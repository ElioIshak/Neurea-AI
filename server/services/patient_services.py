import uuid

from fastapi import HTTPException
from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from db.models.Patients import Patient
from schemas.auth import UserResponse
from schemas.patient import NewPatientInput, PatientInput, NewPatientOutput, PatientOutput


def _user_id(current_user: UserResponse) -> uuid.UUID:
    """
    Convert the current user's ID to a UUID object.

    Args:
        current_user: Authenticated user data.
    Returns:
        The user's ID as a UUID.
    """
    return uuid.UUID(str(current_user.id))


# create a patient
async def create_patient(new_patient_input: NewPatientInput, current_user: UserResponse, db: Session) -> NewPatientOutput:
    """
    Create and save a patient for the current user.

    Args:
        new_patient_input: Patient data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The created patient.
    """
    patient = Patient(
        **new_patient_input.model_dump(),
        owner_user_id=_user_id(current_user),
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    return patient


# modify an existing patient
async def modify_patient(patient_input: PatientInput, current_user: UserResponse, db: Session) -> PatientOutput:
    """
    Update an existing patient owned by the current user.

    Args:
        patient_input: Patient update data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The updated patient.
    """
    stmt = select(Patient).where(
        Patient.owner_user_id == _user_id(current_user),
        Patient.id == patient_input.id,
    )
    patient = db.execute(stmt).scalar_one_or_none()

    if patient is None:
        raise HTTPException(status_code=404, detail='Patient does not exist')

    updates = patient_input.model_dump(exclude={'id'}, exclude_unset=True)

    for key, val in updates.items():
        setattr(patient, key, val)

    db.commit()
    db.refresh(patient)

    return patient


# delete a patient
async def delete_patient(patient_id: uuid.UUID, current_user: UserResponse, db: Session) -> bool:
    """
    Delete a patient owned by the current user.

    Args:
        patient_id: Patient identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        True when deleted.
    """
    stmt = select(Patient).where(
        Patient.id == patient_id,
        Patient.owner_user_id == _user_id(current_user),
    )
    patient = db.execute(stmt).scalar_one_or_none()

    if patient is None:
        raise HTTPException(status_code=404, detail='Patient does not exist')

    db.delete(patient)
    db.commit()

    return True


# get all patients by user
async def get_patients(current_user: UserResponse, db: Session) -> list[PatientOutput]:
    """
    Get all patients owned by the current user.

    Args:
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of the user's patients.
    """
    stmt = select(Patient).where(Patient.owner_user_id == _user_id(current_user))
    return db.execute(stmt).scalars().all()


# get a patient
async def get_patient(patient_id: uuid.UUID, current_user: UserResponse, db: Session) -> PatientOutput:
    """
    Get one patient owned by the current user.

    Args:
        patient_id: Patient identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The requested patient.
    """
    stmt = select(Patient).where(
        Patient.owner_user_id == _user_id(current_user),
        Patient.id == patient_id,
    )
    patient = db.execute(stmt).scalar_one_or_none()

    if patient is None:
        raise HTTPException(status_code=404, detail='Patient does not exist')

    return patient

# search patients by name
async def search_patients(query: str, current_user: UserResponse, db: Session) -> list[PatientOutput]:
    """
    Search the user's patients by first or last name.

    Args:
        query: Name search text.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of matching patients.
    """
    search = f"%{query.strip()}%"

    stmt = select(Patient).where(
        Patient.owner_user_id == _user_id(current_user),
        Patient.deleted_at == None,
        or_(
            Patient.first_name.ilike(search),
            Patient.last_name.ilike(search)
        )
    )

    data = db.scalars(stmt).all()

    return data