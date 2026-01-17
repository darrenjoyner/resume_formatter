"""Main resume normalizer"""

from app.models.resume import ResumeData
from .date_normalizer import DateNormalizer
from .bullet_normalizer import BulletNormalizer
from .contact_normalizer import ContactNormalizer
from .text_normalizer import TextNormalizer


class ResumeNormalizer:
    """Normalize resume data according to spec rules"""
    
    def __init__(self):
        self.date_normalizer = DateNormalizer()
        self.bullet_normalizer = BulletNormalizer()
        self.contact_normalizer = ContactNormalizer()
        self.text_normalizer = TextNormalizer()
    
    def normalize(self, resume_data: ResumeData) -> ResumeData:
        """Normalize all aspects of resume data"""
        # Normalize contact info
        resume_data.contact = self.contact_normalizer.normalize(resume_data.contact)
        
        # Normalize each section
        for section in resume_data.sections:
            # Normalize text (whitespace, encoding, hyphenation)
            section.content = self.text_normalizer.normalize(section.content)
            
            # Normalize bullets
            section.content = self.bullet_normalizer.normalize(section.content)
            
            # Normalize dates (within content)
            section.content = self.date_normalizer.normalize_in_text(section.content)
        
        return resume_data

