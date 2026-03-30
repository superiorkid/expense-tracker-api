import jwt

from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash

from app.core.config import get_configs


class SecurityHandler:
    def __init__(self):
        self._config = get_configs()
        self.password_hash = PasswordHash.recommended()

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self.password_hash.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return self.password_hash.hash(password)

    def create_access_token(
        self, data: dict, expires_delta: timedelta | None = None
    ) -> str:
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
        to_encode.update({"exp": expire})
        return jwt.encode(
            to_encode, self._config.secret_key, algorithm=self._config.algorithm
        )


security = SecurityHandler()
