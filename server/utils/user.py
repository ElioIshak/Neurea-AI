import uuid

from schemas.auth import UserResponse


def _user_id(current_user: UserResponse) -> uuid.UUID:
    return uuid.UUID(str(current_user.id))