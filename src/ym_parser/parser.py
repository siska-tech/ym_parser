"""
Main YM file parser implementation.

This module provides the YMParser class for parsing YM music files.
"""

import struct
from pathlib import Path
from typing import Optional, Tuple, Union

from .constants import (
    MAX_DD_SAMPLES,
    STRUCT_DWORD_BE,
    STRUCT_WORD_BE,
    SUPPORTED_VERSIONS,
    YM3_FRAME_SIZE,
    YM3_MAGIC,
    YM3B_MAGIC,
    YM5_CHECK_STRING,
    YM5_FIXED_HEADER_SIZE,
    YM5_FRAME_SIZE,
    YM5_MAGIC,
    YM6_MAGIC,
)
from .deinterleave import deinterleave_data, validate_frame_data
from .errors import (
    CorruptedHeaderError,
    InvalidFrameDataError,
    InvalidMetadataError,
    UnknownYMVersionError,
)
from .lha_utils import try_decompress_if_compressed
from .models import YMFrame, YMHeader, YMMusic
from .string_utils import read_multiple_null_terminated_strings


class YMParser:
    """
    Parser for YM chiptune format files.

    Supports YM2!, YM3!, YM3b, YM4!, YM5!, and YM6! formats.

    Example:
        >>> parser = YMParser()
        >>> music = parser.parse("song.ym")
        >>> print(music.song_name)
        >>> print(music.song_duration())
    """

    def parse(self, file_path: Union[str, Path]) -> YMMusic:
        """
        Parse a YM file and return a YMMusic object.

        Args:
            file_path: Path to the YM file (compressed or uncompressed)

        Returns:
            YMMusic object containing all parsed data

        Raises:
            FileNotFoundError: If file doesn't exist
            LhaDecompressionError: If LHA decompression fails
            UnknownYMVersionError: If YM version is not supported
            InvalidYMDataError: If file data is corrupted or invalid
        """
        # Step 1: Decompress if needed
        data = try_decompress_if_compressed(file_path)

        # Step 2: Identify version
        version = self._identify_version(data)

        # Step 3: Parse based on version
        if version in ("YM3", "YM3b"):
            return self._parse_ym3(data, version)
        elif version in ("YM5", "YM6"):
            return self._parse_ym5(data, version)
        else:
            # YM2, YM4 not yet implemented
            raise NotImplementedError(f"Parsing for {version} not yet implemented")

    def _identify_version(self, data: bytes) -> str:
        """
        Identify YM file version from magic ID.

        Args:
            data: Raw file data

        Returns:
            Version string (e.g., "YM3", "YM5")

        Raises:
            UnknownYMVersionError: If version is not recognized
            CorruptedHeaderError: If data is too short
        """
        if len(data) < 4:
            raise CorruptedHeaderError("File too short to contain version ID")

        magic_id = data[0:4]

        if magic_id in SUPPORTED_VERSIONS:
            return SUPPORTED_VERSIONS[magic_id]
        else:
            # Try to decode as string for error message
            try:
                magic_str = magic_id.decode("ascii", errors="replace")
            except Exception:
                magic_str = repr(magic_id)

            raise UnknownYMVersionError(magic_str)

    def _parse_ym3(self, data: bytes, version: str) -> YMMusic:
        """
        Parse YM3 or YM3b format file.

        YM3 format:
        - 4 bytes: Magic ID ('YM3!' or 'YM3b')
        - N * 14 bytes: Interleaved register data
        - 4 bytes (YM3b only): Loop frame number (DWORD, big-endian)

        Args:
            data: Raw file data
            version: "YM3" or "YM3b"

        Returns:
            YMMusic object

        Raises:
            CorruptedHeaderError: If header is invalid
            InvalidFrameDataError: If frame data is corrupted
        """
        # Parse header (just the 4-byte magic ID for YM3)
        header, data_offset = self._parse_ym3_header(data, version)

        # Calculate number of frames
        # For YM3b, subtract 4 bytes (loop frame DWORD) from the end
        available_data_size = len(data) - data_offset
        if version == "YM3b":
            available_data_size -= 4

        if available_data_size < 0:
            raise CorruptedHeaderError("File too short for YM3b format")

        num_frames = available_data_size // YM3_FRAME_SIZE

        if num_frames <= 0:
            raise InvalidFrameDataError("No frame data found in file")

        # Update header with calculated frame count
        header.num_frames = num_frames

        # Extract frame data
        frame_data_end = data_offset + (num_frames * YM3_FRAME_SIZE)
        frame_data = data[data_offset:frame_data_end]

        # Deinterleave frame data
        deinterleaved = deinterleave_data(frame_data, num_frames, YM3_FRAME_SIZE)

        # Validate frame data
        validate_frame_data(deinterleaved, YM3_FRAME_SIZE)

        # Create frame objects
        frames = self._create_frame_objects(deinterleaved)

        # Parse loop frame for YM3b
        loop_frame = 0
        if version == "YM3b":
            loop_frame = self._parse_ym3b_loop_frame(data, frame_data_end)

        # Create YMMusic object
        music = YMMusic(
            version=version,
            loop_frame=loop_frame,
            frames=frames,
        )

        return music

    def _parse_ym3_header(self, data: bytes, version: str) -> Tuple[YMHeader, int]:
        """
        Parse YM3/YM3b header.

        Args:
            data: Raw file data
            version: "YM3" or "YM3b"

        Returns:
            Tuple of (YMHeader, data_offset)
            data_offset is the position where frame data starts

        Raises:
            CorruptedHeaderError: If header is invalid
        """
        if len(data) < 4:
            raise CorruptedHeaderError("File too short for YM3 header")

        # Verify magic ID
        expected_magic = YM3B_MAGIC if version == "YM3b" else YM3_MAGIC
        actual_magic = data[0:4]

        if actual_magic != expected_magic:
            raise CorruptedHeaderError(
                f"Invalid magic ID: expected {expected_magic!r}, got {actual_magic!r}"
            )

        # YM3 header is just the 4-byte magic ID
        header = YMHeader(
            version=version,
            num_frames=0,  # Will be calculated from file size
        )

        return header, 4  # Data starts at offset 4

    def _parse_ym3b_loop_frame(self, data: bytes, offset: int) -> int:
        """
        Parse loop frame number from YM3b file.

        Args:
            data: Raw file data
            offset: Position of loop frame DWORD

        Returns:
            Loop frame number

        Raises:
            CorruptedHeaderError: If data is too short
        """
        if len(data) < offset + 4:
            raise CorruptedHeaderError("File too short to contain loop frame")

        # Read 4-byte DWORD (big-endian)
        loop_frame_bytes = data[offset : offset + 4]
        (loop_frame,) = struct.unpack(STRUCT_DWORD_BE, loop_frame_bytes)

        return loop_frame

    def _create_frame_objects(self, deinterleaved_data: list[list[int]]) -> list[YMFrame]:
        """
        Create YMFrame objects from deinterleaved data.

        Args:
            deinterleaved_data: List of frames (each frame is a list of register values)

        Returns:
            List of YMFrame objects
        """
        frames = []

        for frame_data in deinterleaved_data:
            # Convert list to tuple for YMFrame
            registers = tuple(frame_data)
            frame = YMFrame(registers)
            frames.append(frame)

        return frames

    def _parse_ym5(self, data: bytes, version: str) -> YMMusic:
        """
        Parse YM5 or YM6 format file.

        YM5/YM6 format:
        - 4 bytes: Magic ID ('YM5!' or 'YM6!')
        - 8 bytes: Check string ('LeOnArD!')
        - Fixed header fields (see YM5_HEADER_OFFSETS)
        - WORD: Number of digi-drum samples
        - For each sample:
            - DWORD: Sample size
            - N bytes: Sample data
        - NULL-terminated strings: song name, author, comment
        - N * 16 bytes: Interleaved register data

        Args:
            data: Raw file data
            version: "YM5" or "YM6"

        Returns:
            YMMusic object

        Raises:
            CorruptedHeaderError: If header is invalid
            InvalidFrameDataError: If frame data is corrupted
            InvalidMetadataError: If metadata strings are invalid
        """
        # Parse header
        header, data_offset = self._parse_ym5_header(data, version)

        # Parse digi-drum samples if present
        dd_samples, dd_samples_ends, data_offset = self._parse_dd_samples(
            data, data_offset, header.num_dd_samples
        )

        # Parse metadata strings (song name, author, comment)
        metadata_strings, data_offset = read_multiple_null_terminated_strings(
            data, data_offset, count=3
        )
        song_name, author_name, comment = metadata_strings

        # Update header with metadata
        header.song_name = song_name
        header.author_name = author_name
        header.comment = comment

        # Extract and deinterleave frame data
        frame_data_size = header.num_frames * YM5_FRAME_SIZE
        frame_data_end = data_offset + frame_data_size

        if frame_data_end > len(data):
            raise InvalidFrameDataError(
                f"Insufficient data for frames: expected {frame_data_size} bytes, "
                f"got {len(data) - data_offset}"
            )

        frame_data = data[data_offset:frame_data_end]

        # Deinterleave frame data
        deinterleaved = deinterleave_data(frame_data, header.num_frames, YM5_FRAME_SIZE)

        # Validate frame data
        validate_frame_data(deinterleaved, YM5_FRAME_SIZE)

        # Create frame objects
        frames = self._create_frame_objects(deinterleaved)

        # Create YMMusic object
        music = YMMusic(
            version=version,
            song_name=song_name if song_name else None,
            author_name=author_name if author_name else None,
            comment=comment if comment else None,
            attributes=header.attributes,
            clock_hz=header.clock_frequency,
            frame_rate_hz=header.frame_frequency,
            loop_frame=header.loop_frame,
            frames=frames,
            dd_samples=dd_samples,
            dd_samples_ends=dd_samples_ends,
        )

        return music

    def _parse_ym5_header(self, data: bytes, version: str) -> Tuple[YMHeader, int]:
        """
        Parse YM5/YM6 extended header.

        Args:
            data: Raw file data
            version: "YM5" or "YM6"

        Returns:
            Tuple of (YMHeader, data_offset)

        Raises:
            CorruptedHeaderError: If header is invalid
        """
        if len(data) < YM5_FIXED_HEADER_SIZE:
            raise CorruptedHeaderError(
                f"File too short for YM5 header: expected at least "
                f"{YM5_FIXED_HEADER_SIZE} bytes, got {len(data)}"
            )

        # Verify magic ID
        expected_magic = YM6_MAGIC if version == "YM6" else YM5_MAGIC
        actual_magic = data[0:4]

        if actual_magic != expected_magic:
            raise CorruptedHeaderError(
                f"Invalid magic ID: expected {expected_magic!r}, got {actual_magic!r}"
            )

        # Verify check string
        check_string = data[4:12]
        if check_string != YM5_CHECK_STRING:
            raise CorruptedHeaderError(
                f"Invalid check string: expected {YM5_CHECK_STRING!r}, got {check_string!r}"
            )

        # Parse fixed header fields (all big-endian)
        offset = 12

        # Number of frames (DWORD)
        (num_frames,) = struct.unpack(STRUCT_DWORD_BE, data[offset : offset + 4])
        offset += 4

        # Song attributes (DWORD)
        (attributes,) = struct.unpack(STRUCT_DWORD_BE, data[offset : offset + 4])
        offset += 4

        # Number of digi-drum samples (WORD)
        (num_dd_samples,) = struct.unpack(STRUCT_WORD_BE, data[offset : offset + 2])
        offset += 2

        if num_dd_samples > MAX_DD_SAMPLES:
            raise CorruptedHeaderError(
                f"Too many digi-drum samples: {num_dd_samples} (max {MAX_DD_SAMPLES})"
            )

        # Chipset clock frequency (DWORD)
        (clock_freq,) = struct.unpack(STRUCT_DWORD_BE, data[offset : offset + 4])
        offset += 4

        # Frame frequency (WORD)
        (frame_freq,) = struct.unpack(STRUCT_WORD_BE, data[offset : offset + 2])
        offset += 2

        # Loop frame (DWORD)
        (loop_frame,) = struct.unpack(STRUCT_DWORD_BE, data[offset : offset + 4])
        offset += 4

        # Future data size (WORD) - should be 0
        (future_size,) = struct.unpack(STRUCT_WORD_BE, data[offset : offset + 2])
        offset += 2

        if future_size != 0:
            # Skip future data if present
            offset += future_size

        # Create header object
        header = YMHeader(
            version=version,
            num_frames=num_frames,
            attributes=attributes,
            num_dd_samples=num_dd_samples,
            clock_frequency=clock_freq,
            frame_frequency=frame_freq,
            loop_frame=loop_frame,
        )

        return header, offset

    def _parse_dd_samples(
        self, data: bytes, offset: int, num_samples: int
    ) -> Tuple[Optional[bytes], list[int], int]:
        """
        Parse digi-drum sample data.

        Args:
            data: Raw file data
            offset: Starting position
            num_samples: Number of samples to read

        Returns:
            Tuple of (sample_data_bytes, sample_end_positions, next_offset)

        Raises:
            InvalidMetadataError: If sample data is corrupted
        """
        if num_samples == 0:
            return None, [], offset

        all_sample_data = bytearray()
        sample_ends = []
        current_offset = offset

        for i in range(num_samples):
            # Read sample size (DWORD, big-endian)
            if current_offset + 4 > len(data):
                raise InvalidMetadataError(
                    f"Insufficient data for sample {i} size at offset {current_offset}"
                )

            (sample_size,) = struct.unpack(
                STRUCT_DWORD_BE, data[current_offset : current_offset + 4]
            )
            current_offset += 4

            # Read sample data
            if current_offset + sample_size > len(data):
                raise InvalidMetadataError(
                    f"Insufficient data for sample {i}: expected {sample_size} bytes, "
                    f"got {len(data) - current_offset}"
                )

            sample_data = data[current_offset : current_offset + sample_size]
            all_sample_data.extend(sample_data)
            current_offset += sample_size

            # Record the end position of this sample
            sample_ends.append(len(all_sample_data))

        # Pad the list to MAX_DD_SAMPLES with the last position
        while len(sample_ends) < MAX_DD_SAMPLES:
            sample_ends.append(sample_ends[-1] if sample_ends else 0)

        return bytes(all_sample_data), sample_ends, current_offset


def parse(file_path: Union[str, Path]) -> YMMusic:
    """
    Convenience function to parse a YM file.

    Args:
        file_path: Path to the YM file

    Returns:
        YMMusic object

    Raises:
        FileNotFoundError: If file doesn't exist
        LhaDecompressionError: If LHA decompression fails
        UnknownYMVersionError: If YM version is not supported
        InvalidYMDataError: If file data is corrupted or invalid
    """
    parser = YMParser()
    return parser.parse(file_path)
