from app.core.config import get_configs
from imagekitio import ImageKit

config = get_configs()

imagekit = ImageKit(private_key=config.imagekit_private_key)


ALLOWED_IMAGE_TYPES: set[str] = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/avif",
}

ALLOWED_DOCUMENT_TYPES: set[str] = {
    "application/pdf",
}


ALLOWED_TRANSACTION_ATTACHMENT_TYPES: set[str] = ALLOWED_IMAGE_TYPES.union(
    ALLOWED_DOCUMENT_TYPES
)
MAX_TRANSACTION_ATTACHMENT_SIZES: int = 5 * 1024 * 1024  # 5MB
