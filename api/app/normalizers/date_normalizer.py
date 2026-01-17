"""Date normalization"""

import re
from datetime import datetime
from typing import Optional


class DateNormalizer:
    """Normalize date formats in resume content"""
    
    # Common date patterns
    DATE_PATTERNS = [
        (r'\b(Jan|January|Feb|February|Mar|March|Apr|April|May|Jun|June|Jul|July|Aug|August|Sep|September|Oct|October|Nov|November|Dec|December)\s+(\d{4})\b', r'\1 \2'),
        (r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b', r'\1/\2/\3'),  # MM/DD/YYYY
        (r'\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b', r'\1/\2/\3'),  # YYYY/MM/DD
    ]
    
    PRESENT_KEYWORDS = ['present', 'current', 'now', 'ongoing']
    
    def normalize(self, date_str: str) -> str:
        """Normalize a date string"""
        # Handle present/current
        if date_str.lower().strip() in self.PRESENT_KEYWORDS:
            return "Present"
        
        # Apply patterns
        normalized = date_str
        for pattern, replacement in self.DATE_PATTERNS:
            normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
        
        return normalized
    
    def normalize_in_text(self, text: str) -> str:
        """Normalize dates within text content"""
        normalized = text
        
        # Normalize "Present" keywords
        for keyword in self.PRESENT_KEYWORDS:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            normalized = re.sub(pattern, 'Present', normalized, flags=re.IGNORECASE)
        
        # Normalize date ranges (e.g., "Jan 2020 - Present")
        date_range_pattern = r'(\w+\s+\d{4})\s*[-–—]\s*(present|current|now)'
        normalized = re.sub(date_range_pattern, r'\1 - Present', normalized, flags=re.IGNORECASE)
        
        return normalized
    
    def normalize_year_only(self, year_str: str) -> str:
        """Normalize year-only dates (e.g., "2020" -> "2020")"""
        year_match = re.match(r'^\d{4}$', year_str.strip())
        if year_match:
            return year_match.group(0)
        return year_str

