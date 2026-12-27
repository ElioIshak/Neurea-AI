import asyncio
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from schemas.patient import NewPatientInput, PatientInput
from services import patient_services


def test_user_id_converts_string_to_uuid(user):
    """
    Check that the helper converts the user's ID to a UUID.

    Args:
        user: Fake authenticated user.
    Returns:
        None.
    """
    assert patient_services._user_id(user) == uuid.UUID(user.id)


def test_create_patient_saves_patient(db, user):
    """
    Check that a patient is created and saved for the current user.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
    Returns:
        None.
    """
    input_data = NewPatientInput(first_name="Jane", last_name="Doe")

    result = asyncio.run(patient_services.create_patient(input_data, user, db))

    assert result.first_name == "Jane"
    assert str(result.owner_user_id) == user.id
    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_modify_patient_updates_fields(db, user, scalar_result):
    """
    Check that an existing patient is updated with the given fields.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    patient = SimpleNamespace(
        id=patient_id,
        owner_user_id=uuid.UUID(user.id),
        first_name="Old",
        last_name="Name",
    )
    db.execute.return_value = scalar_result(patient)
    input_data = PatientInput(id=patient_id, first_name="New")

    result = asyncio.run(patient_services.modify_patient(input_data, user, db))

    assert result.first_name == "New"
    assert result.last_name == "Name"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(patient)


def test_modify_patient_missing_raises_404(db, user, scalar_result):
    """
    Check that modifying a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    db.execute.return_value = scalar_result(None)
    input_data = PatientInput(id=patient_id, first_name="New")

    with pytest.raises(HTTPException) as error:
        asyncio.run(patient_services.modify_patient(input_data, user, db))

    assert error.value.status_code == 404


def test_delete_patient_deletes_patient(db, user, scalar_result):
    """
    Check that an existing patient is deleted.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    patient = SimpleNamespace(id=uuid.uuid4())
    db.execute.return_value = scalar_result(patient)

    result = asyncio.run(patient_services.delete_patient(patient.id, user, db))

    assert result is True
    db.delete.assert_called_once_with(patient)
    db.commit.assert_called_once()


def test_delete_patient_missing_raises_404(db, user, scalar_result):
    """
    Check that deleting a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(patient_services.delete_patient(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_get_patients_returns_user_patients(db, user, scalars_result):
    """
    Check that the user's patients are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    patients = [SimpleNamespace(first_name="Jane"), SimpleNamespace(first_name="John")]
    db.execute.return_value = scalars_result(patients)

    result = asyncio.run(patient_services.get_patients(user, db))

    assert result == patients


def test_get_patient_returns_patient(db, user, scalar_result):
    """
    Check that a single patient is returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    patient = SimpleNamespace(id=uuid.uuid4(), first_name="Jane")
    db.execute.return_value = scalar_result(patient)

    result = asyncio.run(patient_services.get_patient(patient.id, user, db))

    assert result == patient


def test_get_patient_missing_raises_404(db, user, scalar_result):
    """
    Check that getting a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(patient_services.get_patient(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_search_patients_returns_matches(db, user):
    """
    Check that patient search returns matching patients.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
    Returns:
        None.
    """
    patients = [SimpleNamespace(first_name="Alice")]
    db.scalars.return_value.all.return_value = patients

    result = asyncio.run(patient_services.search_patients(" ali ", user, db))

    assert result == patients
    db.scalars.assert_called_once()
