"""
Enhanced PDF Download and Storage Manager
Provides organized folder structure based on categories, companies, and dates
"""

import os
import requests
import logging
import hashlib
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, List
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, unquote

from ..database.models import AnnouncementData
from ..utils.category_manager import CategoryManager, CategoryType

logger = logging.getLogger(__name__)


class EnhancedPDFDownloadManager:
    """Enhanced PDF manager with organized folder structure and category management"""
    
    def __init__(self, config: Dict, category_manager: CategoryManager):
        """Initialize enhanced PDF manager"""
        self.config = config
        self.category_manager = category_manager
        self.storage_config = config['storage']
        self.scraping_config = config['scraping']
        
        # Setup storage paths
        self.base_path = Path(self.storage_config['pdf_base_path'])
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Folder organization settings
        self.folder_config = self.storage_config.get('folder_structure', {})
        self.organize_by_tier = self.folder_config.get('organize_by_tier', True)
        self.organize_by_category_group = self.folder_config.get('organize_by_category_group', True)
        self.organize_by_subcategory = self.folder_config.get('organize_by_subcategory', True)
        self.organize_by_company = self.folder_config.get('organize_by_company', True)
        self.organize_by_date = self.folder_config.get('organize_by_date', False)  # Disabled
        self.embed_date_in_filename = self.folder_config.get('embed_date_in_filename', True)
        self.date_format = self.folder_config.get('date_format', '%Y%m%d')  # YYYYMMDD for filenames
        
        # Download settings
        self.max_file_size = self.storage_config.get('max_file_size_mb', 50) * 1024 * 1024
        self.allowed_extensions = self.storage_config.get('allowed_extensions', ['.pdf', '.xbrl', '.xml'])
        self.concurrent_downloads = self.scraping_config.get('concurrent_downloads', 5)
        
        # Backup settings
        self.backup_config = self.storage_config.get('backup', {})
        self.backup_enabled = self.backup_config.get('enabled', False)
        self.retention_days = self.backup_config.get('retention_days', 90)
        
        # Setup download session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/pdf,application/xbrl+xml,application/xml,*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        })
    
    def get_organized_storage_path(self, announcement: AnnouncementData, 
                                 category_type: CategoryType = None) -> Path:
        """
        Generate organized storage path based on configuration
        
        Args:
            announcement: AnnouncementData object
            category_type: Classified category type
            
        Returns:
            Path object for organized storage location
        """
        path_components = [self.base_path]
        
        # NEW TIER-BASED STRUCTURE: Tier > Category_Group > Subcategory > Company
        
        # 1. Add Tier folder (Gold/Silver)
        if self.folder_config.get('organize_by_tier', True):
            tier_folder = self._get_tier_folder(announcement.SUB_CATEGORY)
            path_components.append(tier_folder)
        
        # 2. Add Category Group folder
        if self.folder_config.get('organize_by_category_group', True):
            category_group_folder = self._get_category_group_folder(announcement.SUB_CATEGORY)
            path_components.append(category_group_folder)
        
        # 3. Add Subcategory folder
        if self.folder_config.get('organize_by_subcategory', True):
            subcategory_folder = self._sanitize_folder_name(
                announcement.SUB_CATEGORY or "General"
            )
            path_components.append(subcategory_folder)
        
        # 4. Add Company folder
        if self.organize_by_company:
            company_folder = self._sanitize_folder_name(
                announcement.COMPANY_NAME or "Unknown_Company"
            )
            path_components.append(company_folder)
        
        # Create the full path
        storage_path = Path(*path_components)
        
        # Ensure path length doesn't exceed Windows limits (260 characters)
        if len(str(storage_path)) > 240:  # Leave room for filename
            storage_path = self._truncate_path(storage_path)
        
        # Create directories
        try:
            storage_path.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            logger.error(f"Error creating storage path {storage_path}: {e}")
            # Fallback to simple structure
            storage_path = self.base_path / "fallback"
            storage_path.mkdir(parents=True, exist_ok=True)
        
        return storage_path
    
    def _extract_date_from_announcement(self, announcement: AnnouncementData) -> str:
        """Extract date string from announcement for folder organization"""
        if announcement.EX_DATE:
            try:
                date_obj = datetime.strptime(announcement.EX_DATE, '%m/%d/%Y %I:%M:%S %p')
                return date_obj.strftime('%Y-%m-%d')
            except ValueError:
                pass
        
        return datetime.now().strftime('%Y-%m-%d')
    
    def _get_date_folder(self, announcement: AnnouncementData) -> str:
        """Get date folder based on announcement date"""
        if announcement.EX_DATE:
            try:
                date_obj = datetime.strptime(announcement.EX_DATE, '%m/%d/%Y %I:%M:%S %p')
                return date_obj.strftime(self.date_format)
            except ValueError:
                pass
        
        return datetime.now().strftime(self.date_format)
    
    def _truncate_path(self, path: Path) -> Path:
        """Truncate path components to fit within Windows path limits"""
        parts = list(path.parts)
        truncated_parts = []
        
        for part in parts:
            if len(part) > 50:  # Truncate long folder names
                truncated_part = part[:47] + "..."
            else:
                truncated_part = part
            truncated_parts.append(truncated_part)
        
        return Path(*truncated_parts)
    
    def _sanitize_folder_name(self, name: str) -> str:
        """Sanitize string for use as folder name"""
        if not name:
            return "Unknown"
        
        # Remove or replace invalid characters for Windows
        invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        sanitized = name
        
        for char in invalid_chars:
            sanitized = sanitized.replace(char, '_')
        
        # Replace multiple spaces with single underscore
        sanitized = ' '.join(sanitized.split())
        sanitized = sanitized.replace(' ', '_')
        
        # Remove multiple underscores
        while '__' in sanitized:
            sanitized = sanitized.replace('__', '_')
        
        # Remove leading/trailing underscores and dots
        sanitized = sanitized.strip('_.')
        
        # Limit length
        if len(sanitized) > 50:
            sanitized = sanitized[:47] + "..."
        
        return sanitized or "Unknown"
    
    def _get_tier_folder(self, subcategory: str) -> str:
        """Determine tier folder based on subcategory"""
        gold_tier_categories = {
            "Award of Order / Receipt of Order",
            "Agreements, Contracts, Arrangements, MOU",
            "Joint Venture",
            "Acquisition",
            "Amalgamation",
            "Merger",
            "De-merger",
            "Scheme of Arrangement",
            "Slump Sale",
            "Sale or disposal",
            "Diversification / Disinvestment",
            "Restructuring / Other Restructuring",
            "Press Release / Media Release",
            "Update-Acquisition/Scheme/Sale/Disposal/Reg30"
        }
        
        if subcategory in gold_tier_categories:
            return "🏆_GOLD_TIER"
        else:
            return "🥈_SILVER_TIER"
    
    def _get_category_group_folder(self, subcategory: str) -> str:
        """Determine category group folder based on subcategory"""
        category_groups = {
            # Gold Tier Groups
            "Contracts_and_Orders": {
                "Award of Order / Receipt of Order",
                "Agreements, Contracts, Arrangements, MOU",
                "Joint Venture"
            },
            "Mergers_Acquisitions_Restructuring": {
                "Acquisition",
                "Amalgamation",
                "Merger",
                "De-merger",
                "Scheme of Arrangement",
                "Slump Sale",
                "Sale or disposal",
                "Diversification / Disinvestment",
                "Restructuring / Other Restructuring"
            },
            "Updates_and_Announcements": {
                "Press Release / Media Release",
                "Update-Acquisition/Scheme/Sale/Disposal/Reg30"
            },
            # Silver Tier Groups
            "Fundraising_Activities": {
                "Raising of Funds",
                "Qualified Institutional Placement (QIP)",
                "Allotment of Equity Shares / Warrants",
                "Issue of Securities / Debt Securities / FCCBs"
            },
            "Strategic_Direction_Planning": {
                "Analyst / Investor Meet",
                "Investor Presentation / Earnings Call Transcript",
                "Utilisation of Funds",
                "Change in Management Control"
            },
            "Credit_Financial_Health": {
                "Credit Rating"
            }
        }
        
        for group_name, categories in category_groups.items():
            if subcategory in categories:
                return group_name
        
        return "Other_Categories"
    
    def generate_enhanced_filename(self, announcement: AnnouncementData,
                                 category_type: CategoryType = None) -> str:
        """
        Generate enhanced filename with category information
        
        Args:
            announcement: AnnouncementData object
            category_type: Classified category type
            
        Returns:
            Enhanced filename
        """
        # Extract date - use configured format for embedding in filename
        date_format = self.folder_config.get('date_format', '%Y%m%d')
        if announcement.EX_DATE:
            try:
                date_obj = datetime.strptime(announcement.EX_DATE, '%m/%d/%Y %I:%M:%S %p')
                date_str = date_obj.strftime(date_format)
            except ValueError:
                date_str = datetime.now().strftime(date_format)
        else:
            date_str = datetime.now().strftime(date_format)
        
        # Get category prefix
        category_prefix = "GEN"  # General default
        if category_type:
            for metadata in self.category_manager.categories.values():
                if metadata.type == category_type:
                    category_prefix = metadata.folder_prefix
                    break
        
        # Clean company name (short version for filename)
        company_name = self._sanitize_folder_name(
            announcement.COMPANY_NAME or "Unknown"
        )[:15]  # Very short for filename
        
        # News ID for uniqueness
        news_id = (announcement.NEWSID or "no_id")[:10]
        
        # Get file extension
        original_filename = announcement.ATTACHMENTNAME or ""
        ext = Path(original_filename).suffix.lower()
        if ext not in self.allowed_extensions:
            ext = '.pdf'  # Default
        
        # Create filename: CATEGORY_DATE_COMPANY_NEWSID.ext
        filename_parts = [
            category_prefix,
            date_str,
            company_name,
            news_id
        ]
        
        filename = "_".join(part for part in filename_parts if part) + ext
        
        # Ensure filename isn't too long
        if len(filename) > 100:
            # Truncate company name further if needed
            company_name = company_name[:8]
            filename_parts[2] = company_name
            filename = "_".join(part for part in filename_parts if part) + ext
        
        return filename
    
    def download_pdf(self, pdf_url: str, announcement: AnnouncementData,
                    category_type: CategoryType = None,
                    timeout: int = 30) -> Tuple[bool, Optional[str], Optional[Dict]]:
        """
        Enhanced PDF download with organized storage
        
        Args:
            pdf_url: URL to download
            announcement: AnnouncementData object
            category_type: Classified category type for organization
            timeout: Request timeout in seconds
            
        Returns:
            Tuple of (success, file_path, metadata)
        """
        if not pdf_url:
            return False, None, {"error": "No PDF URL provided"}
        
        metadata = {
            "url": pdf_url,
            "announcement_id": announcement.NEWSID,
            "category_type": category_type.value if category_type else None,
            "start_time": time.time()
        }
        
        try:
            # Generate enhanced filename and storage path
            filename = self.generate_enhanced_filename(announcement, category_type)
            storage_path = self.get_organized_storage_path(announcement, category_type)
            file_path = storage_path / filename
            
            # Check if file already exists
            if file_path.exists():
                file_size = file_path.stat().st_size
                if file_size > 0:  # Valid file
                    logger.info(f"PDF already exists: {file_path} ({file_size:,} bytes)")
                    metadata.update({
                        "file_size": file_size,
                        "status": "already_exists",
                        "download_time": 0,
                        "file_path": str(file_path)
                    })
                    return True, str(file_path), metadata
                else:
                    # Remove zero-byte file
                    file_path.unlink()
            
            # Start download
            logger.info(f"Downloading PDF: {pdf_url} -> {file_path}")
            
            response = self.session.get(pdf_url, timeout=timeout, stream=True)
            response.raise_for_status()
            
            # Validate response
            content_type = response.headers.get('content-type', '').lower()
            if 'html' in content_type:
                # Likely an error page
                return False, None, {
                    "error": f"Received HTML content instead of PDF from {pdf_url}",
                    "content_type": content_type
                }
            
            # Check file size from headers
            content_length = response.headers.get('content-length')
            if content_length:
                file_size = int(content_length)
                if file_size > self.max_file_size:
                    return False, None, {
                        "error": f"File too large: {file_size:,} bytes (max: {self.max_file_size:,})"
                    }
                metadata["expected_size"] = file_size
            
            # Download and save file
            downloaded_size = 0
            hash_md5 = hashlib.md5()
            
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:  # Filter out keep-alive chunks
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        hash_md5.update(chunk)
                        
                        # Check size during download
                        if downloaded_size > self.max_file_size:
                            f.close()
                            file_path.unlink()  # Delete incomplete file
                            return False, None, {
                                "error": f"File size exceeded during download: {downloaded_size:,} bytes"
                            }
            
            # Verify download
            if downloaded_size == 0:
                file_path.unlink()
                return False, None, {"error": "Downloaded file is empty"}
            
            # Update metadata
            download_time = time.time() - metadata["start_time"]
            metadata.update({
                "file_size": downloaded_size,
                "file_hash": hash_md5.hexdigest(),
                "download_time": download_time,
                "status": "downloaded",
                "file_path": str(file_path)
            })
            
            logger.info(f"Successfully downloaded PDF: {file_path} ({downloaded_size:,} bytes, {download_time:.2f}s)")
            
            # Create backup if enabled
            if self.backup_enabled:
                self._create_backup(file_path, metadata)
            
            return True, str(file_path), metadata
            
        except requests.exceptions.Timeout:
            return False, None, {"error": f"Download timeout after {timeout} seconds"}
        
        except requests.exceptions.RequestException as e:
            return False, None, {"error": f"Request error: {str(e)}"}
        
        except IOError as e:
            return False, None, {"error": f"File I/O error: {str(e)}"}
        
        except Exception as e:
            logger.error(f"Unexpected error downloading PDF from {pdf_url}: {e}")
            return False, None, {"error": f"Unexpected error: {str(e)}"}
    
    def _create_backup(self, file_path: Path, metadata: Dict):
        """Create backup of downloaded file"""
        try:
            backup_dir = self.base_path / "backups" / datetime.now().strftime('%Y%m%d')
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            backup_file = backup_dir / file_path.name
            
            # Copy file to backup location
            import shutil
            shutil.copy2(file_path, backup_file)
            
            # Save metadata
            metadata_file = backup_file.with_suffix('.json')
            import json
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2, default=str)
            
            logger.debug(f"Created backup: {backup_file}")
            
        except Exception as e:
            logger.error(f"Failed to create backup for {file_path}: {e}")
    
    def batch_download(self, download_list: List[Tuple[str, AnnouncementData, CategoryType]], 
                      max_workers: int = None) -> Dict[str, List]:
        """
        Download multiple PDFs concurrently with enhanced organization
        
        Args:
            download_list: List of (url, announcement, category_type) tuples
            max_workers: Maximum number of concurrent downloads
            
        Returns:
            Dictionary with results categorized by success/failure
        """
        max_workers = max_workers or self.concurrent_downloads
        results = {
            "successful": [],
            "failed": [],
            "skipped": []
        }
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all download tasks
            future_to_data = {}
            for url, announcement, category_type in download_list:
                future = executor.submit(
                    self.download_pdf, url, announcement, category_type
                )
                future_to_data[future] = (url, announcement, category_type)
            
            # Process completed downloads
            for future in as_completed(future_to_data):
                url, announcement, category_type = future_to_data[future]
                
                try:
                    success, file_path, metadata = future.result()
                    
                    result_data = {
                        "url": url,
                        "announcement_id": announcement.NEWSID,
                        "company_name": announcement.COMPANY_NAME,
                        "category": category_type.value if category_type else "Unknown",
                        "file_path": file_path,
                        "metadata": metadata
                    }
                    
                    if success:
                        if metadata and metadata.get("status") == "already_exists":
                            results["skipped"].append(result_data)
                        else:
                            results["successful"].append(result_data)
                    else:
                        results["failed"].append(result_data)
                        
                except Exception as e:
                    results["failed"].append({
                        "url": url,
                        "announcement_id": announcement.NEWSID,
                        "error": f"Task execution error: {str(e)}"
                    })
        
        return results
    
    def get_storage_statistics(self) -> Dict[str, any]:
        """Get comprehensive storage statistics"""
        stats = {
            "total_files": 0,
            "total_size_bytes": 0,
            "total_size_mb": 0.0,
            "categories": {},
            "file_types": {},
            "largest_files": [],
            "recent_downloads": []
        }
        
        try:
            # Walk through all storage directories
            for root, dirs, files in os.walk(self.base_path):
                for file in files:
                    if file.endswith('.json'):  # Skip metadata files
                        continue
                        
                    file_path = Path(root) / file
                    file_size = file_path.stat().st_size
                    file_ext = file_path.suffix.lower()
                    
                    # Update totals
                    stats["total_files"] += 1
                    stats["total_size_bytes"] += file_size
                    
                    # Update file type stats
                    stats["file_types"][file_ext] = stats["file_types"].get(file_ext, 0) + 1
                    
                    # Track category stats
                    category_path = Path(root).relative_to(self.base_path)
                    category = str(category_path.parts[0]) if category_path.parts else "Unknown"
                    
                    if category not in stats["categories"]:
                        stats["categories"][category] = {"files": 0, "size_bytes": 0}
                    
                    stats["categories"][category]["files"] += 1
                    stats["categories"][category]["size_bytes"] += file_size
                    
                    # Track largest files
                    stats["largest_files"].append({
                        "file": str(file_path),
                        "size_bytes": file_size,
                        "size_mb": file_size / (1024 * 1024)
                    })
            
            # Sort and limit largest files
            stats["largest_files"].sort(key=lambda x: x["size_bytes"], reverse=True)
            stats["largest_files"] = stats["largest_files"][:10]
            
            # Calculate total size in MB
            stats["total_size_mb"] = stats["total_size_bytes"] / (1024 * 1024)
            
            # Add size in MB for categories
            for category_stats in stats["categories"].values():
                category_stats["size_mb"] = category_stats["size_bytes"] / (1024 * 1024)
            
        except Exception as e:
            logger.error(f"Error generating storage statistics: {e}")
            stats["error"] = str(e)
        
        return stats
    
    def cleanup_old_backups(self):
        """Clean up old backup files based on retention policy"""
        if not self.backup_enabled:
            return
        
        try:
            backup_dir = self.base_path / "backups"
            if not backup_dir.exists():
                return
            
            cutoff_date = datetime.now() - timedelta(days=self.retention_days)
            
            for backup_folder in backup_dir.iterdir():
                if backup_folder.is_dir():
                    try:
                        folder_date = datetime.strptime(backup_folder.name, '%Y%m%d')
                        if folder_date < cutoff_date:
                            import shutil
                            shutil.rmtree(backup_folder)
                            logger.info(f"Removed old backup folder: {backup_folder}")
                    except (ValueError, OSError) as e:
                        logger.warning(f"Error processing backup folder {backup_folder}: {e}")
            
        except Exception as e:
            logger.error(f"Error cleaning up old backups: {e}")
    
    def close(self):
        """Close the download session"""
        if self.session:
            self.session.close()
