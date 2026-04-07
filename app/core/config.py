from pydantic import SecretStr
import secrets

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    database_url: str
    origins: str

    # security settings
    secret_key: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    algorithm: str

    default_category_color: str = "#0000FF"

    resend_api_key: str
    default_from_email: str

    redis_url: str

    field_encryption_key: str

    imagekit_private_key: str
    imagekit_public_key: str
    imagekit_url_endpoint: str

    mail_username: str
    mail_password: SecretStr
    mail_from: str
    mail_port: int
    mail_server: str
    mail_from_name: str

    openai_api_key: str
    openai_base_url: str
    openai_model: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_configs() -> Config:
    return Config()  # ty:ignore[missing-argument]
