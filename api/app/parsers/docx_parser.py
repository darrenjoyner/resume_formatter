"""DOCX resume parser with edge case handling"""

from pathlib import Path
from docx import Document
from typing import Optional
import re

from app.parsers.base import ResumeParser, ParseResult
from app.models.resume import ResumeData, ResumeSection, ContactInfo, QualityFlag
from app.config import settings


class DOCXParser(ResumeParser):
    """DOCX parser with support for table-based layouts and complex formatting"""
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a DOCX, DOC, or DOTX"""
        return file_path.suffix.lower() in [".docx", ".doc", ".dotx"]
    
    def get_page_count(self, file_path: Path) -> int:
        """Estimate page count from DOCX (approximate)"""
        try:
            doc = Document(file_path)
            # Rough estimate: ~50 lines per page
            total_paragraphs = len(doc.paragraphs)
            return max(1, total_paragraphs // 50)
        except Exception:
            return 0
    
    def parse(self, file_path: Path) -> ParseResult:
        """Parse DOCX resume"""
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
            doc = Document(file_path)
            
            # Detect table-based layout
            if len(doc.tables) > 2:
                quality_flags.append(QualityFlag.TABLE_LAYOUT)
            
            # Extract text
            text = self._extract_text(doc)
            
            # Parse contact info and sections
            contact = self._extract_contact_info(text, doc)
            sections = self._extract_sections(text, doc)
            
            resume_data = ResumeData(
                contact=contact,
                sections=sections,
                quality_flags=quality_flags,
                metadata={
                    "page_count": page_count,
                    "file_size_mb": file_size_mb,
                    "source": "docx",
                    "table_count": len(doc.tables)
                }
            )
            
            return ParseResult(resume_data=resume_data, quality_flags=quality_flags)
            
        except Exception as e:
            return ParseResult(error=f"DOCX parsing error: {str(e)}", quality_flags=quality_flags)
    
    def _extract_text(self, doc: Document) -> str:
        """Extract text from document"""
        text_parts = []
        
        # Extract from paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                text_parts.append(text)
        
        # Extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    text_parts.append(" | ".join(row_text))
        
        return "\n".join(text_parts)
    
    def _extract_contact_info(self, text: str, doc: Document) -> ContactInfo:
        """Extract contact information"""
        contact = ContactInfo()
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contact.email = emails[0]
        
        # Extract phone
        phone_patterns = [
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            r'\+\d{1,3}[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
        ]
        for pattern in phone_patterns:
            phones = re.findall(pattern, text[:500])
            if phones:
                contact.phone = phones[0]
                break
        
        # Extract name (first paragraph usually)
        if doc.paragraphs:
            first_para = doc.paragraphs[0].text.strip()
            if len(first_para) > 0 and len(first_para) < 80:
                contact.name = first_para
        
        # Extract LinkedIn
        linkedin_pattern = r'linkedin\.com/in/[\w-]+'
        linkedin_matches = re.findall(linkedin_pattern, text, re.IGNORECASE)
        if linkedin_matches:
            contact.linkedin = f"https://www.{linkedin_matches[0]}"
        
        return contact
    
    def _extract_sections(self, text: str, doc: Document) -> list[ResumeSection]:
        """Extract resume sections"""
        sections = []
        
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
            
            section_found = None
            for section_id, pattern in section_patterns.items():
                if re.search(pattern, line_upper):
                    if current_section and current_content:
                        sections.append(ResumeSection(
                            section_id=current_section,
                            content="\n".join(current_content).strip()
                        ))
                    current_section = section_id
                    current_content = []
                    section_found = True
                    break
            
            if not section_found and current_section:
                current_content.append(line)
        
        if current_section and current_content:
            sections.append(ResumeSection(
                section_id=current_section,
                content="\n".join(current_content).strip()
            ))
        
        return sections

