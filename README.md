# OptiFlow

A Python toolkit for processing and converting motion capture data from OptiTrack Motive and C3D files.

**Version:** 0.2.0
**Status:** Active Development

## Overview

OptiFlow streamlines the workflow of converting motion capture data into analysis-ready CSV formats. It provides batch processing capabilities for:
- **C3D files**: Export marker trajectories and force plate data to CSV
- **OptiTrack .tak files**: Convert Motive take files to C3D and CSV formats

Originally developed by Simon [@LEOMO] for strength & conditioning research and biomechanics analysis.

## What's New in v0.2.0 🎉

- ✅ **Command-Line Interface**: Use from terminal without editing code
- ✅ **Configuration File Support**: YAML-based configuration system
- ✅ **Progress Bars**: Visual feedback during batch processing (tqdm)
- ✅ **Type Hints**: Full type annotations for better IDE support
- ✅ **Pathlib Integration**: Modern path handling throughout
- ✅ **Rotating Log Files**: Better log management with size limits
- ✅ **Metadata Preservation**: Automatic JSON metadata export
- ✅ **Data Validation**: Optional quality checks for marker and force data
- ✅ **Better Error Handling**: Comprehensive error reporting
- ✅ **Unit Tests**: Basic test suite with pytest
- ✅ **Package Installation**: Install with pip via setup.py

## Features

### C3D Processing (`exportc3d.py`)
- **Command-line interface** with argparse
- **Batch conversion** of C3D files to CSV format with progress bars
- Separate extraction of:
  - 3D marker trajectories (X, Y, Z coordinates)
  - Force plate analog data
- **Automatic filtering** of unlabeled markers
- **Metadata export** (JSON files with capture information)
- **Data quality validation** (optional gap detection, force range checks)
- **Rotating log files** (10 MB limit, 5 backups)
- **Type-safe** code with comprehensive type hints
- Configurable via YAML or command-line arguments

### TAK Processing (`exporttak.py`)
- Export OptiTrack Motive .tak files to C3D format
- Export to CSV with multiple rotation conventions:
  - Quaternions
  - Euler angles (XYZ, ZXY, ZYX)
- Support for both local and global coordinate systems
- Batch processing with customizable export settings

### Utilities (`utils.py`)
- Helper functions for batch processing .tak files
- Error handling and logging for failed conversions
- File extension management

## Requirements

### For C3D Processing
- Python 3.7+
- Core dependencies (auto-installed):
  - `ezc3d` - C3D file reader
  - `pandas` - Data manipulation
  - `numpy` - Numerical operations
  - `pyyaml` - Configuration file parsing
  - `tqdm` - Progress bars

### For TAK Processing (OptiTrack)
- **IronPython 2.7** (required)
- OptiTrack Motive installed
- NMotive assembly (included with Motive)

## Installation

### Option 1: Install with pip (recommended)

```bash
git clone https://github.com/SiGran/OptiFlow.git
cd OptiFlow
pip install -e .
```

### Option 2: Install dependencies only

```bash
git clone https://github.com/SiGran/OptiFlow.git
cd OptiFlow
pip install -r requirements.txt
```

### Option 3: Development installation

```bash
git clone https://github.com/SiGran/OptiFlow.git
cd OptiFlow
pip install -e ".[dev]"  # Includes pytest, black, flake8, mypy
```

## Usage

### Command-Line Interface (Recommended)

#### Process C3D Files

```bash
# Export both markers and force plate data
python exportc3d.py --folder /path/to/data --markers --forceplate

# Export only markers with verbose logging
python exportc3d.py --folder /path/to/data --markers --verbose

# Disable progress bar
python exportc3d.py --folder /path/to/data --markers --no-progress

# Use custom configuration file
python exportc3d.py --folder /path/to/data --config my_config.yaml

# Keep unlabeled markers (don't filter them out)
python exportc3d.py --folder /path/to/data --markers --no-filter-unlabeled
```

#### Show help

```bash
python exportc3d.py --help
```

### Python API (Programmatic)

```python
from pathlib import Path
from exportc3d import export_all_c3d_to_csv

# Set your data folder path
folder = Path('path/to/your/c3d/files')

# Export both markers and force plate data
stats = export_all_c3d_to_csv(
    folder=folder,
    markers=True,
    forceplate=True,
    filter_unlabeled=True,
    show_progress=True
)

print(f"Processed: {stats['processed']}, Failed: {stats['failed']}")
```

**Output structure:**
```
your_folder/
├── file1.c3d
├── FP/
│   └── file1.csv          # Force plate data
├── markers/
│   └── file1.csv          # Marker trajectories
└── metadata/
    └── file1_metadata.json # Export metadata
```

### Processing TAK Files

```python
from exporttak import process_taks_for_csv

# Set your data folder containing MOCAP_reconstructed subfolder
folder = r'path/to/your/project/folder'

# This will create MOCAP_to_csv folder with multiple export variants
process_taks_for_csv(folder)
```

**Expected folder structure:**
```
your_folder/
├── MOCAP_reconstructed/   # Input: .tak files
│   └── take1.tak
└── MOCAP_to_csv/          # Output: CSV exports
    ├── loc_quat_take1.csv
    ├── loc_XYZ_take1.csv
    ├── glob_quat_take1.csv
    └── ...
```

## Configuration

OptiFlow uses a YAML configuration file (`config.yaml`) for default settings. You can override these with command-line arguments.

### Configuration File Example

```yaml
# C3D Export Settings
c3d_export:
  markers: true
  forceplate: true
  filter_unlabeled: true

# Logging Configuration
logging:
  level: INFO
  console_output: true
  max_bytes: 10485760  # 10 MB

# Performance Settings
performance:
  show_progress: true

# Data Quality Checks (optional)
quality_checks:
  enabled: false
  warn_on_gaps: true
  warn_on_unusual_forces: true
```

### C3D Export Options
- `markers`: Export marker trajectories (default: True)
- `forceplate`: Export force plate data (default: True)
- `filter_unlabeled`: Remove unlabeled markers (default: True)
- `show_progress`: Display progress bars (default: True)

### TAK Export Options
Exports are generated for all combinations of:
- **Coordinate systems**: Local (`loc`) and Global (`glob`)
- **Rotation formats**: Quaternions (`quat`), Euler XYZ, ZXY, ZYX

## Logging

The new version uses **rotating log files** that automatically manage disk space:

### C3D Processing
- **File**: `c3d_export.log` (with `.log.1`, `.log.2` backups)
- **Max Size**: 10 MB per file
- **Backups**: 5 files kept
- **Console Output**: Enabled by default (configurable)

### TAK Processing
- **File**: `tak_export_log.log`
- **Level**: DEBUG (detailed information)

### Controlling Log Level

```bash
# Via command-line
python exportc3d.py --folder /path/to/data --markers --verbose  # DEBUG level

# Via config file
logging:
  level: INFO  # or DEBUG, WARNING, ERROR
  console_output: true
```

## Testing

Run the test suite with pytest:

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v

# Run specific test file
pytest tests/test_exportc3d.py -v

# Run with coverage report
pytest tests/ --cov=. --cov-report=html
```

## Known Limitations

- Calibration files in C3D folders are automatically skipped
- Unlabeled markers are filtered out by default
- TAK processing requires IronPython 2.7 and cannot use standard Python 3
- Hard-coded paths in example usage need to be updated for your system

## Roadmap / TODO

- [ ] Add option to export unlabeled markers
- [ ] Migrate all path handling to `pathlib` for better cross-platform support
- [ ] Clean up logging configuration
- [ ] Consolidate print statements and logging
- [ ] Add support for merging multiple part files (for large captures)
- [ ] Create configuration file for export options
- [ ] Add unit tests
- [ ] Add command-line interface (CLI) support

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Author

Simon [@LEOMO]

## License

Please add appropriate license information.

## Acknowledgments

- Built using the `ezc3d` library for C3D file parsing
- OptiTrack/Motive batch processor example scripts provided the foundation for TAK processing
- Original example scripts: `C:\Program Files\OptiTrack\Motive\MotiveBatchProcessor\ExampleScripts\ExporterScripts`
