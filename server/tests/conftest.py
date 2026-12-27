import os
import uuid
from unittest.mock import MagicMock

import pytest

# Prevent db.db from failing on import when no .env file is present.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://test:test@localhost:5432/neurea_test",
)

from schemas.auth import UserResponse

# Import all models, like main.py does, so SQLAlchemy can resolve relationships.
from db.models.Cases import Case
from db.models.CaseResearchPapers import CaseResearchPaper
from db.models.Chats import Chat
from db.models.Messages import Message
from db.models.Mris import MRI
from db.models.MRIFile import MRIFile
from db.models.Papers import Paper
from db.models.Patients import Patient
from db.models.Users import User


@pytest.fixture
def db():
    """
    Provide a fake database session for service tests.

    Args:
        None.
    Returns:
        A MagicMock standing in for a SQLAlchemy Session.
    """
    return MagicMock()


@pytest.fixture
def user():
    """
    Provide a fake authenticated user.

    Args:
        None.
    Returns:
        A UserResponse with a generated ID.
    """
    return UserResponse(
        id=str(uuid.uuid4()),
        name="Test User",
        email="test@example.com",
    )


@pytest.fixture
def scalar_result():
    """
    Build a fake query result whose scalar_one_or_none returns a value.

    Args:
        None.
    Returns:
        A factory function that takes the value to return.
    """
    def make(value):
        """
        Create a fake scalar query result.

        Args:
            value: Value returned by scalar_one_or_none().
        Returns:
            The fake result object.
        """
        result = MagicMock()
        result.scalar_one_or_none.return_value = value
        return result

    return make


@pytest.fixture
def scalars_result():
    """
    Build a fake query result whose scalars().all() returns a list.

    Args:
        None.
    Returns:
        A factory function that takes the list to return.
    """
    def make(values):
        """
        Create a fake list query result.

        Args:
            values: List returned by scalars().all().
        Returns:
            The fake result object.
        """
        result = MagicMock()
        result.scalars.return_value.all.return_value = values
        return result

    return make
