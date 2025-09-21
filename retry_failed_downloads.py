#!/usr/bin/env python
"""
Retry Failed Downloads Script
Downloads any PDFs that failed in the previous run with enhanced parallel processing
"""

import sys
import time
from pathlib import Path
from datetime import datetime, date, timedelta

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.utils.logger import setup_logging, get_logger
from bse_extractor.database.connection import DatabaseManager, DatabaseService
from bse_extractor.storage.pdf_manager import PDFDownloadManager
from bse_extractor.database.models import AnnouncementData


def retry_failed_downloads(max_retries=3, max_parallel_workers=20):
    """Retry downloading all failed PDFs with enhanced parallel processing"""
    
    print("🔄 RETRYING FAILED PDF DOWNLOADS")
    print("=" * 60)
    
    # Load configuration
    config = load_config()
    logger = setup_logging(config.get_logging_config())
    
    # Initialize components
    db_manager = DatabaseManager(config.to_dict())
    db_service = DatabaseService(db_manager)
    pdf_manager = PDFDownloadManager(config.to_dict())
    
    print(f"⚙️  Configuration loaded successfully")
    print(f"📊 Max parallel workers: {max_parallel_workers}")
    print(f"🔁 Max retries per file: {max_retries}")
    
    try:
        # Get all unprocessed announcements
        unprocessed = db_service.get_unprocessed_announcements(limit=None)  # Get ALL unprocessed
        
        if not unprocessed:
            print("✅ No unprocessed announcements found!")
            return
        
        print(f"📋 Found {len(unprocessed)} unprocessed announcements")
        
        # Prepare download list
        download_list = []
        for announcement in unprocessed:
            if announcement.pdf_url:
                # Create AnnouncementData object for PDF manager
                ann_data = AnnouncementData(
                    COMPANY_NAME=announcement.company.name,
                    SUBJECT=announcement.headline,
                    CATEGORY=announcement.category,
                    SUB_CATEGORY=announcement.subcategory,
                    EX_DATE=announcement.announcement_date.strftime('%m/%d/%Y %I:%M:%S %p') if announcement.announcement_date else "",
                    NEWSID=announcement.bse_announcement_id,
                    ATTACHMENTNAME=announcement.pdf_url.split('/')[-1] if announcement.pdf_url else "",
                    MORE=announcement.full_text or ""
                )
                
                download_list.append((announcement.pdf_url, ann_data, announcement.announcement_id))
        
        if not download_list:
            print("🚫 No PDFs to download!")
            return
        
        print(f"📦 Total PDFs to download: {len(download_list)}")
        print(f"🚀 Starting parallel download with {min(max_parallel_workers, len(download_list))} workers...")
        
        # Retry mechanism
        total_successful = 0
        total_failed = 0
        
        for attempt in range(1, max_retries + 1):
            print(f"\n🔄 ATTEMPT {attempt}/{max_retries}")
            print("-" * 40)
            
            if not download_list:
                print("✅ All downloads completed successfully!")
                break
            
            print(f"📥 Downloading {len(download_list)} PDFs...")
            
            # Prepare data for parallel download
            pdf_download_data = [(pdf_url, ann_data) for pdf_url, ann_data, announcement_id in download_list]
            
            # Download with parallel processing
            start_time = time.time()
            results = pdf_manager.download_multiple_pdfs(
                pdf_download_data,
                max_workers=min(max_parallel_workers, len(download_list))
            )
            download_time = time.time() - start_time
            
            print(f"⏱️  Download time: {download_time:.2f} seconds")
            print(f"✅ Successful: {results['successful']}")
            print(f"❌ Failed: {results['failed']}")
            
            # Process results and update database
            successful_ids = []
            failed_downloads = []
            
            for i, result in enumerate(results["results"]):
                if i < len(download_list):
                    announcement_id = download_list[i][2]
                    
                    if result["success"]:
                        # Update database
                        metadata = result.get("metadata", {})
                        file_size = metadata.get("file_size", 0)
                        file_path = result.get("file_path")
                        
                        if file_path:
                            db_service.update_announcement_pdf_path(
                                announcement_id, file_path, file_size
                            )
                            
                            db_service.create_audit_log(
                                announcement_id,
                                "PDF_Downloaded",
                                f"Successfully downloaded PDF: {file_path}",
                                processing_time=metadata.get("download_time", 0)
                            )
                            
                            db_service.mark_announcement_processed(announcement_id)
                            successful_ids.append(announcement_id)
                            total_successful += 1
                            
                            print(f"  ✅ {file_path}")
                    else:
                        # Keep failed downloads for retry
                        failed_downloads.append(download_list[i])
                        
                        # Log failure
                        metadata = result.get("metadata", {})
                        error_msg = metadata.get("error", "Unknown error")
                        db_service.create_audit_log(
                            announcement_id,
                            "PDF_Download_Failed",
                            f"Failed to download PDF (attempt {attempt}): {error_msg}",
                            error_details=str(metadata)
                        )
            
            # Update download list with only failed items
            download_list = failed_downloads
            total_failed = len(failed_downloads)
            
            if not download_list:
                print("🎉 All downloads completed successfully!")
                break
            
            if attempt < max_retries:
                wait_time = min(10 * attempt, 30)  # Progressive wait: 10s, 20s, 30s max
                print(f"⏳ Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
        
        # Final summary
        print(f"\n📊 FINAL SUMMARY")
        print("=" * 60)
        print(f"✅ Total Successful: {total_successful}")
        print(f"❌ Total Failed: {total_failed}")
        print(f"📈 Success Rate: {total_successful/(total_successful + total_failed)*100:.1f}%" if (total_successful + total_failed) > 0 else "N/A")
        
        if total_failed > 0:
            print(f"\n⚠️  {total_failed} downloads still failed after {max_retries} attempts")
            print("You may want to:")
            print("  • Check network connectivity")
            print("  • Verify PDF URLs are still valid")
            print("  • Run the script again later")
        
    except Exception as e:
        print(f"❌ Error during retry process: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        if pdf_manager:
            pdf_manager.close()
        if db_manager:
            db_manager.close()
        
        print(f"\n🏁 Retry process completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def check_current_status():
    """Check current download status"""
    
    config = load_config()
    db_manager = DatabaseManager(config.to_dict())
    db_service = DatabaseService(db_manager)
    
    try:
        # Get recent announcements
        recent_announcements = db_service.get_recent_announcements(days=7, limit=1000)
        
        processed = sum(1 for ann in recent_announcements if ann.processed_flag)
        unprocessed = len(recent_announcements) - processed
        
        print("📊 CURRENT STATUS")
        print("=" * 40)
        print(f"📋 Total Recent Announcements (7 days): {len(recent_announcements)}")
        print(f"✅ Processed: {processed}")
        print(f"⏳ Unprocessed: {unprocessed}")
        print(f"📈 Processing Rate: {processed/len(recent_announcements)*100:.1f}%" if recent_announcements else "N/A")
        
        return unprocessed > 0
        
    except Exception as e:
        print(f"❌ Error checking status: {e}")
        return True
    finally:
        db_manager.close()


if __name__ == "__main__":
    print("🎯 BSE PDF DOWNLOAD RETRY SYSTEM")
    print("=" * 60)
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check if we need to retry
    if check_current_status():
        print("\n🔄 Starting retry process...")
        retry_failed_downloads(
            max_retries=3,
            max_parallel_workers=20  # Increase parallel workers for speed
        )
    else:
        print("\n✅ All announcements are already processed!")
        print("No retry needed.")
