"""Tests for custom exceptions."""

from ym_parser.errors import (
    CorruptedHeaderError,
    InvalidFrameDataError,
    InvalidMetadataError,
    InvalidYMDataError,
    LhaDecompressionError,
    UnknownYMVersionError,
    YMParserError,
)


class TestExceptions:
    """Test exception hierarchy."""

    def test_base_exception(self) -> None:
        """Test that YMParserError is the base exception."""
        exc = YMParserError("test error")
        assert isinstance(exc, Exception)
        assert str(exc) == "test error"

    def test_lha_decompression_error(self) -> None:
        """Test LhaDecompressionError."""
        exc = LhaDecompressionError("decompression failed")
        assert isinstance(exc, YMParserError)
        assert "decompression failed" in str(exc)

    def test_unknown_version_error(self) -> None:
        """Test UnknownYMVersionError with version info."""
        exc = UnknownYMVersionError("ABCD")
        assert isinstance(exc, YMParserError)
        assert "ABCD" in str(exc)
        assert "Supported versions" in str(exc)
        assert exc.version_id == "ABCD"

    def test_invalid_data_error(self) -> None:
        """Test InvalidYMDataError."""
        exc = InvalidYMDataError("invalid data")
        assert isinstance(exc, YMParserError)

    def test_corrupted_header_error(self) -> None:
        """Test CorruptedHeaderError is subclass of InvalidYMDataError."""
        exc = CorruptedHeaderError("header corrupted")
        assert isinstance(exc, InvalidYMDataError)
        assert isinstance(exc, YMParserError)

    def test_invalid_frame_data_error(self) -> None:
        """Test InvalidFrameDataError is subclass of InvalidYMDataError."""
        exc = InvalidFrameDataError("frame data invalid")
        assert isinstance(exc, InvalidYMDataError)

    def test_invalid_metadata_error(self) -> None:
        """Test InvalidMetadataError is subclass of InvalidYMDataError."""
        exc = InvalidMetadataError("metadata invalid")
        assert isinstance(exc, InvalidYMDataError)
