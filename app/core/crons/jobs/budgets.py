from fastapi_mail import MessageSchema, NameEmail, MessageType
from decimal import Decimal
from sqlalchemy.orm import Session, joinedload

from app.core.email import mail
from app.services.budget import calculate_budget_spent
from app.database import SessionLocal
from app.models import Budget
from app.core.templates import render_template


def register_budget_crons(crons):
    @crons.cron("0 19 * * *", name="budget-warning", tags=["budget"])
    async def budget_warning():

        db: Session = SessionLocal()

        try:

            budgets: list[Budget] = (
                db.query(Budget).options(joinedload(Budget.user)).all()
            )

            for budget in budgets:
                spent = calculate_budget_spent(db, budget)
                if spent >= budget.amount * Decimal(0.8):
                    html = render_template(
                        template_name="emails/budget_warning.html",
                        context={
                            "username": budget.user.username,
                            "category": (
                                budget.category.name if budget.category else "General"
                            ),
                            "budget_amount": budget.amount,
                            "spent_amount": spent,
                            "percentage": int((spent / budget.amount) * 100),
                        },
                    )

                    message = MessageSchema(
                        subject="Budget Warning",
                        recipients=[
                            NameEmail(
                                name=budget.user.username, email=budget.user.email
                            )
                        ],
                        body=html,
                        subtype=MessageType.html,
                    )

                    await mail.send_message(message)

        finally:
            db.close()
