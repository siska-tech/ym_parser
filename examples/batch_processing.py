"""
Batch Processing Example

This example demonstrates how to process multiple YM files in a directory.
"""

from pathlib import Path
from typing import Dict, List

from ym_parser import YMParser
from ym_parser.errors import YMParserError


def main() -> None:
    """Main example function."""
    parser = YMParser()

    # Directory containing YM files (modify as needed)
    ym_directory = Path("ym_files")

    if not ym_directory.exists():
        print(f"Error: Directory {ym_directory} not found")
        print("Creating example directory...")
        ym_directory.mkdir(exist_ok=True)
        print(f"Please place YM files in {ym_directory.absolute()}")
        return

    # Find all YM files
    ym_files = list(ym_directory.glob("*.ym"))
    lha_files = list(ym_directory.glob("*.lzh")) + list(ym_directory.glob("*.lha"))
    all_files = ym_files + lha_files

    if not all_files:
        print(f"No YM files found in {ym_directory}")
        return

    print(f"Found {len(all_files)} files to process\n")

    # Statistics
    stats: Dict[str, int] = {
        "total": 0,
        "success": 0,
        "failed": 0,
        "YM3": 0,
        "YM3b": 0,
        "YM5": 0,
        "YM6": 0,
    }

    results: List[Dict] = []

    # Process each file
    for file_path in all_files:
        stats["total"] += 1
        print(f"Processing: {file_path.name}...", end=" ")

        try:
            music = parser.parse(file_path)
            stats["success"] += 1
            stats[music.header.version] = stats.get(music.header.version, 0) + 1

            result = {
                "file": file_path.name,
                "version": music.header.version,
                "title": music.header.song_name or "(untitled)",
                "author": music.header.author_name or "(unknown)",
                "duration": music.duration_seconds,
                "frames": len(music.frames),
            }
            results.append(result)

            print(f"✓ {music.header.version}")

        except YMParserError as e:
            stats["failed"] += 1
            print(f"✗ Error: {e}")

    # Print results table
    print("\n" + "=" * 80)
    print("PROCESSING RESULTS")
    print("=" * 80)
    print(f"{'File':<30} {'Format':<8} {'Title':<25} {'Duration':<10}")
    print("-" * 80)

    for result in results:
        print(
            f"{result['file']:<30} {result['version']:<8} "
            f"{result['title'][:24]:<25} {result['duration']:>6.2f}s"
        )

    # Print statistics
    print("\n" + "=" * 80)
    print("STATISTICS")
    print("=" * 80)
    print(f"Total files:     {stats['total']}")
    print(f"Success:         {stats['success']}")
    print(f"Failed:          {stats['failed']}")
    print()
    print("Format breakdown:")
    for fmt in ["YM3", "YM3b", "YM5", "YM6"]:
        if stats[fmt] > 0:
            print(f"  {fmt}:  {stats[fmt]}")


if __name__ == "__main__":
    main()
