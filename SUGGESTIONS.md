# OptiFlow Improvement Suggestions

This document outlines potential improvements to enhance the functionality, maintainability, and usability of the OptiFlow project.

## High Priority Improvements

### 1. Configuration Management

**Current Issue:** Hard-coded paths and settings in script files
**Suggestion:** Create a configuration file system

```python
# config.yaml example
data_paths:
  input_folder: "G:/My Drive/R&D Test Data"
  output_folder: "./processed"

export_settings:
  c3d:
    markers: true
    forceplate: true
    filter_unlabeled: true

  tak:
    coordinate_systems: ["local", "global"]
    rotation_formats: ["quat", "XYZ", "ZXY", "ZYX"]
    units: "millimeters"

logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  console_output: true
```

**Benefits:**
- No need to edit Python code to change settings
- Easy to manage different configurations for different projects
- Better for version control (config files can be in .gitignore)

### 2. Command-Line Interface (CLI)

**Current Issue:** Must edit Python files to run with different settings
**Suggestion:** Add argparse-based CLI

```python
# Example usage:
python exportc3d.py --folder "path/to/data" --markers --forceplate --verbose
python exporttak.py --folder "path/to/data" --format csv --coords global --rotation quat
```

**Implementation:**
```python
import argparse

def main():
    parser = argparse.ArgumentParser(description='Export C3D files to CSV')
    parser.add_argument('--folder', required=True, help='Input folder path')
    parser.add_argument('--markers', action='store_true', help='Export marker data')
    parser.add_argument('--forceplate', action='store_true', help='Export force plate data')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    args = parser.parse_args()

    export_all_c3d_to_csv(args.folder, args.markers, args.forceplate, args.verbose)

if __name__ == '__main__':
    main()
```

**Benefits:**
- User-friendly command-line operation
- No code editing required
- Easy to integrate into automated pipelines

### 3. Path Handling with pathlib

**Current Issue:** Mix of `os.path` and `pathlib.Path`
**Suggestion:** Migrate entirely to `pathlib` for consistency

**Before:**
```python
fp_folder = os.path.join(dirpath, 'FP')
if not os.path.exists(fp_folder):
    os.mkdir(fp_folder)
```

**After:**
```python
from pathlib import Path

fp_folder = Path(dirpath) / 'FP'
fp_folder.mkdir(exist_ok=True, parents=True)
```

**Benefits:**
- More Pythonic and readable code
- Better cross-platform compatibility
- Simpler path operations
- Less error-prone

### 4. Error Handling and Validation

**Current Issue:** Silent failures and basic error handling
**Suggestion:** Implement comprehensive error handling

```python
class C3DExportError(Exception):
    """Custom exception for C3D export errors"""
    pass

def export_all_c3d_to_csv(folder, markers=False, forceplate=True, print_info=False):
    # Validate inputs
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise C3DExportError(f"Invalid directory: {folder}")

    # Track statistics
    stats = {'processed': 0, 'failed': 0, 'skipped': 0}

    try:
        # ... processing logic
        stats['processed'] += 1
    except Exception as e:
        stats['failed'] += 1
        logger.error(f"Failed to process {file}: {e}")

    # Report summary
    logger.info(f"Summary: {stats['processed']} processed, {stats['failed']} failed")
    return stats
```

**Benefits:**
- Better error reporting
- Easier debugging
- Processing statistics for batch operations

## Medium Priority Improvements

### 5. Add Unit Tests

**Suggestion:** Implement pytest-based testing

```python
# tests/test_exportc3d.py
import pytest
from pathlib import Path
from exportc3d import export_all_c3d_to_csv

def test_export_c3d_invalid_folder():
    with pytest.raises(LookupError):
        export_all_c3d_to_csv("/nonexistent/path")

def test_export_c3d_valid_folder(tmp_path):
    # Create test C3D file
    test_file = tmp_path / "test.c3d"
    # ... create valid C3D file

    result = export_all_c3d_to_csv(str(tmp_path), markers=True)
    assert (tmp_path / "markers" / "test.csv").exists()
```

**Benefits:**
- Catch regressions early
- Ensure code quality
- Easier refactoring

### 6. Progress Indicators

**Current Issue:** No feedback during long batch operations
**Suggestion:** Add progress bars with `tqdm`

```python
from tqdm import tqdm

for dirpath, dirname, filenames in os.walk(folder):
    c3d_files = [f for f in filenames if f.endswith('.c3d')]

    for file in tqdm(c3d_files, desc="Processing C3D files"):
        # ... processing logic
```

**Benefits:**
- Better user experience
- Estimated time remaining
- Visual feedback during long operations

### 7. Parallel Processing

**Suggestion:** Add multiprocessing support for faster batch operations

```python
from multiprocessing import Pool
from functools import partial

def process_single_file(file_info, markers, forceplate):
    # Process one file
    pass

def export_all_c3d_to_csv_parallel(folder, markers=False, forceplate=True, workers=4):
    file_list = collect_all_c3d_files(folder)

    with Pool(workers) as pool:
        process_func = partial(process_single_file, markers=markers, forceplate=forceplate)
        pool.map(process_func, file_list)
```

**Benefits:**
- Significant speed improvements for large batches
- Better resource utilization

### 8. Data Validation and Quality Checks

**Suggestion:** Add optional data quality validation

```python
def validate_c3d_data(data):
    """Run quality checks on C3D data"""
    issues = []

    # Check for excessive gaps in marker data
    if has_excessive_gaps(data):
        issues.append("Warning: Large gaps detected in marker trajectories")

    # Check force plate data ranges
    if not is_force_data_reasonable(data):
        issues.append("Warning: Unusual force plate readings detected")

    return issues

# In main processing:
issues = validate_c3d_data(data)
if issues:
    for issue in issues:
        logger.warning(f"{file}: {issue}")
```

**Benefits:**
- Early detection of data quality issues
- More reliable analysis results
- Better experimental protocol validation

## Low Priority / Nice-to-Have

### 9. Export Format Options

**Suggestion:** Support additional export formats
- JSON (for web applications)
- HDF5 (for large datasets, better compression)
- Parquet (for data science workflows)
- MATLAB .mat files (for MATLAB users)

### 10. Metadata Preservation

**Suggestion:** Export metadata alongside data

```python
metadata = {
    'source_file': str(load_path),
    'export_date': datetime.now().isoformat(),
    'settings': {
        'markers': markers,
        'forceplate': forceplate,
        'filter_unlabeled': True
    },
    'capture_info': {
        'frame_rate': data['parameters']['POINT']['RATE']['value'][0],
        'num_markers': data['parameters']['POINT']['USED']['value'][0],
        'duration': calculate_duration(data)
    }
}

# Save as separate JSON file
with open(save_path.with_suffix('.json'), 'w') as f:
    json.dump(metadata, f, indent=2)
```

**Benefits:**
- Better data provenance
- Easier to track processing history
- Helpful for reproducible research

### 11. Visualization Tools

**Suggestion:** Add optional quick visualization

```python
import matplotlib.pyplot as plt

def quick_plot_marker_trajectory(csv_file, marker_name):
    """Generate quick 3D trajectory plot"""
    df = pd.read_csv(csv_file)
    # ... plotting logic
    plt.savefig(f"{marker_name}_trajectory.png")
```

**Benefits:**
- Quick data quality checks
- Visual verification of exports
- Useful for presentations

### 12. Documentation Generation

**Suggestion:** Auto-generate documentation from docstrings

```bash
# Using Sphinx
sphinx-quickstart docs
sphinx-apidoc -o docs/source .
make html
```

**Benefits:**
- Professional documentation
- Easy to maintain
- Searchable API reference

### 13. Logging Improvements

**Current Issue:** Log files are overwritten each run
**Suggestion:** Implement rotating log files

```python
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    'c3d_export.log',
    maxBytes=10*1024*1024,  # 10 MB
    backupCount=5
)
logger.addHandler(handler)
```

**Benefits:**
- Log history preserved
- Easier debugging of past runs
- Disk space management

### 14. Create requirements.txt and setup.py

**Suggestion:** Proper Python package structure

```python
# requirements.txt
ezc3d>=1.4.0
pandas>=1.3.0
numpy>=1.20.0
tqdm>=4.60.0  # if implemented
pyyaml>=5.4.0  # if config implemented

# setup.py
from setuptools import setup, find_packages

setup(
    name='optiflow',
    version='0.2.0',
    packages=find_packages(),
    install_requires=[
        'ezc3d>=1.4.0',
        'pandas>=1.3.0',
        'numpy>=1.20.0',
    ],
    entry_points={
        'console_scripts': [
            'optiflow-c3d=exportc3d:main',
            'optiflow-tak=exporttak:main',
        ],
    },
)
```

**Benefits:**
- Easy installation with pip
- Dependency management
- Distributable package

## Code Quality Improvements

### 15. Code Style Consistency

**Suggestion:** Use code formatters and linters
- **Black**: Automatic code formatting
- **flake8**: Style guide enforcement
- **pylint**: Code quality checks
- **mypy**: Type checking

```bash
# Install tools
pip install black flake8 pylint mypy

# Format code
black *.py

# Check style
flake8 *.py

# Type checking
mypy exportc3d.py
```

### 16. Type Hints

**Suggestion:** Add type annotations for better IDE support

```python
from typing import List, Optional, Dict, Any
from pathlib import Path

def export_all_c3d_to_csv(
    folder: str,
    markers: bool = False,
    forceplate: bool = True,
    print_info: bool = False
) -> Dict[str, int]:
    """Export C3D files with type-checked parameters"""
    # ... implementation
```

**Benefits:**
- Better IDE autocomplete
- Catch type errors early
- Self-documenting code

## Security Considerations

### 17. Input Sanitization

**Suggestion:** Validate and sanitize file paths

```python
import os

def sanitize_path(user_path: str) -> Path:
    """Safely resolve user-provided paths"""
    path = Path(user_path).resolve()

    # Prevent directory traversal
    if '..' in path.parts:
        raise ValueError("Invalid path: contains parent directory reference")

    return path
```

## Performance Optimizations

### 18. Memory-Efficient Processing

**Suggestion:** Process large files in chunks

```python
def process_large_c3d_chunked(file_path, chunk_size=1000):
    """Process large C3D files in chunks to reduce memory usage"""
    data = c3d(file_path)
    num_frames = data['header']['points']['last_frame']

    for start_frame in range(0, num_frames, chunk_size):
        end_frame = min(start_frame + chunk_size, num_frames)
        chunk = extract_frame_range(data, start_frame, end_frame)
        process_chunk(chunk)
```

## Summary

Implementing these suggestions would significantly improve:
1. **Usability**: CLI, configuration files, progress bars
2. **Reliability**: Better error handling, tests, validation
3. **Performance**: Parallel processing, memory optimization
4. **Maintainability**: Type hints, documentation, code style
5. **Features**: New export formats, visualization, metadata

**Recommended Implementation Order:**
1. Configuration management + CLI (enables other improvements)
2. Path handling migration (cleanup)
3. Error handling improvements
4. Unit tests
5. Documentation
6. Performance optimizations
