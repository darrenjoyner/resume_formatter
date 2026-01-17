"""Base parser interface"""

from abc import ABC, abstractmethod
from typing import Optional
from pathlib import Path
from app.models.resume import ResumeData, QualityFlag


class ParseResult:
    """Result of parsing operation"""
    def __init__(
        self,
        resume_data: Optional[ResumeData] = None,
        error: Optional[str] = None,
        quality_flags: Optional[list[QualityFlag]] = None
    ):
        self.resume_data = resume_data
        self.error = error
        self.quality_flags = quality_flags or []
        self.success = resume_data is not None and error is None


class ResumeParser(ABC):
    """Base class for resume parsers"""
    
    @abstractmethod
    def can_parse(self, file_path: Path) -> bool:
        """Check if this parser can handle the file"""
        pass
    
    @abstractmethod
    def parse(self, file_path: Path) -> ParseResult:
        """Parse a resume file"""
        pass
    
    @abstractmethod
    def get_page_count(self, file_path: Path) -> int:
        """Get number of pages in the document"""
        pass

