"""Resume data models"""

from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ResumeSection(BaseModel):
    """A section of a resume"""
    section_id: str = Field(description="Section identifier")
    content: str = Field(description="Section content (normalized text)")
    raw_content: Optional[str] = Field(default=None, description="Original content before normalization")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ContactInfo(BaseModel):
    """Contact information"""
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    website: Optional[str] = None


class QualityFlag(str, Enum):
    """Quality flags for parsed resumes"""
    MULTI_COLUMN_DETECTED = "multi_column_detected"
    SCANNED_PDF = "scanned_pdf"
    TABLE_LAYOUT = "table_layout"
    MISSING_SECTIONS = "missing_sections"
    DATE_FORMAT_ISSUES = "date_format_issues"
    ENCODING_ISSUES = "encoding_issues"
    LARGE_FILE = "large_file"
    MANY_PAGES = "many_pages"


class ResumeData(BaseModel):
    """Parsed and normalized resume data"""
    contact: ContactInfo = Field(default_factory=ContactInfo)
    sections: List[ResumeSection] = Field(default_factory=list)
    quality_flags: List[QualityFlag] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Processing metadata")
    
    def get_section(self, section_id: str) -> Optional[ResumeSection]:
        """Get a section by ID"""
        for section in self.sections:
            if section.section_id == section_id:
                return section
        return None
    
    def has_quality_flag(self, flag: QualityFlag) -> bool:
        """Check if resume has a quality flag"""
        return flag in self.quality_flags

