#!/usr/bin/env python
"""
Demo: Exact Tier Structure for BSE Announcements
Shows the precise folder organization you requested
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.storage.pdf_manager import PDFDownloadManager
from bse_extractor.database.models import AnnouncementData


def demo_tier_structure():
    """Demonstrate the exact tier structure with real examples"""
    
    print("🎯 BSE TIER STRUCTURE DEMONSTRATION")
    print("=" * 60)
    
    config = {
        'storage': {
            'pdf_base_path': './storage/pdfs',
            'max_file_size_mb': 50,
            'allowed_extensions': ['.pdf', '.xbrl', '.xml']
        },
        'scraping': {
            'concurrent_downloads': 5
        }
    }
    
    pdf_manager = PDFDownloadManager(config)
    
    # Test cases covering your exact requirements
    test_cases = [
        # GOLD TIER Examples
        {
            "company": "Relicab Cable Manufacturing Ltd - 539760",
            "subcategory": "Award of Order / Receipt of Order",
            "expected_path": "🏆_GOLD_TIER/Contracts_and_Orders/Award_of_Order_Receipt_of_Order/",
            "expected_filename": "ORDER_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "Western Carriers (India) Ltd - 544258",
            "subcategory": "Joint Venture", 
            "expected_path": "🏆_GOLD_TIER/Contracts_and_Orders/Joint_Venture/",
            "expected_filename": "JV_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "Tata Steel Ltd - 500470",
            "subcategory": "Acquisition",
            "expected_path": "🏆_GOLD_TIER/Mergers_Acquisitions_Restructuring/Acquisition/",
            "expected_filename": "ACQ_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "Infosys Ltd - 500209",
            "subcategory": "Press Release / Media Release",
            "expected_path": "🏆_GOLD_TIER/Updates_and_Announcements/Press_Release_Media_Release/",
            "expected_filename": "PRESS_20250115_CompanyName_ID.pdf"
        },
        # SILVER TIER Examples
        {
            "company": "Virat Industries Ltd - 530521",
            "subcategory": "Raising of Funds",
            "expected_path": "🥈_SILVER_TIER/Fundraising_Activities/Raising_of_Funds/",
            "expected_filename": "FUND_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "P.M. Telelinks Ltd - 513403",
            "subcategory": "Qualified Institutional Placement (QIP)",
            "expected_path": "🥈_SILVER_TIER/Fundraising_Activities/Qualified_Institutional_Placement_(QIP)/",
            "expected_filename": "QIP_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "Ambo Agritec Ltd - 543678",
            "subcategory": "Analyst / Investor Meet",
            "expected_path": "🥈_SILVER_TIER/Strategic_Direction_Planning/Analyst_Investor_Meet/",
            "expected_filename": "MEET_20250115_CompanyName_ID.pdf"
        },
        {
            "company": "Reliance Industries Ltd - 500325",
            "subcategory": "Credit Rating",
            "expected_path": "🥈_SILVER_TIER/Credit_Financial_Health/Credit_Rating/",
            "expected_filename": "RATE_20250115_CompanyName_ID.pdf"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. {test_case['subcategory']}")
        print(f"   Company: {test_case['company']}")
        
        # Create announcement data
        announcement = AnnouncementData(
            COMPANY_NAME="Test Company",
            SUBJECT=f"{test_case['company']} - {test_case['subcategory']}",
            CATEGORY="Company Update",
            SUB_CATEGORY=test_case['subcategory'],
            EX_DATE="01/15/2025 10:00:00 AM",
            NEWSID="20250115100000_test",
            ATTACHMENTNAME="test.pdf",
        )
        
        # Extract company info
        company_info = pdf_manager.company_extractor.extract_company_info(announcement.SUBJECT)
        
        # Generate actual paths
        storage_path = pdf_manager.get_storage_path(announcement, company_info)
        filename = pdf_manager.generate_pdf_filename(announcement, company_info)
        
        # Get relative path from base
        relative_path = storage_path.relative_to(Path(config['storage']['pdf_base_path']))
        
        # Get filename prefix
        prefix = pdf_manager._get_category_prefix(test_case['subcategory'])
        
        print(f"   📂 Path: {relative_path}/")
        print(f"   📄 Prefix: {prefix}")
        print(f"   📁 File Example: {filename}")
        
        if company_info:
            print(f"   🏢 Extracted: {company_info.company_name}")
    
    # Show complete structure
    print("\n🌳 COMPLETE FOLDER STRUCTURE")
    print("=" * 60)
    
    structure = """
storage/pdfs/
├── 🏆_GOLD_TIER/
│   ├── Contracts_and_Orders/
│   │   ├── Award_of_Order_Receipt_of_Order/
│   │   │   └── Relicab_Cable_Manufacturing_Ltd/
│   │   │       └── ORDER_20250115_Relicab_Cable_Manufacturing_Lt_ID.pdf
│   │   ├── Agreements_Contracts_Arrangements_MOU/
│   │   │   └── [Company_Name]/
│   │   │       └── CONTRACT_YYYYMMDD_CompanyName_ID.pdf
│   │   └── Joint_Venture/
│   │       └── Western_Carriers_India_Ltd/
│   │           └── JV_20250115_Western_Carriers_India_ID.pdf
│   │
│   ├── Mergers_Acquisitions_Restructuring/
│   │   ├── Acquisition/
│   │   │   └── Tata_Steel_Ltd/
│   │   │       └── ACQ_20250115_Tata_Steel_Ltd_ID.pdf
│   │   ├── Amalgamation/
│   │   ├── Merger/
│   │   ├── De-merger/
│   │   ├── Scheme_of_Arrangement/
│   │   ├── Slump_Sale/
│   │   ├── Sale_or_disposal/
│   │   ├── Diversification_Disinvestment/
│   │   └── Restructuring_Other_Restructuring/
│   │
│   └── Updates_and_Announcements/
│       ├── Press_Release_Media_Release/
│       │   └── Infosys_Ltd/
│       │       └── PRESS_20250115_Infosys_Ltd_ID.pdf
│       └── Update-Acquisition_Scheme_Sale_Disposal_Reg30/
│
└── 🥈_SILVER_TIER/
    ├── Fundraising_Activities/
    │   ├── Raising_of_Funds/
    │   │   └── Virat_Industries_Ltd/
    │   │       └── FUND_20250115_Virat_Industries_Ltd_ID.pdf
    │   ├── Qualified_Institutional_Placement_(QIP)/
    │   │   └── P.M._Telelinks_Ltd/
    │   │       └── QIP_20250115_P.M._Telelinks_Ltd_ID.pdf
    │   ├── Allotment_of_Equity_Shares_Warrants/
    │   └── Issue_of_Securities_Debt_Securities_FCCBs/
    │
    ├── Strategic_Direction_Planning/
    │   ├── Analyst_Investor_Meet/
    │   │   └── Ambo_Agritec_Ltd/
    │   │       └── MEET_20250115_Ambo_Agritec_Ltd_ID.pdf
    │   ├── Investor_Presentation_Earnings_Call_Transcript/
    │   ├── Utilisation_of_Funds/
    │   └── Change_in_Management_Control/
    │
    └── Credit_Financial_Health/
        └── Credit_Rating/
            └── Reliance_Industries_Ltd/
                └── RATE_20250115_Reliance_Industries_ID.pdf
    """
    
    print(structure)
    
    print("\n🎉 KEY BENEFITS:")
    print("   ✅ Clean company names (extracted from titles)")
    print("   ✅ Proper tier organization (🏆 Gold, 🥈 Silver)")
    print("   ✅ Logical category grouping")
    print("   ✅ Descriptive filename prefixes")
    print("   ✅ Date-based chronological sorting")


if __name__ == "__main__":
    demo_tier_structure()
