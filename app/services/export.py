from app.models.recurring_transaction import RecurringTransaction
from decimal import Decimal
from app.models.budget import Budget
import csv
import io

from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, extract, case
from datetime import date, datetime
from typing import Optional

from app.models.transaction import Transaction, TransactionType
from app.models.category import Category


def export_transactions_service(
    db: Session,
    user_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
    category_id: Optional[int],
    type: Optional[str],
    format: str = "csv",
):
    query = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id)
    )

    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)

    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)

    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    if type:
        query = query.filter(Transaction.type == type)

    transactions = query.order_by(Transaction.transaction_date.desc()).all()

    if format != "csv":
        raise ValueError("Unsupported format")

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        ["id", "date", "type", "amount", "category", "description", "created_at"]
    )

    for tx in transactions:
        writer.writerow(
            [
                tx.id,
                tx.type.value if hasattr(tx.type, "value") else tx.type,
                tx.amount,
                tx.category.name if tx.category else None,
                tx.description,
                tx.created_at,
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transaction.csv"},
    )


def export_category_summary_service(
    db: Session, user_id: int, month: str | None, format: str = "csv"
):
    query = (
        db.query(
            Category.name.label("category"),
            func.sum(Transaction.amount).label("total_spent"),
            func.count(Transaction.id).label("transaction_count"),
        )
        .join(Transaction.category)
        .filter(
            Transaction.user_id == user_id, Transaction.type == TransactionType.EXPENSE
        )
    )

    if month:
        start = datetime.strptime(month, "%Y-%m").date()
        end = (
            datetime(start.year, start.month + 1, 1).date()
            if start.month < 12
            else datetime(start.year + 1, 1, 1).date()
        )
        query = query.filter(
            Transaction.transaction_date >= start, Transaction.transaction_date < end
        )

    results = query.group_by(Category.name).all()

    if format != "csv":
        raise ValueError("Unsupported format")

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["category", "total_spent", "transaction_count"])
    for row in results:
        writer.writerow([row.category, row.total_spent, row.transaction_count])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=category_summary.csv"},
    )


def export_monthly_summary_service(
    db: Session, user_id: int, year: int | None, format: str = "csv"
):
    query = db.query(
        extract("month", Transaction.transaction_date).label("month"),
        func.sum(
            case(
                (Transaction.type == TransactionType.INCOME, Transaction.amount),
                else_=0,
            )
        ).label("income"),
        func.sum(
            case(
                (Transaction.type == TransactionType.EXPENSE, Transaction.amount),
                else_=0,
            )
        ).label("expense"),
    ).filter(Transaction.user_id == user_id)

    if year:
        query = query.filter(extract("year", Transaction.transaction_date) == year)

    results = query.group_by("month").order_by("month").all()

    if format != "csv":
        raise ValueError("Unsupported format")

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["month", "income", "expense", "balance"])

    for row in results:
        balance = (row.income or 0) - (row.expense or 0)
        writer.writerow([int(row.month), row.income or 0, row.expense or 0, balance])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=monthly_summary.csv"},
    )


def export_budget_service(db: Session, user_id: int, format: str = "csv"):
    budgets = (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.user_id == user_id)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        ["category", "budget_amount", "spent", "remaining", "percentage_used"]
    )

    for budget in budgets:
        spent = (
            db.query(func.coalesce(func.sum(Transaction.amount), 0))
            .filter(
                Transaction.user_id == user_id,
                Transaction.category_id,
                budget.category_id,
                Transaction.type == TransactionType.EXPENSE,
            )
            .scalar()
        )

        remaining = budget.amount - spent
        percentage_used = (
            (spent / budget.amount) * 100 if budget.amount > 0 else Decimal(0)
        )

        writer.writerow(
            [
                budget.category.name if budget.category else None,
                budget.amount,
                spent,
                remaining,
                round(percentage_used, 2),
            ]
        )

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=budgets_report.csv"},
    )


def export_recurring_transactions_service(
    db: Session, user_id: int, format: str = "csv"
):
    recurring_transactions = (
        db.query(RecurringTransaction)
        .filter(RecurringTransaction.user_id == user_id)
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        [
            "id",
            "description",
            "amount",
            "type",
            "frequency",
            "start_date",
            "end_date",
            "next_occurrence",
            "is_active",
            "created_at",
        ]
    )

    for r in recurring_transactions:
        writer.writerow(
            [
                r.id,
                r.description,
                r.amount,
                r.type.value if hasattr(r.type, "value") else r.type,
                r.frequency.value if hasattr(r.frequency, "value") else r.frequency,
                r.start_date,
                r.end_date,
                r.next_occurrence,
                r.is_active,
                r.created_at,
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=recurring_transactions.csv"
        },
    )
