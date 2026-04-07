from app.core.config import get_configs
from receipt_ocr import OpenAIProvider, ReceiptProcessor

config = get_configs()

provider = OpenAIProvider(
    api_key=config.openai_api_key, base_url=config.openai_base_url
)

processor = ReceiptProcessor(provider)
