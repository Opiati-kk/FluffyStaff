import re
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(default=55432, ge=1, le=65535)
    postgres_db: str = "fluffystaff"
    postgres_user: str = "fluffystaff"
    postgres_password: SecretStr = Field(min_length=1)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


class Settings(DatabaseSettings):
    bot_token: SecretStr = Field(min_length=1)
    operator_username: str = ""
    worker_ids: frozenset[int] = frozenset()
    balance_admin_ids: frozenset[int] = frozenset()
    worker_api_url: str = ""
    worker_api_token: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def validate_worker_api(self):
        if bool(self.worker_api_url) != bool(self.worker_api_token.get_secret_value()):
            raise ValueError("Заполните WORKER_API_URL и WORKER_API_TOKEN вместе.")
        if self.worker_api_url:
            parsed = urlsplit(self.worker_api_url)
            if (
                parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.query or parsed.fragment
            ):
                raise ValueError("WORKER_API_URL должен быть HTTPS-адресом без логина и параметров.")
        return self

    @field_validator("operator_username")
    @classmethod
    def validate_operator_username(cls, value: str) -> str:
        username = value.strip().removeprefix("@")
        if username and not re.fullmatch(r"[a-zA-Z0-9_]{1,32}", username):
            raise ValueError("Укажите в OPERATOR_USERNAME юзернейм Telegram, например @example")
        return username
