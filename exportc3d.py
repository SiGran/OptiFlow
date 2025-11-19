"""
C3D to CSV Exporter - Enhanced Version

This module provides functionality to batch convert C3D (Coordinate 3D) motion capture files
to CSV format. It extracts both marker trajectory data and force plate analog data.

C3D files are a standard binary format for storing 3D motion capture data, commonly used
in biomechanics, animation, and sports science research.

Features:
- Batch processing of entire directory trees with progress bars
- Separate extraction of marker positions (3D coordinates) and force plate data
- Automatic filtering of unlabeled markers
- Multi-index column headers for organized marker data (Marker name + X/Y/Z axis)
- Time-series data with calculated timestamps based on sampling frequency
- Metadata preservation (JSON export)
- Configuration file support
- Command-line interface
- Rotating log files
- Type hints for better code quality

Python Version: 3.7+
Author: Simon @leomo
Last Updated: 2025-11-19
Status: Active development

Dependencies:
- ezc3d: C3D file reader library
- pandas: Data manipulation and CSV export
- numpy: Numerical operations
- pathlib: Modern path handling
- tqdm: Progress bars
- pyyaml: Configuration file parsing
"""

import argparse
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime

try:
    from ezc3d import c3d
    import pandas as pd
    import numpy as np
    from tqdm import tqdm
except ImportError as e:
    print(f"Error importing required packages: {e}")
    print("Please install requirements: pip install -r requirements.txt")
    exit(1)

from config_manager import get_config


# ============================================================================
# CUSTOM EXCEPTIONS
# ============================================================================


class C3DExportError(Exception):
    """Custom exception for C3D export errors"""
    pass


class C3DValidationError(Exception):
    """Custom exception for C3D validation errors"""
    pass


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================


def setup_logging(log_level: str = 'INFO', console_output: bool = True) -> logging.Logger:
    """
    Configure logging with rotating file handler and optional console output.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        console_output: If True, also output logs to console

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger('C3D_Exporter')
    logger.setLevel(getattr(logging, log_level.upper()))

    # Clear existing handlers
    logger.handlers = []

    # Rotating file handler (10 MB max, keep 5 backups)
    file_handler = RotatingFileHandler(
        'c3d_export.log',
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5
    )
    file_handler.setFormatter(
        logging.Formatter('%(asctime)s | %(levelname)s: %(message)s')
    )
    logger.addHandler(file_handler)

    # Console handler (optional)
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(
            logging.Formatter('%(levelname)s: %(message)s')
        )
        logger.addHandler(console_handler)

    return logger


# Initialize logger
config = get_config()
logger = setup_logging(
    log_level=config.get('logging', 'level', default='INFO'),
    console_output=config.get('logging', 'console_output', default=True)
)


# ============================================================================
# DATA VALIDATION FUNCTIONS
# ============================================================================


def validate_c3d_data(data: Dict[str, Any], filename: str) -> List[str]:
    """
    Run quality checks on C3D data.

    Args:
        data: C3D data dictionary from ezc3d
        filename: Name of the file being validated

    Returns:
        List of warning messages (empty if no issues)
    """
    issues = []

    try:
        # Check if marker data exists
        if 'data' in data and 'points' in data['data']:
            marker_data = data['data']['points'][0:3, :, :]

            # Check for excessive missing data (NaN or zero)
            if np.isnan(marker_data).sum() > (marker_data.size * 0.1):
                issues.append(f"{filename}: >10% missing marker data detected")

        # Check force plate data ranges (if exists)
        if 'data' in data and 'analogs' in data['data']:
            analog_data = data['data']['analogs'][0]

            # Check for suspiciously large values (>10000 N typically unusual)
            if np.abs(analog_data).max() > 10000:
                issues.append(f"{filename}: Unusually large force values detected (>{np.abs(analog_data).max()})")

    except Exception as e:
        logger.debug(f"Validation check failed for {filename}: {e}")

    return issues


# ============================================================================
# METADATA PRESERVATION
# ============================================================================


def create_metadata(
    source_file: Path,
    export_settings: Dict[str, bool],
    data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create metadata dictionary for export.

    Args:
        source_file: Path to source C3D file
        export_settings: Dictionary of export settings used
        data: C3D data dictionary

    Returns:
        Metadata dictionary
    """
    try:
        frame_rate = data['parameters']['POINT']['RATE']['value'][0]
        num_frames = data['parameters']['POINT']['FRAMES']['value'][0]
        duration = num_frames / frame_rate if frame_rate > 0 else 0
    except Exception:
        frame_rate = num_frames = duration = None

    metadata = {
        'source_file': str(source_file),
        'export_date': datetime.now().isoformat(),
        'optiflow_version': '0.2.0',
        'export_settings': export_settings,
        'capture_info': {
            'frame_rate_hz': frame_rate,
            'num_frames': num_frames,
            'duration_seconds': duration,
            'num_markers': data.get('parameters', {}).get('POINT', {}).get('USED', {}).get('value', [0])[0],
            'num_analogs': data.get('parameters', {}).get('ANALOG', {}).get('USED', {}).get('value', [0])[0],
        }
    }

    return metadata


def save_metadata(metadata: Dict[str, Any], output_path: Path) -> None:
    """
    Save metadata to JSON file.

    Args:
        metadata: Metadata dictionary
        output_path: Path where JSON file will be saved
    """
    try:
        with open(output_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        logger.debug(f"Saved metadata to {output_path}")
    except Exception as e:
        logger.warning(f"Failed to save metadata: {e}")


# ============================================================================
# CORE EXPORT FUNCTIONS
# ============================================================================


def process_marker_data(
    data: Dict[str, Any],
    filter_unlabeled: bool = True
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Extract and process marker trajectory data from C3D file.

    Args:
        data: C3D data dictionary
        filter_unlabeled: If True, remove unlabeled markers

    Returns:
        Tuple of (DataFrame with marker data, list of warnings)
    """
    warnings = []

    # Extract 3D marker position data
    # C3D stores markers in 4D array: [X/Y/Z/residual, markers, frames]
    mr_data = data['data']['points'][0:3, :, :]  # Shape: (3, num_markers, num_frames)

    # Reshape from 3D to 2D for DataFrame compatibility
    # Fortran-order ('F') preserves column-major layout used in motion capture
    mr_data_2d = mr_data.reshape(1, 3 * len(mr_data[0]), len(mr_data[0][0]), order='F')[0].T

    # Get marker labels
    mr_labels = data['parameters']['POINT']['LABELS']['value'].copy()

    # Filter out unlabeled markers if requested
    if filter_unlabeled:
        original_count = len(mr_labels)
        while any("Unlabeled" in marker for marker in mr_labels):
            unlabeled = [m for m in mr_labels if 'Unlabeled' in m]
            for marker in unlabeled:
                mr_labels.remove(marker)

        removed_count = original_count - len(mr_labels)
        if removed_count > 0:
            warnings.append(f"Removed {removed_count} unlabeled markers")
            logger.debug(f"Filtered out {removed_count} unlabeled markers")

    # Create multi-level column headers
    axis = []
    for i in range(1, len(mr_labels) + 1):
        axis.append(['X' + str(i), 'Y' + str(i), 'Z' + str(i)])

    multiple_columns = [np.array(mr_labels).repeat(3), np.array(axis).flatten()]
    tuple_columns = list(zip(*multiple_columns))
    header = pd.MultiIndex.from_tuples(tuple_columns)

    # Create DataFrame
    mr_df = pd.DataFrame(mr_data_2d, columns=header)

    # Add time column
    F_s = data['parameters']['POINT']['RATE']['value'][0]
    times = [index / F_s for index in range(0, len(mr_data_2d))]
    mr_df.insert(0, 'Time', times)

    return mr_df, warnings


def process_forceplate_data(data: Dict[str, Any]) -> pd.DataFrame:
    """
    Extract and process force plate analog data from C3D file.

    Args:
        data: C3D data dictionary

    Returns:
        DataFrame with force plate data
    """
    # Extract analog data (force plates, EMG, etc.)
    fp_data = data['data']['analogs'][0].T

    # Get channel labels
    fp_labels = data['parameters']['ANALOG']['LABELS']['value']

    # Create DataFrame
    fp_df = pd.DataFrame(fp_data, columns=fp_labels)

    # Add time column
    F_s = data['parameters']['ANALOG']['RATE']['value'][0]
    times = [index / F_s for index in range(0, len(fp_data))]
    fp_df.insert(0, 'Time', times)

    return fp_df


def process_single_c3d_file(
    file_path: Path,
    output_base_dir: Path,
    markers: bool = True,
    forceplate: bool = True,
    filter_unlabeled: bool = True,
    save_metadata: bool = True
) -> Dict[str, Any]:
    """
    Process a single C3D file and export to CSV.

    Args:
        file_path: Path to C3D file
        output_base_dir: Base directory for output
        markers: Export marker data
        forceplate: Export force plate data
        filter_unlabeled: Filter unlabeled markers
        save_metadata: Save metadata JSON file

    Returns:
        Dictionary with processing results

    Raises:
        C3DExportError: If export fails
    """
    result = {
        'file': file_path.name,
        'success': False,
        'warnings': [],
        'error': None
    }

    try:
        # Load C3D file
        logger.debug(f"Loading {file_path}")
        data = c3d(str(file_path))

        # Run quality checks if enabled
        if config.get('quality_checks', 'enabled', default=False):
            issues = validate_c3d_data(data, file_path.name)
            result['warnings'].extend(issues)

        # Create output directories
        fp_folder = output_base_dir / 'FP'
        mr_folder = output_base_dir / 'markers'

        if forceplate:
            fp_folder.mkdir(parents=True, exist_ok=True)
        if markers:
            mr_folder.mkdir(parents=True, exist_ok=True)

        # Define output paths
        stem = file_path.stem
        save_fp_path = fp_folder / f'{stem}.csv'
        save_mr_path = mr_folder / f'{stem}.csv'
        metadata_path = output_base_dir / 'metadata' / f'{stem}_metadata.json'

        # Export marker data
        if markers:
            mr_df, warnings = process_marker_data(data, filter_unlabeled)
            result['warnings'].extend(warnings)
            mr_df.to_csv(save_mr_path, index=False)
            logger.info(f"Saved marker data: {save_mr_path}")

        # Export force plate data
        if forceplate:
            fp_df = process_forceplate_data(data)
            fp_df.to_csv(save_fp_path, index=False)
            logger.info(f"Saved force plate data: {save_fp_path}")

        # Save metadata
        if save_metadata:
            metadata_path.parent.mkdir(parents=True, exist_ok=True)
            metadata = create_metadata(
                file_path,
                {'markers': markers, 'forceplate': forceplate, 'filter_unlabeled': filter_unlabeled},
                data
            )
            save_metadata(metadata, metadata_path)

        result['success'] = True

    except ValueError as e:
        error_msg = f"Invalid C3D file: {e}"
        logger.error(f"{file_path.name}: {error_msg}")
        result['error'] = error_msg
    except Exception as e:
        error_msg = f"Processing failed: {e}"
        logger.error(f"{file_path.name}: {error_msg}")
        result['error'] = error_msg

    return result


# ============================================================================
# BATCH PROCESSING
# ============================================================================


def collect_c3d_files(folder: Path) -> List[Path]:
    """
    Recursively collect all C3D files in a folder.

    Args:
        folder: Root folder to search

    Returns:
        List of Path objects to C3D files
    """
    c3d_files = []

    for file_path in folder.rglob('*.c3d'):
        # Skip calibration files
        if 'calibration' not in file_path.name.lower():
            c3d_files.append(file_path)

    return sorted(c3d_files)


def export_all_c3d_to_csv(
    folder: Path,
    markers: bool = True,
    forceplate: bool = True,
    filter_unlabeled: bool = True,
    show_progress: bool = True
) -> Dict[str, Any]:
    """
    Recursively process all C3D files in a folder and export to CSV.

    Args:
        folder: Root directory containing C3D files
        markers: Export marker trajectory data
        forceplate: Export force plate analog data
        filter_unlabeled: Remove unlabeled markers
        show_progress: Show progress bar

    Returns:
        Summary statistics dictionary

    Raises:
        C3DExportError: If folder is invalid
    """
    # Validate folder
    if not folder.is_dir():
        raise C3DExportError(f"Invalid directory: {folder}")

    logger.info(f"Starting C3D export from: {folder}")

    # Collect all C3D files
    c3d_files = collect_c3d_files(folder)

    if not c3d_files:
        logger.warning(f"No C3D files found in {folder}")
        return {'processed': 0, 'failed': 0, 'skipped': 0}

    logger.info(f"Found {len(c3d_files)} C3D files to process")

    # Process files with progress bar
    stats = {'processed': 0, 'failed': 0, 'skipped': 0, 'warnings': []}

    iterator = tqdm(c3d_files, desc="Processing C3D files") if show_progress else c3d_files

    for file_path in iterator:
        # Determine output directory (same as input by default)
        output_dir = file_path.parent

        result = process_single_c3d_file(
            file_path,
            output_dir,
            markers=markers,
            forceplate=forceplate,
            filter_unlabeled=filter_unlabeled
        )

        if result['success']:
            stats['processed'] += 1
        else:
            stats['failed'] += 1

        if result['warnings']:
            stats['warnings'].extend(result['warnings'])

    # Log summary
    logger.info(f"Processing complete: {stats['processed']} succeeded, {stats['failed']} failed")

    if stats['warnings']:
        logger.warning(f"Total warnings: {len(stats['warnings'])}")

    return stats


# ============================================================================
# COMMAND-LINE INTERFACE
# ============================================================================


def main():
    """
    Main entry point for command-line interface.
    """
    parser = argparse.ArgumentParser(
        description='Export C3D motion capture files to CSV format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Export both markers and force plate data
  python exportc3d.py --folder /path/to/data --markers --forceplate

  # Export only markers with verbose output
  python exportc3d.py --folder /path/to/data --markers --verbose

  # Use custom config file
  python exportc3d.py --folder /path/to/data --config my_config.yaml
        """
    )

    parser.add_argument(
        '--folder',
        type=str,
        required=True,
        help='Input folder containing C3D files'
    )

    parser.add_argument(
        '--markers',
        action='store_true',
        help='Export marker trajectory data'
    )

    parser.add_argument(
        '--forceplate',
        action='store_true',
        help='Export force plate data'
    )

    parser.add_argument(
        '--no-filter-unlabeled',
        action='store_true',
        help='Include unlabeled markers in output'
    )

    parser.add_argument(
        '--no-progress',
        action='store_true',
        help='Disable progress bar'
    )

    parser.add_argument(
        '--config',
        type=str,
        help='Path to custom configuration file'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose (DEBUG) logging'
    )

    args = parser.parse_args()

    # Load custom config if provided
    if args.config:
        from config_manager import reload_config
        reload_config(Path(args.config))

    # Setup logging level
    if args.verbose:
        logger.setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    # Convert folder to Path
    folder = Path(args.folder).resolve()

    # Use config defaults if flags not provided
    markers = args.markers or config.get('c3d_export', 'markers', default=True)
    forceplate = args.forceplate or config.get('c3d_export', 'forceplate', default=True)
    filter_unlabeled = not args.no_filter_unlabeled

    try:
        stats = export_all_c3d_to_csv(
            folder=folder,
            markers=markers,
            forceplate=forceplate,
            filter_unlabeled=filter_unlabeled,
            show_progress=not args.no_progress
        )

        print(f"\n✓ Export complete!")
        print(f"  Processed: {stats['processed']}")
        print(f"  Failed: {stats['failed']}")

        if stats['warnings']:
            print(f"  Warnings: {len(stats['warnings'])}")

    except C3DExportError as e:
        logger.error(f"Export failed: {e}")
        print(f"\n✗ Error: {e}")
        exit(1)
    except KeyboardInterrupt:
        print("\n\nExport cancelled by user")
        exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"\n✗ Unexpected error: {e}")
        exit(1)


if __name__ == '__main__':
    main()
