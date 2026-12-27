from functools import lru_cache
from pathlib import Path

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql://insureguide:insureguide@postgres:5432/insureguide"
    llm_base_url: str = "https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1"
    llm_api_key: str = ""
    llm_model: str = "deepseek-v4.1-flash-1017"
    llm_enable_thinking: bool = False
    llm_enable_search: bool = False
    top_k: int = 8
    heartbeat_seconds: int = 15


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def load_yaml(name: str) -> dict:
    path = ROOT / "config" / name
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)
