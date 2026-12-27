import asyncio
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from schemas.auth import loginInput, signupInput
from services import auth_service


def login_input():
    """
    Build valid login input data for tests.

    Args:
        None.
    Returns:
        A loginInput instance.
    """
    return loginInput(email="test@example.com", password="Password1!")


def signup_input():
    """
    Build valid signup input data for tests.

    Args:
        None.
    Returns:
        A signupInput instance.
    """
    return signupInput(
        name="Jane Doe",
        email="jane@example.com",
        password="Password1!",
        confirmation_password="Password1!",
    )


def test_login_returns_token(db, scalar_result, monkeypatch):
    """
    Check that valid credentials return a bearer token.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_pass="hashed",
    )
    db.execute.return_value = scalar_result(user)
    monkeypatch.setattr("services.auth_service.verify_pass", lambda p, h: True)
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_DAYS", "10")

    result = asyncio.run(auth_service.login(login_input(), db))

    assert result["token"]
    assert result["token_type"] == "bearer"


def test_login_unknown_email_raises_401(db, scalar_result, monkeypatch):
    """
    Check that an unknown email raises a 401 error.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.login(login_input(), db))

    assert error.value.status_code == 401


def test_login_wrong_password_raises_401(db, scalar_result, monkeypatch):
    """
    Check that a wrong password raises a 401 error.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_pass="hashed",
    )
    db.execute.return_value = scalar_result(user)
    monkeypatch.setattr("services.auth_service.verify_pass", lambda p, h: False)

    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.login(login_input(), db))

    assert error.value.status_code == 401


def test_signup_creates_user(db, scalar_result, monkeypatch):
    """
    Check that signup creates and saves a new user.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    created_user = SimpleNamespace(
        id=uuid.uuid4(),
        name="Jane Doe",
        email="jane@example.com",
    )
    db.execute.side_effect = [scalar_result(None), scalar_result(created_user)]
    monkeypatch.setattr("services.auth_service.hash_pass", lambda p: "hashed")

    result = asyncio.run(auth_service.signup(signup_input(), db))

    assert result is created_user
    db.commit.assert_called_once()


def test_signup_existing_email_raises_http_error(db, scalar_result, monkeypatch):
    """
    Check that signing up with an existing email is rejected.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    existing_user = SimpleNamespace(
        id=uuid.uuid4(),
        email="jane@example.com",
    )
    db.execute.return_value = scalar_result(existing_user)

    with pytest.raises(HTTPException):
        asyncio.run(auth_service.signup(signup_input(), db))


def test_signup_insert_failure_raises_http_error(db, scalar_result, monkeypatch):
    """
    Check that a failed user insert raises an HTTP error.

    Args:
        db: Fake database session.
        scalar_result: Factory for fake scalar query results.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    db.execute.side_effect = [scalar_result(None), scalar_result(None)]
    monkeypatch.setattr("services.auth_service.hash_pass", lambda p: "hashed")

    with pytest.raises(HTTPException):
        asyncio.run(auth_service.signup(signup_input(), db))
