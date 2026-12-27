import gzip
import nibabel as nib
import pydicom


def is_dicom(file) -> bool:
    """
    Check whether a file-like object is a valid DICOM file.

    Args:
        file: File-like object opened in binary mode.
    Returns:
        True if the file can be read as DICOM, otherwise False.
    """
    try:
        file.seek(0)
        pydicom.dcmread(
            file,
            stop_before_pixels=True
        )

        return True
    
    except Exception:
        return False

def is_nifti(file) -> bool:
    """
    Check whether a file-like object is a valid NIfTI file.

    Args:
        file: File-like object opened in binary mode.
    Returns:
        True if the file is a NIfTI image (plain or gzipped), otherwise False.
    """
    try:
        # Start from the beginning even if a previous check read the stream.
        file.seek(0)

        # Detect gzip compression
        magic = file.read(2)
        file.seek(0)

        if magic == b"\x1f\x8b":
            stream = gzip.GzipFile(fileobj=file)
        else:
            stream = file

        # Determine NIfTI version from header size
        header_size = stream.read(4)
        stream.seek(0)

        if len(header_size) != 4:
            return False

        import struct

        little_endian = struct.unpack("<i", header_size)[0]
        big_endian = struct.unpack(">i", header_size)[0]

        if little_endian == 348 or big_endian == 348:
            header = nib.Nifti1Header.from_fileobj(stream)

        elif little_endian == 540 or big_endian == 540:
            header = nib.Nifti2Header.from_fileobj(stream)

        else:
            return False

        # Verify NIfTI magic
        return header.is_single

    except Exception:
        return False

    finally:
        if "stream" in locals() and stream is not file:
            stream.close()