"""
YM6 Special Effects Example

This example demonstrates how to decode YM6 special effects.
"""

from pathlib import Path

from ym_parser import YMParser
from ym_parser.errors import YMParserError
from ym_parser.models import EffectType


def main() -> None:
    """Main example function."""
    parser = YMParser()

    # Example YM6 file (replace with actual file)
    ym6_file = Path("example_ym6.ym")

    if not ym6_file.exists():
        print(f"Error: {ym6_file} not found")
        print("Please provide a valid YM6 file to analyze.")
        return

    try:
        print(f"Parsing {ym6_file}...")
        music = parser.parse(ym6_file)

        if music.header.version != "YM6":
            print(f"Warning: File is {music.header.version}, not YM6")
            print("Special effects are only available in YM6 format.")
            return

        print(f"\n=== YM6 File: {music.header.song_name} ===")

        # Analyze effects usage across all frames
        effect_stats = {
            EffectType.NONE: 0,
            EffectType.SID_VOICE: 0,
            EffectType.DIGIDRUM: 0,
            EffectType.SINUS_SID: 0,
            EffectType.SYNC_BUZZER: 0,
        }

        print("\n=== Scanning for special effects... ===")

        for i, frame in enumerate(music.frames):
            # Check all three voices
            for voice in ["A", "B", "C"]:
                effect_type, params = frame.get_special_effect(voice)
                effect_stats[effect_type] += 1

                # Print non-NONE effects
                if effect_type != EffectType.NONE:
                    print(f"Frame {i:4d}, Voice {voice}: {effect_type.name}")
                    if params:
                        print(f"         Parameters: {params}")

        # Print statistics
        print("\n=== Effect Usage Statistics ===")
        total_voices = len(music.frames) * 3
        for effect_type, count in effect_stats.items():
            percentage = (count / total_voices) * 100 if total_voices > 0 else 0
            print(f"{effect_type.name:15s}: {count:6d} ({percentage:5.2f}%)")

    except YMParserError as e:
        print(f"Error parsing YM6 file: {e}")


if __name__ == "__main__":
    main()
