import pytest

from app.auth import hash_password, verify_password


def test_password_hash_verifies_correct_password():
    password_hash = hash_password("demo-password")

    assert password_hash != "demo-password"
    assert verify_password("demo-password", password_hash)


def test_wrong_password_is_rejected():
    password_hash = hash_password("demo-password")

    assert not verify_password("wrong-password", password_hash)


def test_hashes_use_different_salts():
    first_hash = hash_password("demo-password")
    second_hash = hash_password("demo-password")

    assert first_hash != second_hash
    assert verify_password("demo-password", first_hash)
    assert verify_password("demo-password", second_hash)


def test_empty_password_is_rejected():
    with pytest.raises(ValueError):
        hash_password("")


def test_password_over_72_bytes_is_rejected():
    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_invalid_hash_is_rejected():
    assert not verify_password("demo-password", "not-a-valid-hash")