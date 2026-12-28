from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    data_dir: str = Field(default="data", validation_alias=AliasChoices("DATA_PATH", "DATA_DIR"))
    top_k: int = 6
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_requests: int = 30
    rate_limit_window: int = 3600
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def data_path(self) -> Path:
        configured = Path(self.data_dir)
        if configured.is_absolute():
            return configured
        return Path(__file__).resolve().parents[1] / configured


settings = Settings()
