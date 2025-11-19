"""
Configuration Management for OptiFlow

This module handles loading and validating configuration from YAML files.
It provides a singleton ConfigManager class that can be accessed throughout the application.

Usage:
    from config_manager import get_config

    config = get_config()
    markers_enabled = config.get('c3d_export', 'markers')
"""

import yaml
from pathlib import Path
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigManager:
    """
    Singleton configuration manager for OptiFlow.

    Loads configuration from YAML file and provides easy access to settings.
    """

    _instance: Optional['ConfigManager'] = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        """Ensure only one instance exists (singleton pattern)"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize configuration manager"""
        if not self._config:  # Only load once
            self.load_config()

    def load_config(self, config_path: Optional[Path] = None) -> None:
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to configuration file. If None, uses default config.yaml
        """
        if config_path is None:
            # Look for config.yaml in the same directory as this module
            config_path = Path(__file__).parent / 'config.yaml'

        try:
            with open(config_path, 'r') as f:
                self._config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {config_path}")
        except FileNotFoundError:
            logger.warning(f"Config file not found: {config_path}. Using defaults.")
            self._config = self._get_default_config()
        except yaml.YAMLError as e:
            logger.error(f"Error parsing config file: {e}. Using defaults.")
            self._config = self._get_default_config()

    def get(self, *keys: str, default: Any = None) -> Any:
        """
        Get a configuration value using dot notation.

        Args:
            *keys: Hierarchical keys to traverse (e.g., 'c3d_export', 'markers')
            default: Default value if key not found

        Returns:
            Configuration value or default

        Examples:
            >>> config.get('c3d_export', 'markers')
            True
            >>> config.get('logging', 'level')
            'INFO'
        """
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, *keys: str, value: Any) -> None:
        """
        Set a configuration value.

        Args:
            *keys: Hierarchical keys to traverse
            value: Value to set

        Examples:
            >>> config.set('c3d_export', 'markers', False)
        """
        config = self._config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def get_all(self) -> Dict[str, Any]:
        """Get the entire configuration dictionary"""
        return self._config.copy()

    @staticmethod
    def _get_default_config() -> Dict[str, Any]:
        """Return default configuration if config file is not available"""
        return {
            'data_paths': {
                'input_folder': None,
                'output_folder': None,
            },
            'c3d_export': {
                'markers': True,
                'forceplate': True,
                'filter_unlabeled': True,
                'print_info': False,
            },
            'tak_export': {
                'coordinate_systems': ['local', 'global'],
                'rotation_formats': ['quat', 'XYZ', 'ZXY', 'ZYX'],
                'units': 'millimeters',
                'export_options': {
                    'markers': True,
                    'rigid_bodies': True,
                    'rigid_body_markers': True,
                    'quality_stats': False,
                    'unlabeled_markers': False,
                },
            },
            'logging': {
                'level': 'INFO',
                'console_output': True,
                'file_output': True,
                'max_bytes': 10485760,
                'backup_count': 5,
            },
            'performance': {
                'show_progress': True,
                'parallel_processing': False,
                'num_workers': 4,
            },
            'quality_checks': {
                'enabled': False,
                'warn_on_gaps': True,
                'warn_on_unusual_forces': True,
            },
        }


# Singleton instance accessor
_config_instance: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """
    Get the singleton configuration manager instance.

    Returns:
        ConfigManager instance

    Example:
        >>> from config_manager import get_config
        >>> config = get_config()
        >>> markers = config.get('c3d_export', 'markers')
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager()
    return _config_instance


def reload_config(config_path: Optional[Path] = None) -> None:
    """
    Reload configuration from file.

    Args:
        config_path: Path to configuration file
    """
    config = get_config()
    config.load_config(config_path)
