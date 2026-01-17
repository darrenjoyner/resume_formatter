"""Contact information normalization"""

import re
from app.models.resume import ContactInfo


class ContactNormalizer:
    """Normalize contact information"""
    
    def normalize(self, contact: ContactInfo) -> ContactInfo:
        """Normalize contact info fields"""
        if contact.name:
            contact.name = self._normalize_name(contact.name)
        
        if contact.phone:
            contact.phone = self._normalize_phone(contact.phone)
        
        if contact.email:
            contact.email = contact.email.lower().strip()
        
        if contact.location:
            contact.location = self._normalize_location(contact.location)
        
        return contact
    
    def _normalize_name(self, name: str) -> str:
        """Normalize name formatting"""
        # Remove extra whitespace
        name = ' '.join(name.split())
        
        # Title case (but preserve initials)
        # Simple approach: capitalize first letter of each word
        words = name.split()
        normalized_words = []
        for word in words:
            if '.' in word:  # Likely an initial
                normalized_words.append(word.upper())
            else:
                normalized_words.append(word.capitalize())
        
        return ' '.join(normalized_words)
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number format"""
        # Remove all non-digit characters except +
        digits = re.sub(r'[^\d+]', '', phone)
        
        # Format US numbers: (XXX) XXX-XXXX
        if len(digits) == 10 or (len(digits) == 11 and digits.startswith('1')):
            if digits.startswith('1'):
                digits = digits[1:]
            return f"({digits[0:3]}) {digits[3:6]}-{digits[6:10]}"
        
        # For international, keep + prefix if present
        if digits.startswith('+'):
            return digits
        elif len(digits) > 10:
            return '+' + digits
        
        # Return as-is if formatting unclear
        return phone
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location format"""
        # Remove extra whitespace
        location = ' '.join(location.split())
        
        # Capitalize appropriately (city, state format)
        parts = location.split(',')
        if len(parts) == 2:
            city = parts[0].strip().title()
            state = parts[1].strip().upper()  # State abbreviations in caps
            return f"{city}, {state}"
        
        return location.title()

