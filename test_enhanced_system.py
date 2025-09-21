#!/usr/bin/env python3
"""
Test script for enhanced BSE system with new categories
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.utils.category_manager import CategoryManager, CategoryType
from bse_extractor.utils.enhanced_impact_scorer import EnhancedImpactScorer
from bse_extractor.storage.enhanced_pdf_manager import EnhancedPDFDownloadManager
from bse_extractor.database.models import AnnouncementData

def test_category_manager():
    """Test the category manager functionality"""
    print("=" * 60)
    print("TESTING CATEGORY MANAGER")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    category_manager = CategoryManager(config.to_dict())
    
    # Test classification
    test_cases = [
        {
            "title": "Joint Venture Agreement with ABC Company",
            "content": "We are pleased to announce that our company has entered into a joint venture with ABC Company for establishing a new manufacturing facility. The JV will require an investment of Rs. 50 crore.",
            "expected_category": CategoryType.JOINT_VENTURE
        },
        {
            "title": "MOU signed with XYZ Corporation",
            "content": "The company has signed a Memorandum of Understanding with XYZ Corporation for strategic partnership in the field of renewable energy. This framework agreement is valid for 3 years.",
            "expected_category": CategoryType.AGREEMENTS_CONTRACTS
        },
        {
            "title": "Order received worth Rs. 100 crore",
            "content": "We have received a major order from the Government of India worth Rs. 100 crore for supply of equipment. The order is to be executed within 18 months.",
            "expected_category": CategoryType.ORDER_RECEIPT
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest Case {i}:")
        print(f"Title: {test_case['title']}")
        print(f"Content: {test_case['content'][:100]}...")
        
        category_type, confidence = category_manager.classify_announcement(
            test_case["title"], test_case["content"]
        )
        
        print(f"Classified as: {category_type.value}")
        print(f"Confidence: {confidence:.2f}")
        print(f"Expected: {test_case['expected_category'].value}")
        print(f"Correct: {'✓' if category_type == test_case['expected_category'] else '✗'}")
        
        # Test key information extraction
        extracted_info = category_manager.extract_key_information(
            category_type, test_case["title"], test_case["content"]
        )
        print(f"Extracted info: {extracted_info}")

def test_impact_scorer():
    """Test the enhanced impact scorer"""
    print("\n" + "=" * 60)
    print("TESTING ENHANCED IMPACT SCORER")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    category_manager = CategoryManager(config.to_dict())
    impact_scorer = EnhancedImpactScorer(config.to_dict(), category_manager)
    
    test_cases = [
        {
            "title": "Strategic Joint Venture with International Partner",
            "content": "Major international joint venture agreement signed worth USD 100 million for technology transfer and manufacturing. This strategic alliance will establish a new business entity with 50:50 partnership.",
            "category": "Joint Venture",
            "category_type": CategoryType.JOINT_VENTURE
        },
        {
            "title": "Long-term Supply Agreement",
            "content": "Exclusive supply agreement signed with leading automotive company for 5 years duration. This framework agreement ensures steady revenue stream.",
            "category": "Agreements, Contracts, Arrangements, MOU",
            "category_type": CategoryType.AGREEMENTS_CONTRACTS
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest Case {i}:")
        print(f"Title: {test_case['title']}")
        
        # Extract information first
        extracted_info = category_manager.extract_key_information(
            test_case["category_type"], test_case["title"], test_case["content"]
        )
        
        # Calculate impact score
        impact_score, scoring_details = impact_scorer.calculate_impact_score(
            test_case["title"],
            test_case["content"],
            test_case["category"],
            test_case["category_type"],
            extracted_info
        )
        
        print(f"Impact Score: {impact_score:.3f}")
        print(f"Keyword Score: {scoring_details['keyword_score']:.3f}")
        print(f"Financial Score: {scoring_details['financial_score']:.3f}")
        print(f"Category Multiplier: {scoring_details['category_multiplier']:.1f}")
        print(f"Category Specific Score: {scoring_details['category_specific_score']:.3f}")
        
        impact_level, description = impact_scorer.get_impact_classification(impact_score)
        print(f"Impact Classification: {impact_level} - {description}")

def test_folder_structure():
    """Test the organized folder structure"""
    print("\n" + "=" * 60)
    print("TESTING FOLDER STRUCTURE")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    category_manager = CategoryManager(config.to_dict())
    
    test_announcements = [
        {
            "company": "Reliance Industries Ltd",
            "date": "2024-01-15",
            "category_type": CategoryType.JOINT_VENTURE
        },
        {
            "company": "Tata Consultancy Services",
            "date": "2024-01-20", 
            "category_type": CategoryType.AGREEMENTS_CONTRACTS
        },
        {
            "company": "Infosys Limited",
            "date": "2024-02-10",
            "category_type": CategoryType.ORDER_RECEIPT
        }
    ]
    
    for i, test_data in enumerate(test_announcements, 1):
        print(f"\nTest Case {i}:")
        print(f"Company: {test_data['company']}")
        print(f"Date: {test_data['date']}")
        print(f"Category: {test_data['category_type'].value}")
        
        folder_structure = category_manager.get_folder_structure(
            test_data["category_type"],
            test_data["company"], 
            test_data["date"]
        )
        
        print(f"Folder Structure: {folder_structure}")

def test_pdf_manager():
    """Test the enhanced PDF manager (dry run)"""
    print("\n" + "=" * 60)
    print("TESTING PDF MANAGER (DRY RUN)")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    category_manager = CategoryManager(config.to_dict())
    pdf_manager = EnhancedPDFDownloadManager(config.to_dict(), category_manager)
    
    # Create test announcement
    test_announcement = AnnouncementData(
        COMPANY_NAME="Test Company Ltd",
        SUBJECT="Test Joint Venture Announcement",
        CATEGORY="Company Update",
        SUB_CATEGORY="Joint Venture",
        EX_DATE="1/15/2024 10:30:00 AM",
        NEWSID="TEST123456",
        ATTACHMENTNAME="test_document.pdf",
        MORE="This is a test joint venture announcement with significant investment of Rs. 100 crore."
    )
    
    # Test folder structure generation
    storage_path = pdf_manager.get_organized_storage_path(
        test_announcement, CategoryType.JOINT_VENTURE
    )
    print(f"Storage Path: {storage_path}")
    
    # Test filename generation
    filename = pdf_manager.generate_enhanced_filename(
        test_announcement, CategoryType.JOINT_VENTURE
    )
    print(f"Generated Filename: {filename}")
    
    # Test statistics (if storage directory exists)
    try:
        stats = pdf_manager.get_storage_statistics()
        print(f"Storage Stats: {stats}")
    except Exception as e:
        print(f"Storage stats not available: {e}")

def main():
    """Run all tests"""
    print("BSE ENHANCED SYSTEM TEST SUITE")
    print("=" * 60)
    
    try:
        test_category_manager()
        test_impact_scorer()
        test_folder_structure()
        test_pdf_manager()
        
        print("\n" + "=" * 60)
        print("ALL TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
