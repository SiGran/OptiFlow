"""
Unit tests for exportc3d module.

Run tests with: pytest tests/
"""

import pytest
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from exportc3d import (
    C3DExportError,
    collect_c3d_files,
    create_metadata,
    validate_c3d_data,
)
from config_manager import get_config


class TestConfigManager:
    """Tests for configuration management"""

    def test_config_loads(self):
        """Test that config loads successfully"""
        config = get_config()
        assert config is not None

    def test_config_get_value(self):
        """Test getting configuration values"""
        config = get_config()
        # Check default values
        markers = config.get('c3d_export', 'markers', default=True)
        assert isinstance(markers, bool)

    def test_config_set_value(self):
        """Test setting configuration values"""
        config = get_config()
        config.set('test', 'value', value=123)
        assert config.get('test', 'value') == 123


class TestFileCollection:
    """Tests for file collection functions"""

    def test_collect_c3d_files_invalid_folder(self, tmp_path):
        """Test collecting files from non-existent folder"""
        fake_path = tmp_path / "nonexistent"
        files = collect_c3d_files(fake_path)
        # Should return empty list for non-existent folder
        assert files == []

    def test_collect_c3d_files_empty_folder(self, tmp_path):
        """Test collecting files from empty folder"""
        files = collect_c3d_files(tmp_path)
        assert files == []

    def test_collect_c3d_files_with_c3d(self, tmp_path):
        """Test collecting C3D files"""
        # Create fake C3D files
        (tmp_path / "test1.c3d").touch()
        (tmp_path / "test2.c3d").touch()
        (tmp_path / "calibration.c3d").touch()  # Should be skipped

        files = collect_c3d_files(tmp_path)

        # Should find 2 files (calibration is skipped)
        assert len(files) == 2
        assert all(f.suffix == '.c3d' for f in files)
        assert all('calibration' not in f.name.lower() for f in files)


class TestMetadata:
    """Tests for metadata functions"""

    def test_create_metadata_structure(self):
        """Test metadata structure"""
        # Create mock C3D data
        mock_data = {
            'parameters': {
                'POINT': {
                    'RATE': {'value': [100.0]},
                    'FRAMES': {'value': [1000]},
                    'USED': {'value': [39]},
                },
                'ANALOG': {
                    'USED': {'value': [8]},
                }
            }
        }

        metadata = create_metadata(
            Path("/fake/path/test.c3d"),
            {'markers': True, 'forceplate': True},
            mock_data
        )

        # Check metadata structure
        assert 'source_file' in metadata
        assert 'export_date' in metadata
        assert 'optiflow_version' in metadata
        assert 'export_settings' in metadata
        assert 'capture_info' in metadata

        # Check capture info
        assert metadata['capture_info']['frame_rate_hz'] == 100.0
        assert metadata['capture_info']['num_frames'] == 1000
        assert metadata['capture_info']['duration_seconds'] == 10.0
        assert metadata['capture_info']['num_markers'] == 39


class TestDataValidation:
    """Tests for data validation functions"""

    def test_validate_c3d_data_no_issues(self):
        """Test validation with good data"""
        import numpy as np

        mock_data = {
            'data': {
                'points': np.random.rand(4, 10, 100),  # 10 markers, 100 frames
                'analogs': np.random.rand(1, 8, 1000) * 100  # Normal force values
            }
        }

        issues = validate_c3d_data(mock_data, "test.c3d")
        assert isinstance(issues, list)

    def test_validate_c3d_data_with_nans(self):
        """Test validation with excessive NaN values"""
        import numpy as np

        # Create data with >10% NaN
        marker_data = np.random.rand(4, 10, 100)
        marker_data[:, :, :20] = np.nan  # 20% missing

        mock_data = {
            'data': {
                'points': marker_data,
                'analogs': np.random.rand(1, 8, 1000)
            }
        }

        issues = validate_c3d_data(mock_data, "test.c3d")
        assert len(issues) > 0
        assert "missing marker data" in issues[0].lower()

    def test_validate_c3d_data_large_forces(self):
        """Test validation with unusually large force values"""
        import numpy as np

        mock_data = {
            'data': {
                'points': np.random.rand(4, 10, 100),
                'analogs': np.random.rand(1, 8, 1000) * 20000  # Very large values
            }
        }

        issues = validate_c3d_data(mock_data, "test.c3d")
        assert len(issues) > 0
        assert "force values" in issues[0].lower()


# Run tests
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
