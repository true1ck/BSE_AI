#!/usr/bin/env python3
"""
Simple runner script for BSE Announcements Extractor
"""

import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import and run the main application
from bse_extractor.main import main

if __name__ == "__main__":
    main()
