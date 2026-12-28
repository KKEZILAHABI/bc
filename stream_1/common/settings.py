"""Settings read from environment variables. The defaults are those in .env.example."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment variables used by the Python code."""

    # Error messages must not print passwords or keys
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    database_url: str
    test_database_url: str | None = None
    data_source: Literal["pinned", "hdx"] = "hdx"
    stream2_impl: Literal["stub", "real"] = "stub"
    stream3_impl: Literal["stub", "real"] = "stub"
    admin_api_key: SecretStr = SecretStr("")
    cors_origins: str = "http://localhost:5180"
    git_sha: str = "dev"


@lru_cache
def get_settings() -> Settings:
    """Read the settings once per process."""
    return Settings()
