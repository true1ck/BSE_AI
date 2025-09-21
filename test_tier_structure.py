#!/usr/bin/env python3
"""
Test script for the new tier-based folder structure
"""

import os
import sys
import yaml
from pathlib import Path

# Add src to path
sys.path.append('src')

from bse_extractor.storage.enhanced_pdf_manager import EnhancedPDFDownloadManager
from bse_extractor.database.models import AnnouncementData
from bse_extractor.utils.category_manager import CategoryManager

def test_folder_structure():
    """Test the new tier-based folder structure"""
    
    # Load configuration
    with open('config/settings.yaml', 'r') as file:
        config = yaml.safe_load(file)
    
    # Create managers
    category_manager = CategoryManager(config)
    pdf_manager = EnhancedPDFDownloadManager(config, category_manager)
    
    # Test cases for different subcategories
    test_cases = [
        # Gold Tier - Contracts & Orders
        {
            'subcategory': 'Award of Order / Receipt of Order',
            'company': 'NTPC Ltd',
            'expected_path': '🏆_GOLD_TIER/Contracts_and_Orders/Award_of_Order___Receipt_of_Order/NTPC_Ltd'
        },
        {
            'subcategory': 'Joint Venture', 
            'company': 'Kotak Mahindra Bank Limited',
            'expected_path': '🏆_GOLD_TIER/Contracts_and_Orders/Joint_Venture/Kotak_Mahindra_Bank_Limited'
        },
        
        # Gold Tier - M&A
        {
            'subcategory': 'Acquisition',
            'company': 'Bata India Limited', 
            'expected_path': '🏆_GOLD_TIER/Mergers_Acquisitions_Restructuring/Acquisition/Bata_India_Limited'
        },
        
        # Gold Tier - Updates
        {
            'subcategory': 'Press Release / Media Release',
            'company': 'Zomato Limited',
            'expected_path': '🏆_GOLD_TIER/Updates_and_Announcements/Press_Release___Media_Release/Zomato_Limited'
        },
        
        # Silver Tier - Fundraising
        {
            'subcategory': 'Raising of Funds',
            'company': 'Fino Payments Bank Limited',
            'expected_path': '🥈_SILVER_TIER/Fundraising_Activities/Raising_of_Funds/Fino_Payments_Bank_Limited'
        },
        
        # Silver Tier - Strategic
        {
            'subcategory': 'Analyst / Investor Meet',
            'company': 'Nazara Technologies Limited',
            'expected_path': '🥈_SILVER_TIER/Strategic_Direction_Planning/Analyst___Investor_Meet/Nazara_Technologies_Limited'
        },
        
        # Silver Tier - Credit
        {
            'subcategory': 'Credit Rating',
            'company': 'Eco Hotels and Resorts Limited',
            'expected_path': '🥈_SILVER_TIER/Credit_Financial_Health/Credit_Rating/Eco_Hotels_and_Resorts_Limited'
        }
    ]
    
    print("🧪 TESTING NEW TIER-BASED FOLDER STRUCTURE")
    print("=" * 60)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {test_case['subcategory']}")
        print(f"   Company: {test_case['company']}")
        
        # Create mock announcement
        announcement = AnnouncementData()
        announcement.SUB_CATEGORY = test_case['subcategory']
        announcement.COMPANY_NAME = test_case['company']
        announcement.EX_DATE = "01/15/2025 10:30:00 AM"
        announcement.NEWSID = f"test_{i:03d}"
        
        # Generate path
        storage_path = pdf_manager.get_organized_storage_path(announcement)
        relative_path = str(storage_path).replace(str(pdf_manager.base_path) + os.sep, "")
        
        print(f"   Generated: {relative_path}")
        print(f"   Expected:  {test_case['expected_path']}")
        
        # Test filename generation
        filename = pdf_manager.generate_enhanced_filename(announcement)
        print(f"   Filename:  {filename}")
        
        # Check if path structure matches expectation
        if test_case['expected_path'] in relative_path:
            print("   ✅ STRUCTURE: PASSED")
        else:
            print("   ❌ STRUCTURE: FAILED")
        
        # Check if date is in filename
        if "20250115" in filename:
            print("   ✅ DATE EMBED: PASSED")
        else:
            print("   ❌ DATE EMBED: FAILED")
        
        print(f"   Full Path: {storage_path}")
    
    print("\n" + "=" * 60)
    print("🏗️  EXPECTED FOLDER STRUCTURE:")
    print("""
    storage/pdfs/
    ├── 🏆_GOLD_TIER/
    │   ├── Contracts_and_Orders/
    │   │   ├── Award_of_Order___Receipt_of_Order/
    │   │   ├── Agreements,_Contracts,_Arrangements,_MOU/
    │   │   └── Joint_Venture/
    │   ├── Mergers_Acquisitions_Restructuring/
    │   │   ├── Acquisition/
    │   │   ├── Merger/
    │   │   ├── De-merger/
    │   │   └── [8 other M&A categories]/
    │   └── Updates_and_Announcements/
    │       ├── Press_Release___Media_Release/
    │       └── Update-Acquisition_Scheme_Sale_Disposal_Reg30/
    └── 🥈_SILVER_TIER/
        ├── Fundraising_Activities/
        │   ├── Raising_of_Funds/
        │   ├── Qualified_Institutional_Placement_(QIP)/
        │   └── [2 other fundraising categories]/
        ├── Strategic_Direction_Planning/
        │   ├── Analyst___Investor_Meet/
        │   └── [3 other strategic categories]/
        └── Credit_Financial_Health/
            └── Credit_Rating/
    """)

if __name__ == "__main__":
    test_folder_structure()
