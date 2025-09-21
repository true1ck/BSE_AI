"""
Category Manager for BSE Announcements
Handles different announcement categories and their specific processing requirements
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class CategoryType(Enum):
    """Enumeration of announcement categories"""
    COMPANY_UPDATE = "Company Update"
    AGREEMENTS_CONTRACTS = "Agreements, Contracts, Arrangements, MOU"
    JOINT_VENTURE = "Joint Venture"
    ORDER_RECEIPT = "Award of Order / Receipt of Order"

@dataclass
class CategoryMetadata:
    """Metadata for announcement categories"""
    name: str
    type: CategoryType
    keywords: List[str]
    high_impact_indicators: List[str]
    processing_priority: int
    folder_prefix: str
    description: str

class CategoryManager:
    """Manages different announcement categories and their processing requirements"""
    
    def __init__(self, config: Dict):
        """Initialize category manager with configuration"""
        self.config = config
        self.categories = self._initialize_categories()
        self.keyword_patterns = self._compile_keyword_patterns()
    
    def _initialize_categories(self) -> Dict[str, CategoryMetadata]:
        """Initialize category metadata"""
        categories = {
            CategoryType.AGREEMENTS_CONTRACTS.value: CategoryMetadata(
                name="Agreements, Contracts, Arrangements, MOU",
                type=CategoryType.AGREEMENTS_CONTRACTS,
                keywords=[
                    "agreement", "contract", "arrangement", "mou", "memorandum", 
                    "understanding", "partnership", "collaboration", "alliance",
                    "framework", "master agreement", "service agreement",
                    "supply agreement", "distribution agreement", "licensing",
                    "strategic partnership", "cooperation agreement"
                ],
                high_impact_indicators=[
                    "strategic", "long-term", "exclusive", "multi-year", 
                    "significant", "major", "substantial", "key partnership",
                    "global agreement", "framework agreement"
                ],
                processing_priority=2,
                folder_prefix="AGMT",
                description="Partnerships and MOUs that are strong precursors to new projects"
            ),
            
            CategoryType.JOINT_VENTURE.value: CategoryMetadata(
                name="Joint Venture",
                type=CategoryType.JOINT_VENTURE,
                keywords=[
                    "joint venture", "jv", "joint", "venture", "consortium",
                    "joint business", "new entity", "business entity",
                    "subsidiary formation", "special purpose vehicle", "spv",
                    "partnership entity", "joint operation", "co-investment"
                ],
                high_impact_indicators=[
                    "new business entity", "significant investment", "strategic jv",
                    "major joint venture", "international jv", "technology transfer",
                    "capital investment", "equity participation", "50:50 venture"
                ],
                processing_priority=1,  # Highest priority
                folder_prefix="JV",
                description="New business entities formed for specific purposes, often requiring significant investment"
            ),
            
            CategoryType.ORDER_RECEIPT.value: CategoryMetadata(
                name="Award of Order / Receipt of Order",
                type=CategoryType.ORDER_RECEIPT,
                keywords=[
                    "order", "award", "contract award", "purchase order",
                    "work order", "supply order", "service order", "tender",
                    "bid", "procurement", "contract received"
                ],
                high_impact_indicators=[
                    "major order", "significant contract", "large order",
                    "multi-crore", "substantial order", "key contract"
                ],
                processing_priority=3,
                folder_prefix="ORD",
                description="Orders and contracts received by companies"
            )
        }
        
        return categories
    
    def _compile_keyword_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for efficient keyword matching"""
        patterns = {}
        
        for category_name, metadata in self.categories.items():
            # Combine all keywords and high impact indicators
            all_keywords = metadata.keywords + metadata.high_impact_indicators
            
            # Create pattern that matches any of the keywords (case insensitive)
            pattern_str = r'\b(?:' + '|'.join(re.escape(keyword) for keyword in all_keywords) + r')\b'
            patterns[category_name] = re.compile(pattern_str, re.IGNORECASE)
        
        return patterns
    
    def classify_announcement(self, title: str, content: str, category: str = None) -> Tuple[CategoryType, float]:
        """
        Classify an announcement and return its type and confidence score
        
        Args:
            title: Announcement title
            content: Announcement content
            category: Predefined category from BSE (if available)
            
        Returns:
            Tuple of (CategoryType, confidence_score)
        """
        text_to_analyze = f"{title} {content}".lower()
        
        # If category is predefined and matches our categories, use it
        if category and category in self.categories:
            metadata = self.categories[category]
            return metadata.type, self._calculate_confidence_score(text_to_analyze, metadata)
        
        # Otherwise, classify based on content
        best_match = None
        highest_score = 0.0
        
        for category_name, metadata in self.categories.items():
            score = self._calculate_confidence_score(text_to_analyze, metadata)
            if score > highest_score:
                highest_score = score
                best_match = metadata.type
        
        return best_match or CategoryType.COMPANY_UPDATE, highest_score
    
    def _calculate_confidence_score(self, text: str, metadata: CategoryMetadata) -> float:
        """Calculate confidence score for a category based on keyword matches"""
        pattern = self.keyword_patterns[metadata.name]
        matches = pattern.findall(text)
        
        if not matches:
            return 0.0
        
        # Base score from number of matches
        base_score = min(len(matches) / 10.0, 0.8)  # Cap at 0.8
        
        # Bonus for high-impact indicators
        high_impact_matches = sum(1 for indicator in metadata.high_impact_indicators 
                                  if indicator.lower() in text)
        impact_bonus = min(high_impact_matches * 0.1, 0.2)  # Cap at 0.2
        
        return min(base_score + impact_bonus, 1.0)
    
    def get_processing_priority(self, category_type: CategoryType) -> int:
        """Get processing priority for a category (lower number = higher priority)"""
        for metadata in self.categories.values():
            if metadata.type == category_type:
                return metadata.processing_priority
        return 999  # Default low priority
    
    def get_folder_structure(self, category_type: CategoryType, company_name: str, 
                           announcement_date: str) -> str:
        """
        Generate organized folder structure for PDF storage
        
        Args:
            category_type: Type of announcement category
            company_name: Company name for the announcement
            announcement_date: Date of announcement in YYYY-MM-DD format
            
        Returns:
            Relative folder path
        """
        # Get category metadata
        metadata = None
        for cat_metadata in self.categories.values():
            if cat_metadata.type == category_type:
                metadata = cat_metadata
                break
        
        if not metadata:
            metadata = CategoryMetadata(
                name="Other", type=CategoryType.COMPANY_UPDATE, keywords=[], 
                high_impact_indicators=[], processing_priority=999, 
                folder_prefix="OTH", description="Other announcements"
            )
        
        # Clean company name for folder structure
        clean_company_name = self._sanitize_folder_name(company_name)
        
        # Extract year and month from date
        try:
            year_month = announcement_date[:7].replace('-', '/')  # Convert YYYY-MM-DD to YYYY/MM
        except (IndexError, AttributeError):
            year_month = "Unknown"
        
        # Build folder structure: Category/Year-Month/Company
        folder_path = f"{metadata.folder_prefix}_{metadata.type.value.replace(' ', '_')}/{year_month}/{clean_company_name}"
        
        return folder_path
    
    def _sanitize_folder_name(self, name: str) -> str:
        """Sanitize string for use in folder names"""
        if not name:
            return "Unknown_Company"
        
        # Remove or replace invalid characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', name)
        sanitized = re.sub(r'[^\w\s\-_.]', '', sanitized)
        sanitized = re.sub(r'\s+', '_', sanitized.strip())
        
        # Limit length
        if len(sanitized) > 50:
            sanitized = sanitized[:47] + "..."
        
        return sanitized or "Unknown_Company"
    
    def extract_key_information(self, category_type: CategoryType, title: str, content: str) -> Dict[str, str]:
        """
        Extract key information specific to the category type
        
        Args:
            category_type: Type of announcement
            title: Announcement title
            content: Announcement content
            
        Returns:
            Dictionary with extracted key information
        """
        text = f"{title} {content}"
        
        if category_type == CategoryType.JOINT_VENTURE:
            return self._extract_joint_venture_info(text)
        elif category_type == CategoryType.AGREEMENTS_CONTRACTS:
            return self._extract_agreement_info(text)
        elif category_type == CategoryType.ORDER_RECEIPT:
            return self._extract_order_info(text)
        else:
            return {"category": "general", "extracted_info": "Standard company update"}
    
    def _extract_joint_venture_info(self, text: str) -> Dict[str, str]:
        """Extract specific information for joint venture announcements"""
        info = {"category": "joint_venture"}
        
        # Look for partners
        partner_patterns = [
            r"joint venture with ([^.]+)",
            r"partnership with ([^.]+)",
            r"tie-up with ([^.]+)",
            r"collaboration with ([^.]+)"
        ]
        
        for pattern in partner_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["partner"] = match.group(1).strip()
                break
        
        # Look for investment amounts
        amount_patterns = [
            r"Rs\.?\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:crore|lakh|million|billion)",
            r"USD\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:million|billion)",
            r"investment of.*?Rs\.?\s*([0-9,]+)"
        ]
        
        for pattern in amount_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["investment_amount"] = match.group(1)
                break
        
        # Look for business purpose
        purpose_patterns = [
            r"for the purpose of ([^.]+)",
            r"to (?:develop|establish|create|manufacture|provide) ([^.]+)",
            r"in the field of ([^.]+)"
        ]
        
        for pattern in purpose_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["purpose"] = match.group(1).strip()
                break
        
        return info
    
    def _extract_agreement_info(self, text: str) -> Dict[str, str]:
        """Extract specific information for agreement/contract announcements"""
        info = {"category": "agreement"}
        
        # Look for agreement type
        agreement_types = [
            "memorandum of understanding", "mou", "master service agreement",
            "distribution agreement", "supply agreement", "licensing agreement",
            "framework agreement", "strategic partnership", "collaboration agreement"
        ]
        
        for agreement_type in agreement_types:
            if agreement_type in text.lower():
                info["agreement_type"] = agreement_type
                break
        
        # Look for duration
        duration_patterns = [
            r"for a period of ([^.]+)",
            r"valid for ([^.]+)",
            r"term of ([^.]+) years?",
            r"duration of ([^.]+)"
        ]
        
        for pattern in duration_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["duration"] = match.group(1).strip()
                break
        
        # Look for counterparty
        party_patterns = [
            r"agreement with ([^.]+)",
            r"signed with ([^.]+)",
            r"entered into with ([^.]+)"
        ]
        
        for pattern in party_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["counterparty"] = match.group(1).strip()
                break
        
        return info
    
    def _extract_order_info(self, text: str) -> Dict[str, str]:
        """Extract specific information for order/contract award announcements"""
        info = {"category": "order"}
        
        # Look for order value
        value_patterns = [
            r"worth Rs\.?\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:crore|lakh|million)",
            r"value.*?Rs\.?\s*([0-9,]+(?:\.[0-9]+)?)\s*(?:crore|lakh)",
            r"amount.*?Rs\.?\s*([0-9,]+(?:\.[0-9]+)?)"
        ]
        
        for pattern in value_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["order_value"] = match.group(1)
                break
        
        # Look for client/customer
        client_patterns = [
            r"order from ([^.]+)",
            r"contract from ([^.]+)",
            r"awarded by ([^.]+)",
            r"client ([^.]+)"
        ]
        
        for pattern in client_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["client"] = match.group(1).strip()
                break
        
        # Look for delivery timeline
        timeline_patterns = [
            r"to be (?:completed|delivered) (?:within|in|by) ([^.]+)",
            r"delivery period of ([^.]+)",
            r"execution period of ([^.]+)"
        ]
        
        for pattern in timeline_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info["timeline"] = match.group(1).strip()
                break
        
        return info
    
    def get_category_list(self) -> List[Dict[str, str]]:
        """Get list of all available categories"""
        return [
            {
                "name": metadata.name,
                "type": metadata.type.value,
                "description": metadata.description,
                "folder_prefix": metadata.folder_prefix
            }
            for metadata in self.categories.values()
        ]
