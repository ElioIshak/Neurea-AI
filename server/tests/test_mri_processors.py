import uuid
import zipfile

import nibabel as nib
import numpy as np
import pytest
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from services.mri.mri_services import (
    MRIType,
    detect_mri_archive_type,
    generate_storage_key,
)
from services.mri.processors.dicom_archive_processor import DicomArchiveProcessor
from services.mri.processors.nifti_archive_processor import NiftiArchiveProcessor


def write_dicom(path):
    """Create a tiny valid DICOM file and return its raw bytes."""
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.4"
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian

    dataset = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
    dataset.Modality = "MR"
    dataset.StudyDate = "20260101"
    dataset.StudyDescription = "Brain MRI"
    dataset.SeriesDescription = "T1"
    dataset.StudyInstanceUID = generate_uid()
    dataset.SeriesInstanceUID = generate_uid()
    dataset.save_as(path, enforce_file_format=True)
    return path.read_bytes()


def write_nifti(path):
    """Create a tiny valid NIfTI file (.nii or .nii.gz) and return its raw bytes."""
    image = nib.Nifti1Image(np.zeros((2, 2, 2), dtype=np.float32), np.eye(4))
    nib.save(image, path)
    return path.read_bytes()


def make_zip(zip_path, files):
    """files: list of (source_path, archive_name) tuples."""
    with zipfile.ZipFile(zip_path, "w") as archive:
        for source, archive_name in files:
            archive.write(source, archive_name)


def test_detect_dicom_archive(tmp_path):
    """
    Check that a DICOM zip is detected as DICOM.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    dicom = tmp_path / "slice.dcm"
    write_dicom(dicom)
    archive = tmp_path / "dicom.zip"
    make_zip(archive, [(dicom, "nested/slice.dcm")])

    assert detect_mri_archive_type(str(archive)) is MRIType.DICOM


@pytest.mark.parametrize("filename", ["brain.nii", "brain.nii.gz"])
def test_detect_nifti_archive(tmp_path, filename):
    """
    Check that plain and gzipped NIfTI zips are detected.

    Args:
        tmp_path: Pytest temporary directory.
        filename: NIfTI file name used in the test.
    Returns:
        None.
    """
    nifti = tmp_path / filename
    write_nifti(nifti)
    archive = tmp_path / "nifti.zip"
    make_zip(archive, [(nifti, filename)])

    assert detect_mri_archive_type(str(archive)) is MRIType.NIFTI


def test_detect_mixed_archive_raises(tmp_path):
    """
    Check that mixed DICOM and NIfTI archives are rejected.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    dicom = tmp_path / "slice.dcm"
    write_dicom(dicom)
    nifti = tmp_path / "brain.nii.gz"
    write_nifti(nifti)
    archive = tmp_path / "mixed.zip"
    make_zip(archive, [(dicom, "slice.dcm"), (nifti, "brain.nii.gz")])

    with pytest.raises(ValueError, match="Mixed MRI formats"):
        detect_mri_archive_type(str(archive))


def test_detect_archive_without_mri_raises(tmp_path):
    """
    Check that archives without MRI files are rejected.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    notes = tmp_path / "notes.txt"
    notes.write_text("not an mri")
    archive = tmp_path / "empty.zip"
    make_zip(archive, [(notes, "notes.txt")])

    with pytest.raises(ValueError, match="No valid MRI files"):
        detect_mri_archive_type(str(archive))


def test_dicom_processor_extracts_identical_bytes(tmp_path):
    """
    Check that DICOM extraction preserves file bytes.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    dicom = tmp_path / "slice.dcm"
    original = write_dicom(dicom)
    archive = tmp_path / "dicom.zip"
    make_zip(archive, [(dicom, "nested/slice.dcm")])
    output_dir = tmp_path / "output"

    processor = DicomArchiveProcessor(archive, output_dir)

    assert len(processor.extracted_files) == 1
    extracted = processor.extracted_files[0]
    assert extracted == output_dir / "nested" / "slice.dcm"
    assert extracted.read_bytes() == original


def test_dicom_processor_ignores_non_dicom_files(tmp_path):
    """
    Check that non-DICOM files are ignored.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    dicom = tmp_path / "slice.dcm"
    write_dicom(dicom)
    notes = tmp_path / "notes.txt"
    notes.write_text("ignore me")
    archive = tmp_path / "dicom.zip"
    make_zip(archive, [(dicom, "slice.dcm"), (notes, "notes.txt")])

    processor = DicomArchiveProcessor(archive, tmp_path / "output")

    assert len(processor.extracted_files) == 1
    assert processor.extracted_files[0].name == "slice.dcm"


@pytest.mark.parametrize("filename", ["brain.nii", "brain.nii.gz"])
def test_nifti_processor_extracts_identical_bytes(tmp_path, filename):
    """
    Check that NIfTI extraction preserves file bytes.

    Args:
        tmp_path: Pytest temporary directory.
        filename: NIfTI file name used in the test.
    Returns:
        None.
    """
    nifti = tmp_path / filename
    original = write_nifti(nifti)
    archive = tmp_path / "nifti.zip"
    make_zip(archive, [(nifti, f"nested/{filename}")])
    output_dir = tmp_path / "output"

    processor = NiftiArchiveProcessor(archive, output_dir)

    assert len(processor.extracted_files) == 1
    extracted = processor.extracted_files[0]
    assert extracted == output_dir / "nested" / filename
    assert extracted.read_bytes() == original


def test_nifti_processor_ignores_non_nifti_files(tmp_path):
    """
    Check that non-NIfTI files are ignored.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    nifti = tmp_path / "brain.nii.gz"
    write_nifti(nifti)
    notes = tmp_path / "notes.txt"
    notes.write_text("ignore me")
    archive = tmp_path / "nifti.zip"
    make_zip(archive, [(nifti, "brain.nii.gz"), (notes, "notes.txt")])

    processor = NiftiArchiveProcessor(archive, tmp_path / "output")

    assert len(processor.extracted_files) == 1
    assert processor.extracted_files[0].name == "brain.nii.gz"


def test_dicom_processor_extracts_metadata(tmp_path):
    """
    Check that basic DICOM metadata is extracted from the archive.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    dicom = tmp_path / "slice.dcm"
    write_dicom(dicom)
    archive = tmp_path / "dicom.zip"
    make_zip(archive, [(dicom, "slice.dcm")])

    processor = DicomArchiveProcessor(archive, tmp_path / "output")

    assert processor.metadata["modality"] == "MR"
    assert processor.metadata["study_date"] == "20260101"
    assert processor.metadata["study_description"] == "Brain MRI"
    assert processor.metadata["series_description"] == "T1"
    assert processor.metadata["study_instance_uid"]
    assert processor.metadata["series_instance_uid"]


def test_nifti_processor_extracts_metadata(tmp_path):
    """
    Check that basic NIfTI metadata is extracted from the archive.

    Args:
        tmp_path: Pytest temporary directory.
    Returns:
        None.
    """
    nifti = tmp_path / "brain.nii.gz"
    write_nifti(nifti)
    archive = tmp_path / "nifti.zip"
    make_zip(archive, [(nifti, "brain.nii.gz")])

    processor = NiftiArchiveProcessor(archive, tmp_path / "output")

    assert processor.metadata["shape"] == [2, 2, 2]
    assert processor.metadata["voxel_spacing"] == [1.0, 1.0, 1.0]
    assert processor.metadata["orientation"] == "RAS"
    assert processor.metadata["data_type"] == "float32"


def test_generate_storage_key():
    """
    Check the generated storage key format.

    Args:
        None.
    Returns:
        None.
    """
    mri_id = uuid.uuid4()

    assert generate_storage_key(mri_id, "scan", "zip") == f"mris/{mri_id}/scan.zip"
