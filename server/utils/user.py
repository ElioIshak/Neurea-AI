import uuid

from schemas.auth import UserResponse


def _user_id(current_user: UserResponse) -> uuid.UUID:
    """
    Convert the current user's ID to a UUID object.

    Args:
        current_user: Authenticated user data.
    Returns:
        The user's ID as a UUID.
    """
    return uuid.UUID(str(current_user.id))