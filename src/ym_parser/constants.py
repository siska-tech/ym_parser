"""
Constants used throughout the YM parser.

This module defines magic numbers, default values, and other constants
used in parsing YM files.
"""

# YM format version identifiers (magic IDs)
YM2_MAGIC = b"YM2!"
YM3_MAGIC = b"YM3!"
YM3B_MAGIC = b"YM3b"
YM4_MAGIC = b"YM4!"
YM5_MAGIC = b"YM5!"
YM6_MAGIC = b"YM6!"

# All supported version magic IDs
SUPPORTED_VERSIONS = {
    YM2_MAGIC: "YM2",
    YM3_MAGIC: "YM3",
    YM3B_MAGIC: "YM3b",
    YM4_MAGIC: "YM4",
    YM5_MAGIC: "YM5",
    YM6_MAGIC: "YM6",
}

# YM5/YM6 check string (follows the version ID)
YM5_CHECK_STRING = b"LeOnArD!"

# Frame sizes
YM3_FRAME_SIZE = 14  # R0-R13
YM5_FRAME_SIZE = 16  # R0-R15 (includes virtual registers)

# Default values
DEFAULT_CHIPSET_FREQUENCY = 2_000_000  # 2 MHz (Atari ST)
DEFAULT_FRAME_FREQUENCY = 50  # 50 Hz (PAL video standard)

# YM5/YM6 header offsets (in bytes)
YM5_HEADER_OFFSETS = {
    "id": 0,  # 4 bytes: 'YM5!' or 'YM6!'
    "check": 4,  # 8 bytes: 'LeOnArD!'
    "num_frames": 12,  # 4 bytes: DWORD (big-endian)
    "attributes": 16,  # 4 bytes: DWORD (big-endian)
    "num_dd_samples": 20,  # 2 bytes: WORD (big-endian)
    "clock_freq": 22,  # 4 bytes: DWORD (big-endian)
    "frame_freq": 26,  # 2 bytes: WORD (big-endian)
    "loop_frame": 28,  # 4 bytes: DWORD (big-endian)
    "future_data_size": 32,  # 2 bytes: WORD (big-endian)
}

# YM5/YM6 fixed header size (before variable-length data)
YM5_FIXED_HEADER_SIZE = 34

# Maximum number of digi-drum samples
MAX_DD_SAMPLES = 32

# Special register values
ENVELOPE_SKIP_VALUE = 0xFF  # R13 = 0xFF means don't update envelope

# Struct format strings (big-endian)
STRUCT_DWORD_BE = ">I"  # 4 bytes, unsigned, big-endian
STRUCT_WORD_BE = ">H"  # 2 bytes, unsigned, big-endian

# MFP (Multi-Function Peripheral) timer frequency
# Used for special effect frequency calculations
MFP_TIMER_FREQUENCY = 2_457_600

# Pre-divisor values for special effects (YM6)
# Maps 3-bit value to actual divisor
PREDIVISOR_MAP = {
    0b000: 0,  # Timer off
    0b001: 4,
    0b010: 10,
    0b011: 16,
    0b100: 50,
    0b101: 64,
    0b110: 100,
    0b111: 200,
}
