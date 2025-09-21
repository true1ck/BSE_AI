"""
Configuration management utilities for BSE Announcements platform
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from string import Template

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages application configuration with environment variable substitution"""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize configuration manager"""
        self.config_path = config_path or self._find_config_file()
        self.config_data = {}
        self._load_config()
    
    def _find_config_file(self) -> str:
        """Find configuration file in standard locations"""
        
        # Try different possible locations
        possible_paths = [
            "config/settings.yaml",
            "config/config.yaml", 
            "../config/settings.yaml",
            "../../config/settings.yaml",
            os.path.join(os.getcwd(), "config", "settings.yaml")
        ]
        
        for path in possible_paths:
            if Path(path).exists():
                return str(Path(path).absolute())
        
        raise FileNotFoundError(f"Configuration file not found. Tried: {possible_paths}")
    
    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                config_content = file.read()
                
                # Substitute environment variables
                config_content = self._substitute_env_vars(config_content)
                
                # Parse YAML
                self.config_data = yaml.safe_load(config_content)
                
                logger.info(f"Configuration loaded from {self.config_path}")
                
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def _substitute_env_vars(self, content: str) -> str:
        """Substitute environment variables in configuration content"""
        
        # Use Template for safe substitution
        template = Template(content)
        
        # Get all environment variables
        env_vars = dict(os.environ)
        
        # Add some default values for common variables
        defaults = {
            'DB_PASSWORD': '',
            'BSE_API_KEY': '',
            'LOG_LEVEL': 'INFO'
        }
        
        # Merge defaults with environment variables (env vars take precedence)
        substitution_vars = {**defaults, **env_vars}
        
        try:
            # Perform safe substitution (only substitutes existing variables)
            return template.safe_substitute(substitution_vars)
        except Exception as e:
            logger.warning(f"Error substituting environment variables: {e}")
            return content
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key"""
        
        keys = key.split('.')
        value = self.config_data
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return self.get('database', {})
    
    def get_bse_api_config(self) -> Dict[str, Any]:
        """Get BSE API configuration"""
        return self.get('bse_api', {})
    
    def get_scraping_config(self) -> Dict[str, Any]:
        """Get scraping configuration"""
        return self.get('scraping', {})
    
    def get_storage_config(self) -> Dict[str, Any]:
        """Get storage configuration"""
        return self.get('storage', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return self.get('logging', {})
    
    def get_impact_scoring_config(self) -> Dict[str, Any]:
        """Get impact scoring configuration"""
        return self.get('impact_scoring', {})
    
    def get_processing_config(self) -> Dict[str, Any]:
        """Get processing configuration"""
        return self.get('processing', {})
    
    def validate_config(self) -> Dict[str, list]:
        """Validate configuration and return any issues"""
        
        issues = {
            'errors': [],
            'warnings': []
        }
        
        # Check required sections
        required_sections = ['database', 'bse_api', 'scraping', 'storage', 'logging']
        for section in required_sections:
            if section not in self.config_data:
                issues['errors'].append(f"Missing required configuration section: {section}")
        
        # Validate database config
        db_config = self.get_database_config()
        required_db_fields = ['host', 'port', 'name', 'username']
        for field in required_db_fields:
            if not db_config.get(field):
                issues['errors'].append(f"Missing required database field: {field}")
        
        # Check if password is set (either in config or environment)
        if not db_config.get('password') and not os.getenv('DB_PASSWORD'):
            issues['warnings'].append("No database password set in config or DB_PASSWORD environment variable")
        
        # Validate BSE API config
        bse_config = self.get_bse_api_config()
        if not bse_config.get('base_url'):
            issues['errors'].append("Missing BSE API base_url")
        
        # Validate storage paths
        storage_config = self.get_storage_config()
        pdf_path = storage_config.get('pdf_base_path')
        if pdf_path:
            try:
                Path(pdf_path).mkdir(parents=True, exist_ok=True)
            except Exception as e:
                issues['errors'].append(f"Cannot create PDF storage path {pdf_path}: {e}")
        
        # Validate logging configuration
        logging_config = self.get_logging_config()
        log_file_path = logging_config.get('file_path')
        if log_file_path:
            try:
                log_dir = Path(log_file_path).parent
                log_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                issues['warnings'].append(f"Cannot create log directory for {log_file_path}: {e}")
        
        return issues
    
    def reload(self):
        """Reload configuration from file"""
        logger.info("Reloading configuration...")
        self._load_config()
    
    def to_dict(self) -> Dict[str, Any]:
        """Return full configuration as dictionary"""
        return self.config_data.copy()
    
    def __str__(self) -> str:
        """String representation of configuration"""
        return f"ConfigManager(config_path='{self.config_path}', sections={list(self.config_data.keys())})"


def load_config(config_path: Optional[str] = None) -> ConfigManager:
    """Load configuration with validation"""
    
    config_manager = ConfigManager(config_path)
    
    # Validate configuration
    validation_results = config_manager.validate_config()
    
    # Log validation results
    if validation_results['errors']:
        for error in validation_results['errors']:
            logger.error(f"Configuration error: {error}")
        raise ValueError(f"Configuration validation failed with {len(validation_results['errors'])} errors")
    
    if validation_results['warnings']:
        for warning in validation_results['warnings']:
            logger.warning(f"Configuration warning: {warning}")
    
    logger.info("Configuration loaded and validated successfully")
    return config_manager
