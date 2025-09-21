"""
PDF download and storage management for BSE announcements
"""

import os
import requests
import logging
import hashlib
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, unquote

from ..database.models import AnnouncementData
from ..utils.company_name_extractor import CompanyNameExtractor, CompanyInfo

logger = logging.getLogger(__name__)


class PDFDownloadManager:
    """Manages PDF downloads and storage with proper organization"""
    
    def __init__(self, config: dict):
        """Initialize PDF manager with configuration"""
        self.config = config
        self.storage_config = config['storage']
        self.scraping_config = config['scraping']
        
        # Setup storage paths
        self.base_path = Path(self.storage_config['pdf_base_path'])
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Download settings
        self.max_file_size = self.storage_config.get('max_file_size_mb', 50) * 1024 * 1024  # Convert to bytes
        self.allowed_extensions = self.storage_config.get('allowed_extensions', ['.pdf', '.xbrl', '.xml'])
        self.concurrent_downloads = self.scraping_config.get('concurrent_downloads', 5)
        
        # Initialize company name extractor
        self.company_extractor = CompanyNameExtractor()
        
        # Setup session for downloads
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def generate_pdf_filename(self, announcement: AnnouncementData, company_info: Optional[CompanyInfo] = None) -> str:
        """
        Generate proper filename for PDF storage using extracted company information
        
        Args:
            announcement: AnnouncementData object
            company_info: Extracted company information
            
        Returns:
            Sanitized filename
        """
        
        # Extract date for filename
        date_str = "unknown_date"
        if announcement.EX_DATE:
            try:
                date_obj = datetime.strptime(announcement.EX_DATE, '%m/%d/%Y %I:%M:%S %p')
                date_str = date_obj.strftime('%Y%m%d')
            except ValueError:
                date_str = "invalid_date"
        
        # Use extracted company information if available
        if company_info:
            company_name = self._sanitize_filename(company_info.company_name)
            bse_code = company_info.bse_code
        else:
            # Fallback to original company name
            company_name = self._sanitize_filename(announcement.COMPANY_NAME or "unknown_company")
            bse_code = "000000"
        
        # Get original filename extension
        original_filename = announcement.ATTACHMENTNAME or ""
        ext = Path(original_filename).suffix.lower()
        
        if ext not in self.allowed_extensions:
            ext = '.pdf'  # Default extension
        
        # Generate category prefix for filename
        category_prefix = self._get_category_prefix(announcement.SUB_CATEGORY)
        
        # Create filename: PREFIX_DATE_CompanyName_ID.ext
        filename_parts = [
            category_prefix,
            date_str,
            company_name[:30],  # Company name (cleaned)
            (announcement.NEWSID or "no_id").replace("_", "")[:12]  # News ID without underscores
        ]
        
        filename = "_".join(part for part in filename_parts if part) + ext
        
        return filename
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe storage"""
        if not filename:
            return "unnamed"
        
        # Replace problematic characters
        replacements = {
            ' ': '_',
            '/': '_',
            '\\': '_',
            ':': '_',
            '*': '_',
            '?': '_',
            '"': '_',
            '<': '_',
            '>': '_',
            '|': '_',
            '\n': '_',
            '\r': '_',
            '\t': '_',
        }
        
        sanitized = filename
        for char, replacement in replacements.items():
            sanitized = sanitized.replace(char, replacement)
        
        # Remove multiple underscores
        while '__' in sanitized:
            sanitized = sanitized.replace('__', '_')
        
        # Remove leading/trailing underscores
        sanitized = sanitized.strip('_')
        
        return sanitized or "unnamed"
    
    def _get_tier_and_category_group(self, subcategory: str) -> Tuple[str, str]:
        """
        Determine tier and category group based on subcategory
        
        Args:
            subcategory: The subcategory string
            
        Returns:
            Tuple of (tier_folder, category_group_folder)
        """
        
        # GOLD TIER categories
        gold_tier_mapping = {
            # Contracts & Orders
            "Award of Order / Receipt of Order": ("🏆_GOLD_TIER", "Contracts_and_Orders"),
            "Agreements, Contracts, Arrangements, MOU": ("🏆_GOLD_TIER", "Contracts_and_Orders"),
            "Joint Venture": ("🏆_GOLD_TIER", "Contracts_and_Orders"),
            
            # Mergers, Acquisitions & Restructuring
            "Acquisition": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Amalgamation": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Merger": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "De-merger": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Scheme of Arrangement": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Slump Sale": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Sale or disposal": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Diversification / Disinvestment": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            "Restructuring / Other Restructuring": ("🏆_GOLD_TIER", "Mergers_Acquisitions_Restructuring"),
            
            # Updates & Announcements
            "Press Release / Media Release": ("🏆_GOLD_TIER", "Updates_and_Announcements"),
            "Update-Acquisition/Scheme/Sale/Disposal/Reg30": ("🏆_GOLD_TIER", "Updates_and_Announcements"),
        }
        
        # SILVER TIER categories
        silver_tier_mapping = {
            # Fundraising Activities
            "Raising of Funds": ("🥈_SILVER_TIER", "Fundraising_Activities"),
            "Qualified Institutional Placement (QIP)": ("🥈_SILVER_TIER", "Fundraising_Activities"),
            "Allotment of Equity Shares / Warrants": ("🥈_SILVER_TIER", "Fundraising_Activities"),
            "Issue of Securities / Debt Securities / FCCBs": ("🥈_SILVER_TIER", "Fundraising_Activities"),
            
            # Strategic Direction & Planning
            "Analyst / Investor Meet": ("🥈_SILVER_TIER", "Strategic_Direction_Planning"),
            "Investor Presentation / Earnings Call Transcript": ("🥈_SILVER_TIER", "Strategic_Direction_Planning"),
            "Utilisation of Funds": ("🥈_SILVER_TIER", "Strategic_Direction_Planning"),
            "Change in Management Control": ("🥈_SILVER_TIER", "Strategic_Direction_Planning"),
            
            # Credit & Financial Health
            "Credit Rating": ("🥈_SILVER_TIER", "Credit_Financial_Health"),
        }
        
        # Check Gold tier first
        if subcategory in gold_tier_mapping:
            return gold_tier_mapping[subcategory]
        
        # Check Silver tier
        if subcategory in silver_tier_mapping:
            return silver_tier_mapping[subcategory]
        
        # Default fallback
        return ("🏆_GOLD_TIER", "Updates_and_Announcements")
    
    def _get_category_prefix(self, subcategory: str) -> str:
        """
        Get category prefix for filename based on subcategory
        
        Args:
            subcategory: The subcategory string
            
        Returns:
            Category prefix for filename
        """
        
        prefix_mapping = {
            # Contracts & Orders (Gold Tier)
            "Award of Order / Receipt of Order": "ORDER",
            "Agreements, Contracts, Arrangements, MOU": "CONTRACT",
            "Joint Venture": "JV",
            
            # Mergers, Acquisitions & Restructuring (Gold Tier)
            "Acquisition": "ACQ",
            "Amalgamation": "AMAL",
            "Merger": "MERGER",
            "De-merger": "DEMERGER",
            "Scheme of Arrangement": "SCHEME",
            "Slump Sale": "SLUMP",
            "Sale or disposal": "DISPOSAL",
            "Diversification / Disinvestment": "DIVEST",
            "Restructuring / Other Restructuring": "RESTRUCT",
            
            # Updates & Announcements (Gold Tier)
            "Press Release / Media Release": "PRESS",
            "Update-Acquisition/Scheme/Sale/Disposal/Reg30": "UPDATE",
            
            # Fundraising Activities (Silver Tier)
            "Raising of Funds": "FUND",
            "Qualified Institutional Placement (QIP)": "QIP",
            "Allotment of Equity Shares / Warrants": "ALLOT",
            "Issue of Securities / Debt Securities / FCCBs": "ISSUE",
            
            # Strategic Direction & Planning (Silver Tier)
            "Analyst / Investor Meet": "MEET",
            "Investor Presentation / Earnings Call Transcript": "PRESENT",
            "Utilisation of Funds": "UTILIZE",
            "Change in Management Control": "MGMT",
            
            # Credit & Financial Health (Silver Tier)
            "Credit Rating": "RATE",
        }
        
        return prefix_mapping.get(subcategory, "GEN")
    
    def _get_main_category(self, subcategory: str) -> str:
        """
        Get main category folder based on subcategory
        This can be customized based on your specific category requirements
        
        Args:
            subcategory: The subcategory string
            
        Returns:
            Main category folder name
        """
        
        # Default mapping - you can modify these categories as needed
        category_mapping = {
            # Financial Categories
            "Credit Rating": "Financial",
            "Raising of Funds": "Financial",
            "Qualified Institutional Placement (QIP)": "Financial",
            "Allotment of Equity Shares / Warrants": "Financial",
            "Issue of Securities / Debt Securities / FCCBs": "Financial",
            "Utilisation of Funds": "Financial",
            
            # Business Operations Categories
            "Award of Order / Receipt of Order": "Business_Operations",
            "Agreements, Contracts, Arrangements, MOU": "Business_Operations",
            "Joint Venture": "Business_Operations",
            
            # Corporate Actions Categories
            "Acquisition": "Corporate_Actions",
            "Amalgamation": "Corporate_Actions",
            "Merger": "Corporate_Actions",
            "De-merger": "Corporate_Actions",
            "Scheme of Arrangement": "Corporate_Actions",
            "Slump Sale": "Corporate_Actions",
            "Sale or disposal": "Corporate_Actions",
            "Diversification / Disinvestment": "Corporate_Actions",
            "Restructuring / Other Restructuring": "Corporate_Actions",
            "Change in Management Control": "Corporate_Actions",
            
            # Communications Categories
            "Press Release / Media Release": "Communications",
            "Update-Acquisition/Scheme/Sale/Disposal/Reg30": "Communications",
            "Analyst / Investor Meet": "Communications",
            "Investor Presentation / Earnings Call Transcript": "Communications",
        }
        
        return category_mapping.get(subcategory, "General")
    
    def get_storage_path(self, announcement: AnnouncementData, company_info: Optional[CompanyInfo] = None) -> Path:
        """
        Get storage path for announcement PDF using tier-based structure with enhanced company information
        
        Structure: base/BSE_Category/Category_Group/🏆_GOLD_TIER or 🥈_SILVER_TIER/Subcategory/Company_Name/
        
        Args:
            announcement: AnnouncementData object
            company_info: Extracted company information
            
        Returns:
            Path object for storage location
        """
        
        subcategory = announcement.SUB_CATEGORY or "unknown_subcategory"
        
        # Get BSE category (Company Update, Board Meeting, etc.) - default to Company Update for now
        bse_category = announcement.CATEGORY or "Company Update"
        bse_category_folder = self._sanitize_filename(bse_category.replace('/', '_').replace(' ', '_'))
        
        # Determine tier and category group based on subcategory
        tier_folder, category_group_folder = self._get_tier_and_category_group(subcategory)
        
        # Sanitize subcategory folder name
        subcategory_folder = self._sanitize_filename(subcategory.replace('/', '_').replace(' ', '_'))
        
        # Create company folder using extracted information (just company name, clean and proper)
        if company_info and company_info.confidence_score > 0.7:
            company_folder_name = company_info.company_name
        else:
            # Fallback: clean up the original company name
            company_folder_name = announcement.COMPANY_NAME or "Unknown_Company"
            # Try to clean up common patterns
            if ' - ' in company_folder_name and ' - ' in company_folder_name:
                # Extract just the company part if it looks like "Company Name - 123456 - ..."
                parts = company_folder_name.split(' - ')
                if len(parts) > 1 and parts[1].strip().isdigit():
                    company_folder_name = parts[0].strip()
        
        company_folder = self._sanitize_filename(company_folder_name[:50])  # Limit folder name length
        
        # Create path: base/bse_category/tier/category_group/subcategory/company/
        # Correct structure: Company_Update/🏆_GOLD_TIER/Contracts_and_Orders/Joint_Venture/Company_Name/
        storage_path = self.base_path / bse_category_folder / tier_folder / category_group_folder / subcategory_folder / company_folder
        storage_path.mkdir(parents=True, exist_ok=True)
        
        return storage_path
    
    def download_pdf(self, pdf_url: str, announcement: AnnouncementData, 
                    timeout: int = 30) -> Tuple[bool, Optional[str], Optional[Dict]]:
        """
        Download PDF file with enhanced company name extraction
        
        Args:
            pdf_url: URL to download
            announcement: AnnouncementData object
            timeout: Request timeout in seconds
            
        Returns:
            Tuple of (success, file_path, metadata)
        """
        
        if not pdf_url:
            return False, None, {"error": "No PDF URL provided"}
        
        try:
            # Extract company information from announcement title/subject
            title_to_extract = announcement.SUBJECT or ""
            company_info = None
            
            if title_to_extract:
                company_info = self.company_extractor.extract_company_info(title_to_extract)
                if company_info:
                    logger.info(f"Extracted company info: {company_info.company_name} ({company_info.bse_code})")
            
            # Generate filename and storage path using extracted info
            filename = self.generate_pdf_filename(announcement, company_info)
            storage_path = self.get_storage_path(announcement, company_info)
            file_path = storage_path / filename
            
            # Check if file already exists
            if file_path.exists():
                file_size = file_path.stat().st_size
                logger.info(f"PDF already exists: {file_path} ({file_size} bytes)")
                
                # Prepare metadata for existing file
                existing_metadata = {
                    "file_size": file_size,
                    "status": "already_exists",
                    "download_time": 0
                }
                
                # Add extracted company information to metadata
                if company_info:
                    existing_metadata.update({
                        "extracted_company_name": company_info.company_name,
                        "extracted_bse_code": company_info.bse_code,
                        "extraction_confidence": company_info.confidence_score
                    })
                
                return True, str(file_path), existing_metadata
            
            # Start download
            start_time = time.time()
            logger.info(f"Downloading PDF: {pdf_url} -> {file_path}")
            
            response = self.session.get(pdf_url, timeout=timeout, stream=True)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type and 'application/octet-stream' not in content_type:
                logger.warning(f"Unexpected content type: {content_type}")
            
            # Check file size
            content_length = response.headers.get('content-length')
            if content_length:
                file_size = int(content_length)
                if file_size > self.max_file_size:
                    return False, None, {
                        "error": f"File too large: {file_size} bytes (max: {self.max_file_size})"
                    }
            
            # Download and save
            total_size = 0
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        total_size += len(chunk)
                        
                        # Check size during download
                        if total_size > self.max_file_size:
                            f.close()
                            file_path.unlink()  # Delete partial file
                            return False, None, {
                                "error": f"File too large during download: {total_size} bytes"
                            }
            
            download_time = time.time() - start_time
            
            # Verify file was created and has content
            if not file_path.exists() or file_path.stat().st_size == 0:
                return False, None, {"error": "Downloaded file is empty or missing"}
            
            final_size = file_path.stat().st_size
            
            logger.info(f"Successfully downloaded PDF: {file_path} ({final_size} bytes in {download_time:.2f}s)")
            
            # Prepare metadata with company information
            metadata = {
                "file_size": final_size,
                "download_time": download_time,
                "status": "downloaded"
            }
            
            # Add extracted company information to metadata
            if company_info:
                metadata.update({
                    "extracted_company_name": company_info.company_name,
                    "extracted_bse_code": company_info.bse_code,
                    "extraction_confidence": company_info.confidence_score
                })
            
            return True, str(file_path), metadata
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error downloading {pdf_url}: {e}")
            return False, None, {"error": f"Request error: {str(e)}"}
        
        except Exception as e:
            logger.error(f"Unexpected error downloading {pdf_url}: {e}")
            return False, None, {"error": f"Unexpected error: {str(e)}"}
    
    def download_multiple_pdfs(self, pdf_urls_and_announcements: list, 
                             max_workers: Optional[int] = None) -> Dict:
        """
        Download multiple PDFs concurrently with enhanced error handling
        
        Args:
            pdf_urls_and_announcements: List of (pdf_url, announcement) tuples
            max_workers: Maximum number of concurrent downloads
            
        Returns:
            Dictionary with download results
        """
        
        if not pdf_urls_and_announcements:
            return {"total": 0, "successful": 0, "failed": 0, "results": []}
        
        max_workers = max_workers or min(self.concurrent_downloads, 10)  # Max 10 concurrent
        
        logger.info(f"Starting concurrent download of {len(pdf_urls_and_announcements)} PDFs with {max_workers} workers")
        
        results = {
            "total": len(pdf_urls_and_announcements),
            "successful": 0,
            "failed": 0,
            "results": []
        }
        
        def download_single_pdf(pdf_url, announcement):
            """Download a single PDF with error handling"""
            try:
                success, file_path, metadata = self.download_pdf(pdf_url, announcement)
                return {
                    "pdf_url": pdf_url,
                    "company_name": getattr(announcement, 'COMPANY_NAME', 'Unknown'),
                    "subject": getattr(announcement, 'SUBJECT', 'Unknown'),
                    "news_id": getattr(announcement, 'NEWSID', 'Unknown'),
                    "success": success,
                    "file_path": file_path,
                    "metadata": metadata
                }
            except Exception as e:
                logger.error(f"Error downloading {pdf_url}: {str(e)}")
                return {
                    "pdf_url": pdf_url,
                    "company_name": getattr(announcement, 'COMPANY_NAME', 'Unknown'),
                    "subject": getattr(announcement, 'SUBJECT', 'Unknown'),
                    "news_id": getattr(announcement, 'NEWSID', 'Unknown'),
                    "success": False,
                    "file_path": None,
                    "metadata": {"error": f"Download error: {str(e)}"}
                }
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all download tasks
            future_to_data = {}
            for pdf_url, announcement in pdf_urls_and_announcements:
                future = executor.submit(download_single_pdf, pdf_url, announcement)
                future_to_data[future] = (pdf_url, announcement)
            
            # Process completed downloads with progress tracking
            completed = 0
            for future in as_completed(future_to_data):
                try:
                    result = future.result(timeout=30)  # 30 second timeout per task
                    results["results"].append(result)
                    
                    if result["success"]:
                        results["successful"] += 1
                    else:
                        results["failed"] += 1
                    
                    completed += 1
                    if completed % 10 == 0:  # Progress update every 10 downloads
                        logger.info(f"Progress: {completed}/{len(pdf_urls_and_announcements)} PDFs processed")
                        
                except Exception as e:
                    pdf_url, announcement = future_to_data[future]
                    logger.error(f"Future error for {pdf_url}: {e}")
                    results["failed"] += 1
                    results["results"].append({
                        "pdf_url": pdf_url,
                        "success": False,
                        "error": f"Future error: {str(e)}"
                    })
        
        logger.info(f"Parallel download completed: {results['successful']} successful, {results['failed']} failed")
        return results
    
    def get_storage_statistics(self) -> Dict:
        """Get storage statistics"""
        
        stats = {
            "total_files": 0,
            "total_size_bytes": 0,
            "total_size_mb": 0.0,
            "categories": {},
            "companies": {},
            "file_types": {}
        }
        
        if not self.base_path.exists():
            return stats
        
        for file_path in self.base_path.rglob('*'):
            if file_path.is_file():
                try:
                    file_size = file_path.stat().st_size
                    stats["total_files"] += 1
                    stats["total_size_bytes"] += file_size
                    
                    # Get relative path parts
                    relative_path = file_path.relative_to(self.base_path)
                    parts = relative_path.parts
                    
                    # Count by category
                    if len(parts) > 0:
                        category = parts[0]
                        stats["categories"][category] = stats["categories"].get(category, 0) + 1
                    
                    # Count by company (assuming company is the 3rd level)
                    if len(parts) > 2:
                        company = parts[2]
                        stats["companies"][company] = stats["companies"].get(company, 0) + 1
                    
                    # Count by file type
                    ext = file_path.suffix.lower()
                    stats["file_types"][ext] = stats["file_types"].get(ext, 0) + 1
                    
                except Exception as e:
                    logger.warning(f"Error processing file {file_path}: {e}")
        
        stats["total_size_mb"] = stats["total_size_bytes"] / (1024 * 1024)
        
        return stats
    
    def update_announcement_with_company_info(self, announcement: AnnouncementData, company_info: CompanyInfo) -> AnnouncementData:
        """
        Update announcement data with extracted company information
        
        Args:
            announcement: Original announcement data
            company_info: Extracted company information
            
        Returns:
            Updated AnnouncementData object
        """
        
        # Create a copy of the announcement to avoid modifying the original
        updated_announcement = AnnouncementData(
            **{field: getattr(announcement, field) for field in announcement._fields}
        )
        
        # Update company name if extraction was successful and confident
        if company_info.confidence_score > 0.7:
            updated_announcement.COMPANY_NAME = company_info.company_name
            
            # Add BSE code to the SCRIP_CD if not already present
            if not updated_announcement.SCRIP_CD or updated_announcement.SCRIP_CD == "000000":
                updated_announcement.SCRIP_CD = company_info.bse_code
        
        return updated_announcement
    
    def batch_extract_company_info(self, announcements: list) -> Dict[str, CompanyInfo]:
        """
        Extract company information from multiple announcements
        
        Args:
            announcements: List of AnnouncementData objects
            
        Returns:
            Dictionary mapping news IDs to CompanyInfo objects
        """
        
        results = {}
        
        for announcement in announcements:
            title_to_extract = announcement.SUBJECT or announcement.HEADLINE or ""
            
            if title_to_extract:
                company_info = self.company_extractor.extract_company_info(title_to_extract)
                if company_info:
                    results[announcement.NEWSID] = company_info
        
        logger.info(f"Extracted company information for {len(results)} out of {len(announcements)} announcements")
        return results
    
    def cleanup_empty_directories(self):
        """Remove empty directories in storage path"""
        
        removed_count = 0
        
        # Walk the directory tree bottom-up
        for root, dirs, files in os.walk(self.base_path, topdown=False):
            for dir_name in dirs:
                dir_path = Path(root) / dir_name
                try:
                    # Try to remove if empty
                    if dir_path.exists() and not any(dir_path.iterdir()):
                        dir_path.rmdir()
                        removed_count += 1
                        logger.debug(f"Removed empty directory: {dir_path}")
                except OSError:
                    # Directory not empty or other error
                    pass
        
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} empty directories")
    
    def close(self):
        """Close the session"""
        self.session.close()
        logger.info("PDF download manager session closed")


class PDFValidator:
    """Validate downloaded PDF files"""
    
    @staticmethod
    def validate_pdf_file(file_path: Path) -> Tuple[bool, Dict]:
        """
        Validate PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (is_valid, validation_info)
        """
        
        validation_info = {
            "file_exists": False,
            "file_size": 0,
            "is_pdf": False,
            "readable": False,
            "pages": 0,
            "errors": []
        }
        
        try:
            # Check if file exists
            if not file_path.exists():
                validation_info["errors"].append("File does not exist")
                return False, validation_info
            
            validation_info["file_exists"] = True
            validation_info["file_size"] = file_path.stat().st_size
            
            # Check file size
            if validation_info["file_size"] == 0:
                validation_info["errors"].append("File is empty")
                return False, validation_info
            
            # Basic PDF header check
            with open(file_path, 'rb') as f:
                header = f.read(10)
                if header.startswith(b'%PDF'):
                    validation_info["is_pdf"] = True
                else:
                    validation_info["errors"].append("File does not have PDF header")
            
            # Try to read with PyMuPDF if available
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(str(file_path))
                validation_info["pages"] = doc.page_count
                validation_info["readable"] = True
                doc.close()
            except ImportError:
                # PyMuPDF not available, basic validation only
                if validation_info["is_pdf"]:
                    validation_info["readable"] = True
            except Exception as e:
                validation_info["errors"].append(f"PDF reading error: {str(e)}")
            
            # Determine overall validity
            is_valid = (
                validation_info["file_exists"] and
                validation_info["file_size"] > 0 and
                validation_info["is_pdf"] and
                len(validation_info["errors"]) == 0
            )
            
            return is_valid, validation_info
            
        except Exception as e:
            validation_info["errors"].append(f"Validation error: {str(e)}")
            return False, validation_info
