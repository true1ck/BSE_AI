"""
BSE Announcements Extractor & Insights Platform

A comprehensive platform for extracting, storing, and analyzing BSE company announcements.
"""

__version__ = "1.0.0"
__author__ = "BSE Platform Team"

# Import main components for easy access
from .main import BSEExtractorOrchestrator
from .scrapers.bse_scraper import BSEScraper
from .database.connection import DatabaseManager, DatabaseService
from .storage.pdf_manager import PDFDownloadManager
from .utils.config_manager import ConfigManager, load_config
from .utils.logger import setup_logging, get_logger

__all__ = [
    "BSEExtractorOrchestrator",
    "BSEScraper", 
    "DatabaseManager",
    "DatabaseService",
    "PDFDownloadManager",
    "ConfigManager",
    "load_config",
    "setup_logging",
    "get_logger"
]
