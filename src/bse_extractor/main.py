"""
Main application orchestrator for BSE Announcements Extractor & Insights Platform
"""

import sys
import time
import argparse
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.utils.logger import setup_logging, get_logger, PerformanceMonitor, ErrorTracker
from bse_extractor.utils.category_manager import CategoryManager, CategoryType
from bse_extractor.utils.enhanced_impact_scorer import EnhancedImpactScorer
from bse_extractor.database.connection import DatabaseManager, DatabaseService
from bse_extractor.scrapers.bse_scraper import BSEScraper, AnnouncementProcessor
from bse_extractor.storage.pdf_manager import PDFDownloadManager
from bse_extractor.database.models import AnnouncementData


class BSEExtractorOrchestrator:
    """Main orchestrator for BSE announcements extraction and processing"""
    
    def __init__(self, config_path: str = None):
        """Initialize the orchestrator"""
        
        # Load configuration
        self.config = load_config(config_path)
        
        # Setup logging
        self.logger = setup_logging(self.config.get_logging_config())
        
        # Initialize performance monitoring and error tracking
        self.performance_monitor = PerformanceMonitor(self.logger)
        self.error_tracker = ErrorTracker(self.logger)
        
        # Initialize components
        self.db_manager = None
        self.db_service = None
        self.scraper = None
        self.pdf_manager = None
        self.category_manager = None
        self.impact_scorer = None
        
        self.logger.info("BSE Extractor Orchestrator initialized")
    
    def initialize_components(self):
        """Initialize all components"""
        
        try:
            self.logger.info("Initializing components...")
            
            # Initialize database
            self.db_manager = DatabaseManager(self.config.to_dict())
            self.db_service = DatabaseService(self.db_manager)
            
            # Test database connection
            if not self.db_manager.test_connection():
                raise Exception("Database connection test failed")
            
            # Initialize category manager
            self.category_manager = CategoryManager(self.config.to_dict())
            
            # Initialize enhanced impact scorer
            self.impact_scorer = EnhancedImpactScorer(self.config.to_dict(), self.category_manager)
            
            # Initialize scraper
            self.scraper = BSEScraper(self.config.to_dict())
            
            # Initialize PDF manager with company name extraction
            self.pdf_manager = PDFDownloadManager(self.config.to_dict())
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.error_tracker.log_error(e, "Component initialization", "initialization")
            raise
    
    def extract_announcements(self, start_date: date = None, end_date: date = None, parallel: bool = True, max_workers: int = 8) -> List[AnnouncementData]:
        """Extract announcements from BSE API
        
        Args:
            start_date: Start date for extraction
            end_date: End date for extraction  
            parallel: Whether to use parallel fetching (default: True)
            max_workers: Maximum parallel workers (default: 8)
        """
        
        self.performance_monitor.start_timer("extract_announcements")
        
        try:
            self.logger.info("Starting announcement extraction...")
            
            # Use default date range if not provided
            if not end_date:
                end_date = date.today()
            if not start_date:
                start_date = end_date - timedelta(days=7)
            
            self.logger.info(f"Extracting announcements from {start_date} to {end_date}")
            self.logger.info(f"Using {'parallel' if parallel else 'sequential'} fetching with {max_workers if parallel else 'N/A'} workers")
            
            # Choose fetching method
            if parallel:
                # Use parallel fetching for much faster performance
                results_dict = self.scraper.fetch_announcements_by_categories_parallel(
                    start_date=start_date,
                    end_date=end_date,
                    max_workers=max_workers
                )
            else:
                # Use sequential fetching (original method)
                results_dict = self.scraper.fetch_announcements_by_categories(
                    start_date=start_date,
                    end_date=end_date
                )
            
            # Flatten results from dictionary to list
            all_announcements = []
            for category_key, announcements in results_dict.items():
                all_announcements.extend(announcements)
                self.logger.debug(f"Added {len(announcements)} announcements from {category_key}")
            
            self.performance_monitor.end_timer("extract_announcements", 
                                             f"Extracted {len(all_announcements)} announcements")
            
            return all_announcements
            
        except Exception as e:
            self.error_tracker.log_error(e, "Announcement extraction", "scraping")
            self.performance_monitor.end_timer("extract_announcements", "Failed")
            raise
    
    def process_and_store_announcements(self, announcements: List[AnnouncementData]) -> Dict[str, int]:
        """Process and store announcements in database"""
        
        self.performance_monitor.start_timer("process_store_announcements")
        
        stats = {
            "total": len(announcements),
            "processed": 0,
            "skipped": 0,
            "errors": 0
        }
        
        try:
            self.logger.info(f"Processing and storing {len(announcements)} announcements...")
            
            for announcement in announcements:
                try:
                    # Validate announcement
                    is_valid, issues = AnnouncementProcessor.validate_announcement(announcement)
                    
                    if not is_valid:
                        self.logger.warning(f"Invalid announcement {announcement.NEWSID}: {issues}")
                        stats["skipped"] += 1
                        continue
                    
                    # Check if announcement already exists
                    if self.db_service.announcement_exists(announcement.NEWSID):
                        self.logger.debug(f"Announcement {announcement.NEWSID} already exists")
                        stats["skipped"] += 1
                        continue
                    
                    # Extract enhanced company info using company name extractor
                    title_to_extract = announcement.SUBJECT or ""
                    extracted_company_info = None
                    
                    if title_to_extract:
                        extracted_company_info = self.pdf_manager.company_extractor.extract_company_info(title_to_extract)
                    
                    # Use extracted information or fallback to original data
                    if extracted_company_info and extracted_company_info.confidence_score > 0.7:
                        company_name = extracted_company_info.company_name
                        bse_code = extracted_company_info.bse_code
                        self.logger.info(f"Extracted company info: {company_name} ({bse_code}) - Confidence: {extracted_company_info.confidence_score:.2f}")
                    else:
                        # Fallback to original extraction logic
                        company_name = announcement.COMPANY_NAME
                        bse_code = announcement.SCRIP_CD
                        
                        # If company name is missing, try to extract from content
                        if not company_name and announcement.MORE:
                            import re
                            # Look for company name patterns in the content
                            company_match = re.search(r'([A-Z][a-zA-Z\s&]+(?:Ltd|Limited|Inc|Corporation))', announcement.MORE)
                            if company_match:
                                company_name = company_match.group(1).strip()
                        
                        # Use scrip code as company name if both are missing
                        if not company_name:
                            company_name = f"Company_{bse_code}" if bse_code else f"Company_{announcement.NEWSID}"
                        
                        if not bse_code:
                            bse_code = announcement.NEWSID or "Unknown"
                    
                    # Get or create company (now returns company ID directly)
                    company_id = self.db_service.get_or_create_company(
                        bse_code=str(bse_code),
                        company_name=company_name
                    )
                    
                    if not company_id:
                        self.logger.error(f"Failed to get company ID for {company_name}")
                        stats["errors"] += 1
                        continue
                    
                    # Classify announcement using category manager
                    category_type, confidence = self.category_manager.classify_announcement(
                        announcement.SUBJECT or "",
                        announcement.MORE or "",
                        announcement.SUB_CATEGORY
                    )
                    
                    # Extract category-specific information
                    extracted_info = self.category_manager.extract_key_information(
                        category_type,
                        announcement.SUBJECT or "",
                        announcement.MORE or ""
                    )
                    
                    # Calculate enhanced impact score
                    impact_score, scoring_details = self.impact_scorer.calculate_impact_score(
                        announcement.SUBJECT or "",
                        announcement.MORE or "",
                        announcement.SUB_CATEGORY or "",
                        category_type,
                        extracted_info
                    )
                    
                    # Parse announcement date
                    announcement_date = None
                    if announcement.EX_DATE:
                        try:
                            announcement_date = datetime.strptime(
                                announcement.EX_DATE, '%m/%d/%Y %I:%M:%S %p'
                            ).date()
                        except ValueError:
                            self.logger.warning(f"Invalid date format: {announcement.EX_DATE}")
                    
                    # Extract headline - use SUBJECT or first part of MORE content
                    headline = announcement.SUBJECT
                    if not headline and announcement.MORE:
                        # Use first 200 characters of MORE as headline
                        headline = announcement.MORE[:200].strip()
                        if len(announcement.MORE) > 200:
                            headline += "..."
                    
                    # Prepare announcement data for database (compatible with existing schema)
                    announcement_data = {
                        "company_id": company_id,
                        "bse_announcement_id": announcement.NEWSID,
                        "category": announcement.CATEGORY or "Company Update",
                        "subcategory": announcement.SUB_CATEGORY or category_type.value,
                        "headline": headline,
                        "full_text": announcement.MORE,
                        "pdf_url": self.scraper.get_pdf_url(announcement),
                        "announcement_date": announcement_date,
                        "impact_score": impact_score
                    }
                    
                    # Create announcement in database
                    created_announcement = self.db_service.create_announcement(announcement_data)
                    
                    if created_announcement:
                        # Create audit log
                        self.db_service.create_audit_log(
                            created_announcement.announcement_id,
                            "Scraped",
                            f"Successfully scraped and stored announcement from {announcement.COMPANY_NAME}"
                        )
                        
                        stats["processed"] += 1
                        self.logger.debug(f"Stored announcement: {announcement.SUBJECT[:50]}...")
                    else:
                        stats["errors"] += 1
                        
                except Exception as e:
                    self.error_tracker.log_error(e, f"Processing announcement {announcement.NEWSID}", "processing")
                    stats["errors"] += 1
            
            self.performance_monitor.end_timer("process_store_announcements", 
                                             f"Processed: {stats['processed']}, Skipped: {stats['skipped']}, Errors: {stats['errors']}")
            
            return stats
            
        except Exception as e:
            self.error_tracker.log_error(e, "Processing and storing announcements", "processing")
            self.performance_monitor.end_timer("process_store_announcements", "Failed")
            raise
    
    def download_pdfs(self, limit: int = None, force_all: bool = False, start_date: date = None, end_date: date = None) -> Dict[str, Any]:
        """Download PDFs for announcements
        
        Args:
            limit: Maximum number of PDFs to download
            force_all: If True, download PDFs for all announcements in date range, not just unprocessed
            start_date: Start date for downloading PDFs (when force_all=True)
            end_date: End date for downloading PDFs (when force_all=True)
        """
        
        self.performance_monitor.start_timer("download_pdfs")
        
        try:
            self.logger.info("Starting PDF downloads...")
            
            if force_all and start_date and end_date:
                # Get all announcements in date range, regardless of processing status
                announcements_to_download = self.db_service.get_announcements_by_date_range(start_date, end_date, limit or 10000)
                self.logger.info(f"Force downloading PDFs for all {len(announcements_to_download)} announcements from {start_date} to {end_date}")
            else:
                # Get unprocessed announcements
                announcements_to_download = self.db_service.get_unprocessed_announcements(limit or 10000)
            
            if not announcements_to_download:
                self.logger.info("No announcements found for PDF download")
                return {"total": 0, "successful": 0, "failed": 0}
            
            self.logger.info(f"Found {len(announcements_to_download)} announcements to process for PDF download")
            
            # Prepare download list with enhanced company extraction
            download_list = []
            for announcement in announcements_to_download:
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
                self.logger.info("No PDFs to download")
                return {"total": 0, "successful": 0, "failed": 0}
            
            # Download PDFs with parallel processing and enhanced company name extraction
            self.logger.info(f"Starting parallel PDF download for {len(download_list)} files...")
            
            # Prepare data for parallel download
            pdf_download_data = [(pdf_url, ann_data) for pdf_url, ann_data, announcement_id in download_list]
            
            # Use parallel download with enhanced error handling
            parallel_results = self.pdf_manager.download_multiple_pdfs(
                pdf_download_data, 
                max_workers=min(10, len(download_list))  # Use up to 10 parallel workers
            )
            
            # Process results and update database
            results = {
                "total": parallel_results["total"],
                "successful": 0,
                "failed": 0,
                "results": []
            }
            
            # Match results back to announcement IDs
            for i, result in enumerate(parallel_results["results"]):
                if i < len(download_list):
                    announcement_id = download_list[i][2]  # Get announcement_id from download_list
                    
                    enhanced_result = {
                        "announcement_id": announcement_id,
                        "pdf_url": result["pdf_url"],
                        "success": result["success"],
                        "file_path": result.get("file_path"),
                        "metadata": result.get("metadata", {})
                    }
                    
                    results["results"].append(enhanced_result)
                    
                    if result["success"]:
                        results["successful"] += 1
                        
                        # Update database with PDF path and file size
                        metadata = result.get("metadata", {})
                        file_size = metadata.get("file_size", 0)
                        file_path = result.get("file_path")
                        
                        if file_path:
                            self.db_service.update_announcement_pdf_path(
                                announcement_id, file_path, file_size
                            )
                            
                            # Create audit log
                            self.db_service.create_audit_log(
                                announcement_id,
                                "PDF_Downloaded",
                                f"Successfully downloaded PDF: {file_path}",
                                processing_time=metadata.get("download_time", 0)
                            )
                            
                            # Mark as processed
                            self.db_service.mark_announcement_processed(announcement_id)
                    else:
                        results["failed"] += 1
                        
                        # Log download failure
                        metadata = result.get("metadata", {})
                        error_msg = metadata.get("error", "Unknown error")
                        self.db_service.create_audit_log(
                            announcement_id,
                            "PDF_Download_Failed",
                            f"Failed to download PDF: {error_msg}",
                            error_details=str(metadata)
                        )
            
            self.performance_monitor.end_timer("download_pdfs", 
                                             f"Downloaded {results['successful']}/{results['total']} PDFs")
            
            return results
            
        except Exception as e:
            self.error_tracker.log_error(e, "PDF download process", "pdf_download")
            self.performance_monitor.end_timer("download_pdfs", "Failed")
            raise
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate summary report of the extraction process"""
        
        try:
            self.logger.info("Generating summary report...")
            
            # Get recent announcements
            recent_announcements = self.db_service.get_recent_announcements(days=7, limit=1000)
            
            # Get storage statistics
            storage_stats = self.pdf_manager.get_storage_statistics()
            
            # Get performance metrics
            performance_metrics = self.performance_monitor.get_metrics()
            
            # Get error summary
            error_summary = self.error_tracker.get_error_summary()
            
            report = {
                "timestamp": datetime.now().isoformat(),
                "database_stats": {
                    "recent_announcements_count": len(recent_announcements),
                    "companies_involved": len(set(ann.company.name for ann in recent_announcements))
                },
                "storage_stats": storage_stats,
                "performance_metrics": performance_metrics,
                "error_summary": error_summary
            }
            
            self.logger.info("Summary report generated successfully")
            return report
            
        except Exception as e:
            self.error_tracker.log_error(e, "Generate summary report", "reporting")
            raise
    
    def run_full_pipeline(self, start_date: date = None, end_date: date = None, 
                         download_limit: int = None, parallel: bool = True, max_workers: int = 8, 
                         force_download_all: bool = False) -> Dict[str, Any]:
        """Run the complete extraction and processing pipeline
        
        Args:
            start_date: Start date for extraction
            end_date: End date for extraction
            download_limit: Limit for PDF downloads
            parallel: Use parallel fetching (default: True)
            max_workers: Maximum parallel workers (default: 8)
        """
        
        pipeline_start_time = time.time()
        
        try:
            self.logger.info("=" * 60)
            self.logger.info("STARTING BSE ANNOUNCEMENTS EXTRACTION PIPELINE")
            self.logger.info("=" * 60)
            
            # Initialize components
            self.initialize_components()
            
            # Step 1: Extract announcements with parallel processing
            announcements = self.extract_announcements(start_date, end_date, parallel=parallel, max_workers=max_workers)
            self.logger.info(f"Step 1 completed: Extracted {len(announcements)} announcements")
            
            # Step 2: Process and store announcements
            processing_stats = self.process_and_store_announcements(announcements)
            self.logger.info(f"Step 2 completed: {processing_stats}")
            
            # Step 3: Download PDFs
            if force_download_all:
                self.logger.info("Force downloading all PDFs in date range...")
                download_stats = self.download_pdfs(
                    limit=download_limit, 
                    force_all=True, 
                    start_date=start_date, 
                    end_date=end_date
                )
            else:
                download_stats = self.download_pdfs(download_limit)
            self.logger.info(f"Step 3 completed: {download_stats}")
            
            # Step 4: Generate summary report
            summary_report = self.generate_summary_report()
            
            # Calculate total pipeline time
            pipeline_time = time.time() - pipeline_start_time
            
            # Final summary
            final_summary = {
                "pipeline_execution_time": pipeline_time,
                "extraction_stats": {
                    "announcements_extracted": len(announcements)
                },
                "processing_stats": processing_stats,
                "download_stats": download_stats,
                "summary_report": summary_report
            }
            
            self.logger.info("=" * 60)
            self.logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            self.logger.info(f"Total execution time: {pipeline_time:.2f} seconds")
            self.logger.info(f"Announcements processed: {processing_stats['processed']}")
            self.logger.info(f"PDFs downloaded: {download_stats.get('successful', 0)}")
            self.logger.info("=" * 60)
            
            return final_summary
            
        except Exception as e:
            pipeline_time = time.time() - pipeline_start_time
            self.logger.error("=" * 60)
            self.logger.error("PIPELINE FAILED")
            self.logger.error(f"Execution time before failure: {pipeline_time:.2f} seconds")
            self.logger.error(f"Error: {e}")
            self.logger.error("=" * 60)
            self.error_tracker.log_error(e, "Full pipeline execution", "pipeline")
            raise
    
    def cleanup(self):
        """Cleanup resources"""
        
        try:
            if self.scraper:
                self.scraper.close()
            if self.pdf_manager:
                self.pdf_manager.close()
            if self.db_manager:
                self.db_manager.close()
            
            self.logger.info("Resources cleaned up successfully")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(description="BSE Announcements Extractor & Insights Platform")
    
    parser.add_argument("--config", type=str, help="Path to configuration file")
    parser.add_argument("--start-date", type=str, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", type=str, help="End date (YYYY-MM-DD)")
    parser.add_argument("--download-limit", type=int, help="Limit number of PDFs to download")
    parser.add_argument("--extract-only", action="store_true", help="Only extract announcements, don't download PDFs")
    parser.add_argument("--no-parallel", action="store_true", help="Disable parallel fetching (use sequential)")
    parser.add_argument("--max-workers", type=int, default=8, help="Maximum parallel workers (default: 8)")
    parser.add_argument("--force-download-all", action="store_true", help="Force download PDFs for all announcements in date range, not just unprocessed")
    
    args = parser.parse_args()
    
    # Parse dates
    start_date = None
    end_date = None
    
    if args.start_date:
        try:
            start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Invalid start date format: {args.start_date}. Use YYYY-MM-DD")
            sys.exit(1)
    
    if args.end_date:
        try:
            end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
        except ValueError:
            print(f"Invalid end date format: {args.end_date}. Use YYYY-MM-DD")
            sys.exit(1)
    
    # Initialize orchestrator
    orchestrator = None
    
    try:
        orchestrator = BSEExtractorOrchestrator(args.config)
        
        # Determine parallel processing settings
        use_parallel = not args.no_parallel
        max_workers = max(1, min(args.max_workers, 16))  # Clamp between 1 and 16
        
        if args.extract_only:
            # Extract only mode
            orchestrator.initialize_components()
            announcements = orchestrator.extract_announcements(
                start_date, end_date, parallel=use_parallel, max_workers=max_workers
            )
            processing_stats = orchestrator.process_and_store_announcements(announcements)
            print(f"Extraction completed: {processing_stats}")
        else:
            # Full pipeline
            result = orchestrator.run_full_pipeline(
                start_date=start_date,
                end_date=end_date,
                download_limit=args.download_limit,
                parallel=use_parallel,
                max_workers=max_workers,
                force_download_all=args.force_download_all
            )
            print("Pipeline completed successfully!")
            print(f"Processing stats: {result['processing_stats']}")
            print(f"Download stats: {result['download_stats']}")
        
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
    
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
    
    finally:
        if orchestrator:
            orchestrator.cleanup()


if __name__ == "__main__":
    main()
