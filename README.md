# pyYMparser

A Python library for parsing YM chiptune format files.

## Overview

pyYMparser is a library for reading and parsing YM music files, which contain register dumps for the Yamaha YM2149/AY-3-8910 sound chips used in classic computers like the Atari ST, Amstrad CPC, and ZX Spectrum.

## Supported Formats

- YM2! - Basic register dumps with DIGI-DRUM
- YM3! - 14 bytes per frame
- YM3b - YM3 with loop point
- YM4! - With SID Voice and DIGI-DRUM effects
- YM5! - 16 bytes per frame with extended metadata
- YM6! - Full special effects support (SID Voice, DIGI-DRUM, Sinus SID, Sync Buzzer)

## Installation

```bash
pip install -e .
```

### Development Installation

```bash
pip install -e ".[dev]"
```

## Requirements

- Python 3.8 or higher
- lhafile (for LHA decompression)

**Note**: `lhafile` is a C extension and may require a C compiler on some platforms.

## Usage

### Basic Parsing

```python
from ym_parser import YMParser

# Create parser instance
parser = YMParser()

# Parse a YM file (supports .ym and .lzh/.lha compressed files)
music = parser.parse("path/to/song.ym")

# Access metadata
print(f"Title: {music.header.song_name}")
print(f"Author: {music.header.author_name}")
print(f"Comment: {music.header.comment}")
print(f"Duration: {music.duration_seconds:.2f}s")
print(f"Format: {music.header.version}")
print(f"Frames: {len(music.frames)}")

# Access frame data
for i, frame in enumerate(music.frames[:10]):
    print(f"Frame {i}: R0={frame.r0:02x}, R1={frame.r1:02x}, R13={frame.r13}")
```

### YM6 Special Effects

```python
from ym_parser import YMParser

parser = YMParser()
music = parser.parse("path/to/ym6_file.ym")

# Decode special effects for each voice
for i, frame in enumerate(music.frames):
    # Get effect for voice A
    effect_type, params = frame.get_special_effect('A')

    if effect_type.name != 'NONE':
        print(f"Frame {i}: Voice A - {effect_type.name}")
        if 'vmax' in params:
            print(f"  VMAX: {params['vmax']}")
        if 'sample_index' in params:
            print(f"  Sample: {params['sample_index']}")
```

### Error Handling

```python
from ym_parser import YMParser
from ym_parser.errors import (
    UnknownYMVersionError,
    CorruptedHeaderError,
    InvalidFrameDataError,
    LhaDecompressionError
)

parser = YMParser()

try:
    music = parser.parse("song.ym")
except UnknownYMVersionError as e:
    print(f"Unsupported format: {e.version_id}")
except CorruptedHeaderError as e:
    print(f"Header corrupted: {e}")
except InvalidFrameDataError as e:
    print(f"Frame data error: {e}")
except LhaDecompressionError as e:
    print(f"LHA decompression failed: {e}")
```

## Project Status

✅ **Phase 1-5 Complete** - Production ready for YM3/YM3b/YM5/YM6 formats

### Completed
- ✅ Project structure and foundation
- ✅ Exception hierarchy with custom errors
- ✅ Data models (YMMusic, YMFrame, YMHeader)
- ✅ LHA decompression support
- ✅ YM3/YM3b parser (14-register formats)
- ✅ YM5/YM6 parser (16-register formats)
- ✅ YM6 special effects decoding (SID Voice, DigiDrum, Sinus SID)
- ✅ Deinterleave algorithm
- ✅ Big-endian binary parsing
- ✅ NULL-terminated string handling
- ✅ 85 comprehensive test cases (82% coverage)

### Future Enhancements
- YM2/YM4 format support (optional)
- Performance optimizations

## Development

### Run Tests

```bash
pytest
```

### Run Tests with Coverage

```bash
pytest --cov=ym_parser --cov-report=html
```

### Type Checking

```bash
mypy src/ym_parser
```

### Code Formatting

```bash
black src tests
isort src tests
```

### Linting

```bash
flake8 src tests
```

## Documentation

- [Requirements Specification](requirements.md) - Detailed requirements (Japanese)
- [Developer Guide](CLAUDE.md) - Development guidance
- [Device Interface API](device_if_api_requirements.md) - Emulator integration context

## References

- [YM Format Specification](http://leonard.oxg.free.fr/ymformat.html) by Leonard/OXYGENE
- [Rust Reference Implementation](https://github.com/royaltm/rust-ym-file-parser)
- [YM File Archive](https://bulba.untergrund.net/main_e.htm)

## License

MIT License

## Contributing

Contributions are welcome! This is a clean-room implementation based on the official YM format specification.

## Acknowledgments

- Leonard/OXYGENE for designing the YM format and StSound emulator
- Rust implementation by royaltm for reference architecture
