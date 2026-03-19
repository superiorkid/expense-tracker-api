from fastapi import APIRouter

transactions_router_v1 = APIRouter(tags=["Transactions"])


@transactions_router_v1.post("/")
def create_transaction():
    pass
