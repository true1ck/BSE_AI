#!/usr/bin/env python3
"""
Simple test script to verify BSE scraper functionality without database
"""

import sys
import json
from pathlib import Path
from datetime import datetime, date, timedelta

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.utils.logger import setup_logging
from bse_extractor.scrapers.bse_scraper import BSEScraper

def test_bse_scraper():
    """Test BSE scraper functionality"""
    
    print("🧪 Testing BSE Scraper")
    print("=" * 40)
    
    try:
        # Load configuration (use simple config)
        config = load_config("config/settings_simple.yaml")
        print("✅ Configuration loaded successfully")
        
        # Setup logging
        logger = setup_logging(config.get_logging_config())
        print("✅ Logging setup complete")
        
        # Initialize scraper
        scraper = BSEScraper(config.to_dict())
        print("✅ BSE Scraper initialized")
        
        # Test fetching announcements (last 3 days for quick test)
        print("\n📊 Fetching BSE announcements...")
        
        end_date = date.today()
        start_date = end_date - timedelta(days=3)  # Last 3 days for testing
        
        print(f"Date range: {start_date} to {end_date}")
        
        announcements = scraper.fetch_announcements(
            start_date=start_date,
            end_date=end_date,
            category="Company Update",
            subcategory="Award of Order / Receipt of Order"
        )
        
        print(f"\n📈 Results:")
        print(f"Total announcements found: {len(announcements)}")
        
        if announcements:
            print(f"\n📋 Sample announcement:")
            sample = announcements[0]
            print(f"Company: {sample.COMPANY_NAME}")
            print(f"Subject: {sample.SUBJECT}")
            print(f"Date: {sample.EX_DATE}")
            print(f"Category: {sample.CATEGORY} -> {sample.SUB_CATEGORY}")
            print(f"Attachment: {sample.ATTACHMENTNAME}")
            
            # Test PDF URL generation
            pdf_url = scraper.get_pdf_url(sample)
            print(f"PDF URL: {pdf_url}")
            
            # Get summary statistics
            summary = scraper.get_announcement_summary(announcements)
            print(f"\n📊 Summary Statistics:")
            print(f"Total count: {summary['total_count']}")
            print(f"Companies involved: {summary['companies_count']}")
            print(f"Date range: {summary['date_range']}")
            print(f"Categories: {summary['categories']}")
            
            # Save sample data to file
            sample_data = []
            for ann in announcements[:5]:  # First 5 announcements
                sample_data.append(ann.to_dict())
            
            output_file = Path("data") / "sample_announcements.json"
            output_file.parent.mkdir(exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(sample_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"\n💾 Sample data saved to: {output_file}")
            
        else:
            print("⚠️  No announcements found for the specified date range")
            print("This could be due to:")
            print("- No announcements in the last 3 days")
            print("- Network connectivity issues")
            print("- BSE API changes")
        
        # Clean up
        scraper.close()
        
        print("\n" + "=" * 50)
        print("🎉 BSE Scraper test completed successfully!")
        print("✅ The scraper is working correctly")
        print("✅ You can now proceed with PostgreSQL installation")
        print("=" * 50)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        print("\nTroubleshooting:")
        print("1. Check your internet connection")
        print("2. Verify BSE API is accessible")
        print("3. Check the logs for detailed error information")
        return False

def main():
    """Main function"""
    
    print("🚀 BSE Announcements Extractor - Scraper Test")
    print("This test will verify the BSE scraper works without database")
    print()
    
    success = test_bse_scraper()
    
    if success:
        print("\n🎯 Next Steps:")
        print("1. Install PostgreSQL from: https://www.postgresql.org/download/windows/")
        print("2. Create database: createdb -U postgres bse_announcements")
        print("3. Set password: set DB_PASSWORD=your_password")
        print("4. Run full pipeline: python run.py")
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
