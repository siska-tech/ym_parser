"""
String utilities for YM file parsing.

This module provides functions for reading NULL-terminated strings from YM files.
"""

from typing import Tuple

from .errors import InvalidMetadataError


def read_null_terminated_string(
    data: bytes, offset: int, encoding: str = "utf-8", errors: str = "replace"
) -> Tuple[str, int]:
    """
    Read a NULL-terminated string from binary data.

    YM5/YM6 files store metadata as NULL-terminated strings (C-style strings).
    This function reads bytes until it finds a NULL byte (0x00) and decodes
    them as a string.

    Args:
        data: Binary data containing the string
        offset: Starting position to read from
        encoding: Character encoding (default: utf-8)
        errors: Error handling for decoding (default: replace)

    Returns:
        Tuple of (decoded_string, next_offset)
        next_offset is the position after the NULL terminator

    Raises:
        InvalidMetadataError: If string is not properly terminated or data is too short
    """
    if offset >= len(data):
        raise InvalidMetadataError(f"String offset {offset} is beyond data length {len(data)}")

    # Find the NULL terminator
    null_pos = data.find(b"\x00", offset)

    if null_pos == -1:
        raise InvalidMetadataError(
            f"NULL-terminated string at offset {offset} is not properly terminated"
        )

    # Extract the string bytes (excluding the NULL terminator)
    string_bytes = data[offset:null_pos]

    # Decode the string
    try:
        decoded_string = string_bytes.decode(encoding, errors=errors)
    except Exception as e:
        raise InvalidMetadataError(f"Failed to decode string at offset {offset}: {e}") from e

    # Return the string and the position after the NULL terminator
    next_offset = null_pos + 1

    return decoded_string, next_offset


def read_multiple_null_terminated_strings(
    data: bytes, offset: int, count: int, encoding: str = "utf-8"
) -> Tuple[list[str], int]:
    """
    Read multiple NULL-terminated strings in sequence.

    This is useful for reading the song name, author name, and comment
    fields from YM5/YM6 files.

    Args:
        data: Binary data containing the strings
        offset: Starting position
        count: Number of strings to read
        encoding: Character encoding

    Returns:
        Tuple of (list_of_strings, next_offset)

    Raises:
        InvalidMetadataError: If any string is not properly terminated
    """
    strings = []
    current_offset = offset

    for i in range(count):
        try:
            string, current_offset = read_null_terminated_string(data, current_offset, encoding)
            strings.append(string)
        except InvalidMetadataError as e:
            raise InvalidMetadataError(f"Failed to read string {i + 1} of {count}: {e}") from e

    return strings, current_offset


def calculate_null_terminated_string_size(s: str, encoding: str = "utf-8") -> int:
    """
    Calculate the size in bytes of a NULL-terminated string.

    This includes the bytes for the encoded string plus one byte for the
    NULL terminator.

    Args:
        s: String to measure
        encoding: Character encoding

    Returns:
        Size in bytes
    """
    encoded = s.encode(encoding)
    return len(encoded) + 1  # +1 for NULL terminator
