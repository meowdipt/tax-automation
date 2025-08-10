import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    
    DATABASE_URL: str = "sqlite:///./tax.db"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    REPORTS_DIR: str = "./reports"
    SIGN_WITH: str = "pycryptodome"
    PRIVATE_KEY_PATH: str = "private.pem"
    PUBLIC_KEY_PATH: str = "public.pem"
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    
    @property
    def reports_path(self):
        return Path(self.REPORTS_DIR)

settings = Settings()