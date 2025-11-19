"""
C3D to CSV Exporter

This module provides functionality to batch convert C3D (Coordinate 3D) motion capture files
to CSV format. It extracts both marker trajectory data and force plate analog data.

C3D files are a standard binary format for storing 3D motion capture data, commonly used
in biomechanics, animation, and sports science research.

Features:
- Batch processing of entire directory trees
- Separate extraction of marker positions (3D coordinates) and force plate data
- Automatic filtering of unlabeled markers
- Multi-index column headers for organized marker data (Marker name + X/Y/Z axis)
- Time-series data with calculated timestamps based on sampling frequency

Python Version: 3.x
Author: Simon @leomo
Last Updated: 2019-09-26
Status: Moved to leomo-strength-conditioning project

Dependencies:
- ezc3d: C3D file reader library
- pandas: Data manipulation and CSV export
- numpy: Numerical operations
- pathlib: Modern path handling
"""

import os
from ezc3d import c3d
import pandas as pd
import numpy as np
import logging
from pathlib import Path

# TODO: make all the paths be done with pathlib
# TODO: clean up the logging
# TODO: also clean up the printing


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

# Create and configure logger to write to file
# Logs are written with timestamp and level (DEBUG, INFO, ERROR) for troubleshooting
logging.basicConfig(filename="c3d_export_log.log",
                    format='%(asctime)s | %(levelname)s:	%(message)s',
                    filemode='w')  # 'w' mode overwrites log file on each run
logger = logging.getLogger('C3D exporter')

# Setting the threshold of logger to DEBUG for detailed information
# Note: Change to INFO when deployed, DEBUG is verbose and useful for troubleshooting
logger.setLevel(logging.DEBUG)

# ============================================================================
# MAIN EXPORT FUNCTION
# ============================================================================

# TODO: Merge multiple files together (if it contains 'part' and a number), for if it's too big
def export_all_c3d_to_csv(folder, markers=False, forceplate=True, print_info=False):
    """
    Recursively processes all C3D files in a folder and exports data to CSV files.

    This function walks through a directory tree, finds all .c3d files, and exports
    their data into organized CSV files. It creates separate subdirectories for
    force plate data (FP/) and marker data (markers/).

    Args:
        folder (str): Root directory path containing C3D files to process
        markers (bool): If True, export 3D marker trajectory data. Default: False
        forceplate (bool): If True, export force plate analog data. Default: True
        print_info (bool): If True, print detailed C3D file metadata to console. Default: False

    Directory structure created:
        original_folder/
        ├── file.c3d
        ├── FP/
        │   └── file.csv          # Force plate data (if forceplate=True)
        └── markers/
            └── file.csv          # Marker trajectories (if markers=True)

    Raises:
        LookupError: If the provided folder path is not a valid directory

    Notes:
        - Files containing 'calibration' in the name are automatically skipped
        - Invalid C3D files are logged as errors and skipped
        - Unlabeled markers are automatically filtered out
    """
    # Validate that the provided path is a directory
    try:
        os.path.isdir(folder)
    except:
        raise LookupError('Given folder is not a directory')

    logger.info('entering the directory: %s', folder)

    # Walk through all subdirectories recursively
    for dirpath, dirname, filenames in os.walk(folder):
        # Process each file in the current directory
        for file in filenames:
            # Skip calibration files (not needed for analysis)
            if 'calibration' in file:
                continue

            # Extract filename without extension using pathlib
            filename = Path(file).stem
            extension = Path(file).suffix

            # Only process files with .c3d extension
            if extension == '.c3d':
                print(f"found file with c3d extension {file}")

                # TODO: could make this all more pythonic by using pathlib Path

                # Create output directories for force plate and marker data
                fp_folder = os.path.join(dirpath, 'FP')
                if not os.path.exists(fp_folder):
                    logger.info("creating folder %s", fp_folder)
                    os.mkdir(fp_folder)

                mr_folder = os.path.join(dirpath, 'markers')
                if not os.path.exists(mr_folder):
                    logger.info('creating folder %s', mr_folder)
                    os.mkdir(mr_folder)

                # Define file paths for loading and saving
                load_path = os.path.join(dirpath, file)
                save_fp_path = os.path.join(fp_folder, filename + '.csv')
                save_mr_path = os.path.join(mr_folder, filename + '.csv')

                logger.info('Attempting to process: %s', load_path)

                # Attempt to load the C3D file
                try:
                    data = c3d(load_path)
                except ValueError:
                    logger.error("The file you tried to parse is not a valid c3d file, it will be skipped from parsing")
                    logger.error(load_path)
                except OSError:
                    # File system error - skip this file
                    print("something's off, continue")
                    continue
                # ============================================================
                # OPTIONAL: Print detailed C3D file information
                # ============================================================
                if print_info:
                    # Print header information (metadata about the capture)
                    print("# ---- HEADER ---- #")
                    print(f"Number of points = {data['header']['points']['size']}")
                    print(f"Point frame rate = {data['header']['points']['frame_rate']}")
                    print(f"Index of the first point frame = {data['header']['points']['first_frame']}")
                    print(f"Index of the last point frame = {data['header']['points']['last_frame']}")
                    print("")
                    print(f"Number of analogs = {data['header']['analogs']['size']}")
                    print(f"Analog frame rate = {data['header']['analogs']['frame_rate']}")
                    print(f"Index of the first analog frame = {data['header']['analogs']['first_frame']}")
                    print(f"Index of the last analog frame = {data['header']['analogs']['last_frame']}")
                    print("")
                    print("")

                    # Print parameters (configuration details)
                    print("# ---- PARAMETERS ---- #")
                    print(f"Number of points = {data['parameters']['POINT']['USED']['value'][0]}")
                    print(f"Name of the points = {data['parameters']['POINT']['LABELS']['value']}")
                    print(f"Point frame rate = {data['parameters']['POINT']['RATE']['value'][0]}")
                    print(f"Number of frames = {data['parameters']['POINT']['FRAMES']['value'][0]}")
                    print("")
                    print(f"Number of analogs = {data['parameters']['ANALOG']['USED']['value'][0]}")
                    print(f"Name of the analogs = {data['parameters']['ANALOG']['LABELS']['value']}")
                    print(f"Analog frame rate = {data['parameters']['ANALOG']['RATE']['value'][0]}")
                    print("")
                    print("")

                    # Print sample of actual data
                    print("# ---- DATA ---- #")
                    print(f" = {data['data']['points'][0:3, :, :]}")
                    print(f" = {data['data']['analogs']}")

                # ============================================================
                # MARKER DATA PROCESSING
                # ============================================================
                if markers:
                    # Extract 3D marker position data
                    # C3D stores markers in 4D array: [X/Y/Z/residual, markers, frames]
                    # We only need first 3 dimensions (X, Y, Z coordinates)
                    mr_data = data['data']['points'][0:3, :, :]  # Shape: (3, num_markers, num_frames)

                    # Reshape from 3D to 2D for DataFrame compatibility
                    # Fortran-order ('F') preserves column-major layout used in motion capture
                    # Final shape: (num_frames, num_markers * 3)
                    mr_data_2d = mr_data.reshape(1, 3 * len(mr_data[0]), len(mr_data[0][0]), order='F')[0].T

                    # Get marker labels from C3D parameters
                    mr_labels = data['parameters']['POINT']['LABELS']['value']

                    # --------------------------------------------------------
                    # Filter out unlabeled markers
                    # --------------------------------------------------------
                    # Unlabeled markers are tracking errors that should be removed
                    # Use while loop in case there are many unlabeled markers
                    while any("Unlabeled" in marker for marker in mr_labels):
                        logger.debug("Starting to remove unlabeled markers. Current dimensions of "
                                     "dataframe: %i by %i", len(mr_data_2d), len(mr_data_2d[0]))

                        # Find all markers with 'Unlabeled' in their name
                        all_unlabeled = list(filter(lambda marker: 'Unlabeled' in marker, mr_labels))
                        logger.debug("We found %i unlabeled markers", len(all_unlabeled))

                        # Remove unlabeled markers from label list
                        for marker in all_unlabeled:
                            mr_labels.remove(marker)

                        logger.debug("After attempting to discard dimensions are: %i by %i", len(mr_data_2d),
                                     len(mr_data_2d[0]))

                    # --------------------------------------------------------
                    # Create multi-level column headers
                    # --------------------------------------------------------
                    # Structure: (MarkerName1, X1), (MarkerName1, Y1), (MarkerName1, Z1), ...
                    axis = []
                    for i in range(1, len(mr_labels) + 1):
                        axis.append(['X' + str(i), 'Y' + str(i), 'Z' + str(i)])

                    # Create tuples of (marker_name, axis) for multi-index columns
                    multiple_columns = [np.array(mr_labels).repeat(3), np.array(axis).flatten()]
                    tuple_columns = list(zip(*multiple_columns))
                    header = pd.MultiIndex.from_tuples(tuple_columns)

                    # Create DataFrame with multi-index columns
                    mr_df = pd.DataFrame(mr_data_2d, columns=header)

                    # --------------------------------------------------------
                    # Add time column based on sampling frequency
                    # --------------------------------------------------------
                    F_s = data['parameters']['POINT']['RATE']['value'][0]  # Sampling frequency (Hz)
                    times = [index / F_s for index in range(0, len(mr_data_2d))]  # Convert frame index to seconds
                    mr_df.insert(0, 'Time', times)

                    # Save marker data to CSV
                    logger.info("Saving markers to csv as: %s", save_mr_path)
                    mr_df.to_csv(save_mr_path, index=False)

                # ============================================================
                # FORCE PLATE DATA PROCESSING
                # ============================================================
                if forceplate:
                    # Extract analog data (force plate sensors, EMG, etc.)
                    # C3D stores analog data in 3D array with redundant first dimension
                    # Transpose to get (num_frames, num_channels) for DataFrame
                    fp_data = data['data']['analogs'][0].T

                    # Get channel labels (e.g., Fx1, Fy1, Fz1 for force components)
                    fp_labels = data['parameters']['ANALOG']['LABELS']['value']

                    # Create DataFrame with labeled columns
                    fp_df = pd.DataFrame(fp_data, columns=fp_labels)

                    # --------------------------------------------------------
                    # Add time column based on analog sampling frequency
                    # --------------------------------------------------------
                    # Note: Analog sampling rate is often higher than marker rate
                    # (e.g., 1000 Hz for force plates vs 100 Hz for markers)
                    F_s = data['parameters']['ANALOG']['RATE']['value'][0]  # Sampling frequency (Hz)
                    times = [index / F_s for index in range(0, len(fp_data))]  # Convert frame index to seconds
                    fp_df.insert(0, 'Time', times)

                    # Save force plate data to CSV
                    logger.info("Saving force plate data to csv as: %s", save_fp_path)
                    fp_df.to_csv(save_fp_path, index=False)


# ============================================================================
# EXAMPLE USAGE (Comment out or modify for your use case)
# ============================================================================
# Example folder paths - update these to your data location
folder = r'G:\My Drive\R&D Test Data\2019\20190925_S&C_Dylan_Joe&Conor_Jumps'
folder = r"G:\My Drive\R&D Test Data\2019\20190925_S&C_Simon_Joe&Conor_Jumps"

# Process all C3D files in the folder
# markers=True exports 3D marker trajectories
# forceplate is True by default to export force plate data
export_all_c3d_to_csv(folder, markers=True)