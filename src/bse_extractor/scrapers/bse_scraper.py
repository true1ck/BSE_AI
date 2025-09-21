"""
BSE API scraper for fetching company announcements
"""

import requests
import time
import logging
from datetime import datetime, timedelta, date
from typing import List, Dict, Optional, Tuple
from urllib.parse import urljoin, quote
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from ..database.models import AnnouncementData

logger = logging.getLogger(__name__)


class BSEScraper:
    """BSE API scraper for fetching announcements"""
    
    def __init__(self, config: dict):
        """Initialize BSE scraper with configuration"""
        self.config = config
        self.bse_config = config['bse_api']
        self.scraping_config = config['scraping']
        self.session = requests.Session()
        
        # Set headers
        self.session.headers.update(self.bse_config['headers'])
        
        # Request settings
        self.timeout = self.bse_config.get('timeout', 15)
        self.max_retries = self.bse_config.get('max_retries', 3)
        self.retry_delay = self.bse_config.get('retry_delay', 5)
        self.delay_between_requests = self.scraping_config.get('delay_between_requests', 1)
    
    def fetch_announcements(self, 
                          start_date: Optional[date] = None,
                          end_date: Optional[date] = None,
                          category: str = "Company Update",
                          subcategory: str = "Award of Order / Receipt of Order") -> List[AnnouncementData]:
        """
        Fetch company announcements from BSE API with pagination
        
        Args:
            start_date: Start date for fetching announcements
            end_date: End date for fetching announcements  
            category: Announcement category
            subcategory: Announcement subcategory
            
        Returns:
            List of AnnouncementData objects
        """
        
        # Set default date range
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=self.scraping_config.get('default_days_back', 7))
        
        logger.info(f"Fetching BSE announcements from {start_date} to {end_date}")
        logger.info(f"Category: {category}, Subcategory: {subcategory}")
        
        # Format dates for API
        end_date_str = end_date.strftime('%Y%m%d')
        start_date_str = start_date.strftime('%Y%m%d')
        
        all_announcements = []
        page = 1
        total_pages_fetched = 0
        
        while True:
            try:
                # Prepare request parameters
                params = {
                    "pageno": str(page),
                    "strCat": category,
                    "strPrevDate": start_date_str,
                    "strScrip": "",
                    "strSearch": "P",
                    "strToDate": end_date_str,
                    "strType": "C",
                    "subcategory": subcategory
                }
                
                logger.debug(f"Fetching page {page} with params: {params}")
                
                # Make API request with retries
                response_data = self._make_request_with_retries(
                    self.bse_config['base_url'], 
                    params
                )
                
                if not response_data:
                    logger.warning(f"No data received for page {page}")
                    break
                
                # Extract table data
                json_data = response_data.get("Table", [])
                
                if not json_data:
                    logger.info(f"No more data found at page {page}. Total pages fetched: {total_pages_fetched}")
                    break
                
                # Convert to AnnouncementData objects and fix subcategory 
                page_announcements = []
                for item in json_data:
                    # Create AnnouncementData object
                    announcement = AnnouncementData(**item)
                    # Override the generic subcategory with the actual one used in the request
                    announcement.SUB_CATEGORY = subcategory
                    page_announcements.append(announcement)
                
                all_announcements.extend(page_announcements)
                
                logger.info(f"Fetched {len(page_announcements)} announcements from page {page}")
                
                page += 1
                total_pages_fetched += 1
                
                # Delay between requests to be respectful
                if self.delay_between_requests > 0:
                    time.sleep(self.delay_between_requests)
                
                # Safety check - prevent infinite loops
                if total_pages_fetched > 1000:  # Reasonable limit
                    logger.warning("Reached maximum page limit (1000), stopping")
                    break
                    
            except Exception as e:
                logger.error(f"Error fetching page {page}: {e}")
                break
        
        logger.info(f"Total announcements fetched: {len(all_announcements)} across {total_pages_fetched} pages")
        return all_announcements
    
    def _make_request_with_retries(self, url: str, params: dict) -> Optional[dict]:
        """Make HTTP request with retry logic"""
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.warning(f"Request failed with status {response.status_code}, attempt {attempt + 1}/{self.max_retries}")
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request error on attempt {attempt + 1}/{self.max_retries}: {e}")
            
            # Wait before retry (except on last attempt)
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)
        
        logger.error(f"Failed to fetch data after {self.max_retries} attempts")
        return None
    
    def get_pdf_url(self, announcement: AnnouncementData) -> Optional[str]:
        """
        Generate PDF URL for announcement
        
        Args:
            announcement: AnnouncementData object
            
        Returns:
            PDF URL string or None
        """
        if not announcement.ATTACHMENTNAME:
            return None
        
        # BSE PDF URL pattern - correct format based on XBRL data analysis
        # URL format: http://www.bseindia.com/stockinfo/AnnPdfOpen.aspx?Pname=[filename]
        base_pdf_url = "http://www.bseindia.com/stockinfo/AnnPdfOpen.aspx?Pname="
        
        # Clean filename
        filename = announcement.ATTACHMENTNAME.strip()
        if not filename:
            return None
        
        # Ensure .pdf extension if not present
        if not filename.lower().endswith('.pdf'):
            filename += '.pdf'
        
        # Construct full URL - note: no need for urljoin or quote since it's a query parameter
        pdf_url = base_pdf_url + filename
        
        return pdf_url
    
    def fetch_announcements_by_categories(self, 
                                        start_date: Optional[date] = None,
                                        end_date: Optional[date] = None) -> Dict[str, List[AnnouncementData]]:
        """
        Fetch announcements for all configured categories and subcategories (sequential)
        
        Returns:
            Dictionary with category_subcategory as key and announcements as value
        """
        
        all_results = {}
        
        for category_config in self.scraping_config.get('categories', []):
            category_name = category_config['name']
            
            for subcategory in category_config.get('subcategories', []):
                key = f"{category_name}_{subcategory}".replace(" ", "_").replace("/", "_")
                
                logger.info(f"Fetching: {category_name} -> {subcategory}")
                
                announcements = self.fetch_announcements(
                    start_date=start_date,
                    end_date=end_date,
                    category=category_name,
                    subcategory=subcategory
                )
                
                all_results[key] = announcements
                
                # Small delay between different categories
                time.sleep(1)
        
        return all_results
    
    def fetch_announcements_by_categories_parallel(self, 
                                                 start_date: Optional[date] = None,
                                                 end_date: Optional[date] = None,
                                                 max_workers: int = 8) -> Dict[str, List[AnnouncementData]]:
        """
        Fetch announcements for all configured categories and subcategories in parallel
        
        Args:
            start_date: Start date for fetching
            end_date: End date for fetching
            max_workers: Maximum number of parallel workers (default: 8)
        
        Returns:
            Dictionary with category_subcategory as key and announcements as value
        """
        
        logger.info(f"Starting parallel fetching with {max_workers} workers")
        
        # Collect all category-subcategory combinations
        fetch_tasks = []
        for category_config in self.scraping_config.get('categories', []):
            category_name = category_config['name']
            for subcategory in category_config.get('subcategories', []):
                fetch_tasks.append({
                    'category': category_name,
                    'subcategory': subcategory,
                    'key': f"{category_name} -> {subcategory}"
                })
        
        logger.info(f"Total tasks to process: {len(fetch_tasks)}")
        
        all_results = {}
        completed_tasks = 0
        
        # Use ThreadPoolExecutor for parallel fetching
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_task = {
                executor.submit(
                    self._fetch_single_category,
                    task['category'], 
                    task['subcategory'],
                    start_date,
                    end_date
                ): task for task in fetch_tasks
            }
            
            # Process completed tasks
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                completed_tasks += 1
                
                try:
                    announcements = future.result()
                    all_results[task['key']] = announcements
                    
                    logger.info(f"[{completed_tasks}/{len(fetch_tasks)}] Completed: {task['key']} - {len(announcements)} announcements")
                    
                except Exception as e:
                    logger.error(f"[{completed_tasks}/{len(fetch_tasks)}] Failed: {task['key']} - Error: {e}")
                    all_results[task['key']] = []
        
        total_announcements = sum(len(announcements) for announcements in all_results.values())
        logger.info(f"Parallel fetching completed: {total_announcements} total announcements from {len(fetch_tasks)} categories")
        
        return all_results
    
    def _fetch_single_category(self, 
                             category: str, 
                             subcategory: str, 
                             start_date: Optional[date],
                             end_date: Optional[date]) -> List[AnnouncementData]:
        """
        Fetch announcements for a single category-subcategory combination.
        This method creates its own session to be thread-safe.
        
        Args:
            category: Category name
            subcategory: Subcategory name
            start_date: Start date
            end_date: End date
            
        Returns:
            List of AnnouncementData objects with corrected subcategory
        """
        
        # Create a new session for this thread to avoid conflicts
        thread_session = requests.Session()
        thread_session.headers.update(self.bse_config['headers'])
        
        try:
            # Set default date range
            if not end_date:
                end_date = date.today()
            if not start_date:
                start_date = end_date - timedelta(days=self.scraping_config.get('default_days_back', 7))
            
            # Format dates for API
            end_date_str = end_date.strftime('%Y%m%d')
            start_date_str = start_date.strftime('%Y%m%d')
            
            all_announcements = []
            page = 1
            total_pages_fetched = 0
            
            while True:
                try:
                    # Prepare request parameters
                    params = {
                        "pageno": str(page),
                        "strCat": category,
                        "strPrevDate": start_date_str,
                        "strScrip": "",
                        "strSearch": "P",
                        "strToDate": end_date_str,
                        "strType": "C",
                        "subcategory": subcategory
                    }
                    
                    # Make API request with retries
                    response_data = self._make_thread_safe_request(
                        thread_session,
                        self.bse_config['base_url'], 
                        params
                    )
                    
                    if not response_data:
                        break
                    
                    # Extract table data
                    json_data = response_data.get("Table", [])
                    
                    if not json_data:
                        logger.debug(f"No more data found at page {page} for {category} -> {subcategory}")
                        break
                    
                    # Convert to AnnouncementData objects and fix subcategory
                    page_announcements = []
                    for item in json_data:
                        # Create AnnouncementData object
                        announcement = AnnouncementData(**item)
                        # Override the generic subcategory with the actual one used in the request
                        announcement.SUB_CATEGORY = subcategory
                        page_announcements.append(announcement)
                    
                    all_announcements.extend(page_announcements)
                    
                    logger.debug(f"Fetched {len(page_announcements)} announcements from page {page} ({category} -> {subcategory})")
                    
                    page += 1
                    total_pages_fetched += 1
                    
                    # Small delay between pages to be respectful
                    time.sleep(0.5)  # Reduced delay for parallel processing
                    
                    # Safety check - prevent infinite loops
                    if total_pages_fetched > 100:  # Reasonable limit per category
                        logger.warning(f"Reached maximum page limit (100) for {category} -> {subcategory}")
                        break
                        
                except Exception as e:
                    logger.error(f"Error fetching page {page} for {category} -> {subcategory}: {e}")
                    break
            
            logger.debug(f"Total announcements fetched for {category} -> {subcategory}: {len(all_announcements)} across {total_pages_fetched} pages")
            return all_announcements
            
        except Exception as e:
            logger.error(f"Error in _fetch_single_category for {category} -> {subcategory}: {e}")
            return []
        finally:
            thread_session.close()
    
    def _make_thread_safe_request(self, session: requests.Session, url: str, params: dict) -> Optional[dict]:
        """Make HTTP request with retry logic using a specific session"""
        
        for attempt in range(self.max_retries):
            try:
                response = session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.debug(f"Request failed with status {response.status_code}, attempt {attempt + 1}/{self.max_retries}")
                    
            except requests.exceptions.RequestException as e:
                logger.debug(f"Request error on attempt {attempt + 1}/{self.max_retries}: {e}")
            
            # Wait before retry (except on last attempt)
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)
        
        logger.debug(f"Failed to fetch data after {self.max_retries} attempts")
        return None
    
    def get_announcement_summary(self, announcements: List[AnnouncementData]) -> Dict[str, any]:
        """Get summary statistics for announcements"""
        
        if not announcements:
            return {
                'total_count': 0,
                'companies_count': 0,
                'date_range': None,
                'categories': {}
            }
        
        companies = set()
        categories = {}
        dates = []
        
        for ann in announcements:
            # Count companies
            if ann.COMPANY_NAME:
                companies.add(ann.COMPANY_NAME)
            
            # Count categories
            category = ann.CATEGORY or 'Unknown'
            subcategory = ann.SUB_CATEGORY or 'Unknown'
            category_key = f"{category} -> {subcategory}"
            categories[category_key] = categories.get(category_key, 0) + 1
            
            # Collect dates
            if ann.EX_DATE:
                try:
                    date_obj = datetime.strptime(ann.EX_DATE, '%m/%d/%Y %I:%M:%S %p').date()
                    dates.append(date_obj)
                except:
                    pass
        
        date_range = None
        if dates:
            dates.sort()
            date_range = {
                'start': dates[0],
                'end': dates[-1]
            }
        
        return {
            'total_count': len(announcements),
            'companies_count': len(companies),
            'date_range': date_range,
            'categories': categories
        }
    
    def close(self):
        """Close the session"""
        self.session.close()
        logger.info("BSE scraper session closed")


class AnnouncementProcessor:
    """Process and validate announcement data"""
    
    @staticmethod
    def validate_announcement(announcement: AnnouncementData) -> Tuple[bool, List[str]]:
        """
        Validate announcement data
        
        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        
        # Essential fields - at least one should be present
        has_essential_data = bool(
            announcement.NEWSID or 
            announcement.SCRIP_CD or 
            announcement.ATTACHMENTNAME or
            announcement.MORE  # The detailed content
        )
        
        if not has_essential_data:
            issues.append("Missing all essential data fields")
            return False, issues
        
        # Check if has attachment for PDF processing
        if not announcement.ATTACHMENTNAME:
            issues.append("No PDF attachment")
        
        # Relaxed validation - allow processing if we have attachment or detailed content
        # Even if company name/subject are missing from API response
        if announcement.ATTACHMENTNAME or announcement.MORE:
            return True, issues  # Allow processing for PDF download
        
        return len(issues) == 0, issues
    
    @staticmethod
    def calculate_impact_score(announcement: AnnouncementData, keywords_config: dict) -> float:
        """
        Calculate impact score based on content analysis
        
        Args:
            announcement: AnnouncementData object
            keywords_config: Impact scoring keywords from config
            
        Returns:
            Impact score between 0.0 and 1.0
        """
        
        if not announcement.SUBJECT:
            return 0.0
        
        subject_lower = announcement.SUBJECT.lower()
        
        # Check for high impact keywords
        high_impact_keywords = keywords_config.get('high_impact', [])
        medium_impact_keywords = keywords_config.get('medium_impact', [])
        low_impact_keywords = keywords_config.get('low_impact', [])
        
        high_impact_score = sum(1 for keyword in high_impact_keywords if keyword.lower() in subject_lower)
        medium_impact_score = sum(1 for keyword in medium_impact_keywords if keyword.lower() in subject_lower)
        low_impact_score = sum(1 for keyword in low_impact_keywords if keyword.lower() in subject_lower)
        
        # Calculate weighted score
        total_score = (high_impact_score * 1.0) + (medium_impact_score * 0.6) + (low_impact_score * 0.3)
        
        # Normalize to 0-1 range
        max_possible_score = len(high_impact_keywords) * 1.0
        if max_possible_score > 0:
            normalized_score = min(total_score / max_possible_score, 1.0)
        else:
            normalized_score = 0.5  # Default score
        
        return normalized_score
