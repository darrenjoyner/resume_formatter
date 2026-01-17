"""TXT resume parser for plain text resumes"""

from pathlib import Path
from typing import Optional
import re

from app.parsers.base import ResumeParser, ParseResult
from app.models.resume import ResumeData, ResumeSection, ContactInfo, QualityFlag
from app.config import settings


class TXTParser(ResumeParser):
    """TXT parser for plain text resumes"""
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a TXT"""
        return file_path.suffix.lower() == ".txt"
    
    def get_page_count(self, file_path: Path) -> int:
        """Estimate page count from TXT (approximate: ~50 lines per page)"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
                return max(1, len(lines) // 50)
        except Exception:
            return 0
    
    def parse(self, file_path: Path) -> ParseResult:
        """Parse TXT resume"""
        quality_flags = []
        
        # Check file size
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > settings.max_single_file_size_mb:
            quality_flags.append(QualityFlag.LARGE_FILE)
        
        try:
            # Read text file
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            
            if not text or len(text.strip()) < 50:
                return ParseResult(
                    resume_data=ResumeData(quality_flags=quality_flags),
                    error="File appears to be empty or too short",
                    quality_flags=quality_flags
                )
            
            # Parse contact info and sections
            contact = self._extract_contact_info(text)
            sections = self._extract_sections(text)
            
            resume_data = ResumeData(
                contact=contact,
                sections=sections,
                quality_flags=quality_flags,
                metadata={
                    "file_size_mb": file_size_mb,
                    "source": "txt"
                }
            )
            
            return ParseResult(resume_data=resume_data, quality_flags=quality_flags)
            
        except Exception as e:
            return ParseResult(
                resume_data=ResumeData(quality_flags=quality_flags),
                error=f"Error parsing TXT file: {str(e)}",
                quality_flags=quality_flags
            )
    
    def _extract_contact_info(self, text: str) -> Optional[ContactInfo]:
        """Extract contact information from text"""
        lines = text.split('\n')[:10]  # Check first 10 lines
        email = None
        phone = None
        name = None
        
        # Look for email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        for line in lines:
            email_match = re.search(email_pattern, line)
            if email_match:
                email = email_match.group()
                break
        
        # Look for phone
        phone_pattern = r'(\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'
        for line in lines:
            phone_match = re.search(phone_pattern, line)
            if phone_match:
                phone = phone_match.group().strip()
                break
        
        # First non-empty line is often the name
        for line in lines:
            line = line.strip()
            if line and not email and not phone and len(line) < 50:
                name = line
                break
        
        if email or phone or name:
            return ContactInfo(
                name=name,
                email=email,
                phone=phone
            )
        return None
    
    def _extract_sections(self, text: str) -> list[ResumeSection]:
        """Extract sections from text"""
        sections = []
        
        # Common section headers
        section_patterns = [
            r'^(EXPERIENCE|WORK EXPERIENCE|EMPLOYMENT|PROFESSIONAL EXPERIENCE)',
            r'^(EDUCATION|ACADEMIC)',
            r'^(SKILLS|TECHNICAL SKILLS|COMPETENCIES)',
            r'^(PROJECTS|PROJECT EXPERIENCE)',
            r'^(CERTIFICATIONS|CERTIFICATES)',
            r'^(AWARDS|HONORS)',
            r'^(SUMMARY|PROFESSIONAL SUMMARY|OBJECTIVE)',
        ]
        
        lines = text.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            line_upper = line.strip().upper()
            section_found = False
            
            for pattern in section_patterns:
                if re.match(pattern, line_upper):
                    # Save previous section
                    if current_section and current_content:
                        sections.append(ResumeSection(
                            title=current_section,
                            content='\n'.join(current_content)
                        ))
                    
                    # Start new section
                    current_section = line.strip()
                    current_content = []
                    section_found = True
                    break
            
            if not section_found and current_section:
                if line.strip():
                    current_content.append(line.strip())
        
        # Add last section
        if current_section and current_content:
            sections.append(ResumeSection(
                title=current_section,
                content='\n'.join(current_content)
            ))
        
        return sections


