"""Convert uploaded template files to JSON format"""

from pathlib import Path
from typing import Optional, Dict, Any
import re

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.models.template import TemplateConfig, TypographyConfig, CompanyBrandingConfig, SectionConfig, DEFAULT_TEMPLATE


class TemplateConverter:
    """Converts uploaded template files to TemplateConfig JSON"""
    
    def convert_file(self, file_path: Path, file_type: str) -> TemplateConfig:
        """Convert uploaded template file to TemplateConfig"""
        file_type = file_type.lower()
        
        if file_type in ['.doc', '.docx', '.dotx']:
            return self._convert_docx(file_path)
        elif file_type == '.txt':
            return self._convert_txt(file_path)
        elif file_type == '.pdf':
            # PDF parsing is complex - for now, extract what we can
            return self._convert_pdf(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def _convert_docx(self, file_path: Path) -> TemplateConfig:
        """Convert DOC/DOCX/DOTX template to TemplateConfig"""
        # python-docx doesn't support .doc (old Word format) or .dotx files directly
        # .doc files need to be converted to .docx first (not implemented - would require additional library)
        if file_path.suffix.lower() == '.doc':
            raise ValueError(
                ".doc files (old Word format) are not directly supported for templates. "
                "Please convert to .docx format first, or use .docx, .dotx, .pdf, or .txt files."
            )
        
        # python-docx doesn't support .dotx files directly due to content type
        # Convert .dotx to .docx by modifying internal XML
        if file_path.suffix.lower() == '.dotx':
            import tempfile
            import zipfile
            import shutil
            
            # Create a temporary .docx file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_file:
                tmp_path = Path(tmp_file.name)
            
            try:
                # Copy .dotx to .docx (they're both ZIP files)
                shutil.copy2(file_path, tmp_path)
                
                # Modify [Content_Types].xml to change template to document
                with zipfile.ZipFile(tmp_path, 'r') as zin:
                    with zipfile.ZipFile(tmp_path.with_suffix('.tmp.docx'), 'w', zipfile.ZIP_DEFLATED) as zout:
                        for item in zin.infolist():
                            data = zin.read(item.filename)
                            # Replace template content type with document content type
                            if item.filename == '[Content_Types].xml':
                                data = data.replace(
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml',
                                    b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                                )
                            zout.writestr(item, data)
                
                # Replace original with modified version
                shutil.move(tmp_path.with_suffix('.tmp.docx'), tmp_path)
                
                # Now we can open it with python-docx
                doc = Document(tmp_path)
            finally:
                # Clean up temp files
                if tmp_path.exists():
                    tmp_path.unlink()
                if tmp_path.with_suffix('.tmp.docx').exists():
                    tmp_path.with_suffix('.tmp.docx').unlink()
        else:
            doc = Document(file_path)
        
        # Start with default template structure
        template = DEFAULT_TEMPLATE.model_copy(deep=True)
        template.template_id = str(file_path.stem)  # Use filename as base
        
        # Extract branding information from header
        branding = self._extract_branding_from_docx(doc)
        if branding:
            template.branding = branding
        
        # Extract typography from document
        typography = self._extract_typography_from_docx(doc)
        if typography:
            template.typography = typography
        
        # Extract sections
        sections = self._extract_sections_from_docx(doc)
        if sections:
            template.sections = sections
        
        return template
    
    def _extract_branding_from_docx(self, doc: Document) -> Optional[CompanyBrandingConfig]:
        """Extract company branding from DOCX header"""
        # Look at first few paragraphs for company name and department
        company_name = None
        department_name = None
        template_label = "Resume Template"  # Default
        
        # Check first paragraph for company name (usually bold, centered, larger font)
        for i, para in enumerate(doc.paragraphs[:5]):
            if not para.text.strip():
                continue
            
            text = para.text.strip()
            runs = para.runs
            
            # Check if this looks like a company name (bold, large font, centered)
            if runs and (runs[0].bold or para.alignment == WD_ALIGN_PARAGRAPH.CENTER):
                font_size = runs[0].font.size
                if font_size and font_size.pt >= 11:
                    if not company_name:
                        company_name = text
                    elif not department_name and len(text) < 30:
                        department_name = text
                        break
            
            # Look for template label on the right side
            # This would be in a table or right-aligned paragraph
            if para.alignment == WD_ALIGN_PARAGRAPH.RIGHT:
                if "template" in text.lower() or "resume" in text.lower():
                    template_label = text
        
        if company_name:
            return CompanyBrandingConfig(
                company_name=company_name.upper(),
                department_name=department_name.upper() if department_name else "TALENT ACQUISITION",
                template_label=template_label
            )
        
        return None
    
    def _extract_typography_from_docx(self, doc: Document) -> Optional[TypographyConfig]:
        """Extract typography settings from DOCX"""
        # Sample paragraphs to determine font settings
        font_family = "Calibri"  # Default
        base_font_size = 11
        name_font_size = 14
        section_header_font_size = 12
        
        # Check first 20 paragraphs for font information
        for para in doc.paragraphs[:20]:
            if not para.text.strip():
                continue
            
            runs = para.runs
            if runs:
                run = runs[0]
                
                # Get font family
                if run.font.name:
                    font_family = run.font.name
                
                # Get font sizes based on paragraph style
                if run.font.size:
                    size_pt = run.font.size.pt
                    
                    # Large text (likely name)
                    if size_pt >= 13 and run.bold:
                        name_font_size = int(size_pt)
                    # Medium text (likely headers)
                    elif size_pt >= 11 and run.bold:
                        section_header_font_size = int(size_pt)
                    # Regular text
                    elif 9 <= size_pt <= 12:
                        base_font_size = int(size_pt)
        
        return TypographyConfig(
            font_family=font_family,
            base_font_size_pt=base_font_size,
            name_font_size_pt=name_font_size,
            section_header_font_size_pt=section_header_font_size
        )
    
    def _extract_sections_from_docx(self, doc: Document) -> Optional[list]:
        """Extract section structure from DOCX"""
        sections = []
        section_order = 10
        
        # Common section headers
        section_patterns = {
            'summary': ['professional summary', 'summary', 'objective', 'profile'],
            'experience': ['professional experience', 'experience', 'work experience', 'employment'],
            'education': ['education', 'academic', 'qualifications'],
            'skills': ['technical skills', 'skills', 'competencies', 'technical competencies']
        }
        
        for para in doc.paragraphs:
            text = para.text.strip().upper()
            
            # Check if this looks like a section header (bold, uppercase, short)
            runs = para.runs
            if runs and runs[0].bold and len(text) < 50:
                # Match against known section patterns
                for section_id, patterns in section_patterns.items():
                    for pattern in patterns:
                        if pattern.upper() in text:
                            sections.append(SectionConfig(
                                id=section_id,
                                label=para.text.strip(),
                                order=section_order
                            ))
                            section_order += 10
                            break
        
        # If we found sections, return them; otherwise use default structure
        if sections:
            return sections
        
        return None
    
    def _convert_txt(self, file_path: Path) -> TemplateConfig:
        """Convert TXT template to TemplateConfig"""
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        template = DEFAULT_TEMPLATE.model_copy(deep=True)
        template.template_id = str(file_path.stem)
        
        # Try to extract company name from first few lines
        company_name = None
        for line in lines[:5]:
            line = line.strip()
            if line and len(line) < 50:
                company_name = line.upper()
                break
        
        if company_name:
            template.branding = CompanyBrandingConfig(
                company_name=company_name,
                department_name="TALENT ACQUISITION",
                template_label="Resume Template"
            )
        
        return template
    
    def _convert_pdf(self, file_path: Path) -> TemplateConfig:
        """Convert PDF template to TemplateConfig"""
        # PDF parsing is limited - use default structure
        # In a production system, would use PDF parsing libraries
        template = DEFAULT_TEMPLATE.model_copy(deep=True)
        template.template_id = str(file_path.stem)
        
        # Try to extract text for basic info
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                if pdf.pages:
                    first_page = pdf.pages[0]
                    text = first_page.extract_text()
                    if text:
                        # Try to find company name in first few lines
                        lines = text.split('\n')[:5]
                        for line in lines:
                            line = line.strip()
                            if line and len(line) < 50:
                                template.branding = CompanyBrandingConfig(
                                    company_name=line.upper(),
                                    department_name="TALENT ACQUISITION",
                                    template_label="Resume Template"
                                )
                                break
        except ImportError:
            pass  # pdfplumber not available
        except Exception:
            pass  # PDF parsing failed
        
        return template


# Global converter instance
template_converter = TemplateConverter()

