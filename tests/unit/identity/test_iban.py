import pytest

from rental_marketplace.shared.domain.value_objects.iban import IBAN


VALID_IRANIAN_IBAN = "IR840629600000001003242000"


def test_iban_accepts_valid_iranian_iban():
    assert IBAN(VALID_IRANIAN_IBAN).value == VALID_IRANIAN_IBAN


def test_iban_rejects_invalid_length():
    with pytest.raises(ValueError, match="exactly 26 characters"):
        IBAN("IR3006296000000010032420000")


def test_iban_rejects_invalid_country_prefix():
    with pytest.raises(ValueError, match="start with IR"):
        IBAN("US840629600000001003242000")


def test_iban_rejects_invalid_characters():
    with pytest.raises(ValueError, match="only IR and 24 digits"):
        IBAN("IR84062960000000100324200A")


def test_iban_removes_whitespace_and_uppercases_letters():
    spaced_iban = " ".join(
        (VALID_IRANIAN_IBAN[:2].lower(), VALID_IRANIAN_IBAN[2:4], VALID_IRANIAN_IBAN[4:])
    )
    assert IBAN(f" {spaced_iban} ").value == VALID_IRANIAN_IBAN


def test_iban_rejects_invalid_checksum():
    with pytest.raises(ValueError, match="checksum"):
        IBAN("IR850629600000001003242000")
