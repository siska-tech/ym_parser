"""
LHA archive decompression utilities.

This module provides functions for decompressing LHA-compressed YM files.
"""

from pathlib import Path
from typing import Union

from .errors import LhaDecompressionError


def decompress_lha(file_path: Union[str, Path]) -> bytes:
    """
    Decompress an LHA archive and return its contents.

    YM files are typically distributed as LHA (.lzh) archives containing
    a single file with the actual YM data.

    Args:
        file_path: Path to the LHA archive file

    Returns:
        Decompressed file contents as bytes

    Raises:
        LhaDecompressionError: If decompression fails for any reason
        FileNotFoundError: If the file does not exist
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Try to import lhafile
    try:
        import lhafile
    except ImportError as e:
        raise LhaDecompressionError(
            "lhafile library is not installed. " "Install it with: pip install lhafile"
        ) from e

    try:
        # Open the LHA archive (without context manager)
        archive = lhafile.LhaFile(str(file_path))
        
        try:
            # Get list of files in the archive
            namelist = archive.namelist()

            if not namelist:
                raise LhaDecompressionError(f"LHA archive is empty: {file_path}")

            # YM data is typically the first (and usually only) member
            member_name = namelist[0]

            # Read and return the decompressed data
            data = archive.read(member_name)

            if not data:
                raise LhaDecompressionError(f"Decompressed data is empty for member: {member_name}")

            return data
        finally:
            # Close the archive
            if hasattr(archive, 'close'):
                archive.close()

    except lhafile.BadLhafile as e:
        raise LhaDecompressionError(f"Invalid LHA archive: {file_path}") from e
    except Exception as e:
        raise LhaDecompressionError(f"Failed to decompress LHA file: {e}") from e


def is_lha_file(file_path: Union[str, Path]) -> bool:
    """
    Check if a file is an LHA archive by examining its magic bytes.

    Args:
        file_path: Path to the file to check

    Returns:
        True if the file appears to be an LHA archive, False otherwise
    """
    file_path = Path(file_path)

    if not file_path.exists() or not file_path.is_file():
        return False

    try:
        with open(file_path, "rb") as f:
            # Read first few bytes
            header = f.read(7)

            if len(header) < 7:
                return False

            # LHA archives typically start with specific signatures
            # Common LHA compression methods: -lh0-, -lh1-, -lh4-, -lh5-, -lh6-, -lh7-
            if header[2:7] in (
                b"-lh0-",
                b"-lh1-",
                b"-lh4-",
                b"-lh5-",
                b"-lh6-",
                b"-lh7-",
                b"-lzs-",
                b"-lz4-",
                b"-lz5-",
            ):
                return True

            return False

    except (IOError, OSError):
        return False


def try_decompress_if_compressed(data_or_path: Union[bytes, str, Path]) -> bytes:
    """
    Attempt to decompress data if it's an LHA archive, otherwise return as-is.

    This is a convenience function that handles both compressed and
    uncompressed YM files transparently.

    Args:
        data_or_path: Either raw bytes or a file path

    Returns:
        Decompressed or original data as bytes

    Raises:
        LhaDecompressionError: If decompression is attempted but fails
        FileNotFoundError: If a path is provided but the file doesn't exist
    """
    # If it's bytes, check if it's LHA-compressed
    if isinstance(data_or_path, bytes):
        # Check for LHA magic bytes
        if len(data_or_path) >= 7:
            signature = data_or_path[2:7]
            if signature.startswith(b"-lh") or signature.startswith(b"-lz"):
                # This looks like LHA data, but we need a file to decompress
                raise LhaDecompressionError(
                    "LHA-compressed data provided as bytes, but lhafile requires a file path"
                )
        # Not LHA-compressed, return as-is
        return data_or_path

    # It's a path, check if it needs decompression
    file_path = Path(data_or_path)

    if is_lha_file(file_path):
        # It's an LHA archive, decompress it
        return decompress_lha(file_path)
    else:
        # Not LHA, read the file directly
        with open(file_path, "rb") as f:
            return f.read()
