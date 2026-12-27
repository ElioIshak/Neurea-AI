import asyncio
import uuid
import zipfile
from datetime import datetime, timezone
from types import SimpleNamespace

import nibabel as nib
import numpy as np
import pytest
from fastapi import HTTPException

from db.models.Mris import MRIFormat
from schemas.mri import NewMRIInput
from services.mri import mri_services
from services.core.config import settings


def make_nifti_zip(tmp_path, archive_name="scan.zip"):
    """
    Create a zip containing a tiny NIfTI file.

    Args:
        tmp_path: Pytest temporary directory.
        archive_name: Name of the zip file to create.
    Returns:
        Path to the created zip archive.
    """
    nifti = tmp_path / "brain.nii.gz"
    image = nib.Nifti1Image(np.zeros((2, 2, 2), dtype=np.float32), np.eye(4))
    nib.save(image, nifti)

    archive = tmp_path / archive_name
    with zipfile.ZipFile(archive, "w") as zip_file:
        zip_file.write(nifti, "nested/brain.nii.gz")

    return archive


def make_mri_input(archive, patient_id):
    """
    Build valid MRI input data for an uploaded archive.

    Args:
        archive: Path to the zip archive.
        patient_id: Patient identifier.
    Returns:
        A NewMRIInput instance.
    """
    return NewMRIInput(
        file_name=str(archive),
        patient_id=patient_id,
        user_id=uuid.uuid4(),
        case_id=None,
        file_size=archive.stat().st_size,
        date=datetime.now(timezone.utc),
        metadata={},
    )


def test_create_mri_saves_mri(db, user, scalar_result, tmp_path):
    """
    Check that an MRI record is created for an existing patient.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    archive = make_nifti_zip(tmp_path)
    input_data = make_mri_input(archive, patient_id)
    db.execute.return_value = scalar_result(SimpleNamespace(id=patient_id))

    result = asyncio.run(mri_services.create_mri(input_data, user, db))

    assert result.patient_id == patient_id
    assert result.file_format == MRIFormat.NIFTI_ARCHIVE
    assert result.original_filename == "scan.zip"
    assert result.archive_size == archive.stat().st_size
    assert result.storage_key == f"mris/{result.id}/scan.zip"
    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_create_mri_missing_patient_raises_404(db, user, scalar_result, tmp_path):
    """
    Check that creating an MRI for a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    archive = tmp_path / "scan.zip"
    archive.write_bytes(b"zip")
    input_data = make_mri_input(archive, uuid.uuid4())
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(mri_services.create_mri(input_data, user, db))

    assert error.value.status_code == 404


def test_get_mri_returns_extracted_files(db, user, scalar_result, tmp_path, monkeypatch):
    """
    Check that getting an MRI extracts its archive files temporarily.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Pytest temporary directory.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    monkeypatch.setattr(settings, "MRI_STORAGE_PATH", tmp_path)
    archive = make_nifti_zip(tmp_path)
    mri_id = uuid.uuid4()
    patient_id = uuid.uuid4()
    mri = SimpleNamespace(
        id=mri_id,
        patient_id=patient_id,
        storage_key=archive.name,
        file_format=MRIFormat.NIFTI_ARCHIVE,
    )
    db.execute.return_value = scalar_result(mri)

    result = asyncio.run(mri_services.get_mri(mri_id, user, db))

    assert result.id == mri_id
    assert result.patient_id == patient_id
    assert result.format == "nifti_archive"
    assert len(result.files) == 1
    assert result.files[0].name == "brain.nii.gz"


def test_get_mri_missing_raises_404(db, user, scalar_result):
    """
    Check that getting a missing MRI raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(mri_services.get_mri(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_get_all_mris_returns_mris(db, scalars_result):
    """
    Check that all MRIs are returned.

    Args:
        db: Fake database session.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    mris = [SimpleNamespace(id=uuid.uuid4()), SimpleNamespace(id=uuid.uuid4())]
    db.execute.return_value = scalars_result(mris)

    result = asyncio.run(mri_services.get_all_mris(db))

    assert result == mris


def test_get_patient_mris_returns_mris(db, user, scalar_result, scalars_result):
    """
    Check that MRIs belonging to a patient are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    patient_id = uuid.uuid4()
    mris = [SimpleNamespace(id=uuid.uuid4())]
    db.execute.side_effect = [scalar_result(patient_id), scalars_result(mris)]

    result = asyncio.run(mri_services.get_patient_mris(patient_id, user, db))

    assert result == mris


def test_get_patient_mris_missing_patient_raises_404(db, user, scalar_result):
    """
    Check that listing MRIs for a missing patient raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(mri_services.get_patient_mris(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_get_case_mris_returns_mris(db, user, scalar_result, scalars_result):
    """
    Check that MRIs belonging to a case are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    case_id = uuid.uuid4()
    mris = [SimpleNamespace(id=uuid.uuid4())]
    db.execute.side_effect = [scalar_result(case_id), scalars_result(mris)]

    result = asyncio.run(mri_services.get_case_mris(case_id, user, db))

    assert result == mris


def test_get_case_mris_missing_case_raises_404(db, user, scalar_result):
    """
    Check that listing MRIs for a missing case raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(mri_services.get_case_mris(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_delete_mri_deletes_record_and_archive(db, user, scalar_result, tmp_path, monkeypatch):
    """
    Check that an MRI record and its stored archive are deleted.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Pytest temporary directory.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    monkeypatch.setattr(settings, "MRI_STORAGE_PATH", tmp_path)
    archive = make_nifti_zip(tmp_path)
    mri = SimpleNamespace(id=uuid.uuid4(), storage_key=archive.name)
    db.execute.return_value = scalar_result(mri)

    result = asyncio.run(mri_services.delete_mri(mri.id, user, db))

    assert result is True
    db.delete.assert_called_once_with(mri)
    db.commit.assert_called_once()
    assert not archive.exists()


def test_delete_mri_missing_raises_404(db, user, scalar_result):
    """
    Check that deleting a missing MRI raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(mri_services.delete_mri(uuid.uuid4(), user, db))

    assert error.value.status_code == 404


def test_delete_mri_ignores_archive_outside_storage(db, user, scalar_result, tmp_path, monkeypatch):
    """
    Check that deletion never removes a file outside the MRI storage path.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Pytest temporary directory.
        monkeypatch: Pytest patcher.
    Returns:
        None.
    """
    storage_path = tmp_path / "storage"
    storage_path.mkdir()
    monkeypatch.setattr(settings, "MRI_STORAGE_PATH", storage_path)
    outside_file = tmp_path / "outside.zip"
    outside_file.write_bytes(b"zip")
    mri = SimpleNamespace(id=uuid.uuid4(), storage_key="../outside.zip")
    db.execute.return_value = scalar_result(mri)

    result = asyncio.run(mri_services.delete_mri(mri.id, user, db))

    assert result is True
    assert outside_file.exists()
