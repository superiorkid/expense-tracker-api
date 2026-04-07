from fastapi import APIRouter
from app.api.v1 import (
    auth,
    users,
    categories,
    transactions,
    recurring_transaction,
    budgets,
    saving_goals,
    saving_transactions,
    exports,
    ocrs,
)

api_router = APIRouter()

api_router.include_router(
    auth.auth_router_v1,
    prefix="/auth",
)
api_router.include_router(
    users.users_router_v1,
    prefix="/users",
)
api_router.include_router(
    categories.categories_router_v1,
    prefix="/categories",
)
api_router.include_router(transactions.transactions_router_v1, prefix="/transactions")
api_router.include_router(
    recurring_transaction.recurring_transaction_router_v1,
    prefix="/recurring-transactions",
)
api_router.include_router(budgets.budgets_router_v1, prefix="/budgets")
api_router.include_router(saving_goals.saving_goals_router_v1, prefix="/saving-goals")
api_router.include_router(
    saving_transactions.saving_transaction_router_v1, prefix="/saving-transactions"
)
api_router.include_router(exports.exports_router_v1, prefix="/exports")
api_router.include_router(ocrs.ocr_router_v1, prefix="/ocr/receipt")
