from cryptography.fernet import Fernet, InvalidToken
from app.core.config import get_configs


class FieldEncryption:
    def __init__(self):
        config = get_configs()
        if not config.field_encryption_key:
            raise RuntimeError("FIELD_ENCRYPTION_KEY is not configured.")

        key = config.field_encryption_key
        if isinstance(key, str):
            key = key.encode()

        self._cipher = Fernet(key)

    def encrypt_text(self, value: str | None) -> str | None:
        if not value:
            return value
        encrypted = self._cipher.encrypt(value.encode())
        return encrypted.decode()

    def decrypt_text(self, value: str | None) -> str | None:
        if not value:
            return value

        try:
            decrypted = self._cipher.decrypt(value.encode())
            return decrypted.decode()
        except InvalidToken:
            raise ValueError("Failed to decrypt value. Possibly wrong encryption key.")


field_encryption = FieldEncryption()
