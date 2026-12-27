import asyncio
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from db.models.Cases import Status
from schemas.case import CaseCreateInput, CaseUpdateInput
from services import case_services


def test_user_id_converts_string_to_uuid(user):
    """
    Check that the helper converts the user's ID to a UUID.

    Args:
        user: Fake authenticated user.
    Returns:
        None.
    """
    assert case_services._user_id(user) == uuid.UUID(user.id)


def test_create_case_saves_case(db, user, scalar_result):
    """
    Check that a case is created for an existing patient.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    db.execute.return_value = scalar_result(SimpleNamespace(id=patient_id))
    input_data = CaseCreateInput(
        patient_id=patient_id,
        title="Brain MRI case",
        description="Initial review",
        status=Status.ACTIVE,
    )

    result = asyncio.run(case_services.create_case(input_data, user, db))

    assert result.patient_id == patient_id
    assert str(result.user_id) == user.id
    assert result.title == "Brain MRI case"
    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_create_case_missing_patient_raises_404(db, user, scalar_result):
    """
    Check that creating a case for a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)
    input_data = CaseCreateInput(
        patient_id=uuid.uuid4(),
        description="Initial review",
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(case_services.create_case(input_data, user, db))

    assert error.value.status_code == 404


def test_delete_case_deletes_case(db, user, scalar_result):
    """
    Check that an existing case is deleted.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    case = SimpleNamespace(id=uuid.uuid4())
    db.execute.side_effect = [scalar_result(case), SimpleNamespace()]

    result = asyncio.run(case_services.delete_case(case.id, user, db))

    assert result is True
    db.delete.assert_called_once_with(case)
    db.commit.assert_called_once()


def test_delete_case_missing_raises_404(db, user, scalar_result):
    """
    Check that deleting a missing case raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(case_services.delete_case(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_get_cases_returns_user_cases(db, user, scalars_result):
    """
    Check that the user's cases are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    cases = [SimpleNamespace(title="Case 1"), SimpleNamespace(title="Case 2")]
    db.execute.return_value = scalars_result(cases)

    result = asyncio.run(case_services.get_cases(user, db))

    assert result == cases


def test_get_patient_cases_returns_cases(db, user, scalar_result, scalars_result):
    """
    Check that cases belonging to a patient are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    cases = [SimpleNamespace(title="Case 1")]
    db.execute.side_effect = [scalar_result(patient_id), scalars_result(cases)]

    result = asyncio.run(case_services.get_patient_cases(patient_id, user, db))

    assert result == cases


def test_get_patient_cases_missing_patient_raises_404(db, user, scalar_result):
    """
    Check that a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(case_services.get_patient_cases(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_modify_case_updates_fields(db, user, scalar_result):
    """
    Check that an existing case is updated with the given fields.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    case = SimpleNamespace(
        id=uuid.uuid4(),
        title="Old title",
        description="Old description",
        status=Status.DRAFT,
        report=None,
    )
    db.execute.return_value = scalar_result(case)
    input_data = CaseUpdateInput(title="New title", status=Status.COMPLETED)

    result = asyncio.run(case_services.modify_case(case.id, input_data, user, db))

    assert result.title == "New title"
    assert result.status == Status.COMPLETED
    assert result.description == "Old description"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(case)


def test_modify_case_missing_raises_404(db, user, scalar_result):
    """
    Check that modifying a missing case raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)
    input_data = CaseUpdateInput(title="New title")

    with pytest.raises(HTTPException) as error:
        asyncio.run(case_services.modify_case(uuid.uuid4(), input_data, user, db))

    assert error.value.status_code == 404
