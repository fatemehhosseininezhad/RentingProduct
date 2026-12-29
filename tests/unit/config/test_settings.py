from pathlib import Path

import pytest
from pydantic import ValidationError

from rental_marketplace.advertisement.infrastructure.file_storage.local_file_storage import (
    LocalFileStorage,
)
from rental_marketplace.config.settings import Settings, get_settings


ENVIRONMENT_VARIABLES = (
    "ADVERTISEMENT_MAX_IMAGES",
    "RENTAL_PAYMENT_HOLD_MINUTES",
    "RESERVATION_LOCK_DURATION_MINUTES",
    "ADVERTISEMENT_IMAGE_STORAGE_PATH",
)


@pytest.fixture
def isolated_environment(monkeypatch):
    for name in ENVIRONMENT_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()


def test_settings_load_defaults_without_environment_or_dotenv(isolated_environment):
    settings = Settings(_env_file=None)

    assert settings.advertisement_max_images == 5
    assert settings.rental_payment_hold_minutes == 10
    assert settings.reservation_lock_duration_minutes == 10
    assert settings.advertisement_image_storage_path == Path("./advertisement_images")


def test_settings_read_system_environment_variables(isolated_environment, monkeypatch):
    monkeypatch.setenv("ADVERTISEMENT_MAX_IMAGES", "7")
    monkeypatch.setenv("RENTAL_PAYMENT_HOLD_MINUTES", "12")
    monkeypatch.setenv("RESERVATION_LOCK_DURATION_MINUTES", "8")
    monkeypatch.setenv("ADVERTISEMENT_IMAGE_STORAGE_PATH", "./test-images")

    settings = Settings(_env_file=None)

    assert settings.advertisement_max_images == 7
    assert settings.rental_payment_hold_minutes == 12
    assert settings.reservation_lock_duration_minutes == 8
    assert settings.advertisement_image_storage_path == Path("./test-images")


def test_settings_read_numeric_values_from_dotenv(isolated_environment, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "ADVERTISEMENT_MAX_IMAGES=6\n"
        "RENTAL_PAYMENT_HOLD_MINUTES=15\n"
        "RESERVATION_LOCK_DURATION_MINUTES=9\n"
        "ADVERTISEMENT_IMAGE_STORAGE_PATH=./from-dotenv\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.advertisement_max_images == 6
    assert settings.rental_payment_hold_minutes == 15
    assert settings.reservation_lock_duration_minutes == 9
    assert settings.advertisement_image_storage_path == Path("./from-dotenv")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("ADVERTISEMENT_MAX_IMAGES", "0"),
        ("ADVERTISEMENT_MAX_IMAGES", "-1"),
        ("ADVERTISEMENT_MAX_IMAGES", "many"),
        ("RENTAL_PAYMENT_HOLD_MINUTES", "0"),
        ("RENTAL_PAYMENT_HOLD_MINUTES", "-5"),
        ("RESERVATION_LOCK_DURATION_MINUTES", "0"),
        ("RESERVATION_LOCK_DURATION_MINUTES", "-2"),
    ],
)
def test_settings_reject_invalid_numeric_values(
    isolated_environment, monkeypatch, field, value
):
    monkeypatch.setenv(field, value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_get_settings_returns_one_cached_instance(isolated_environment):
    assert get_settings() is get_settings()


def test_local_file_storage_uses_centralized_storage_path(
    isolated_environment, monkeypatch, tmp_path
):
    monkeypatch.setenv("ADVERTISEMENT_IMAGE_STORAGE_PATH", str(tmp_path))

    assert LocalFileStorage().root == tmp_path.resolve()
