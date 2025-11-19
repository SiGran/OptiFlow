"""
OptiTrack Motive Batch Processing Utilities

This module provides utility functions for batch processing OptiTrack Motive .tak files.
It contains helper functions for file management, take loading, and batch export operations.

IMPORTANT REQUIREMENTS:
- Must be run using IronPython 2.7 (NOT standard Python 3)
- Requires OptiTrack Motive software installation with NMotive.dll

Original Source:
C:/Program Files/OptiTrack/Motive/Samples/NMotive/IronPython/utils.py

Modifications:
Minor changes by Simon @LEOMO (2019-07-30)

Functions:
- changeFileExtension: Modify filename extensions with optional additions
- takesInDirectory: Generator for loading all .tak files from a directory
- processAndExportTakes: Batch process and export takes with error handling
"""

import clr
import sys
import os
import logging

# Add a reference to the NMotive .NET assembly
clr.AddReference("NMotive")

# Import all NMotive classes (OptiTrack's motion capture API)
from NMotive import *


# ============================================================================
# FILE MANAGEMENT UTILITIES
# ============================================================================


def changeFileExtension(fileName, addition, newExtension):
    """
    Change the file extension and optionally add a suffix to the filename.

    This utility function is useful for creating output filenames during batch
    export operations (e.g., converting "capture.tak" to "capture_processed.c3d").

    Args:
        fileName (str): The original file path or filename
        addition (str): String to append before the extension (e.g., "_processed", "")
        newExtension (str): The new file extension (with or without leading dot)

    Returns:
        str: New filename with modified extension and optional addition

    Examples:
        >>> changeFileExtension("foo.txt", "", "py")
        "foo.py"

        >>> changeFileExtension("capture.tak", "_export", ".c3d")
        "capture_export.c3d"

        >>> changeFileExtension("/path/to/file.tak", "", "csv")
        "file.csv"
    """
    # Add dot to extension if not present
    dotString = '' if '.' in newExtension else '.'

    # Extract filename without path or extension
    nameWithoutExtenion = os.path.splitext(os.path.basename(fileName))[0]

    # Construct new filename: basename + addition + . + extension
    return '{0}{1}{2}{3}'.format(nameWithoutExtenion, addition, dotString, newExtension)


# ============================================================================
# TAK FILE LOADING UTILITIES
# ============================================================================


def takesInDirectory(dir):
    """
    Generator function that yields NMotive Take objects for all .tak files in a directory.

    This function is a Python generator that lazily loads .tak files one at a time,
    which is memory-efficient for processing large batches of motion capture data.

    Args:
        dir (str): Directory path containing Motive .tak files

    Yields:
        Take: NMotive Take object containing motion capture data from each .tak file

    Notes:
        - Only files with .tak extension are processed
        - Corrupted or invalid .tak files are logged as errors and skipped
        - Uses lazy loading (generator) to conserve memory with large file sets

    Example:
        >>> for take in takesInDirectory('/path/to/mocap/data'):
        ...     print(take.Name)
        ...     # Process each take
    """
    logger = logging.getLogger(__name__)

    # Get list of all .tak files in the directory
    files = [tf for tf in os.listdir(dir) if tf.endswith('.tak')]

    # Process each .tak file
    for f in files:
        takeFilePath = os.path.join(dir, f)
        logger.info('Loading take file %s', takeFilePath)

        t = None
        try:
            # Load the take using NMotive API
            t = Take(takeFilePath)
        except NMotiveException as e:
            # Log error and skip corrupted/invalid files
            logger.error('Exception loading take %s: %s', takeFilePath, str(e))
            continue

        # Yield the successfully loaded take
        yield t


# ============================================================================
# BATCH PROCESSING UTILITIES
# ============================================================================


def processAndExportTakes(dir, processors, exporter):
    """
    Batch process and export all TAK files in a directory with error handling.

    This function applies a series of processing steps to each take file and then
    exports the result. Failed processing or export operations are logged but don't
    stop the batch operation.

    Processing Pipeline:
    1. Load each .tak file from directory
    2. Apply processors in sequence (e.g., gap filling, smoothing filters)
    3. Export successfully processed takes to specified format
    4. Log all operations and errors

    Args:
        dir (str): Directory path containing .tak files to process
        processors (list[TakeProcessor]): List of NMotive TakeProcessor objects to apply
                                          sequentially. Use empty list [] for no processing.
        exporter (Exporter): NMotive Exporter object (C3DExporter, CSVExporter, etc.)
                             that defines the output format

    Returns:
        None

    Notes:
        - Takes that fail processing are NOT exported
        - Export failures are logged but don't halt batch operation
        - Exported files use same name as source but with new extension
        - Existing files are overwritten

    Example:
        >>> # Export all .tak files to C3D without processing
        >>> exporter = C3DExporter()
        >>> processAndExportTakes('/path/to/data', [], exporter)

        >>> # Apply gap filling before exporting to CSV
        >>> gap_filler = GapFillProcessor()
        >>> csv_exporter = CSVExporter()
        >>> processAndExportTakes('/path/to/data', [gap_filler], csv_exporter)
    """
    logger = logging.getLogger(__name__)

    # Process each take file in the directory
    for t in takesInDirectory(dir):
        # Apply each processor in sequence
        for p in processors:
            logger.info('Executing process %s on take %s', p.Name, t.Name)
            processResult = p.Process(t)

            # If processing fails, log error and skip to next take
            if not processResult.Success:
                logger.error('Process {0} failed for take {1}: {2}.'.format(p.Name, t.Name, processResult.Message))
                continue

        # Generate output filename by changing extension
        exportedFileName = changeFileExtension(t.FileName, exporter.Extension)
        exportedFilePath = os.path.join(dir, exportedFileName)

        # Attempt to export the processed take
        logger.info('Begin exporting take %s to %s format, file %s', t.Name, exporter.Extension, exportedFilePath)
        exportResult = exporter.Export(t, exportedFilePath, True)  # True = overwrite existing

        # Log export result
        if (not exportResult.Success):
            logger.error('Error exporting take %s to %s format: %s', t.Name, exporter.Extension, exportResult.Message)
        else:
            logger.info('Take %s successfully exported to %s format, file %s', t.Name, exporter.Extension,
                        exportedFilePath)
    return
