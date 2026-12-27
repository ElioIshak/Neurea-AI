import tempfile
import uuid
import zipfile

from enum import Enum
from fastapi import HTTPException, UploadFile
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models.Cases import Case
from db.models.Mris import MRI, MRIFormat
from db.models.Patients import Patient
from db.models.Users import User
from services.core.config import settings
from services.mri.processors.dicom_archive_processor import DicomArchiveProcessor
from services.mri.processors.nifti_archive_processor import NiftiArchiveProcessor
from schemas import mri, auth
from utils import extension as ext
from utils import user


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
async def create_mri(new_mri_input: mri.NewMRIInput, current_user: auth.UserResponse, db: Session) -> mri.NewMRIOutput:
    """
    Create and save an MRI record for a user-owned patient.

    Args:
        new_mri_input: New MRI data.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The created MRI record.
    """
    user_id = user._user_id(current_user)

    patient_stmt = select(Patient).where(
        Patient.id == new_mri_input.patient_id,
        Patient.owner_user_id == user_id,
    )
    patient = db.execute(patient_stmt).scalar_one_or_none()

    if patient is None:
        raise HTTPException(status_code=404, detail='Patient does not exist')

    archive_path = Path(new_mri_input.file_name)

    if not archive_path.is_absolute() and not archive_path.exists():
        stored_path = settings.MRI_STORAGE_PATH / archive_path
        if stored_path.exists():
            archive_path = stored_path

    archive_type = detect_mri_archive_type(str(archive_path))

    if archive_type == MRIType.NIFTI:
        file_format = MRIFormat.NIFTI_ARCHIVE
    else:
        file_format = MRIFormat.DICOM_ARCHIVE

    mri_id = uuid.uuid4()
    storage_key = generate_storage_key(
        mri_id,
        archive_path.stem,
        archive_path.suffix.lstrip('.') or 'zip'
    )

    mri = MRI(
        id=mri_id,
        patient_id=new_mri_input.patient_id,
        case_id=new_mri_input.case_id,
        uploaded_by_user_id=new_mri_input.user_id,
        file_format=file_format,
        storage_key=storage_key,
        archive_size=new_mri_input.file_size,
        original_filename=archive_path.name,
        study_date=new_mri_input.date,
        mri_metadata=new_mri_input.metadata
    )

    db.add(mri)
    db.commit()
    db.refresh(mri)

    return mri

# get a mri
async def get_mri(mri_id: uuid.UUID, current_user: auth.UserResponse, db: Session) -> mri.MRIOutput:
    """
    Get an MRI by ID and extract its archive files temporarily.

    Args:
        mri_id: MRI identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        The MRI output with extracted file paths.
    """
    user_id = user._user_id(current_user)

    stmt = select(MRI).where(
        MRI.id == mri_id,
        MRI.uploaded_by_user_id == user_id
    )
    res = db.execute(stmt).scalar_one_or_none()

    if res is None:
        raise HTTPException(status_code=404, detail='MRI does not exist')

    archive_type = res.file_format
    archive_path = Path(res.storage_key)

    if not archive_path.is_absolute():
        archive_path = settings.MRI_STORAGE_PATH / archive_path

    with tempfile.TemporaryDirectory() as tmp:
        output_path = Path(tmp)

        if archive_type == MRIFormat.NIFTI_ARCHIVE:
            processor = NiftiArchiveProcessor(archive_path, output_path)
        else:
            processor = DicomArchiveProcessor(archive_path, output_path)

        files = processor.extracted_files

    output = mri.MRIOutput(
        id=res.id,
        user_id=user_id,
        patient_id=res.patient_id,
        files=files,
        format=archive_type
    )

    return output
    

# get all mris
async def get_all_mris(db: Session) -> list[MRI]:
    """
    Get all MRIs.

    Args:
        db: Database session.
    Returns:
        List of all MRI records.
    """
    stmt = select(MRI).order_by(MRI.created_at.desc())

    return db.execute(stmt).scalars().all()

# get all mris of a patient
async def get_patient_mris(patient_id: uuid.UUID, current_user: auth.UserResponse, db: Session) -> list[MRI]:
    """
    Get all MRIs for a patient owned by the current user.

    Args:
        patient_id: Patient identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of MRI records for the patient.
    """
    user_id = user._user_id(current_user)

    patient_stmt = select(Patient.id).where(
        Patient.id == patient_id,
        Patient.owner_user_id == user_id,
    )
    if db.execute(patient_stmt).scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail='Patient does not exist')

    stmt = select(MRI).where(
        MRI.patient_id == patient_id,
        MRI.uploaded_by_user_id == user_id,
    ).order_by(MRI.created_at.desc())

    return db.execute(stmt).scalars().all()

# get all mris of a case
async def get_case_mris(case_id: uuid.UUID, current_user: auth.UserResponse, db: Session) -> list[MRI]:
    """
    Get all MRIs for a case owned by the current user.

    Args:
        case_id: Case identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        List of MRI records for the case.
    """
    user_id = user._user_id(current_user)

    case_stmt = select(Case.id).where(
        Case.id == case_id,
        Case.user_id == user_id,
        Case.deleted_at.is_(None),
    )
    if db.execute(case_stmt).scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail='Case does not exist')

    stmt = select(MRI).where(
        MRI.case_id == case_id,
        MRI.uploaded_by_user_id == user_id,
    ).order_by(MRI.created_at.desc())

    return db.execute(stmt).scalars().all()

# delete a mri
async def delete_mri(mri_id: uuid.UUID, current_user: auth.UserResponse, db: Session) -> bool:
    """
    Delete an MRI record and its stored archive file.

    Args:
        mri_id: MRI identifier.
        current_user: Authenticated user.
        db: Database session.
    Returns:
        True when deleted.
    """
    user_id = user._user_id(current_user)

    stmt = select(MRI).where(
        MRI.id == mri_id,
        MRI.uploaded_by_user_id == user_id,
    )
    mri = db.execute(stmt).scalar_one_or_none()

    if mri is None:
        raise HTTPException(status_code=404, detail='MRI does not exist')

    storage_key = mri.storage_key

    db.delete(mri)
    db.commit()

    storage_root = settings.MRI_STORAGE_PATH.resolve()
    archive_path = Path(storage_key)

    if not archive_path.is_absolute():
        archive_path = storage_root / archive_path

    archive_path = archive_path.resolve()

    if archive_path.is_relative_to(storage_root) and archive_path.is_file():
        archive_path.unlink()

    return True