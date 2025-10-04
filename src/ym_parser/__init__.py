"""
YM File Parser Library

A Python library for parsing YM chiptune format files.
Supports YM2!, YM3!, YM3b, YM4!, YM5!, and YM6! formats.

Example:
    >>> from ym_parser import parse
    >>> music = parse("song.ym")
    >>> print(f"Title: {music.song_name}")
    >>> print(f"Duration: {music.song_duration():.2f}s")
    >>> for frame in music.frames:
    ...     print(f"R0: {frame.r0:02x}")
"""

__version__ = "0.1.0"

from .errors import (
    CorruptedHeaderError,
    InvalidFrameDataError,
    InvalidMetadataError,
    InvalidYMDataError,
    LhaDecompressionError,
    UnknownYMVersionError,
    YMParserError,
)
from .models import EffectType, YMFrame, YMHeader, YMMusic
from .parser import YMParser, parse

__all__ = [
    # Version
    "__version__",
    # Main classes
    "YMMusic",
    "YMFrame",
    "YMHeader",
    "EffectType",
    # Parser
    "YMParser",
    "parse",
    # Exceptions
    "YMParserError",
    "LhaDecompressionError",
    "UnknownYMVersionError",
    "InvalidYMDataError",
    "CorruptedHeaderError",
    "InvalidFrameDataError",
    "InvalidMetadataError",
]
