from fastapi import APIRouter

transactions_router_v1 = APIRouter(tags=["Transactions"])


@transactions_router_v1.get("/")
def create_transaction():
    pass
