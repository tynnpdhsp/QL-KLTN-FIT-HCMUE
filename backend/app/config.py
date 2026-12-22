from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://kltn:kltn@127.0.0.1:5434/kltn"
    secret_key: str
    site_url: str = "http://localhost:5173"
    storage_dir: Path = ROOT / "backend" / "storage"
    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_security: Literal["none", "starttls", "tls"] = "none"
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "kltn@fit.test"


settings = Settings()
