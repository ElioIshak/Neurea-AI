import bcrypt

from utils.password import hash_pass, verify_pass


def test_hash_and_verify_password(monkeypatch):
    """
    Check that a password can be hashed and then verified.

    Args:
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    monkeypatch.setenv("SALT", bcrypt.gensalt().decode())

    hashed = hash_pass("Password1!")

    assert verify_pass("Password1!", hashed) is True
