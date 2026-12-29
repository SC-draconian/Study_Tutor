from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROVIDER_ORDER: tuple[str, ...] = ("openai", "gemini", "groq", "openrouter", "ollama")


@dataclass(frozen=True)
class ProviderConfig:
    id: str
    label: str
    base_url: str | None
    api_key: str
    model: str
    is_free: bool
    env_var: str
    available: bool

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "model": self.model,
            "is_free": self.is_free,
            "env_var": self.env_var,
            "available": self.available,
        }


def _probe_ollama(base_url: str) -> bool:
    """Quick, non-blocking check to see if a local Ollama server is running."""
    tags_url = base_url.rstrip("/")
    if tags_url.endswith("/v1"):
        tags_url = tags_url[:-3]
    tags_url = f"{tags_url}/api/tags"
    try:
        resp = httpx.get(tags_url, timeout=0.35)
        return resp.status_code == 200
    except Exception:
        return False


class Settings(BaseSettings):
    # OpenAI (Primary)
    openai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    openai_model: str = Field(default="", validation_alias=AliasChoices("OPENAI_MODEL", "CHAT_MODEL"))
    embedding_model: str = "text-embedding-3-small"

    # Google Gemini (Free Tier — OpenAI-compatible)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Groq (Free Tier — OpenAI-compatible)
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    # OpenRouter (Free Tier — OpenAI-compatible)
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"

    # Ollama (Local / Offline — OpenAI-compatible)
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"
    enable_ollama: bool = False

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

    @property
    def resolved_openai_model(self) -> str:
        return (self.openai_model or self.chat_model or "gpt-4o-mini").strip()

    def get_providers(self, probe_local: bool = True) -> list[ProviderConfig]:
        ollama_available = bool(self.enable_ollama)
        if not ollama_available and probe_local:
            ollama_available = _probe_ollama(self.ollama_base_url)

        return [
            ProviderConfig(
                id="openai",
                label="OpenAI",
                base_url=None,
                api_key=self.openai_api_key.strip(),
                model=self.resolved_openai_model,
                is_free=False,
                env_var="OPENAI_API_KEY",
                available=bool(self.openai_api_key.strip()),
            ),
            ProviderConfig(
                id="gemini",
                label="Gemini (Free)",
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=self.gemini_api_key.strip(),
                model=self.gemini_model.strip() or "gemini-3.5-flash-lite",
                is_free=True,
                env_var="GEMINI_API_KEY",
                available=bool(self.gemini_api_key.strip()),
            ),
            ProviderConfig(
                id="groq",
                label="Groq (Free)",
                base_url="https://api.groq.com/openai/v1",
                api_key=self.groq_api_key.strip(),
                model=self.groq_model.strip() or "openai/gpt-oss-120b",
                is_free=True,
                env_var="GROQ_API_KEY",
                available=bool(self.groq_api_key.strip()),
            ),
            ProviderConfig(
                id="openrouter",
                label="OpenRouter (Free)",
                base_url="https://openrouter.ai/api/v1",
                api_key=self.openrouter_api_key.strip(),
                model=self.openrouter_model.strip() or "openrouter/free",
                is_free=True,
                env_var="OPENROUTER_API_KEY",
                available=bool(self.openrouter_api_key.strip()),
            ),
            ProviderConfig(
                id="ollama",
                label="Ollama (Local)",
                base_url=self.ollama_base_url.strip() or "http://localhost:11434/v1",
                api_key="ollama",
                model=self.ollama_model.strip() or "llama3.2",
                is_free=True,
                env_var="ENABLE_OLLAMA=true (or run Ollama locally)",
                available=ollama_available,
            ),
        ]

    def get_default_provider_id(self, probe_local: bool = True) -> str | None:
        for provider in self.get_providers(probe_local=probe_local):
            if provider.available:
                return provider.id
        return None


settings = Settings()
