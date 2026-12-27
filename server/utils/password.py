import bcrypt
import os


def verify_pass(password: str, hashed_pass:str) -> bool:
    """
    Check whether a plain password matches a hashed password.

    Args:
        password: Plain-text password.
        hashed_pass: Stored hashed password.
    Returns:
        True if the password matches, otherwise False.
    """
    return bcrypt.checkpw(password.encode(), hashed_pass.encode())


def hash_pass(password: str) -> str:
    """
    Hash a plain password using the configured salt.

    Args:
        password: Plain-text password.
    Returns:
        The hashed password.
    """
    salt = os.getenv('SALT')
    salt_bytes = salt.encode() if salt else bcrypt.gensalt()

    return bcrypt.hashpw(password.encode(), salt_bytes).decode()