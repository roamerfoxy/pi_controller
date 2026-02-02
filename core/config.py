import yaml
import os
from typing import Dict, Any

class ConfigManager:
    """
    Centralized configuration management.
    Loads from config.yaml and provides access to settings.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigManager, cls).__new__(cls)
            cls._instance._config = {}
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    self._config = yaml.safe_load(f) or {}
            except Exception as e:
                print(f"ERROR: Failed to load config.yaml: {e}")
                self._config = {}
        else:
            self._config = {}

    def get(self, key_path: str, default=None):
        """
        Get a configuration value using a dot-separated path (e.g., 'hardware.display.port').
        """
        keys = key_path.split('.')
        value = self._config
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

# Global instance
config = ConfigManager()
