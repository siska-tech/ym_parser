"""Tests for YM parser."""

import pytest

from ym_parser.errors import (
    CorruptedHeaderError,
    InvalidFrameDataError,
    UnknownYMVersionError,
)
from ym_parser.parser import YMParser


class TestVersionIdentification:
    """Test version identification."""

    def test_identify_ym3(self) -> None:
        """Test identifying YM3 format."""
        parser = YMParser()
        data = b"YM3!\x00\x00\x00\x00"

        version = parser._identify_version(data)
        assert version == "YM3"

    def test_identify_ym3b(self) -> None:
        """Test identifying YM3b format."""
        parser = YMParser()
        data = b"YM3b\x00\x00\x00\x00"

        version = parser._identify_version(data)
        assert version == "YM3b"

    def test_identify_ym5(self) -> None:
        """Test identifying YM5 format."""
        parser = YMParser()
        data = b"YM5!\x00\x00\x00\x00"

        version = parser._identify_version(data)
        assert version == "YM5"

    def test_identify_ym6(self) -> None:
        """Test identifying YM6 format."""
        parser = YMParser()
        data = b"YM6!\x00\x00\x00\x00"

        version = parser._identify_version(data)
        assert version == "YM6"

    def test_unknown_version(self) -> None:
        """Test error on unknown version."""
        parser = YMParser()
        data = b"ABCD\x00\x00\x00\x00"

        with pytest.raises(UnknownYMVersionError, match="ABCD"):
            parser._identify_version(data)

    def test_data_too_short(self) -> None:
        """Test error when data is too short."""
        parser = YMParser()
        data = b"YM"

        with pytest.raises(CorruptedHeaderError, match="too short"):
            parser._identify_version(data)


class TestYM3Parsing:
    """Test YM3 format parsing."""

    def test_parse_minimal_ym3(self) -> None:
        """Test parsing a minimal YM3 file."""
        parser = YMParser()

        # Create minimal YM3 file: 4-byte header + 2 frames * 14 registers
        # Frame 0: [0, 1, 2, ..., 13]
        # Frame 1: [14, 15, 16, ..., 27]
        header = b"YM3!"

        # Interleaved data: R0 values, R1 values, ...
        frame_data = bytes(
            [
                0,
                14,  # R0 for frames 0,1
                1,
                15,  # R1
                2,
                16,  # R2
                3,
                17,  # R3
                4,
                18,  # R4
                5,
                19,  # R5
                6,
                20,  # R6
                7,
                21,  # R7
                8,
                22,  # R8
                9,
                23,  # R9
                10,
                24,  # R10
                11,
                25,  # R11
                12,
                26,  # R12
                13,
                27,  # R13
            ]
        )

        data = header + frame_data

        music = parser._parse_ym3(data, "YM3")

        assert music.version == "YM3"
        assert len(music.frames) == 2
        assert music.loop_frame == 0

        # Check frame 0
        assert music.frames[0].r0 == 0
        assert music.frames[0].r1 == 1
        assert music.frames[0].r13 == 13

        # Check frame 1
        assert music.frames[1].r0 == 14
        assert music.frames[1].r1 == 15
        assert music.frames[1].r13 == 27

    def test_parse_ym3b_with_loop(self) -> None:
        """Test parsing YM3b with loop frame."""
        parser = YMParser()

        # YM3b: header + frame data + 4-byte loop frame (big-endian)
        header = b"YM3b"

        # 2 frames of data
        frame_data = bytes([i % 256 for i in range(2 * 14)])

        # Loop frame = 1 (big-endian DWORD)
        loop_frame = b"\x00\x00\x00\x01"

        data = header + frame_data + loop_frame

        music = parser._parse_ym3(data, "YM3b")

        assert music.version == "YM3b"
        assert len(music.frames) == 2
        assert music.loop_frame == 1

    def test_ym3_r13_special_case(self) -> None:
        """Test that R13=0xFF is handled correctly."""
        parser = YMParser()

        header = b"YM3!"

        # Single frame with R13 = 0xFF
        frame_data = bytes(list(range(13)) + [0xFF])

        data = header + frame_data

        music = parser._parse_ym3(data, "YM3")

        assert len(music.frames) == 1
        # R13 should be None when value is 0xFF
        assert music.frames[0].r13 is None

    def test_ym3_invalid_magic(self) -> None:
        """Test error on invalid magic ID."""
        parser = YMParser()
        data = b"YM5!" + bytes(28)  # Wrong magic for YM3

        with pytest.raises(CorruptedHeaderError, match="Invalid magic ID"):
            parser._parse_ym3(data, "YM3")

    def test_ym3_empty_file(self) -> None:
        """Test error on file with no frame data."""
        parser = YMParser()
        data = b"YM3!"  # Just header, no frame data

        with pytest.raises(InvalidFrameDataError, match="No frame data found"):
            parser._parse_ym3(data, "YM3")


class TestYM3HeaderParsing:
    """Test YM3 header parsing."""

    def test_parse_ym3_header(self) -> None:
        """Test parsing YM3 header."""
        parser = YMParser()
        data = b"YM3!" + bytes(100)

        header, offset = parser._parse_ym3_header(data, "YM3")

        assert header.version == "YM3"
        assert offset == 4  # Data starts after 4-byte magic

    def test_parse_ym3b_header(self) -> None:
        """Test parsing YM3b header."""
        parser = YMParser()
        data = b"YM3b" + bytes(100)

        header, offset = parser._parse_ym3_header(data, "YM3b")

        assert header.version == "YM3b"
        assert offset == 4


class TestLoopFrameParsing:
    """Test loop frame parsing for YM3b."""

    def test_parse_loop_frame(self) -> None:
        """Test parsing loop frame number."""
        parser = YMParser()
        # Create data with loop frame = 42 at offset 10
        data = bytes(10) + b"\x00\x00\x00\x2a"  # 42 in big-endian

        loop_frame = parser._parse_ym3b_loop_frame(data, 10)

        assert loop_frame == 42

    def test_parse_loop_frame_large_value(self) -> None:
        """Test parsing large loop frame value."""
        parser = YMParser()
        # Loop frame = 10000 (0x2710)
        data = bytes(10) + b"\x00\x00\x27\x10"

        loop_frame = parser._parse_ym3b_loop_frame(data, 10)

        assert loop_frame == 10000

    def test_parse_loop_frame_insufficient_data(self) -> None:
        """Test error when data is too short."""
        parser = YMParser()
        data = bytes(5)  # Too short

        with pytest.raises(CorruptedHeaderError, match="too short"):
            parser._parse_ym3b_loop_frame(data, 10)
