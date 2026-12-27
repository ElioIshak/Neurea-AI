import pydicom
import shutil
import zipfile

from pathlib import Path
from utils.extension import is_dicom


class DicomArchiveProcessor():
    def __init__(self, archive_path: Path, output_dir: Path):
        """
        Extract DICOM files and metadata from a zip archive.

        Args:
            archive_path: Path to the zip archive.
            output_dir: Directory where extracted files are written.
        Returns:
            None.
        """
        self.path = archive_path
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.extracted_files: list[Path] = self._extract_files()
        self.metadata: dict = self._extract_metadata()

    def _extract_files(self) -> list[Path]:
        """
        Extract DICOM files from the zip archive.

        Args:
            None.
        Returns:
            List of extracted file paths.
        """
        extracted_files = []

        with zipfile.ZipFile(self.path, mode='r') as zip:
            for file_path in zip.namelist():

                if file_path.endswith('/'):
                    continue

                relative_path = Path(file_path)

                if relative_path.is_absolute() or '..' in relative_path.parts:
                    continue

                with zip.open(file_path) as file:

                    if not is_dicom(file):
                        continue

                    file.seek(0)

                    path = self.output_dir / relative_path
                    path.parent.mkdir(parents=True, exist_ok=True)

                    with path.open('wb') as output:
                        shutil.copyfileobj(file, output)

                    extracted_files.append(path)

        return extracted_files

    def _extract_metadata(self) -> dict:
        """
        Extract basic study and series metadata from the first DICOM file.

        Args:
            None.
        Returns:
            Dictionary containing available DICOM metadata.
        """
        if not self.extracted_files:
            return {}

        dataset = pydicom.dcmread(self.extracted_files[0], stop_before_pixels=True)
        fields = {
            "modality": "Modality",
            "study_description": "StudyDescription",
            "series_description": "SeriesDescription",
            "study_date": "StudyDate",
            "study_instance_uid": "StudyInstanceUID",
            "series_instance_uid": "SeriesInstanceUID",
        }
        
        metadata = {}

        for key, tag in fields.items():
            value = getattr(dataset, tag, None)
            if value is not None:
                metadata[key] = str(value)

        return metadata
