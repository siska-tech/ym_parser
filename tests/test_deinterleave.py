"""Tests for deinterleave module."""

import pytest

from ym_parser.deinterleave import (
    calculate_interleaved_data_size,
    deinterleave_data,
    validate_frame_data,
)
from ym_parser.errors import InvalidFrameDataError


class TestDeinterleave:
    """Test deinterleaving functionality."""

    def test_simple_deinterleave_14_registers(self) -> None:
        """Test deinterleaving with 14 registers (YM3)."""
        # Create test data: 3 frames, 14 registers
        # Frame 0: [0, 1, 2, ..., 13]
        # Frame 1: [14, 15, 16, ..., 27]
        # Frame 2: [28, 29, 30, ..., 41]
        num_frames = 3
        frame_size = 14

        # Interleaved format: all R0 values, then all R1 values, etc.
        # R0: [0, 14, 28], R1: [1, 15, 29], R2: [2, 16, 30], ...
        interleaved = bytes(
            [
                0,
                14,
                28,  # R0 for frames 0,1,2
                1,
                15,
                29,  # R1 for frames 0,1,2
                2,
                16,
                30,  # R2 for frames 0,1,2
                3,
                17,
                31,  # R3
                4,
                18,
                32,  # R4
                5,
                19,
                33,  # R5
                6,
                20,
                34,  # R6
                7,
                21,
                35,  # R7
                8,
                22,
                36,  # R8
                9,
                23,
                37,  # R9
                10,
                24,
                38,  # R10
                11,
                25,
                39,  # R11
                12,
                26,
                40,  # R12
                13,
                27,
                41,  # R13
            ]
        )

        result = deinterleave_data(interleaved, num_frames, frame_size)

        assert len(result) == 3
        assert result[0] == list(range(0, 14))
        assert result[1] == list(range(14, 28))
        assert result[2] == list(range(28, 42))

    def test_simple_deinterleave_16_registers(self) -> None:
        """Test deinterleaving with 16 registers (YM5/YM6)."""
        num_frames = 2
        frame_size = 16

        # Create simple test data
        interleaved = bytes(range(32))  # 2 frames * 16 registers

        result = deinterleave_data(interleaved, num_frames, frame_size)

        assert len(result) == 2
        # Frame 0: [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30]
        # Frame 1: [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31]
        assert result[0] == [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30]
        assert result[1] == [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31]

    def test_insufficient_data(self) -> None:
        """Test error when data is too short."""
        with pytest.raises(InvalidFrameDataError, match="Insufficient frame data"):
            deinterleave_data(b"\x00\x01\x02", num_frames=2, frame_size=14)

    def test_truncated_data(self) -> None:
        """Test error when data is truncated mid-frame."""
        # Should need 28 bytes (2 frames * 14 registers)
        with pytest.raises(InvalidFrameDataError, match="Insufficient frame data"):
            deinterleave_data(bytes(range(20)), num_frames=2, frame_size=14)

    def test_single_frame(self) -> None:
        """Test deinterleaving a single frame."""
        frame_size = 14
        data = bytes(range(14))

        result = deinterleave_data(data, num_frames=1, frame_size=frame_size)

        assert len(result) == 1
        assert result[0] == list(range(14))


class TestValidateFrameData:
    """Test frame data validation."""

    def test_valid_frames(self) -> None:
        """Test validation passes for valid frames."""
        frames = [[i for i in range(14)] for _ in range(5)]
        validate_frame_data(frames, 14)  # Should not raise

    def test_empty_frames(self) -> None:
        """Test error on empty frame list."""
        with pytest.raises(InvalidFrameDataError, match="No frames"):
            validate_frame_data([], 14)

    def test_wrong_frame_size(self) -> None:
        """Test error when frame has wrong number of registers."""
        frames = [[0] * 14, [0] * 13]  # Second frame is wrong size
        with pytest.raises(InvalidFrameDataError, match="has 13 registers, expected 14"):
            validate_frame_data(frames, 14)

    def test_value_out_of_range(self) -> None:
        """Test error when register value is out of range."""
        frames = [[i for i in range(13)] + [256]]  # Last value is too large
        with pytest.raises(InvalidFrameDataError, match="out of range"):
            validate_frame_data(frames, 14)


class TestCalculateSize:
    """Test size calculation."""

    def test_calculate_size_ym3(self) -> None:
        """Test size calculation for YM3."""
        size = calculate_interleaved_data_size(100, 14)
        assert size == 1400

    def test_calculate_size_ym5(self) -> None:
        """Test size calculation for YM5."""
        size = calculate_interleaved_data_size(5000, 16)
        assert size == 80000
