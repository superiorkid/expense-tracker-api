from app.schemas.saving_transaction import SavingTransactionOut
from app.schemas.saving_goal import SavingGoalOut
from app.schemas.budget import BudgetDetailOut, BudgetListOut
from app.schemas.user import UserOut
from app.schemas.response import APIResponse
from app.schemas.recurring import RecurringOut
from app.schemas.attachment import AttachmentOut
from app.schemas.category import CategoryOut
from app.schemas.transaction import TransactionOut


TransactionOut.model_rebuild()
CategoryOut.model_rebuild()
AttachmentOut.model_rebuild()
RecurringOut.model_rebuild()
APIResponse.model_rebuild()
UserOut.model_rebuild()
BudgetDetailOut.model_rebuild()
BudgetListOut.model_rebuild()
SavingGoalOut.model_rebuild()
SavingTransactionOut.model_rebuild()
