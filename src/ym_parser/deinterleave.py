"""
Data deinterleaving algorithms for YM files.

YM files store register data in interleaved format for better LHA compression.
This module provides functions to convert interleaved data back to sequential frames.
"""

from typing import List

from .errors import InvalidFrameDataError


def deinterleave_data(raw_bytes: bytes, num_frames: int, frame_size: int) -> List[List[int]]:
    """
    Deinterleave YM register data from storage format to frame format.

    In YM files, register data is stored interleaved:
    - All R0 values for all frames (N bytes)
    - All R1 values for all frames (N bytes)
    - ...
    - All R(frame_size-1) values for all frames (N bytes)

    This function converts it to:
    - Frame 0: [R0, R1, R2, ..., R(frame_size-1)]
    - Frame 1: [R0, R1, R2, ..., R(frame_size-1)]
    - ...

    Args:
        raw_bytes: Raw interleaved register data
        num_frames: Number of frames in the data
        frame_size: Number of registers per frame (14 or 16)

    Returns:
        List of frames, where each frame is a list of register values

    Raises:
        InvalidFrameDataError: If data size doesn't match expected size
    """
    expected_size = num_frames * frame_size
    actual_size = len(raw_bytes)

    if actual_size < expected_size:
        raise InvalidFrameDataError(
            f"Insufficient frame data: expected {expected_size} bytes, got {actual_size}"
        )

    # Initialize frames: create a list of lists
    frames: List[List[int]] = [[0] * frame_size for _ in range(num_frames)]

    # Deinterleave: for each register position
    for reg_index in range(frame_size):
        # Calculate offset for this register's data block
        offset = reg_index * num_frames

        # Read N bytes (one for each frame)
        for frame_index in range(num_frames):
            byte_position = offset + frame_index

            if byte_position >= len(raw_bytes):
                raise InvalidFrameDataError(
                    f"Data truncated at register {reg_index}, frame {frame_index}"
                )

            # Store the register value in the appropriate frame
            frames[frame_index][reg_index] = raw_bytes[byte_position]

    return frames


def validate_frame_data(frames: List[List[int]], frame_size: int) -> None:
    """
    Validate deinterleaved frame data.

    Args:
        frames: List of frames to validate
        frame_size: Expected number of registers per frame

    Raises:
        InvalidFrameDataError: If validation fails
    """
    if not frames:
        raise InvalidFrameDataError("No frames to validate")

    for i, frame in enumerate(frames):
        if len(frame) != frame_size:
            raise InvalidFrameDataError(
                f"Frame {i} has {len(frame)} registers, expected {frame_size}"
            )

        for reg_index, value in enumerate(frame):
            if not 0 <= value <= 255:
                raise InvalidFrameDataError(
                    f"Frame {i}, register {reg_index}: value {value} out of range [0, 255]"
                )


def calculate_interleaved_data_size(num_frames: int, frame_size: int) -> int:
    """
    Calculate the expected size of interleaved frame data.

    Args:
        num_frames: Number of frames
        frame_size: Number of registers per frame

    Returns:
        Expected data size in bytes
    """
    return num_frames * frame_size
