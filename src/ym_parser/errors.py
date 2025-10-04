"""
Custom exceptions for YM file parser.

This module defines all exception classes used by the YM parser library.
"""


class YMParserError(Exception):
    """Base exception class for all YM parser errors."""

    pass


class LhaDecompressionError(YMParserError):
    """
    Raised when LHA decompression fails.

    This error typically occurs when:
    - The file is not a valid LHA archive
    - The archive is corrupted
    - The lhafile library is not installed
    """

    pass


class UnknownYMVersionError(YMParserError):
    """
    Raised when the YM file version is not recognized.

    The parser supports YM2!, YM3!, YM3b, YM4!, YM5!, and YM6! formats.
    Any other format identifier will trigger this error.
    """

    def __init__(self, version_id: str) -> None:
        """
        Initialize the exception.

        Args:
            version_id: The unrecognized version identifier (first 4 bytes)
        """
        self.version_id = version_id
        super().__init__(
            f"Unknown YM version: {version_id!r}. "
            f"Supported versions: YM2!, YM3!, YM3b, YM4!, YM5!, YM6!"
        )


class InvalidYMDataError(YMParserError):
    """
    Raised when YM file data is invalid or corrupted.

    This is a base class for more specific data validation errors.
    """

    pass


class CorruptedHeaderError(InvalidYMDataError):
    """
    Raised when the YM file header is corrupted or invalid.

    This error occurs when:
    - Header fields contain invalid values
    - Header size doesn't match expectations
    - Required header fields are missing
    """

    pass


class InvalidFrameDataError(InvalidYMDataError):
    """
    Raised when frame data is invalid or corrupted.

    This error occurs when:
    - Frame count doesn't match header specification
    - Frame data size is inconsistent
    - Deinterleaving fails due to data corruption
    """

    pass


class InvalidMetadataError(InvalidYMDataError):
    """
    Raised when metadata (strings, samples) is invalid.

    This error occurs when:
    - NULL-terminated strings are not properly terminated
    - String encoding is invalid
    - Sample data is corrupted or incomplete
    """

    pass
