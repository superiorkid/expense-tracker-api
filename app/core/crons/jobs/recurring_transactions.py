from app.models.transaction import TransactionType
from app.services.recurring_transaction import calculate_next_occurrence
from datetime import datetime, date, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import SessionLocal
from app.models import RecurringTransaction, Transaction


def register_recurring_crons(crons):
    @crons.cron(
        "*/5 * * * *", name="process-recurring-transactions", tags=["transaction"]
    )
    async def process_recurring_transactions():

        db: Session = SessionLocal()

        try:
            now = datetime.now(timezone.utc)

            recurrings = (
                db.execute(
                    select(RecurringTransaction).where(
                        RecurringTransaction.is_active == True,
                        RecurringTransaction.next_occurrence <= now,
                    )
                )
                .scalars()
                .all()
            )

            for recurring in recurrings:

                transaction = Transaction(
                    amount=recurring.amount,
                    description=recurring.description,
                    type=TransactionType(recurring.type),
                    category_id=recurring.category_id,
                    user_id=recurring.user_id,
                    recurring_id=recurring.id,
                    transaction_date=recurring.next_occurrence,
                )

                db.add(transaction)

                recurring.next_occurrence = calculate_next_occurrence(
                    recurring.next_occurrence, recurring.frequency
                )

                if (
                    recurring.end_date
                    and recurring.next_occurrence > recurring.end_date
                ):
                    recurring.is_active = False

            db.commit()

        finally:
            db.close()
