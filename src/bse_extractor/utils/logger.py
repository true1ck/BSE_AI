"""
Logging configuration and setup for BSE Announcements platform
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def setup_logging(config: Dict[str, Any]) -> logging.Logger:
    """
    Setup logging configuration for the application
    
    Args:
        config: Logging configuration dictionary
        
    Returns:
        Configured logger instance
    """
    
    # Extract configuration
    log_level = config.get('level', 'INFO').upper()
    log_format = config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    log_file_path = config.get('file_path', 'logs/bse_extractor.log')
    max_file_size_mb = config.get('max_file_size_mb', 10)
    backup_count = config.get('backup_count', 5)
    console_output = config.get('console_output', True)
    
    # Create logs directory if it doesn't exist
    log_file = Path(log_file_path)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(log_format)
    
    # Add file handler with rotation
    if log_file_path:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file_path,
            maxBytes=max_file_size_mb * 1024 * 1024,  # Convert MB to bytes
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, log_level, logging.INFO))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Add console handler if requested
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level, logging.INFO))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # Create application logger
    app_logger = logging.getLogger('bse_extractor')
    
    # Log initialization
    app_logger.info("Logging system initialized")
    app_logger.info(f"Log level: {log_level}")
    app_logger.info(f"Log file: {log_file_path}")
    app_logger.info(f"Console output: {console_output}")
    
    return app_logger


def get_logger(name: str) -> logging.Logger:
    """Get logger for specific module"""
    return logging.getLogger(f'bse_extractor.{name}')


class LoggerMixin:
    """Mixin class to add logging capability to any class"""
    
    @property
    def logger(self):
        """Get logger for this class"""
        class_name = self.__class__.__name__
        module_name = self.__class__.__module__.replace('src.bse_extractor.', '')
        return logging.getLogger(f'bse_extractor.{module_name}.{class_name}')


def log_function_call(func):
    """Decorator to log function calls"""
    
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(f'bse_extractor.{func.__module__}.{func.__name__}')
        
        # Log function entry
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} failed with error: {e}")
            raise
    
    return wrapper


def log_execution_time(func):
    """Decorator to log function execution time"""
    import time
    
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(f'bse_extractor.{func.__module__}.{func.__name__}')
        
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"{func.__name__} executed in {execution_time:.2f} seconds")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"{func.__name__} failed after {execution_time:.2f} seconds: {e}")
            raise
    
    return wrapper


class ContextLogger:
    """Context manager for logging with additional context"""
    
    def __init__(self, logger: logging.Logger, context: str, level: int = logging.INFO):
        self.logger = logger
        self.context = context
        self.level = level
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.log(self.level, f"Starting {self.context}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        execution_time = time.time() - self.start_time if self.start_time else 0
        
        if exc_type is None:
            self.logger.log(self.level, f"Completed {self.context} in {execution_time:.2f}s")
        else:
            self.logger.error(f"Failed {self.context} after {execution_time:.2f}s: {exc_val}")
        
        return False  # Don't suppress exceptions


# Performance monitoring
class PerformanceMonitor:
    """Monitor and log performance metrics"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger('bse_extractor.performance')
        self.metrics = {}
    
    def start_timer(self, operation: str):
        """Start timing an operation"""
        import time
        self.metrics[operation] = {'start_time': time.time()}
    
    def end_timer(self, operation: str, additional_info: Optional[str] = None):
        """End timing an operation and log the result"""
        import time
        
        if operation not in self.metrics:
            self.logger.warning(f"Timer for operation '{operation}' was not started")
            return
        
        end_time = time.time()
        duration = end_time - self.metrics[operation]['start_time']
        
        log_msg = f"Performance: {operation} took {duration:.2f}s"
        if additional_info:
            log_msg += f" - {additional_info}"
        
        self.logger.info(log_msg)
        
        # Store the duration for future analysis
        self.metrics[operation]['duration'] = duration
        self.metrics[operation]['end_time'] = end_time
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all collected metrics"""
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Reset all metrics"""
        self.metrics.clear()


# Error tracking
class ErrorTracker:
    """Track and categorize errors"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger('bse_extractor.errors')
        self.errors = []
    
    def log_error(self, error: Exception, context: str = "", category: str = "general"):
        """Log and track an error"""
        error_info = {
            'timestamp': time.time(),
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context,
            'category': category
        }
        
        self.errors.append(error_info)
        
        # Log the error
        log_msg = f"Error [{category}]: {error_info['error_type']}: {error_info['error_message']}"
        if context:
            log_msg += f" (Context: {context})"
        
        self.logger.error(log_msg, exc_info=True)
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all errors"""
        if not self.errors:
            return {'total_errors': 0}
        
        summary = {
            'total_errors': len(self.errors),
            'error_types': {},
            'error_categories': {},
            'recent_errors': self.errors[-5:]  # Last 5 errors
        }
        
        for error in self.errors:
            error_type = error['error_type']
            category = error['category']
            
            summary['error_types'][error_type] = summary['error_types'].get(error_type, 0) + 1
            summary['error_categories'][category] = summary['error_categories'].get(category, 0) + 1
        
        return summary
    
    def clear_errors(self):
        """Clear all tracked errors"""
        self.errors.clear()


# Import time for decorators
import time
