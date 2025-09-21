"""
Enhanced Impact Scorer for BSE Announcements
Provides category-specific impact scoring with advanced keyword analysis
"""

import re
from typing import Dict, List, Optional, Tuple
from .category_manager import CategoryManager, CategoryType


class EnhancedImpactScorer:
    """Enhanced impact scorer with category-specific logic"""
    
    def __init__(self, config: Dict, category_manager: CategoryManager):
        """Initialize the enhanced impact scorer"""
        self.config = config
        self.category_manager = category_manager
        self.impact_config = config.get('impact_scoring', {})
        self.keywords = self.impact_config.get('keywords', {})
        self.category_multipliers = self.impact_config.get('category_multipliers', {})
        
        # Compile keyword patterns for efficient matching
        self.keyword_patterns = self._compile_keyword_patterns()
        
        # Financial amount patterns
        self.financial_patterns = [
            r'Rs\.?\s*([0-9,]+(?:\.[0-9]+)?)\s*(crore|lakh|million|billion)',
            r'USD\s*([0-9,]+(?:\.[0-9]+)?)\s*(million|billion)',
            r'INR\s*([0-9,]+(?:\.[0-9]+)?)\s*(crore|lakh|million|billion)',
            r'worth.*?Rs\.?\s*([0-9,]+)',
            r'value.*?Rs\.?\s*([0-9,]+)',
            r'investment.*?Rs\.?\s*([0-9,]+)'
        ]
        
        self.financial_regex = [re.compile(pattern, re.IGNORECASE) for pattern in self.financial_patterns]
    
    def _compile_keyword_patterns(self) -> Dict[str, re.Pattern]:
        """Compile keyword patterns for efficient matching"""
        patterns = {}
        
        for impact_level, keywords in self.keywords.items():
            if keywords:
                # Create pattern that matches any of the keywords (case insensitive, word boundaries)
                pattern_str = r'\b(?:' + '|'.join(re.escape(keyword) for keyword in keywords) + r')\b'
                patterns[impact_level] = re.compile(pattern_str, re.IGNORECASE)
        
        return patterns
    
    def calculate_impact_score(self, title: str, content: str, category: str, 
                             category_type: CategoryType = None, 
                             extracted_info: Dict = None) -> Tuple[float, Dict[str, any]]:
        """
        Calculate comprehensive impact score for an announcement
        
        Args:
            title: Announcement title
            content: Announcement content
            category: Announcement category
            category_type: Classified category type
            extracted_info: Additional extracted information
            
        Returns:
            Tuple of (impact_score, scoring_details)
        """
        text_to_analyze = f"{title} {content}".lower()
        
        # Initialize scoring details
        scoring_details = {
            "base_score": 0.0,
            "keyword_score": 0.0,
            "financial_score": 0.0,
            "category_multiplier": 1.0,
            "category_specific_score": 0.0,
            "final_score": 0.0,
            "keyword_matches": {},
            "financial_amounts": [],
            "category_insights": {}
        }
        
        # 1. Base keyword scoring
        keyword_score, keyword_matches = self._calculate_keyword_score(text_to_analyze)
        scoring_details["keyword_score"] = keyword_score
        scoring_details["keyword_matches"] = keyword_matches
        
        # 2. Financial amount scoring
        financial_score, amounts = self._calculate_financial_score(text_to_analyze)
        scoring_details["financial_score"] = financial_score
        scoring_details["financial_amounts"] = amounts
        
        # 3. Category multiplier
        category_multiplier = self.category_multipliers.get(category, 1.0)
        scoring_details["category_multiplier"] = category_multiplier
        
        # 4. Category-specific scoring
        category_specific_score, category_insights = self._calculate_category_specific_score(
            text_to_analyze, category_type, extracted_info
        )
        scoring_details["category_specific_score"] = category_specific_score
        scoring_details["category_insights"] = category_insights
        
        # 5. Base score calculation
        base_score = self.impact_config.get('default_score', 0.5)
        scoring_details["base_score"] = base_score
        
        # 6. Calculate final score
        final_score = self._calculate_final_score(
            base_score, keyword_score, financial_score, 
            category_multiplier, category_specific_score
        )
        
        scoring_details["final_score"] = final_score
        
        return final_score, scoring_details
    
    def _calculate_keyword_score(self, text: str) -> Tuple[float, Dict[str, List[str]]]:
        """Calculate score based on keyword matches"""
        keyword_matches = {}
        total_score = 0.0
        
        # Weight different impact levels
        impact_weights = {
            "high_impact": 0.3,
            "medium_impact": 0.2,
            "low_impact": 0.1
        }
        
        for impact_level, pattern in self.keyword_patterns.items():
            matches = pattern.findall(text)
            if matches:
                keyword_matches[impact_level] = matches
                # Score based on number of matches and impact weight
                level_score = min(len(matches) * impact_weights.get(impact_level, 0.1), 
                                impact_weights.get(impact_level, 0.1) * 3)
                total_score += level_score
        
        # Cap keyword score at 0.6
        return min(total_score, 0.6), keyword_matches
    
    def _calculate_financial_score(self, text: str) -> Tuple[float, List[Dict[str, str]]]:
        """Calculate score based on financial amounts mentioned"""
        amounts = []
        financial_score = 0.0
        
        for pattern in self.financial_regex:
            matches = pattern.findall(text)
            for match in matches:
                if isinstance(match, tuple):
                    amount, unit = match[0], match[1] if len(match) > 1 else ""
                else:
                    amount, unit = match, ""
                
                amounts.append({"amount": amount, "unit": unit})
                
                # Calculate score based on amount and unit
                try:
                    amount_val = float(amount.replace(',', ''))
                    unit_lower = unit.lower()
                    
                    if unit_lower in ['crore', 'billion']:
                        if amount_val >= 100:
                            financial_score += 0.3  # Very high amount
                        elif amount_val >= 10:
                            financial_score += 0.2  # High amount
                        else:
                            financial_score += 0.1  # Moderate amount
                    elif unit_lower in ['lakh', 'million']:
                        if amount_val >= 100:
                            financial_score += 0.2
                        elif amount_val >= 10:
                            financial_score += 0.1
                        else:
                            financial_score += 0.05
                    else:
                        # Raw numbers (assumed in lakhs if > 100)
                        if amount_val >= 10000:  # >= 1 crore
                            financial_score += 0.2
                        elif amount_val >= 1000:  # >= 10 lakhs
                            financial_score += 0.1
                        elif amount_val >= 100:  # >= 1 lakh
                            financial_score += 0.05
                
                except (ValueError, IndexError):
                    continue
        
        # Cap financial score at 0.4
        return min(financial_score, 0.4), amounts
    
    def _calculate_category_specific_score(self, text: str, category_type: CategoryType, 
                                         extracted_info: Dict = None) -> Tuple[float, Dict[str, any]]:
        """Calculate category-specific scoring"""
        if not category_type:
            return 0.0, {}
        
        extracted_info = extracted_info or {}
        
        if category_type == CategoryType.JOINT_VENTURE:
            return self._score_joint_venture(text, extracted_info)
        elif category_type == CategoryType.AGREEMENTS_CONTRACTS:
            return self._score_agreements(text, extracted_info)
        elif category_type == CategoryType.ORDER_RECEIPT:
            return self._score_orders(text, extracted_info)
        else:
            return 0.0, {}
    
    def _score_joint_venture(self, text: str, extracted_info: Dict) -> Tuple[float, Dict[str, any]]:
        """Category-specific scoring for joint ventures"""
        score = 0.0
        insights = {}
        
        # High-impact JV indicators
        jv_high_impact_patterns = [
            r'international.*?(?:joint venture|jv|partnership)',
            r'strategic.*?(?:joint venture|jv|alliance)',
            r'technology transfer',
            r'50:50.*?venture',
            r'equal.*?partnership',
            r'new.*?entity.*?formation'
        ]
        
        for pattern in jv_high_impact_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 0.1
                insights.setdefault('high_impact_indicators', []).append(pattern.replace('\\', ''))
        
        # Investment amount from extracted info
        if 'investment_amount' in extracted_info:
            insights['investment_detected'] = extracted_info['investment_amount']
            score += 0.15  # Bonus for having investment amount
        
        # Partner information
        if 'partner' in extracted_info:
            insights['partner_detected'] = extracted_info['partner']
            score += 0.1  # Bonus for identified partner
        
        # Business purpose
        if 'purpose' in extracted_info:
            insights['purpose_detected'] = extracted_info['purpose']
            score += 0.05  # Small bonus for purpose
        
        # International scope indicators
        international_indicators = ['international', 'global', 'overseas', 'foreign', 'multinational']
        for indicator in international_indicators:
            if indicator in text:
                score += 0.05
                insights.setdefault('scope_indicators', []).append(indicator)
                break  # Only count once
        
        return min(score, 0.3), insights
    
    def _score_agreements(self, text: str, extracted_info: Dict) -> Tuple[float, Dict[str, any]]:
        """Category-specific scoring for agreements and contracts"""
        score = 0.0
        insights = {}
        
        # High-impact agreement indicators
        agreement_high_impact_patterns = [
            r'strategic.*?(?:agreement|partnership|alliance)',
            r'exclusive.*?(?:agreement|partnership)',
            r'long.?term.*?(?:agreement|contract)',
            r'multi.?year.*?(?:agreement|contract)',
            r'framework.*?agreement',
            r'master.*?agreement'
        ]
        
        for pattern in agreement_high_impact_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 0.08
                insights.setdefault('high_impact_indicators', []).append(pattern.replace('\\', ''))
        
        # Agreement type from extracted info
        if 'agreement_type' in extracted_info:
            insights['agreement_type'] = extracted_info['agreement_type']
            # Strategic partnerships and framework agreements get higher scores
            if any(keyword in extracted_info['agreement_type'].lower() 
                   for keyword in ['strategic', 'framework', 'master']):
                score += 0.12
            else:
                score += 0.08
        
        # Duration information
        if 'duration' in extracted_info:
            insights['duration'] = extracted_info['duration']
            duration_text = extracted_info['duration'].lower()
            if any(term in duration_text for term in ['year', 'annual', 'long-term']):
                score += 0.08  # Long-term agreements are more impactful
        
        # Counterparty information
        if 'counterparty' in extracted_info:
            insights['counterparty'] = extracted_info['counterparty']
            score += 0.05
        
        return min(score, 0.25), insights
    
    def _score_orders(self, text: str, extracted_info: Dict) -> Tuple[float, Dict[str, any]]:
        """Category-specific scoring for orders and contracts"""
        score = 0.0
        insights = {}
        
        # High-impact order indicators
        order_high_impact_patterns = [
            r'major.*?(?:order|contract)',
            r'significant.*?(?:order|contract)',
            r'largest.*?(?:order|contract)',
            r'multi.?crore.*?(?:order|contract)',
            r'repeat.*?(?:order|contract)',
            r'long.?term.*?(?:order|contract)'
        ]
        
        for pattern in order_high_impact_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 0.06
                insights.setdefault('high_impact_indicators', []).append(pattern.replace('\\', ''))
        
        # Order value from extracted info
        if 'order_value' in extracted_info:
            insights['order_value'] = extracted_info['order_value']
            score += 0.1  # Bonus for having order value
        
        # Client information
        if 'client' in extracted_info:
            insights['client'] = extracted_info['client']
            score += 0.05
            
            # Government/PSU clients often indicate higher impact
            client_lower = extracted_info['client'].lower()
            if any(keyword in client_lower for keyword in ['government', 'psu', 'ministry', 'department']):
                score += 0.05
                insights['client_type'] = 'government/psu'
        
        # Timeline information
        if 'timeline' in extracted_info:
            insights['timeline'] = extracted_info['timeline']
            score += 0.03
        
        return min(score, 0.2), insights
    
    def _calculate_final_score(self, base_score: float, keyword_score: float, 
                             financial_score: float, category_multiplier: float, 
                             category_specific_score: float) -> float:
        """Calculate the final impact score"""
        # Combine all scores
        combined_score = (
            base_score * 0.2 +  # Base score has 20% weight
            keyword_score * 0.3 +  # Keyword score has 30% weight
            financial_score * 0.25 +  # Financial score has 25% weight
            category_specific_score * 0.25  # Category-specific score has 25% weight
        )
        
        # Apply category multiplier
        final_score = combined_score * category_multiplier
        
        # Ensure score is between 0 and 1
        return max(0.0, min(final_score, 1.0))
    
    def get_impact_classification(self, score: float) -> Tuple[str, str]:
        """
        Classify impact score into categories
        
        Returns:
            Tuple of (impact_level, description)
        """
        if score >= 0.8:
            return "Very High", "Highly significant announcement with major business impact"
        elif score >= 0.6:
            return "High", "Significant announcement with considerable business impact"
        elif score >= 0.4:
            return "Medium", "Moderately important announcement with some business impact"
        elif score >= 0.2:
            return "Low", "Minor announcement with limited business impact"
        else:
            return "Very Low", "Routine announcement with minimal business impact"
