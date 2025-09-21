"""
Company Name Extractor for BSE Announcements
Extracts proper company names and BSE codes from announcement titles
"""

import re
import logging
from typing import Dict, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class CompanyInfo:
    """Container for extracted company information"""
    company_name: str
    bse_code: str
    original_title: str
    confidence_score: float

class CompanyNameExtractor:
    """Extract company names and BSE codes from BSE announcement titles"""
    
    def __init__(self):
        """Initialize the company name extractor with patterns"""
        
        # Common patterns for BSE announcements
        self.patterns = [
            # Pattern 1: "Company Name Ltd - 123456 - Announcement details"
            r'^(.+?)\s*-\s*(\d{6})\s*-\s*(.+)$',
            
            # Pattern 2: "Company Name Ltd-123456-Announcement details" 
            r'^(.+?)-(\d{6})-(.+)$',
            
            # Pattern 3: "Company Name (123456) - Announcement"
            r'^(.+?)\s*\((\d{6})\)\s*-\s*(.+)$',
            
            # Pattern 4: "Company Name | 123456 | Announcement"
            r'^(.+?)\s*\|\s*(\d{6})\s*\|\s*(.+)$',
        ]
        
        # Company name cleaning patterns
        self.cleanup_patterns = [
            # Remove extra spaces and normalize
            (r'\s+', ' '),
            
            # Remove leading/trailing punctuation
            (r'^[\s\-\|\(\)]+|[\s\-\|\(\)]+$', ''),
            
            # Common company suffixes to preserve
            (r'\b(Limited|Ltd|Private|Pvt|Corporation|Corp|Company|Co)\b', 
             lambda m: m.group(1)),
        ]
        
        # Known company mappings for special cases
        self.known_companies = {
            '539760': 'Relicab Cable Manufacturing Ltd',
            '542830': 'Indian Railway Catering and Tourism Corporation Ltd',
            '530521': 'Virat Industries Ltd',
            '543678': 'Ambo Agritec Ltd',
            '513403': 'P.M. Telelinks Ltd',
            '544258': 'Western Carriers (India) Ltd',
        }
    
    def extract_company_info(self, announcement_title: str) -> Optional[CompanyInfo]:
        """
        Extract company information from announcement title
        
        Args:
            announcement_title: The full announcement title from BSE
            
        Returns:
            CompanyInfo object with extracted details or None if extraction fails
        """
        if not announcement_title or not announcement_title.strip():
            return None
        
        original_title = announcement_title.strip()
        
        # Try each pattern
        for pattern in self.patterns:
            match = re.match(pattern, original_title, re.IGNORECASE)
            if match:
                company_name_raw = match.group(1).strip()
                bse_code = match.group(2).strip()
                announcement_details = match.group(3).strip()
                
                # Clean up company name
                company_name = self._clean_company_name(company_name_raw)
                
                # Check if we have a known mapping
                if bse_code in self.known_companies:
                    company_name = self.known_companies[bse_code]
                
                # Calculate confidence score
                confidence = self._calculate_confidence(
                    company_name, bse_code, announcement_details
                )
                
                return CompanyInfo(
                    company_name=company_name,
                    bse_code=bse_code,
                    original_title=original_title,
                    confidence_score=confidence
                )
        
        # Fallback: try to extract just BSE code
        bse_code_match = re.search(r'\b(\d{6})\b', original_title)
        if bse_code_match:
            bse_code = bse_code_match.group(1)
            if bse_code in self.known_companies:
                return CompanyInfo(
                    company_name=self.known_companies[bse_code],
                    bse_code=bse_code,
                    original_title=original_title,
                    confidence_score=0.7
                )
        
        logger.warning(f"Could not extract company info from: {original_title}")
        return None
    
    def _clean_company_name(self, raw_name: str) -> str:
        """Clean and normalize company name"""
        if not raw_name:
            return "Unknown Company"
        
        cleaned = raw_name.strip()
        
        # Apply cleanup patterns
        for pattern, replacement in self.cleanup_patterns:
            if callable(replacement):
                cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
            else:
                cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        
        # Capitalize properly
        cleaned = self._proper_case_company_name(cleaned)
        
        return cleaned if cleaned else "Unknown Company"
    
    def _proper_case_company_name(self, name: str) -> str:
        """Apply proper case formatting to company names"""
        if not name:
            return name
        
        # Words that should remain lowercase (unless at start)
        lowercase_words = {
            'and', 'or', 'of', 'the', 'in', 'on', 'at', 'to', 'for', 'with', 
            'by', 'from', 'as', 'is', 'are', 'was', 'were'
        }
        
        # Words that should be uppercase
        uppercase_words = {
            'ltd', 'limited', 'pvt', 'private', 'corp', 'corporation', 
            'co', 'company', 'inc', 'incorporated'
        }
        
        words = name.split()
        result = []
        
        for i, word in enumerate(words):
            word_lower = word.lower()
            
            if i == 0:  # First word is always capitalized
                result.append(word.capitalize())
            elif word_lower in uppercase_words:
                result.append(word.title())
            elif word_lower in lowercase_words:
                result.append(word_lower)
            else:
                result.append(word.capitalize())
        
        return ' '.join(result)
    
    def _calculate_confidence(self, company_name: str, bse_code: str, 
                           announcement_details: str) -> float:
        """Calculate confidence score for extraction"""
        confidence = 0.0
        
        # Base confidence for successful extraction
        confidence += 0.5
        
        # Higher confidence for known companies
        if bse_code in self.known_companies:
            confidence += 0.3
        
        # Higher confidence for proper company suffixes
        company_suffixes = r'\b(Limited|Ltd|Private|Pvt|Corporation|Corp|Company|Co)\b'
        if re.search(company_suffixes, company_name, re.IGNORECASE):
            confidence += 0.2
        
        # Lower confidence for very short names
        if len(company_name) < 5:
            confidence -= 0.2
        
        # Higher confidence for detailed announcement
        if len(announcement_details) > 20:
            confidence += 0.1
        
        return min(1.0, max(0.0, confidence))
    
    def batch_extract(self, announcement_titles: list) -> Dict[str, CompanyInfo]:
        """
        Extract company information from multiple announcements
        
        Args:
            announcement_titles: List of announcement titles
            
        Returns:
            Dictionary mapping original titles to CompanyInfo objects
        """
        results = {}
        
        for title in announcement_titles:
            company_info = self.extract_company_info(title)
            if company_info:
                results[title] = company_info
        
        return results

def test_extractor():
    """Test the company name extractor with sample data"""
    extractor = CompanyNameExtractor()
    
    test_cases = [
        "Relicab Cable Manufacturing Ltd - 539760 - Announcement under Regulation 30 (LODR)-Change in Directorate",
        "Indian Railway Catering and Tourism Corporation Ltd - 542830 - Intimation Regarding Revision In Maximum Retail Price (MRP) Of Rail Neer (1000 Ml And 500 Ml) Bottles Pursuant To Reduction In GST On Packaged Drinking Water (PDW) From 18% To 5%.",
        "Virat Industries Ltd - 530521 - Closure of Trading Window",
        "Ambo Agritec Ltd - 543678 - Shareholder Meeting / Postal Ballot-Scrutinizer's Report",
        "P.M. Telelinks Ltd - 513403 - Board Meeting Outcome for Outcome Of Board Meeting - Regulation 30 Read With Schedule II Of SEBI (Listing Obligations And Disclosure Requirements) Regulation, 2015.",
        "Western Carriers (India) Ltd - 544258 - Announcement under Regulation 30 (LODR)-Analyst / Investor Meet - Intimation"
    ]
    
    print("🧪 TESTING COMPANY NAME EXTRACTOR")
    print("=" * 60)
    
    for i, title in enumerate(test_cases, 1):
        print(f"\n{i}. Original Title:")
        print(f"   {title}")
        
        company_info = extractor.extract_company_info(title)
        
        if company_info:
            print(f"   ✅ EXTRACTED:")
            print(f"   Company: {company_info.company_name}")
            print(f"   BSE Code: {company_info.bse_code}")
            print(f"   Confidence: {company_info.confidence_score:.2f}")
        else:
            print("   ❌ EXTRACTION FAILED")

if __name__ == "__main__":
    test_extractor()
