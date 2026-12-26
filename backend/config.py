import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, HttpUrl, SecretStr


class Settings(BaseModel):
    supabase_url: HttpUrl | None = None
    supabase_publishable_key: SecretStr | None = None
    supabase_secret_key: SecretStr | None = None
    sarvam_api_key: SecretStr | None = None
    allowed_frontend_origin: str = ""


def load_settings() -> Settings:
    local = dotenv_values(Path(__file__).with_name(".env"))
    values = {
        field: os.environ.get(field.upper(), local.get(field.upper()))
        for field in Settings.model_fields
    }
    return Settings(**{field: value for field, value in values.items() if value})
