from app.core.crons.jobs.budgets import register_budget_crons
from app.core.crons.jobs.reminders import register_reminder_crons
from app.core.crons.jobs.recurring_transactions import register_recurring_crons

from fastapi import FastAPI
from fastapi_crons import Crons

from app.core.redis import redis_client


def setup_crons(app: FastAPI):
    crons = Crons(app)

    register_recurring_crons(crons)
    register_reminder_crons(crons)
    register_budget_crons(crons)

    return crons
