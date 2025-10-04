"""
Tests for YM6 special effect decoding.

This module tests the YMFrame.get_special_effect() method which decodes
special effects from YM6 format register data.
"""

import pytest
from ym_parser.models import YMFrame, EffectType


class TestYM6EffectDecoding:
    """Test YM6 special effect decoding from register bits."""

    def test_no_effect_ym3_frame(self) -> None:
        """YM3 frames (14 registers) should always return NONE effect."""
        # 14-register frame (YM3)
        registers = tuple([0] * 14)
        frame = YMFrame(registers=registers)

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.NONE
        assert params == {}

    def test_no_effect_when_effect_code_is_zero(self) -> None:
        """Effect type code 0 in R1 bits 6-7 means no effect."""
        # R1 = 0b00000000 (bits 6-7 = 00 = NONE, bits 4-5 = 00 = voice A)
        registers = tuple([0] * 16)
        frame = YMFrame(registers=registers)

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.NONE

    def test_sid_effect_voice_a(self) -> None:
        """SID effect for voice A with VMAX parameter."""
        # R1 = 0b01010000 (bits 6-7 = 01 = SID, bits 4-5 = 01 = voice B)
        # But we'll test voice A, so it should not match
        # Let's set bits 4-5 = 00 for voice A
        # R1 = 0b01000000 (effect=SID, voice=A)
        # R8 = 0b00001010 (volume A, bits 0-3 = VMAX = 10)
        registers = list([0] * 16)
        registers[1] = 0b01000000  # SID effect on voice A
        registers[8] = 0b00001010  # VMAX = 10 for voice A
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.SID_VOICE
        assert params["vmax"] == 10

    def test_sid_effect_voice_b(self) -> None:
        """SID effect for voice B with VMAX parameter."""
        # R1 = 0b01010000 (effect=SID, voice=B)
        # R9 = 0b00001111 (VMAX = 15 for voice B)
        registers = list([0] * 16)
        registers[1] = 0b01010000  # SID effect on voice B
        registers[9] = 0b00001111  # VMAX = 15 for voice B
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("B")
        assert effect == EffectType.SID_VOICE
        assert params["vmax"] == 15

    def test_sid_effect_voice_c(self) -> None:
        """SID effect for voice C with VMAX parameter."""
        # R1 = 0b01100000 (effect=SID, voice=C)
        # R10 = 0b00000111 (VMAX = 7 for voice C)
        registers = list([0] * 16)
        registers[1] = 0b01100000  # SID effect on voice C
        registers[10] = 0b00000111  # VMAX = 7 for voice C
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("C")
        assert effect == EffectType.SID_VOICE
        assert params["vmax"] == 7

    def test_sid_effect_all_voices(self) -> None:
        """SID effect affecting all voices (bits 4-5 = 11)."""
        # R1 = 0b01110000 (effect=SID, voice=All)
        # R8 = 0b00000101 (VMAX = 5 for voice A)
        registers = list([0] * 16)
        registers[1] = 0b01110000  # SID effect on all voices
        registers[8] = 0b00000101  # VMAX = 5 for voice A
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.SID_VOICE
        assert params["vmax"] == 5

    def test_digidrum_effect(self) -> None:
        """DigiDrum effect with sample index."""
        # R1 = 0b10000000 (effect=DigiDrum, voice=A)
        # R14 = 3 (sample index)
        registers = list([0] * 16)
        registers[1] = 0b10000000  # DigiDrum effect on voice A
        registers[14] = 3  # Sample index
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.DIGIDRUM
        assert params["sample_index"] == 3

    def test_sinus_sid_effect(self) -> None:
        """Sinus SID effect with VMAX parameter."""
        # R1 = 0b11000000 (effect=Sinus SID, voice=A)
        # R8 = 0b00001100 (VMAX = 12)
        registers = list([0] * 16)
        registers[1] = 0b11000000  # Sinus SID effect on voice A
        registers[8] = 0b00001100  # VMAX = 12
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.SINUS_SID
        assert params["vmax"] == 12

    def test_effect_not_affecting_voice(self) -> None:
        """Effect targeting voice B should not affect voice A."""
        # R1 = 0b01010000 (effect=SID, voice=B)
        registers = list([0] * 16)
        registers[1] = 0b01010000  # SID effect on voice B
        registers[8] = 0b00001010  # VMAX for voice A (should be ignored)
        frame = YMFrame(registers=tuple(registers))

        # Query for voice A - should get NONE because effect is on voice B
        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.NONE
        assert params == {}

    def test_invalid_voice_identifier(self) -> None:
        """Invalid voice identifier should raise ValueError."""
        registers = tuple([0] * 16)
        frame = YMFrame(registers=registers)

        with pytest.raises(ValueError, match="Voice must be 'A', 'B', or 'C'"):
            frame.get_special_effect("D")

    def test_vmax_extraction_from_volume_register(self) -> None:
        """VMAX should be extracted from lower 4 bits of volume register."""
        # R1 = 0b01000000 (SID on voice A)
        # R8 = 0b11110101 (upper bits should be ignored, VMAX = 0b0101 = 5)
        registers = list([0] * 16)
        registers[1] = 0b01000000
        registers[8] = 0b11110101  # Only bits 0-3 (0b0101) should be used
        frame = YMFrame(registers=tuple(registers))

        effect, params = frame.get_special_effect("A")
        assert effect == EffectType.SID_VOICE
        assert params["vmax"] == 5  # Not 245
