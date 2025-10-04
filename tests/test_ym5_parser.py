"""Tests for YM5/YM6 parser."""

import struct

import pytest

from ym_parser.constants import (
    STRUCT_DWORD_BE,
    STRUCT_WORD_BE,
    YM5_CHECK_STRING,
    YM5_MAGIC,
    YM6_MAGIC,
)
from ym_parser.errors import CorruptedHeaderError
from ym_parser.parser import YMParser


class TestYM5HeaderParsing:
    """Test YM5 header parsing."""

    def create_minimal_ym5_header(
        self,
        num_frames: int = 10,
        attributes: int = 1,
        num_samples: int = 0,
        clock_freq: int = 2_000_000,
        frame_freq: int = 50,
        loop_frame: int = 0,
    ) -> bytes:
        """Helper to create a minimal YM5 header."""
        header = YM5_MAGIC  # 4 bytes
        header += YM5_CHECK_STRING  # 8 bytes
        header += struct.pack(STRUCT_DWORD_BE, num_frames)
        header += struct.pack(STRUCT_DWORD_BE, attributes)
        header += struct.pack(STRUCT_WORD_BE, num_samples)
        header += struct.pack(STRUCT_DWORD_BE, clock_freq)
        header += struct.pack(STRUCT_WORD_BE, frame_freq)
        header += struct.pack(STRUCT_DWORD_BE, loop_frame)
        header += struct.pack(STRUCT_WORD_BE, 0)  # Future data size
        return header

    def test_parse_ym5_header(self) -> None:
        """Test parsing a minimal YM5 header."""
        parser = YMParser()
        data = self.create_minimal_ym5_header() + bytes(1000)

        header, offset = parser._parse_ym5_header(data, "YM5")

        assert header.version == "YM5"
        assert header.num_frames == 10
        assert header.attributes == 1
        assert header.num_dd_samples == 0
        assert header.clock_frequency == 2_000_000
        assert header.frame_frequency == 50
        assert header.loop_frame == 0
        assert offset == 34  # YM5_FIXED_HEADER_SIZE

    def test_parse_ym6_header(self) -> None:
        """Test parsing YM6 header."""
        parser = YMParser()
        # Create YM6 header (same structure as YM5)
        header = YM6_MAGIC + YM5_CHECK_STRING
        header += struct.pack(STRUCT_DWORD_BE, 100)  # frames
        header += struct.pack(STRUCT_DWORD_BE, 0)  # attributes
        header += struct.pack(STRUCT_WORD_BE, 0)  # samples
        header += struct.pack(STRUCT_DWORD_BE, 2_000_000)  # clock
        header += struct.pack(STRUCT_WORD_BE, 50)  # frame rate
        header += struct.pack(STRUCT_DWORD_BE, 0)  # loop
        header += struct.pack(STRUCT_WORD_BE, 0)  # future
        data = header + bytes(1000)

        header_obj, offset = parser._parse_ym5_header(data, "YM6")

        assert header_obj.version == "YM6"
        assert header_obj.num_frames == 100

    def test_invalid_magic_id(self) -> None:
        """Test error on invalid magic ID."""
        parser = YMParser()
        data = b"YM3!" + YM5_CHECK_STRING + bytes(100)

        with pytest.raises(CorruptedHeaderError, match="Invalid magic ID"):
            parser._parse_ym5_header(data, "YM5")

    def test_invalid_check_string(self) -> None:
        """Test error on invalid check string."""
        parser = YMParser()
        data = YM5_MAGIC + b"WrongStr" + bytes(100)

        with pytest.raises(CorruptedHeaderError, match="Invalid check string"):
            parser._parse_ym5_header(data, "YM5")

    def test_file_too_short(self) -> None:
        """Test error when file is too short."""
        parser = YMParser()
        data = b"YM5!"

        with pytest.raises(CorruptedHeaderError, match="too short"):
            parser._parse_ym5_header(data, "YM5")

    def test_too_many_samples(self) -> None:
        """Test error when too many digi-drum samples."""
        parser = YMParser()
        # Create header with 100 samples (max is 32)
        header = YM5_MAGIC + YM5_CHECK_STRING
        header += struct.pack(STRUCT_DWORD_BE, 10)  # frames
        header += struct.pack(STRUCT_DWORD_BE, 0)  # attributes
        header += struct.pack(STRUCT_WORD_BE, 100)  # TOO MANY samples
        data = header + bytes(100)

        with pytest.raises(CorruptedHeaderError, match="Too many digi-drum samples"):
            parser._parse_ym5_header(data, "YM5")


class TestDigiDrumSamples:
    """Test digi-drum sample parsing."""

    def test_parse_no_samples(self) -> None:
        """Test parsing when there are no samples."""
        parser = YMParser()
        data = bytes(100)

        samples, ends, offset = parser._parse_dd_samples(data, 0, num_samples=0)

        assert samples is None
        assert ends == []
        assert offset == 0

    def test_parse_single_sample(self) -> None:
        """Test parsing a single digi-drum sample."""
        parser = YMParser()
        sample_data = b"\x01\x02\x03\x04\x05"
        # DWORD size + sample data
        data = struct.pack(STRUCT_DWORD_BE, 5) + sample_data + bytes(100)

        samples, ends, offset = parser._parse_dd_samples(data, 0, num_samples=1)

        assert samples == sample_data
        assert len(ends) == 32  # Padded to MAX_DD_SAMPLES
        assert ends[0] == 5  # First sample ends at position 5
        assert offset == 9  # 4 bytes size + 5 bytes data

    def test_parse_multiple_samples(self) -> None:
        """Test parsing multiple samples."""
        parser = YMParser()
        sample1 = b"\x10\x20\x30"
        sample2 = b"\x40\x50"

        data = struct.pack(STRUCT_DWORD_BE, 3) + sample1
        data += struct.pack(STRUCT_DWORD_BE, 2) + sample2
        data += bytes(100)

        samples, ends, offset = parser._parse_dd_samples(data, 0, num_samples=2)

        assert samples == sample1 + sample2
        assert ends[0] == 3  # First sample ends at 3
        assert ends[1] == 5  # Second sample ends at 5 (3+2)
        assert offset == 13  # (4+3) + (4+2)


class TestYM5Parsing:
    """Test complete YM5 file parsing."""

    def create_minimal_ym5_file(self, num_frames: int = 2) -> bytes:
        """Helper to create a minimal YM5 file."""
        # Header
        data = YM5_MAGIC + YM5_CHECK_STRING
        data += struct.pack(STRUCT_DWORD_BE, num_frames)
        data += struct.pack(STRUCT_DWORD_BE, 1)  # attributes (interleaved)
        data += struct.pack(STRUCT_WORD_BE, 0)  # no samples
        data += struct.pack(STRUCT_DWORD_BE, 2_000_000)  # clock
        data += struct.pack(STRUCT_WORD_BE, 50)  # frame rate
        data += struct.pack(STRUCT_DWORD_BE, 0)  # loop frame
        data += struct.pack(STRUCT_WORD_BE, 0)  # future data

        # Metadata strings (song, author, comment)
        data += b"Test Song\x00"
        data += b"Test Author\x00"
        data += b"Test Comment\x00"

        # Frame data (interleaved, 16 bytes per frame)
        # Create simple frame data
        for reg in range(16):
            for frame in range(num_frames):
                data += bytes([reg * 10 + frame])

        return data

    def test_parse_minimal_ym5(self) -> None:
        """Test parsing a minimal YM5 file."""
        parser = YMParser()
        data = self.create_minimal_ym5_file(num_frames=2)

        music = parser._parse_ym5(data, "YM5")

        assert music.version == "YM5"
        assert music.song_name == "Test Song"
        assert music.author_name == "Test Author"
        assert music.comment == "Test Comment"
        assert len(music.frames) == 2
        assert music.clock_hz == 2_000_000
        assert music.frame_rate_hz == 50
        assert music.loop_frame == 0

    def test_ym5_frame_access(self) -> None:
        """Test accessing frame data in YM5."""
        parser = YMParser()
        data = self.create_minimal_ym5_file(num_frames=2)

        music = parser._parse_ym5(data, "YM5")

        # Check that frames have 16 registers
        assert len(music.frames[0].registers) == 16
        assert len(music.frames[1].registers) == 16

        # Check R14 and R15 are accessible
        assert music.frames[0].r14 is not None
        assert music.frames[0].r15 is not None

    def test_ym5_empty_metadata(self) -> None:
        """Test YM5 with empty metadata strings."""
        parser = YMParser()
        # Create header
        data = YM5_MAGIC + YM5_CHECK_STRING
        data += struct.pack(STRUCT_DWORD_BE, 1)  # 1 frame
        data += struct.pack(STRUCT_DWORD_BE, 1)
        data += struct.pack(STRUCT_WORD_BE, 0)
        data += struct.pack(STRUCT_DWORD_BE, 2_000_000)
        data += struct.pack(STRUCT_WORD_BE, 50)
        data += struct.pack(STRUCT_DWORD_BE, 0)
        data += struct.pack(STRUCT_WORD_BE, 0)

        # Empty metadata strings
        data += b"\x00\x00\x00"

        # Frame data (1 frame * 16 registers)
        data += bytes(16)

        music = parser._parse_ym5(data, "YM5")

        assert music.song_name is None  # Empty strings become None
        assert music.author_name is None
        assert music.comment is None

    def test_ym5_with_digi_drums(self) -> None:
        """Test YM5 with digi-drum samples."""
        parser = YMParser()
        # Header
        data = YM5_MAGIC + YM5_CHECK_STRING
        data += struct.pack(STRUCT_DWORD_BE, 1)  # 1 frame
        data += struct.pack(STRUCT_DWORD_BE, 1)
        data += struct.pack(STRUCT_WORD_BE, 2)  # 2 samples
        data += struct.pack(STRUCT_DWORD_BE, 2_000_000)
        data += struct.pack(STRUCT_WORD_BE, 50)
        data += struct.pack(STRUCT_DWORD_BE, 0)
        data += struct.pack(STRUCT_WORD_BE, 0)

        # Digi-drum samples
        data += struct.pack(STRUCT_DWORD_BE, 3) + b"\x11\x22\x33"
        data += struct.pack(STRUCT_DWORD_BE, 2) + b"\x44\x55"

        # Metadata
        data += b"Song\x00\x00\x00"

        # Frame data
        data += bytes(16)

        music = parser._parse_ym5(data, "YM5")

        assert music.dd_samples == b"\x11\x22\x33\x44\x55"
        assert music.dd_samples_ends[0] == 3
        assert music.dd_samples_ends[1] == 5
