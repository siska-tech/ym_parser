"""
Basic YM Parser Usage Example

This example demonstrates basic usage of the YM Parser library.
"""

from pathlib import Path

from ym_parser import YMParser
from ym_parser.errors import YMParserError


def main() -> None:
    """Main example function."""
    # Initialize parser
    parser = YMParser()

    # Example YM file path (replace with actual file)
    ym_file = Path("example_song.ym")

    if not ym_file.exists():
        print(f"Error: {ym_file} not found")
        print("Please provide a valid YM file to parse.")
        return

    try:
        # Parse the YM file
        print(f"Parsing {ym_file}...")
        music = parser.parse(ym_file)

        # Display metadata
        print("\n=== Metadata ===")
        print(f"Format: {music.header.version}")
        print(f"Title: {music.header.song_name or '(untitled)'}")
        print(f"Author: {music.header.author_name or '(unknown)'}")
        print(f"Comment: {music.header.comment or '(none)'}")

        # Display technical info
        print("\n=== Technical Info ===")
        print(f"Frames: {len(music.frames)}")
        print(f"Duration: {music.duration_seconds:.2f} seconds")
        print(f"Clock: {music.header.clock_frequency} Hz")
        print(f"Frame Rate: {music.header.frame_rate} Hz")

        if music.header.version in ("YM5", "YM6"):
            print(f"DigiDrum Samples: {music.header.num_dd_samples}")

        # Display first 5 frames
        print("\n=== First 5 Frames ===")
        for i, frame in enumerate(music.frames[:5]):
            print(f"Frame {i:3d}: R0={frame.r0:02X} R1={frame.r1:02X} R13={frame.r13}")

        print(f"\nSuccessfully parsed {ym_file}")

    except YMParserError as e:
        print(f"Error parsing YM file: {e}")


if __name__ == "__main__":
    main()
