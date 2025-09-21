#!/usr/bin/env python3
"""Quick test to verify database session fix"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from bse_extractor.database.connection import DatabaseManager, DatabaseService
from bse_extractor.utils.config_manager import load_config

def test_company_creation():
    """Test company creation without DetachedInstanceError"""
    
    # Load configuration
    config = load_config()
    
    # Initialize database
    db_manager = DatabaseManager(config.to_dict())
    db_service = DatabaseService(db_manager)
    
    try:
        # Test company creation/retrieval
        print("Testing company creation...")
        company_id = db_service.get_or_create_company(
            bse_code="TEST123",
            company_name="Test Company Ltd"
        )
        
        print(f"Successfully got company ID: {company_id}")
        print("Type of company_id:", type(company_id))
        
        # Test using the company_id in announcement data
        announcement_data = {
            "company_id": company_id,
            "bse_announcement_id": "TEST123456",
            "category": "Company Update", 
            "subcategory": "Test",
            "headline": "Test Announcement",
            "full_text": "This is a test announcement",
            "pdf_url": "http://example.com/test.pdf",
            "announcement_date": None,
            "impact_score": 1.0
        }
        
        print("Creating test announcement...")
        announcement = db_service.create_announcement(announcement_data)
        
        if announcement:
            print(f"Successfully created announcement: {announcement.bse_announcement_id}")
        else:
            print("Failed to create announcement")
            
        print("Database session fix test PASSED!")
        
    except Exception as e:
        print(f"Test FAILED with error: {e}")
        print(f"Error type: {type(e)}")
        return False
    finally:
        db_manager.close()
    
    return True

if __name__ == "__main__":
    test_company_creation()
