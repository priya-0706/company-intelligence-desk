"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str = Field(default="")
    tavily_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-1.5-flash")
    whatsapp_access_token: str = Field(default="")
    whatsapp_phone_number_id: str = Field(default="")
    whatsapp_verify_token: str = Field(default="local-demo-token")
    whatsapp_app_secret: str = Field(default="")
    database_url: str = Field(default="sqlite:///./data/company_research.db")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


SETTINGS = Settings()
DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
