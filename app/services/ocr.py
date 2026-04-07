from aiosqlite import IntegrityError
from app.schemas.user import UserOut
from sqlalchemy.orm import Session
import os
import tempfile

from app.core.config import Config
from markdown_it.rules_inline import image
from app.schemas.ocr import OCROutput
from app.core.ocr import processor
from fastapi import UploadFile, HTTPException


def upload_receipt_service(file: UploadFile, config: Config):
    schema_dict = OCROutput.model_json_schema()
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        try:
            content = file.file.read()
            tmp.write(content)
            tmp.flush()  # ensure all data is writen to disk
            tmp.close()

            result = processor.process_receipt(
                image_path=tmp.name, json_schema=schema_dict, model=config.openai_model
            )
            return result
        finally:
            if os.path.exists(tmp.name):
                os.remove(tmp.name)
