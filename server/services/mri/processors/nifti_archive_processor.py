import nibabel as nib
import shutil
import zipfile

from pathlib import Path
from utils.extension import is_nifti


class NiftiArchiveProcessor():
    def __init__(self, archive_path: Path, output_dir: Path):
        """
        Extract NIfTI files and metadata from a zip archive.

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
        Extract NIfTI files from the zip archive.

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
                    if is_nifti(file):

                        file.seek(0)

                        path = self.output_dir / relative_path
                        path.parent.mkdir(parents=True, exist_ok=True)

                        with path.open('wb') as output:
                            shutil.copyfileobj(file, output)

                        extracted_files.append(path)

        return extracted_files

    def _extract_metadata(self) -> dict:
        """
        Extract basic image metadata from the first NIfTI file.

        Args:
            None.
        Returns:
            Dictionary containing shape, spacing, orientation, affine, and data type.
        """
        if not self.extracted_files:
            return {}

        image = nib.load(self.extracted_files[0])

        return {
            "shape": list(image.shape),
            "voxel_spacing": [float(z) for z in image.header.get_zooms()],
            "orientation": "".join(nib.aff2axcodes(image.affine)),
            "affine": image.affine.tolist(),
            "data_type": str(image.get_data_dtype()),
        }
