import uuid

from fastapi import Depends, status
from fastapi.routing import APIRouter
from sqlalchemy.orm import Session

from db.db import get_db
from dependencies.auth import get_current_user
from schemas.auth import UserResponse
from schemas.case import CaseCreateInput, CaseUpdateInput, CaseOutput
from services import case_services


router = APIRouter(prefix='/cases', tags=['Cases'])


@router.post('/{user_name}/create', status_code=status.HTTP_201_CREATED, response_model=CaseOutput)
async def create_case(
    user_name: str,
    input: CaseCreateInput,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new case for a patient.

    Args:
        user_name: Username from the route.
        input: Case data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The created case.
    """
    return await case_services.create_case(input, current_user, db)


@router.delete('/{user_name}/delete/{case_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_case(
    user_name: str,
    case_id: uuid.UUID,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Delete an existing case.

    Args:
        user_name: Username from the route.
        case_id: Case identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        None.
    """
    await case_services.delete_case(case_id, current_user, db)


@router.get('/{user_name}/get_cases', status_code=status.HTTP_200_OK, response_model=list[CaseOutput])
async def get_cases(
    user_name: str,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get all cases owned by the current user.

    Args:
        user_name: Username from the route.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of cases.
    """
    return await case_services.get_cases(current_user, db)


@router.get('/{user_name}/get_patient_cases/{patient_id}', status_code=status.HTTP_200_OK, response_model=list[CaseOutput])
async def get_patient_cases(
    user_name: str,
    patient_id: uuid.UUID,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get all cases belonging to a patient.

    Args:
        user_name: Username from the route.
        patient_id: Patient identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of patient cases.
    """
    return await case_services.get_patient_cases(patient_id, current_user, db)


@router.put('/{user_name}/modify/{case_id}', status_code=status.HTTP_200_OK, response_model=CaseOutput)
async def modify_case(
    user_name: str,
    case_id: uuid.UUID,
    input: CaseUpdateInput,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Modify an existing case.

    Args:
        user_name: Username from the route.
        case_id: Case identifier.
        input: Updated case data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The updated case.
    """
    return await case_services.modify_case(case_id, input, current_user, db)
