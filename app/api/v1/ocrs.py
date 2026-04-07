from app.schemas.transaction import TransactionOut
from app.services.cache import CacheService
from app.schemas.ocr import OCROutput
from app.schemas.response import APIResponse
from app.core.config import Config, get_configs
from app.utils.response import success_response
from app.services.ocr import upload_receipt_service
from sqlalchemy.orm import Session
from typing import Annotated
from fastapi import APIRouter, Depends, UploadFile, status, File

from app.schemas.user import UserOut
from app.api.deps import get_db, get_current_active_user, get_cache


ocr_router_v1 = APIRouter(tags=["OCR"])


@ocr_router_v1.post(
    "/",
    response_model=APIResponse[OCROutput],
    status_code=status.HTTP_200_OK,
    summary="",
    description="",
)
def upload_receipt(
    _current_user: Annotated[UserOut, Depends(get_current_active_user)],
    config: Annotated[Config, Depends(get_configs)],
    file: Annotated[UploadFile, File(...)],
):
    results = upload_receipt_service(file=file, config=config)
    return success_response(
        data=results, message="Extract data from receipt successfully"
    )
