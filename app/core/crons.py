from app.core.redis import redis_client
from fastapi import FastAPI
from sqlalchemy.orm import Session
from datetime import date
from fastapi_crons import Crons
from fastapi_crons.state import RedisStateBackend

from app.models.transaction import Transaction
from app.services.recurring_transaction import should_generate_transaction
from app.models.recurring_transaction import RecurringTransaction
from app.api.deps import get_db


# TODO: change sqllite to redis
def setup_crons(app: FastAPI):
    # state = RedisStateBackend(redis_client=redis_client.client)
    # crons = Crons(app, state_backend=state)

    crons = Crons(app)

    @crons.cron("* * * * *", name="test-cron")
    async def test():
        print("redis cron test")

    @crons.cron("0 0 * * *", name="process-recurring-transactions", tags=["recurring"])
    async def process_recurring_transactions():
        today = date.today()
        db: Session = next(get_db())

        recurring_list = db.query(RecurringTransaction).all()
        for recurring in recurring_list:
            if recurring.start_date > today:
                continue
            if recurring.end_date and recurring.end_date < today:
                continue

            if should_generate_transaction(recurring, today):
                transaction = Transaction(
                    amount=recurring.amount,
                    type=recurring.type,
                    description=recurring.description,
                    transaction_date=today,
                    category_id=recurring.category_id,
                    recurring_id=recurring.id,
                )
                db.add(transaction)
        db.commit()

    @crons.cron("0 8 * * *", name="send-transaction-reminders", tags=["notification"])
    async def send_transaction_reminders():
        print("TODO: notification reminders...")

    return crons
