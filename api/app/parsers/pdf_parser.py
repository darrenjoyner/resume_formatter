"""PDF resume parser with edge case handling"""

import pdfplumber
import PyPDF2
from pathlib import Path
from typing import Optional
import re

from app.parsers.base import ResumeParser, ParseResult
from app.models.resume import ResumeData, ResumeSection, ContactInfo, QualityFlag
from app.config import settings


class PDFParser(ResumeParser):
    """PDF parser with support for text-based, scanned, and multi-column PDFs"""
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a PDF"""
        return file_path.suffix.lower() == ".pdf"
    
    def get_page_count(self, file_path: Path) -> int:
        """Get page count from PDF"""
        try:
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                return len(reader.pages)
        except Exception:
            return 0
    
    def parse(self, file_path: Path) -> ParseResult:
        """Parse PDF resume"""
        quality_flags = []
        
        # Check file size
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > settings.max_single_file_size_mb:
            quality_flags.append(QualityFlag.LARGE_FILE)
        
        # Check page count
        page_count = self.get_page_count(file_path)
        if page_count > settings.max_pages_soft:
            quality_flags.append(QualityFlag.MANY_PAGES)
        
        try:
            # Try text-based extraction first
            text = self._extract_text_pdfplumber(file_path)
            
            if not text or len(text.strip()) < 50:
                # Likely scanned PDF or image-based
                quality_flags.append(QualityFlag.SCANNED_PDF)
                # For now, return minimal data - OCR would be needed in production
                return ParseResult(
                    resume_data=ResumeData(quality_flags=quality_flags),
                    error="Scanned PDF detected - OCR not implemented",
                    quality_flags=quality_flags
                )
            
            # Detect multi-column layout
            if self._detect_multi_column(text):
                quality_flags.append(QualityFlag.MULTI_COLUMN_DETECTED)
            
            # Parse contact info and sections
            contact = self._extract_contact_info(text)
            sections = self._extract_sections(text)
            
            resume_data = ResumeData(
                contact=contact,
                sections=sections,
                quality_flags=quality_flags,
                metadata={
                    "page_count": page_count,
                    "file_size_mb": file_size_mb,
                    "source": "pdf"
                }
            )
            
            return ParseResult(resume_data=resume_data, quality_flags=quality_flags)
            
        except Exception as e:
            return ParseResult(error=f"PDF parsing error: {str(e)}", quality_flags=quality_flags)
    
    def _extract_text_pdfplumber(self, file_path: Path) -> str:
        """Extract text using pdfplumber (better layout preservation)"""
        text_parts = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    # Try to preserve reading order
                    text = page.extract_text(layout=True)
                    if text:
                        text_parts.append(text)
        except Exception:
            # Fallback to PyPDF2
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
        
        return "\n\n".join(text_parts)
    
    def _detect_multi_column(self, text: str) -> bool:
        """Detect if text appears to be multi-column"""
        # Simple heuristic: check for multiple consecutive short lines
        lines = text.split("\n")
        short_lines = sum(1 for line in lines if 0 < len(line.strip()) < 40)
        if len(lines) > 10 and short_lines / len(lines) > 0.5:
            return True
        return False
    
    def _extract_contact_info(self, text: str) -> ContactInfo:
        """Extract contact information from text"""
        contact = ContactInfo()
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contact.email = emails[0]
        
        # Extract phone (various formats)
        phone_patterns = [
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # US format
            r'\+\d{1,3}[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',  # International
        ]
        for pattern in phone_patterns:
            phones = re.findall(pattern, text[:500])  # Check first 500 chars
            if phones:
                contact.phone = phones[0]
                break
        
        # Extract name (first line usually)
        lines = text.split("\n")
        if lines:
            first_line = lines[0].strip()
            if len(first_line) > 0 and len(first_line) < 80:
                contact.name = first_line
        
        # Extract LinkedIn URL
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedin_matches = re.findall(linkedin_pattern, text, re.IGNORECASE)
        if linkedin_matches:
            contact.linkedin = f"https://www.{linkedin_matches[0]}"
        
        return contact
    
    def _extract_sections(self, text: str) -> list[ResumeSection]:
        """Extract resume sections"""
        sections = []
        
        # Common section headers
        section_patterns = {
            "summary": r"(?:summary|profile|objective|about)",
            "experience": r"(?:experience|employment|work history|professional experience)",
            "education": r"(?:education|academic|qualifications)",
            "skills": r"(?:skills|technical competencies|competencies|technical skills)",
        }
        
        lines = text.split("\n")
        current_section = None
        current_content = []
        
        for line in lines:
            line_upper = line.strip().upper()
            
            # Check if line is a section header
            section_found = None
            for section_id, pattern in section_patterns.items():
                if re.search(pattern, line_upper):
                    # Save previous section
                    if current_section and current_content:
                        sections.append(ResumeSection(
                            section_id=current_section,
                            content="\n".join(current_content).strip()
                        ))
                    # Start new section
                    current_section = section_id
                    current_content = []
                    section_found = True
                    break
            
            if not section_found and current_section:
                current_content.append(line)
        
        # Save last section
        if current_section and current_content:
            sections.append(ResumeSection(
                section_id=current_section,
                content="\n".join(current_content).strip()
            ))
        
        return sections

