from functools import lru_cache
from pathlib import Path

from pydantic import PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    advertisement_max_images: PositiveInt = 5
    rental_payment_hold_minutes: PositiveInt = 10
    reservation_lock_duration_minutes: PositiveInt = 10
    advertisement_image_storage_path: Path = Path("./advertisement_images")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
