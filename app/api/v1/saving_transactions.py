from fastapi import APIRouter

saving_transaction_router_v1 = APIRouter(tags=["Saving Goals"])


@saving_transaction_router_v1.get("/{transaction_id}")
def detail_saving_transaction():
    pass


@saving_transaction_router_v1.delete("/{transaction_id}")
def delete_saving_transaction():
    pass
