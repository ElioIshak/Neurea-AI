import uuid
import zipfile

from enum import Enum
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models.Cases import Case
from db.models.Mris import MRI
from db.models.Patients import Patient
from db.models.Users import User
from schemas import mri, auth
from utils import extension as ext


class MRIType(str, Enum):
    DICOM = "dicom"
    NIFTI = "nifti"
    OTHER = "other"

# detect the mri type
def detect_mri_archive_type(path: str) -> MRIType:
    """
    Detect whether a zip archive contains DICOM or NIfTI files.

    Args:
        path: Path to the zip archive.
    Returns:
        The detected MRI type.
    """
    has_dicom = False
    has_nifti = False

    with zipfile.ZipFile(path, mode='r') as zip:
        file_list = zip.namelist()

        for file_path in file_list:

            if not file_path.endswith('/'):

                with zip.open(file_path) as file:

                    if ext.is_dicom(file):
                        has_dicom = True

                    elif ext.is_nifti(file):
                        has_nifti = True

                    if has_nifti and has_dicom:
                        raise ValueError("Mixed MRI formats are not supported.")

    if has_dicom:
        return MRIType.DICOM

    if has_nifti:
        return MRIType.NIFTI

    raise ValueError("No valid MRI files found.")

# generate storage_key
def generate_storage_key(mri_id: uuid.UUID, file_name: str, file_extension: str) -> str:
    """
    Build the storage key for an MRI archive.

    Args:
        mri_id: MRI identifier.
        file_name: File name without extension.
        file_extension: File extension.
    Returns:
        The generated storage key.
    """
    key = '/'.join(['mris', f'{mri_id}', f'{file_name}.{file_extension}'])

    return key

# create a mri
async def create_mri(new_mri_input: mri.NewMriInput, current_user: auth.UserResponse, db: Session):
    """
    Create an MRI record (not implemented yet).

    Args:
        new_mri_input: New MRI data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        Not implemented.
    """
    pass

# get a mri of a case
async def get_mri(mri_id: uuid.UUID, current_user: auth.UserResponse, db: Session):
    """
    Get an MRI by ID (not implemented yet).

    Args:
        mri_id: MRI identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        Not implemented.
    """
    pass

# get all mris
async def get_all_mris(db: Session):
    """
    Get all MRIs (not implemented yet).

    Args:
        db: Database session.
    Returns:
        Not implemented.
    """
    pass

# get all mris of a patient
async def get_patient_mris(current_user: auth.UserResponse, db: Session):
    """
    Get MRIs for a patient (not implemented yet).

    Args:
        current_user: Authenticated user.
        db: Database session.
    Returns:
        Not implemented.
    """
    pass

# delete a mri
async def delete_mri(current_user: auth.UserResponse, db: Session):
    """
    Delete an MRI (not implemented yet).

    Args:
        current_user: Authenticated user.
        db: Database session.
    Returns:
        Not implemented.
    """
    pass