"""
Data models for YM file parser.

This module defines the core data structures for representing parsed YM music files.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class EffectType(Enum):
    """Special effect types in YM6 format."""

    NONE = 0
    SID_VOICE = 1
    DIGIDRUM = 2
    SINUS_SID = 3
    SYNC_BUZZER = 4


@dataclass
class YMFrame:
    """
    Represents a single frame of YM music data.

    A frame contains the state of 14 or 16 YM2149/AY-3-8910 chip registers
    at a specific point in time (typically 1/50th of a second).

    Attributes:
        registers: Tuple of 14 or 16 register values (0-255)
    """

    registers: Tuple[int, ...]

    def __post_init__(self) -> None:
        """Validate register count and values."""
        if len(self.registers) not in (14, 16):
            raise ValueError(f"Frame must have 14 or 16 registers, got {len(self.registers)}")

        for i, reg in enumerate(self.registers):
            if not 0 <= reg <= 255:
                raise ValueError(f"Register {i} value {reg} out of range [0, 255]")

    @property
    def r0(self) -> int:
        """Fine period voice A."""
        return self.registers[0]

    @property
    def r1(self) -> int:
        """Coarse period voice A."""
        return self.registers[1]

    @property
    def r2(self) -> int:
        """Fine period voice B."""
        return self.registers[2]

    @property
    def r3(self) -> int:
        """Coarse period voice B."""
        return self.registers[3]

    @property
    def r4(self) -> int:
        """Fine period voice C."""
        return self.registers[4]

    @property
    def r5(self) -> int:
        """Coarse period voice C."""
        return self.registers[5]

    @property
    def r6(self) -> int:
        """Noise period."""
        return self.registers[6]

    @property
    def r7(self) -> int:
        """Mixer control."""
        return self.registers[7]

    @property
    def r8(self) -> int:
        """Volume voice A."""
        return self.registers[8]

    @property
    def r9(self) -> int:
        """Volume voice B."""
        return self.registers[9]

    @property
    def r10(self) -> int:
        """Volume voice C."""
        return self.registers[10]

    @property
    def r11(self) -> int:
        """Envelope fine period."""
        return self.registers[11]

    @property
    def r12(self) -> int:
        """Envelope coarse period."""
        return self.registers[12]

    @property
    def r13(self) -> Optional[int]:
        """
        Envelope shape.

        Returns None if the value is 0xFF (special case: don't update envelope).
        """
        val = self.registers[13]
        return None if val == 0xFF else val

    @property
    def r14(self) -> Optional[int]:
        """Virtual register for special effects (YM5/YM6 only)."""
        return self.registers[14] if len(self.registers) >= 15 else None

    @property
    def r15(self) -> Optional[int]:
        """Virtual register for special effects (YM5/YM6 only)."""
        return self.registers[15] if len(self.registers) >= 16 else None

    def get_special_effect(self, voice: str) -> Tuple[EffectType, Dict[str, int]]:
        """
        Decode special effect for a given voice (YM6 format).

        YM6 encodes special effects in register bits:
        - R1 bits 6-7: Effect type (0=None, 1=SID, 2=DigiDrum, 3=Sinus SID, 4=Sync Buzzer)
        - R1 bits 4-5: Affected voice (0=A, 1=B, 2=C, 3=All)
        - Volume registers (R8/R9/R10) bits 0-3: VMAX parameter for SID effects

        Args:
            voice: Voice identifier ('A', 'B', or 'C')

        Returns:
            Tuple of (effect_type, parameters_dict)

        Raises:
            ValueError: If voice is not 'A', 'B', or 'C'
        """
        if len(self.registers) < 16:
            # YM3/YM3b only have 14 registers, no special effects
            return (EffectType.NONE, {})

        if voice not in ("A", "B", "C"):
            raise ValueError(f"Voice must be 'A', 'B', or 'C', got {voice!r}")

        # Decode R1: bits 6-7 = effect type, bits 4-5 = affected voice
        r1_value = self.registers[1]
        effect_type_code = (r1_value >> 6) & 0b11
        affected_voice_code = (r1_value >> 4) & 0b11

        # Map voice to code: A=0, B=1, C=2
        voice_map = {"A": 0, "B": 1, "C": 2}
        voice_code = voice_map[voice]

        # Check if this voice is affected (voice_code matches or affected_voice_code is 3 for all)
        if affected_voice_code != 3 and affected_voice_code != voice_code:
            return (EffectType.NONE, {})

        # Map effect type code to EffectType
        effect_type_map = {
            0: EffectType.NONE,
            1: EffectType.SID_VOICE,
            2: EffectType.DIGIDRUM,
            3: EffectType.SINUS_SID,
        }
        effect_type = effect_type_map.get(effect_type_code, EffectType.NONE)

        # Extract parameters based on effect type
        params: Dict[str, int] = {}

        if effect_type == EffectType.SID_VOICE or effect_type == EffectType.SINUS_SID:
            # VMAX is encoded in the volume register bits 0-3
            volume_registers = [self.registers[8], self.registers[9], self.registers[10]]
            vmax = volume_registers[voice_code] & 0x0F
            params["vmax"] = vmax
        elif effect_type == EffectType.DIGIDRUM:
            # DigiDrum sample index might be in R14/R15
            if self.r14 is not None:
                params["sample_index"] = self.r14

        return (effect_type, params)


@dataclass
class YMHeader:
    """
    YM file header information.

    Contains metadata and configuration from the YM file header.
    Fields vary depending on the YM format version.
    """

    version: str
    num_frames: int
    attributes: int = 0
    num_dd_samples: int = 0
    clock_frequency: int = 2_000_000  # Default: 2 MHz
    frame_frequency: int = 50  # Default: 50 Hz
    loop_frame: int = 0
    song_name: str = ""
    author_name: str = ""
    comment: str = ""


@dataclass
class YMMusic:
    """
    Complete representation of a parsed YM music file.

    This is the main output of the parser, containing all metadata
    and frame data from a YM file.

    Attributes:
        version: YM format version (e.g., "YM3", "YM5", "YM6")
        song_name: Song title
        author_name: Author/composer name
        comment: Additional comments
        attributes: Song attributes (bit flags)
        clock_hz: Chipset clock frequency in Hz
        frame_rate_hz: Frame rate in Hz (typically 50)
        loop_frame: Frame number where the song loops
        frames: List of all frames in the song
        dd_samples: Digital drum sample data (YM5/YM6 only)
        dd_samples_ends: End positions of each drum sample
    """

    version: str
    song_name: Optional[str] = None
    author_name: Optional[str] = None
    comment: Optional[str] = None
    attributes: int = 0
    clock_hz: int = 2_000_000
    frame_rate_hz: int = 50
    loop_frame: int = 0
    frames: List[YMFrame] = field(default_factory=list)
    dd_samples: Optional[bytes] = None
    dd_samples_ends: List[int] = field(default_factory=list)

    def song_duration(self) -> float:
        """
        Calculate song duration in seconds.

        Returns:
            Duration in seconds
        """
        if not self.frames or self.frame_rate_hz == 0:
            return 0.0
        return len(self.frames) / self.frame_rate_hz

    def frame_cycles(self) -> float:
        """
        Calculate the number of chipset clock cycles per frame.

        Returns:
            Clock cycles per frame
        """
        if self.frame_rate_hz == 0:
            return 0.0
        return self.clock_hz / self.frame_rate_hz

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        duration = self.song_duration()
        return (
            f"YMMusic({self.version}, "
            f"'{self.song_name or 'Untitled'}' by {self.author_name or 'Unknown'}, "
            f"{len(self.frames)} frames, {duration:.2f}s)"
        )

    def __repr__(self) -> str:
        """Return a detailed string representation."""
        return (
            f"YMMusic(version={self.version!r}, song_name={self.song_name!r}, "
            f"author_name={self.author_name!r}, frames={len(self.frames)}, "
            f"duration={self.song_duration():.2f}s)"
        )
