"""
OptiTrack Motive TAK File Exporter

This module processes .tak (OptiTrack Motive take files) and exports them to C3D and CSV formats.
TAK files are proprietary OptiTrack Motive capture files that store raw motion capture data.

IMPORTANT REQUIREMENTS:
- Must be run using IronPython 2.7 (NOT standard Python 3)
- Requires OptiTrack Motive software installation
- utils.py must be in the same folder or in Python path
- NMotive.dll assembly must be accessible

Features:
- Batch export of .tak files to C3D format
- Export to CSV with multiple rotation conventions:
  * Quaternions (for orientation)
  * Euler angles: XYZ, ZXY, ZYX rotations
- Support for both local and global coordinate systems
- Configurable export options (units, markers, rigid bodies, etc.)

File Structure:
This script expects a folder structure with:
  - MOCAP_reconstructed/ (input folder containing .tak files)
  - MOCAP_to_csv/ (output folder, created automatically)

Based on OptiTrack example scripts from:
C:\Program Files\OptiTrack\Motive\MotiveBatchProcessor\ExampleScripts\ExporterScripts

Author: Simon @LEOMO
Python Version: IronPython 2.7 only
"""

import sys
import clr
import logging

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
# Create and configure logger to write detailed processing information
logging.basicConfig(filename="tak_export_log.log",
                    format='%(asctime)s | %(levelname)s:	%(message)s',
                    filemode='w')  # Overwrite log file on each run
logger = logging.getLogger(".Tak exporter")

# Set to DEBUG for detailed troubleshooting information
logger.setLevel(logging.DEBUG)

# ============================================================================
# IRONPYTHON AND NMOTIVE SETUP
# ============================================================================
# IronPython 2.7 is required for .NET integration with Motive's NMotive library
# Add Motive's platform directory to system path
sys.path.append(r'C:\Program Files\OptiTrack\Motive\MotiveBatchProcessor\platforms')

import os

# Add reference to the NMotive .NET assembly (OptiTrack's motion capture library)
clr.AddReference("NMotive")

# Import .NET system libraries and NMotive classes
from System import *
from NMotive import *

# Import custom utility functions for batch processing
from utils import processAndExportTakes, takesInDirectory, changeFileExtension


# ============================================================================
# EXPORT FUNCTIONS
# ============================================================================


def ProcessTake_tocsv(take, output_file, rotation_type, quaternionformat=True, local=True):
    """
    Export a single TAK file to CSV format with specified rotation convention.

    This function configures and executes the NMotive CSV exporter to convert
    motion capture data from TAK format to human-readable CSV files.

    Args:
        take (Take): NMotive Take object containing motion capture data
        output_file (str): Full path where the CSV file will be saved
        rotation_type (Rotation): Rotation convention to use (Quaternion, XYZ, ZXY, ZYX)
        quaternionformat (bool): If True, use quaternions; if False, use Euler angles. Default: True
        local (bool): If True, use local coordinates; if False, use world/global coordinates. Default: True

    Returns:
        ExportResult: NMotive export result object indicating success/failure

    Notes:
        Rotation Type:
        - Quaternions: 4-value orientation representation (w, x, y, z), no gimbal lock
        - Euler Angles: 3-value representation using right-handed coordinate system
          * XYZ: Pitch (X-axis), Yaw (Y-axis), Roll (Z-axis)
          * Other orders (ZXY, ZYX) change the rotation sequence

        CSV Export includes:
        - 3D marker positions (labeled and unlabeled)
        - Rigid body positions and orientations
        - Rigid body marker positions
        - Optional: Bone data, quality statistics
    """
    # Configure the CSV exporter with desired settings
    exporter = CSVExporter()

    # Set rotation convention (Quaternion or Euler angles)
    exporter.RotationType = rotation_type

    # Set output units to millimeters (common in biomechanics)
    exporter.Units = LengthUnits.Units_Millimeters

    # Set coordinate system: local (body-relative) or global (world space)
    if local:
        exporter.UseWorldSapceCoordinates = False  # Local/body coordinates
    else:
        exporter.UseWorldSapceCoordinates = True   # World/global coordinates

    # Configure what data to include in the CSV export
    # Commented options can be enabled as needed:
    # exporter.WriteUnlabeledMarkers = False    # Exclude tracking errors
    # exporter.WriteBoneMarkers = True          # Include skeleton bone markers
    # exporter.WriteBones = True                # Include bone segment data

    exporter.WriteHeader = True                 # Include CSV header with metadata
    exporter.WriteMarkers = True                # Export 3D marker positions
    exporter.WriteQualityStats = False          # Exclude quality metrics (tracking errors, etc.)
    exporter.WriteRigidBodies = True            # Export rigid body 6DOF data (position + orientation)
    exporter.WriteRigidBodyMarkers = True       # Export markers attached to rigid bodies

    # Additional exporter options (currently commented out):
    # -== Frame range and timing options ==-
    # exporter.StartFrame = 0                   # First frame to export
    # exporter.EndFrame = 1000                  # Last frame to export
    # exporter.FrameRate = 120                  # Output frame rate (Hz)
    # exporter.Scale = 1                        # Scaling factor for coordinates

    # Execute the export operation
    # The third parameter (True) indicates to overwrite existing files
    return exporter.Export(take, output_file, True)


# ----------------------------------------------------------------------------------------------------------------------


def ProcessTake_toc3d(take, output_file, progress):
    """
    Export a single TAK file to C3D format.

    C3D (Coordinate 3D) is a binary file format widely used for storing motion
    capture data. It's supported by most biomechanics analysis software.

    Args:
        take (Take): NMotive Take object containing motion capture data
        output_file (str): Full path where the C3D file will be saved
        progress (ProgressIndicator): Progress indicator object (currently unused)

    Returns:
        ExportResult: NMotive export result object indicating success/failure

    Notes:
        Coordinate System Conversion:
        - Motive uses Y-up coordinate system
        - C3D commonly uses Z-up (biomechanics standard)
        - This configuration remaps axes: X -> -X, Y -> Z, Z -> Y
    """
    # Configure the C3D exporter with desired settings
    exporter = C3DExporter()

    # === Naming and labeling options ===
    exporter.ColonNameSeparator = False         # Use underscore instead of colon in marker names
    exporter.RenameUnlabeledMarkers = False     # Keep unlabeled markers as-is

    # === Units and coordinate system ===
    exporter.Units = LengthUnits.Units_Centimeters  # Biomechanics standard unit

    # === Timing options ===
    exporter.UseTimeCode = True                 # Include timecode metadata
    exporter.UseZeroBasedFrameIndex = True      # Start frame numbering at 0

    # === Data inclusion options ===
    exporter.WriteFingerTipMarkers = False      # Exclude finger tracking (if present)
    exporter.WriteUnlabeledMarkers = False      # Exclude tracking errors/noise

    # === Axis remapping (Motive Y-up -> Biomechanics Z-up) ===
    exporter.XAxis = Axis.Axis_NegativeX        # Flip X-axis direction
    exporter.YAxis = Axis.Axis_PositiveZ        # Motive Y becomes C3D Z (up)
    exporter.ZAxis = Axis.Axis_PositiveY        # Motive Z becomes C3D Y (forward)

    # Execute the export operation
    # The third parameter (True) indicates to overwrite existing files
    return exporter.Export(take, output_file, True)


# ============================================================================
# BATCH PROCESSING FUNCTIONS
# ============================================================================


def process_tak(folder):
    """
    Basic batch processing of TAK files to both C3D and CSV formats.

    This is a simple wrapper function that processes all .tak files in a folder
    using default export settings for both C3D and CSV formats.

    Args:
        folder (str): Directory path containing .tak files to process

    Notes:
        - This function uses default exporter settings
        - For more control, use process_taks_for_csv() instead
        - No processors are applied (empty processor list [])
    """
    # Validate directory exists
    try:
        os.path.isdir(folder)
    except NotADirectoryError:
        logger.error("No directory found at: %s", folder)

    logger.info('entering the directory: %s', folder)

    # Create exporters with default settings
    exporterC3D = C3DExporter()
    exporterCSV = CSVExporter()

    # Process all takes in the folder with both exporters
    # Empty list [] means no additional processing steps
    processAndExportTakes(folder, [], exporterC3D)
    processAndExportTakes(folder, [], exporterCSV)


def process_taks_for_csv(folder):
    """
    Advanced batch processing of TAK files with multiple CSV export variants.

    This function creates comprehensive CSV exports with all combinations of:
    - Coordinate systems: Local and Global
    - Rotation formats: Quaternions, Euler XYZ, Euler ZXY, Euler ZYX

    This results in 8 CSV files per TAK file (2 coordinate systems × 4 rotation formats).

    Args:
        folder (str): Root project folder containing 'MOCAP_reconstructed' subfolder

    Expected Folder Structure:
        folder/
        ├── MOCAP_reconstructed/     (Input: .tak files here)
        │   └── capture01.tak
        └── MOCAP_to_csv/            (Output: Created automatically)
            ├── loc_quat_capture01.csv
            ├── loc_XYZ_capture01.csv
            ├── loc_ZXY_capture01.csv
            ├── loc_ZYX_capture01.csv
            ├── glob_quat_capture01.csv
            ├── glob_XYZ_capture01.csv
            ├── glob_ZXY_capture01.csv
            └── glob_ZYX_capture01.csv

    File Naming Convention:
        - loc_quat_*: Local coordinates, Quaternion rotation
        - loc_XYZ_*: Local coordinates, Euler XYZ rotation
        - glob_quat_*: Global coordinates, Quaternion rotation
        - etc.
    """
    # Define input folder containing reconstructed TAK files
    mocap_folder = os.path.join(folder, 'MOCAP_reconstructed')

    # Process each TAK file in the MOCAP_reconstructed folder
    for take in takesInDirectory(mocap_folder):
        # Extract filename components
        directory, file = os.path.split(take.FileName)
        filename, extension = os.path.splitext(file)

        # Create output directory for CSV exports
        output_folder = os.path.join(folder, 'MOCAP_to_csv')
        if not os.path.isdir(output_folder):
            os.mkdir(output_folder)

        # Loop through coordinate systems: local and global
        for system in ['loc', 'glob']:
            # Determine coordinate system type
            if 'glob' in system:
                local = False  # Global/world coordinates
            else:
                local = True   # Local/body coordinates

            # Loop through rotation formats: quaternion and Euler angles
            for coordinates in ['quat', 'XYZ', 'ZXY', 'ZYX']:
                # Construct output filename: {system}_{coordinates}_{filename}.csv
                output_file = os.path.join(output_folder, system + '_' + coordinates + '_' + filename + '.csv')

                # Determine rotation type based on coordinate format
                if 'quat' in coordinates:
                    quaternionformat = True
                    rotation_type = Rotation.QuaternionFormat
                else:
                    quaternionformat = False
                    # Select Euler angle order
                    if 'XYZ' in coordinates:
                        rotation_type = Rotation.XYZ
                    if 'ZXY' in coordinates:
                        rotation_type = Rotation.ZXY
                    if 'ZYX' in coordinates:
                        rotation_type = Rotation.ZYX

                # Execute the CSV export with configured settings
                ProcessTake_tocsv(take, output_file, rotation_type, quaternionformat, local)

    return


# ============================================================================
# LEGACY CODE (Commented out - replaced by loop above)
# ============================================================================
# The following shows individual export calls that are now handled by the loop:
#
# output_file = os.path.join(output_folder, 'loc_quat_' + filename + '.csv')
# ProcessTake_tocsv(take, output_file)
#
# output_file = os.path.join(output_folder, 'loc_XYZ_' + filename + '.csv')
# ProcessTake_tocsv(take, output_file, quaternionformat=False)
#
# output_file = os.path.join(output_folder, 'glob_quat_' + filename + '.csv')
# ProcessTake_tocsv(take, output_file, local=False)
#
# output_file = os.path.join(output_folder, 'glob_XYZ_' + filename + '.csv')
# ProcessTake_tocsv(take, output_file, quaternionformat=False, local=False)


# ============================================================================
# EXAMPLE USAGE
# ============================================================================
# Update the folder path to your data location before running
folder = 'G:/My Drive/R&D Test Data/2019/20190808_S&C_ConorSimon_SquatsRR'

# Process all TAK files in the MOCAP_reconstructed subfolder
# Creates 8 CSV variants per file (2 coordinate systems × 4 rotation formats)
process_taks_for_csv(folder)

# for dirpath, dirname, filenames in os.walk(folder):
# 	# Go through filenames in current folder
#
# 	for file in filenames:
# 		# only take the .tak files
# 		filename, extension = os.path.splitext(file)
# 		if extension == 'tak':
# 			print('Processing', file)
# 			c3d_path = os.path.join(dirpath, 'C3Ds')
# 			if not os.path.exists(c3d_path):
# 				logger.info("created directory: %s", c3d_path)
# 				os.mkdir(c3d_path)
# 			csv_path = os.path.join(dirpath, 'CSVs')
# 			if not os.path.exists(csv_path):
# 				logger.info("created directory: %s", csv_path)
# 				os.mkdir(csv_path)
#
# 			output_file_c3d = os.path.join(c3d_path, filename + '.c3d')
# 			output_file_csv = os.path.join(csv_path, filename + '.csv')
# 			progress = ProgressIndicator()
# 			progress.SetMessage("Accessing file")
# 			progress.SetProgress(float(0.0))
# 			logger.debug("Loading take %s", file)
# 			take = Take(os.path.join(dirpath, file))
# 			logger.info("Begin exporting the take to C3D")
# 			exported_c3d = ProcessTake_toc3d(take, output_file_c3d, progress)
# 			logger.info("Begin exporting the take to CSV")
# 			ProcessTake_tocsv(take, output_file_csv, progress)
