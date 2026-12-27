import shutil
import uuid
import zipfile

from pathlib import Path

from core.config import settings
from utils.extension import is_nifti

class NiftiArchiveProcessor():
    def __init__(self, archive: Path, mri_id: uuid.UUID):
        self.path = archive
        self.id = mri_id

        self.output_dir = settings.MRI_STORAGE_PATH / str(mri_id)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.extracted_files: list[Path] = self._extract_files()

    def _extract_files(self):
        extracted_files = []
        
        with zipfile.ZipFile(self.path, mode='r') as zip:
            file_list = zip.namelist()

            for file_path in file_list:

                if file_path.endswith('/'):
                    continue

                with zip.open(file_path) as file:
                    if is_nifti(file):

                        path = self.output_dir / Path(file_path).name

                        with path.open('wb') as output:
                            shutil.copyfileobj(file, output)

                        extracted_files.append(path)
        
        return extracted_files