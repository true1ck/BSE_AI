#!/usr/bin/env python
"""
Test Script for Enhanced BSE Company Name Extraction
Demonstrates the improved company name extraction and folder organization
"""

import sys
import os
from pathlib import Path
from datetime import datetime, date, timedelta

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.company_name_extractor import CompanyNameExtractor, CompanyInfo
from bse_extractor.storage.pdf_manager import PDFDownloadManager
from bse_extractor.database.models import AnnouncementData
from bse_extractor.utils.config_manager import load_config


def test_company_extraction():
    """Test company name extraction on sample announcements"""
    
    print("🧪 TESTING ENHANCED COMPANY NAME EXTRACTION")
    print("=" * 80)
    
    # Sample announcement titles from real BSE data
    test_announcements = [
        "Relicab Cable Manufacturing Ltd - 539760 - Announcement under Regulation 30 (LODR)-Change in Directorate",
        "Indian Railway Catering and Tourism Corporation Ltd - 542830 - Intimation Regarding Revision In Maximum Retail Price (MRP)",
        "Virat Industries Ltd - 530521 - Closure of Trading Window",
        "Ambo Agritec Ltd - 543678 - Shareholder Meeting / Postal Ballot-Scrutinizer's Report",
        "P.M. Telelinks Ltd - 513403 - Board Meeting Outcome for Outcome Of Board Meeting",
        "Western Carriers (India) Ltd - 544258 - Announcement under Regulation 30 (LODR)-Analyst / Investor Meet",
        "Tata Steel Ltd - 500470 - Quarterly Results - Q3 FY2025",
        "Infosys Ltd - 500209 - Dividend Declaration and Board Meeting",
        "Reliance Industries Ltd - 500325 - Annual General Meeting Notice"
    ]
    
    # Initialize extractor
    extractor = CompanyNameExtractor()
    
    extraction_results = []
    
    for i, announcement_title in enumerate(test_announcements, 1):
        print(f"\n{i}. Testing Announcement:")
        print(f"   Title: {announcement_title}")
        
        # Extract company information
        company_info = extractor.extract_company_info(announcement_title)
        
        if company_info:
            print(f"   ✅ EXTRACTION SUCCESSFUL:")
            print(f"   📈 Company: {company_info.company_name}")
            print(f"   🏢 BSE Code: {company_info.bse_code}")
            print(f"   📊 Confidence: {company_info.confidence_score:.2f}")
            
            extraction_results.append({
                "original": announcement_title,
                "extracted": company_info,
                "success": True
            })
        else:
            print(f"   ❌ EXTRACTION FAILED")
            extraction_results.append({
                "original": announcement_title,
                "extracted": None,
                "success": False
            })
    
    # Summary
    successful = sum(1 for r in extraction_results if r["success"])
    print(f"\n📋 EXTRACTION SUMMARY:")
    print(f"   Total Announcements: {len(extraction_results)}")
    print(f"   Successful Extractions: {successful}")
    print(f"   Success Rate: {successful/len(extraction_results)*100:.1f}%")
    
    return extraction_results


def test_folder_structure():
    """Test enhanced folder structure generation"""
    
    print("\n🗂️  TESTING ENHANCED FOLDER STRUCTURE")
    print("=" * 80)
    
    # Load configuration
    try:
        config_manager = load_config()
        config = config_manager.to_dict()
    except Exception as e:
        print(f"❌ Could not load config: {e}")
        # Use minimal config for testing
        config = {
            'storage': {
                'pdf_base_path': './test_pdfs',
                'max_file_size_mb': 50,
                'allowed_extensions': ['.pdf', '.xbrl', '.xml']
            },
            'scraping': {
                'concurrent_downloads': 5
            }
        }
    
    # Initialize PDF manager
    pdf_manager = PDFDownloadManager(config)
    
    # Create sample announcement data
    sample_announcements = [
        AnnouncementData(
            COMPANY_NAME="Relicab Cable Manufacturing Ltd",
            SUBJECT="Relicab Cable Manufacturing Ltd - 539760 - Change in Directorate",
            CATEGORY="Company Update",
            SUB_CATEGORY="Change in Directors/ Key Managerial Personnel/ Auditor/ Compliance Officer/ Share Transfer Agent",
            EX_DATE="01/21/2025 01:30:00 PM",
            NEWSID="20250121133009_539760_N",
            ATTACHMENTNAME="directorate_change.pdf",
            MORE="Details of directorate changes...",
            HEADLINE="Change in Directorate"
        ),
        AnnouncementData(
            COMPANY_NAME="Virat Industries Ltd",
            SUBJECT="Virat Industries Ltd - 530521 - Closure of Trading Window",
            CATEGORY="Company Update", 
            SUB_CATEGORY="Trading Window",
            EX_DATE="01/20/2025 11:45:00 AM",
            NEWSID="20250120114500_530521_N",
            ATTACHMENTNAME="trading_window.pdf",
            MORE="Trading window closure details...",
            HEADLINE="Closure of Trading Window"
        )
    ]
    
    print("\n📁 Generated Storage Paths and Filenames:")
    
    for i, announcement in enumerate(sample_announcements, 1):
        print(f"\n{i}. Announcement: {announcement.SUBJECT[:50]}...")
        
        # Extract company information
        title_to_extract = announcement.SUBJECT or announcement.HEADLINE or ""
        company_info = pdf_manager.company_extractor.extract_company_info(title_to_extract)
        
        if company_info:
            print(f"   🏢 Extracted Company: {company_info.company_name}")
            print(f"   📊 BSE Code: {company_info.bse_code}")
            print(f"   📈 Confidence: {company_info.confidence_score:.2f}")
        
        # Generate storage path and filename
        storage_path = pdf_manager.get_storage_path(announcement, company_info)
        filename = pdf_manager.generate_pdf_filename(announcement, company_info)
        full_path = storage_path / filename
        
        print(f"   📂 Storage Path: {storage_path}")
        print(f"   📄 Filename: {filename}")
        print(f"   🔗 Full Path: {full_path}")


def test_batch_extraction():
    """Test batch extraction functionality"""
    
    print("\n⚡ TESTING BATCH EXTRACTION")
    print("=" * 80)
    
    # Load configuration
    try:
        config_manager = load_config()
        config = config_manager.to_dict()
    except Exception as e:
        config = {
            'storage': {
                'pdf_base_path': './test_pdfs',
                'max_file_size_mb': 50,
                'allowed_extensions': ['.pdf', '.xbrl', '.xml']
            },
            'scraping': {
                'concurrent_downloads': 5
            }
        }
    
    pdf_manager = PDFDownloadManager(config)
    
    # Create batch of announcements
    batch_announcements = [
        AnnouncementData(
            SUBJECT="Tata Steel Ltd - 500470 - Quarterly Results Declaration",
            NEWSID="20250121_500470_Q",
            COMPANY_NAME="Tata Steel Ltd"
        ),
        AnnouncementData(
            SUBJECT="Infosys Ltd - 500209 - Dividend Declaration",
            NEWSID="20250121_500209_D", 
            COMPANY_NAME="Infosys Ltd"
        ),
        AnnouncementData(
            SUBJECT="Reliance Industries Ltd - 500325 - AGM Notice",
            NEWSID="20250121_500325_A",
            COMPANY_NAME="Reliance Industries Ltd"
        )
    ]
    
    # Batch extract company information
    company_info_results = pdf_manager.batch_extract_company_info(batch_announcements)
    
    print(f"📊 Batch Extraction Results:")
    print(f"   Total Announcements: {len(batch_announcements)}")
    print(f"   Successfully Extracted: {len(company_info_results)}")
    
    for news_id, company_info in company_info_results.items():
        print(f"\n   📋 {news_id}:")
        print(f"      Company: {company_info.company_name}")
        print(f"      BSE Code: {company_info.bse_code}")
        print(f"      Confidence: {company_info.confidence_score:.2f}")


def demonstrate_improvements():
    """Demonstrate the improvements made"""
    
    print("\n🚀 IMPROVEMENTS DEMONSTRATION")
    print("=" * 80)
    
    improvements = [
        {
            "title": "Enhanced Company Name Extraction",
            "description": "Properly extracts company names and BSE codes from announcement titles using pattern matching",
            "benefits": ["More accurate company identification", "Better folder organization", "Consistent naming"]
        },
        {
            "title": "Improved Folder Structure", 
            "description": "Organizes PDFs in hierarchy: Category > Subcategory > BSE-Code_CompanyName",
            "benefits": ["Easy to find company files", "BSE codes in folder names", "Logical organization"]
        },
        {
            "title": "Enhanced Filename Generation",
            "description": "Creates descriptive filenames: DATE_BSE-CODE_COMPANY_NEWSID.ext",
            "benefits": ["Self-describing files", "Date-based sorting", "Unique identification"]
        },
        {
            "title": "Confidence-Based Processing",
            "description": "Uses confidence scores to determine when to use extracted vs. original data",
            "benefits": ["Higher accuracy", "Fallback mechanisms", "Quality assurance"]
        }
    ]
    
    for i, improvement in enumerate(improvements, 1):
        print(f"\n{i}. {improvement['title']}")
        print(f"   📝 {improvement['description']}")
        print("   ✅ Benefits:")
        for benefit in improvement['benefits']:
            print(f"      • {benefit}")


def main():
    """Main test function"""
    
    print("🎯 BSE ENHANCED COMPANY NAME EXTRACTION TEST")
    print("=" * 80)
    print(f"⏰ Test Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Test 1: Company name extraction
        extraction_results = test_company_extraction()
        
        # Test 2: Folder structure generation
        test_folder_structure()
        
        # Test 3: Batch extraction
        test_batch_extraction()
        
        # Test 4: Demonstrate improvements
        demonstrate_improvements()
        
        print("\n✅ ALL TESTS COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
