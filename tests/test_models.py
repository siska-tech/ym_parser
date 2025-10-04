"""Tests for data models."""

import pytest

from ym_parser.models import YMFrame, YMHeader, YMMusic


class TestYMFrame:
    """Test YMFrame class."""

    def test_create_14_register_frame(self) -> None:
        """Test creating a frame with 14 registers (YM3)."""
        registers = tuple(range(14))
        frame = YMFrame(registers)

        assert len(frame.registers) == 14
        assert frame.r0 == 0
        assert frame.r13 == 13

    def test_create_16_register_frame(self) -> None:
        """Test creating a frame with 16 registers (YM5/YM6)."""
        registers = tuple(range(16))
        frame = YMFrame(registers)

        assert len(frame.registers) == 16
        assert frame.r0 == 0
        assert frame.r14 == 14
        assert frame.r15 == 15

    def test_invalid_register_count(self) -> None:
        """Test that invalid register counts raise ValueError."""
        with pytest.raises(ValueError, match="must have 14 or 16 registers"):
            YMFrame(tuple(range(10)))

    def test_register_value_out_of_range(self) -> None:
        """Test that register values must be 0-255."""
        with pytest.raises(ValueError, match="out of range"):
            YMFrame((256,) + tuple(range(13)))

    def test_r13_special_case(self) -> None:
        """Test R13=0xFF returns None (don't update envelope)."""
        registers = tuple(range(13)) + (0xFF,)
        frame = YMFrame(registers)

        assert frame.r13 is None

    def test_r13_normal_value(self) -> None:
        """Test R13 with normal value."""
        registers = tuple(range(13)) + (0x0A,)
        frame = YMFrame(registers)

        assert frame.r13 == 0x0A

    def test_r14_r15_none_for_14_register_frame(self) -> None:
        """Test that R14/R15 return None for 14-register frames."""
        frame = YMFrame(tuple(range(14)))

        assert frame.r14 is None
        assert frame.r15 is None


class TestYMHeader:
    """Test YMHeader class."""

    def test_create_minimal_header(self) -> None:
        """Test creating header with minimal fields."""
        header = YMHeader(version="YM3", num_frames=100)

        assert header.version == "YM3"
        assert header.num_frames == 100
        assert header.clock_frequency == 2_000_000
        assert header.frame_frequency == 50

    def test_create_full_ym5_header(self) -> None:
        """Test creating full YM5 header."""
        header = YMHeader(
            version="YM5",
            num_frames=5000,
            attributes=1,
            num_dd_samples=10,
            clock_frequency=2_000_000,
            frame_frequency=50,
            loop_frame=100,
            song_name="Test Song",
            author_name="Test Author",
            comment="Test Comment",
        )

        assert header.version == "YM5"
        assert header.song_name == "Test Song"
        assert header.author_name == "Test Author"


class TestYMMusic:
    """Test YMMusic class."""

    def test_create_empty_music(self) -> None:
        """Test creating empty YMMusic object."""
        music = YMMusic(version="YM3")

        assert music.version == "YM3"
        assert len(music.frames) == 0
        assert music.song_duration() == 0.0

    def test_song_duration_calculation(self) -> None:
        """Test song duration calculation."""
        frames = [YMFrame(tuple(range(14))) for _ in range(100)]
        music = YMMusic(version="YM3", frames=frames, frame_rate_hz=50)

        assert music.song_duration() == 2.0  # 100 frames / 50 Hz = 2 seconds

    def test_frame_cycles_calculation(self) -> None:
        """Test frame cycles calculation."""
        music = YMMusic(version="YM3", clock_hz=2_000_000, frame_rate_hz=50)

        assert music.frame_cycles() == 40_000.0  # 2MHz / 50Hz = 40k cycles/frame

    def test_str_representation(self) -> None:
        """Test string representation."""
        music = YMMusic(
            version="YM5",
            song_name="Test Song",
            author_name="Test Author",
            frames=[YMFrame(tuple(range(16))) for _ in range(50)],
        )

        s = str(music)
        assert "YM5" in s
        assert "Test Song" in s
        assert "Test Author" in s

    def test_repr_representation(self) -> None:
        """Test repr representation."""
        music = YMMusic(version="YM3", song_name="Test")

        r = repr(music)
        assert "YMMusic" in r
        assert "YM3" in r
