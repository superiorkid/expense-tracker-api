from fastapi_mail import MessageSchema, MessageType, NameEmail
from datetime import date
from sqlalchemy.orm import Session

from app.core.email import mail
from app.database import SessionLocal
from app.models import User, Transaction
from app.core.templates import render_template


def register_reminder_crons(crons):

    @crons.cron("0 20 * * *", name="daily-expense-reminder", tags=["notification"])
    async def daily_expense_reminder():
        print("daily reminder crons")

        db: Session = SessionLocal()

        try:

            today = date.today()

            users = db.query(User).all()

            for user in users:

                transaction = (
                    db.query(Transaction)
                    .filter(
                        Transaction.user_id == user.id,
                        Transaction.transaction_date == today,
                    )
                    .first()
                )

                if not transaction:
                    html: str = render_template(
                        template_name="emails/daily_expense_reminder.html",
                        context={
                            "username": user.username,
                            "today": today.strftime("%d %B %Y"),
                        },
                    )

                    message = MessageSchema(
                        subject="Daily Expense Remainder",
                        recipients=[NameEmail(name=user.username, email=user.email)],
                        body=html,
                        subtype=MessageType.html,
                    )

                    await mail.send_message(message)

        finally:
            db.close()
