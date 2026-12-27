import shutil
import uuid
import zipfile

from pathlib import Path

from services.core.config import settings
from utils.extension import is_dicom


class DicomArchiveProcessor():
    def __init__(self, archive_path: Path, mri_id: uuid.UUID):
        """
        Set up paths and extract DICOM files from the archive.

        Args:
            archive_path: Path to the zip archive.
            mri_id: MRI identifier.
        Returns:
            None.
        """
        self.path = archive_path
        self.id = mri_id

        self.output_dir = settings.MRI_STORAGE_PATH / str(mri_id)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.extracted_files: list[Path] = self._extract_files()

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
            file_list = zip.namelist()

            for file_path in file_list:

                if file_path.endswith('/'):
                    continue

                with zip.open(file_path) as file:

                    if not is_dicom(file):
                        continue

                    file.seek(0)

                    path = self.output_dir / Path(file_path).name

                    with path.open('wb') as output:
                        shutil.copyfileobj(file, output)

                    extracted_files.append(path)

        return extracted_files





                