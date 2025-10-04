"""Tests for string utilities."""

import pytest

from ym_parser.errors import InvalidMetadataError
from ym_parser.string_utils import (
    calculate_null_terminated_string_size,
    read_multiple_null_terminated_strings,
    read_null_terminated_string,
)


class TestReadNullTerminatedString:
    """Test reading NULL-terminated strings."""

    def test_read_simple_string(self) -> None:
        """Test reading a simple ASCII string."""
        data = b"Hello\x00World"
        string, next_offset = read_null_terminated_string(data, 0)

        assert string == "Hello"
        assert next_offset == 6  # After the NULL terminator

    def test_read_empty_string(self) -> None:
        """Test reading an empty string."""
        data = b"\x00More data"
        string, next_offset = read_null_terminated_string(data, 0)

        assert string == ""
        assert next_offset == 1

    def test_read_string_with_offset(self) -> None:
        """Test reading a string from a specific offset."""
        data = b"Skip\x00Target\x00End"
        string, next_offset = read_null_terminated_string(data, 5)

        assert string == "Target"
        assert next_offset == 12

    def test_read_utf8_string(self) -> None:
        """Test reading a UTF-8 encoded string."""
        data = "Café\x00".encode("utf-8") + b"More"
        string, next_offset = read_null_terminated_string(data, 0)

        assert string == "Café"
        assert next_offset == 6  # UTF-8 'é' is 2 bytes

    def test_string_not_terminated(self) -> None:
        """Test error when string is not NULL-terminated."""
        data = b"No terminator"
        with pytest.raises(InvalidMetadataError, match="not properly terminated"):
            read_null_terminated_string(data, 0)

    def test_offset_beyond_data(self) -> None:
        """Test error when offset is beyond data length."""
        data = b"Short"
        with pytest.raises(InvalidMetadataError, match="beyond data length"):
            read_null_terminated_string(data, 100)


class TestReadMultipleStrings:
    """Test reading multiple NULL-terminated strings."""

    def test_read_three_strings(self) -> None:
        """Test reading three consecutive strings."""
        data = b"Song\x00Author\x00Comment\x00Extra"
        strings, next_offset = read_multiple_null_terminated_strings(data, 0, count=3)

        assert strings == ["Song", "Author", "Comment"]
        assert next_offset == 20  # 5 + 7 + 8 = 20 bytes

    def test_read_empty_strings(self) -> None:
        """Test reading empty strings."""
        data = b"\x00\x00\x00More"
        strings, next_offset = read_multiple_null_terminated_strings(data, 0, count=3)

        assert strings == ["", "", ""]
        assert next_offset == 3

    def test_read_with_offset(self) -> None:
        """Test reading from a specific offset."""
        data = b"Skip\x00First\x00Second\x00"
        strings, next_offset = read_multiple_null_terminated_strings(data, 5, count=2)

        assert strings == ["First", "Second"]

    def test_error_on_unterminated_string(self) -> None:
        """Test error when one of the strings is not terminated."""
        data = b"First\x00Second"  # Second string not terminated
        with pytest.raises(InvalidMetadataError, match="Failed to read string"):
            read_multiple_null_terminated_strings(data, 0, count=2)


class TestCalculateStringSize:
    """Test string size calculation."""

    def test_ascii_string(self) -> None:
        """Test size of ASCII string."""
        size = calculate_null_terminated_string_size("Hello")
        assert size == 6  # 5 chars + 1 NULL

    def test_empty_string(self) -> None:
        """Test size of empty string."""
        size = calculate_null_terminated_string_size("")
        assert size == 1  # Just the NULL terminator

    def test_utf8_string(self) -> None:
        """Test size of UTF-8 string."""
        size = calculate_null_terminated_string_size("Café")
        assert size == 6  # C(1) + a(1) + f(1) + é(2) + NULL(1)
