# OptiFlow

A Python toolkit for processing and converting motion capture data from OptiTrack Motive and C3D files.

## Overview

OptiFlow streamlines the workflow of converting motion capture data into analysis-ready CSV formats. It provides batch processing capabilities for:
- **C3D files**: Export marker trajectories and force plate data to CSV
- **OptiTrack .tak files**: Convert Motive take files to C3D and CSV formats

Originally developed by Simon [@LEOMO] for strength & conditioning research and biomechanics analysis.

## Features

### C3D Processing (`exportc3d.py`)
- Batch conversion of C3D files to CSV format
- Separate extraction of:
  - 3D marker trajectories (X, Y, Z coordinates)
  - Force plate analog data
- Automatic filtering of unlabeled markers
- Configurable output options
- Detailed logging for debugging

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
- Python 3.x
- `ezc3d` - C3D file reader
- `pandas` - Data manipulation
- `numpy` - Numerical operations

### For TAK Processing (OptiTrack)
- **IronPython 2.7** (required)
- OptiTrack Motive installed
- NMotive assembly (included with Motive)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/SiGran/OptiFlow.git
cd OptiFlow
```

2. Install Python dependencies for C3D processing:
```bash
pip install ezc3d pandas numpy
```

3. For TAK processing, install IronPython 2.7 from the official source and ensure OptiTrack Motive is installed.

## Usage

### Processing C3D Files

```python
from exportc3d import export_all_c3d_to_csv

# Set your data folder path
folder = r'path/to/your/c3d/files'

# Export both markers and force plate data
export_all_c3d_to_csv(folder, markers=True, forceplate=True, print_info=False)
```

**Output structure:**
```
your_folder/
├── file1.c3d
├── FP/
│   └── file1.csv          # Force plate data
└── markers/
    └── file1.csv          # Marker trajectories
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

### C3D Export Options
- `markers`: Export marker trajectories (default: False)
- `forceplate`: Export force plate data (default: True)
- `print_info`: Print detailed C3D file information (default: False)

### TAK Export Options
Exports are generated for all combinations of:
- **Coordinate systems**: Local (`loc`) and Global (`glob`)
- **Rotation formats**: Quaternions (`quat`), Euler XYZ, ZXY, ZYX

## Logging

Both scripts generate detailed log files:
- `c3d_export_log.log` - C3D processing logs
- `tak_export_log.log` - TAK processing logs

Log level is set to DEBUG for detailed troubleshooting.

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
