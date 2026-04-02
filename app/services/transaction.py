from concurrent.futures import ThreadPoolExecutor
from imagekitio.types.file_upload_response import FileUploadResponse
import base64
from app.core.imagekit import (
    ALLOWED_TRANSACTION_ATTACHMENT_TYPES,
    MAX_TRANSACTION_ATTACHMENT_SIZES,
    imagekit,
)
from app.core.field_encryption import field_encryption
from app.services.recurring_transaction import calculate_next_occurrence
from sqlalchemy import or_
from app.utils.response import success_response
from typing import Optional, List, Tuple, Union
from fastapi import HTTPException, status, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, exc

from app.models.transaction_attachment import TransactionAttachment
from app.models.transaction import Transaction
from app.schemas.user import UserOut
from app.schemas.transaction import CreateTransaction, UpdateTransaction
from app.models.category import Category
from app.models.recurring_transaction import RecurringTransaction


def create_transaction_service(
    payload: CreateTransaction, db: Session, current_user: UserOut
):
    try:
        data = payload.model_dump(
            exclude={"attachment_ids", "recurring"}, exclude_unset=True
        )

        description = data.get("description")
        if description:
            data["description"] = field_encryption.encrypt_text(description)

        attachment_ids = payload.attachment_ids or []
        recurring: Union[RecurringTransaction, None] = None

        if payload.recurring:
            start_date = payload.recurring.start_date

            recurring = RecurringTransaction(
                amount=payload.amount,
                type=payload.type,
                description=data.get("description"),
                category_id=payload.category_id,
                frequency=payload.recurring.frequency,
                start_date=payload.recurring.start_date,
                end_date=payload.recurring.end_date,
                next_occurrence=calculate_next_occurrence(
                    start_date, payload.recurring.frequency
                ),
                user_id=current_user.id,
            )
            db.add(recurring)
            db.flush()  # get recurring.id

        new_transaction = Transaction(
            **data,
            user_id=current_user.id,
            recurring_id=recurring.id if recurring else None,
        )
        db.add(new_transaction)
        # Flush sends the data to the DB and generates the new_transaction.id
        # without finishing the actual SQL transaction yet.
        db.flush()

        if attachment_ids:
            db.query(TransactionAttachment).filter(
                TransactionAttachment.id.in_(attachment_ids)
            ).update({"transaction_id": new_transaction.id}, synchronize_session=False)

        db.commit()
        db.refresh(new_transaction)
        return new_transaction
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error (possibly invalid foreign key or duplicate data)",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong. Failed to create transaction",
        )


def list_transactions_service(
    db: Session,
    current_user: UserOut,
    search: Optional[str] = None,
    page: int = 1,
    size: int = 20,
) -> Tuple[List[Transaction], int]:
    query = (
        db.query(Transaction)
        .join(Transaction.category, isouter=True)
        .filter(Transaction.user_id == current_user.id)
    )

    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Category.name.ilike(search_filter),
        )

    total_transactions = query.count()

    offset = (page - 1) * size
    transactions = (
        query.options(
            joinedload(Transaction.category),
            joinedload(Transaction.attachments),
            joinedload(Transaction.recurring),
        )
        .order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc())
        .offset(offset)
        .limit(size)
        .all()
    )

    for transaction in transactions:
        if transaction.description:
            transaction.description = field_encryption.decrypt_text(
                transaction.description
            )

        if transaction.recurring and transaction.recurring.description:
            transaction.recurring.description = field_encryption.decrypt_text(
                transaction.recurring.description
            )

    return transactions, total_transactions


def detail_transaction_service(
    transaction_id: int,
    db: Session,
    current_user: UserOut,
):
    transaction = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id)
        .options(
            joinedload(Transaction.attachments),
            joinedload(Transaction.category),
            joinedload(Transaction.recurring),
        )
        .first()
    )

    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with ID {transaction_id} not found or access denied.",
        )

    if transaction.description:
        transaction.description = field_encryption.decrypt_text(transaction.description)

    if transaction.recurring and transaction.recurring.description:
        transaction.recurring.description = field_encryption.decrypt_text(
            transaction.recurring.description
        )

    return transaction


def update_transaction_service(
    transaction_id: int,
    payload: UpdateTransaction,
    db: Session,
    current_user: UserOut,
) -> Transaction:
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )

    if transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this transaction",
        )

    updated_data = payload.model_dump(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(transaction, key, value)

    try:
        db.commit()
        db.refresh(transaction)
        return transaction
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error (possibly invalid foreign key or duplicate data)",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred while updating transaction",
        )


def delete_transaction_service(transaction_id: int, db: Session, current_user: UserOut):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )

    if transaction.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this transaction",
        )

    try:
        db.delete(transaction)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete transaction due to related data",
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred while deleting transaction",
        )


executor = ThreadPoolExecutor()


def upload_transaction_attachments_service(files: List[UploadFile], db: Session):
    attachments: List[TransactionAttachment] = []

    for file in files:
        if file.content_type not in ALLOWED_TRANSACTION_ATTACHMENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: {file.content_type}",
            )

        contents = file.file.read()
        if len(contents) > MAX_TRANSACTION_ATTACHMENT_SIZES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File exceed 5mb limits",
            )

        upload: FileUploadResponse = imagekit.files.upload(
            file=contents,
            file_name=file.filename if file.filename else "default",
            folder="/fastapi-expense",
        )

        attachment = TransactionAttachment(
            file_url=upload.file_path,
            file_type=upload.file_type,
            file_size=upload.size,
            file_name=upload.name,
        )

        db.add(attachment)
        attachments.append(attachment)

    db.commit()
    for attachment in attachments:
        db.refresh(attachment)

    return attachments
