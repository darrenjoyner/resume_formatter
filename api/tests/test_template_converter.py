"""Tests for template converter"""

import pytest
import tempfile
from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.templates.converter import TemplateConverter
from app.models.template import TemplateConfig, DEFAULT_TEMPLATE


class TestTemplateConverter:
    """Test template converter functionality"""
    
    def test_convert_docx_basic(self, temp_dir):
        """Test converting a basic DOCX template"""
        converter = TemplateConverter()
        
        # Create a simple DOCX file
        doc_path = temp_dir / "test_template.docx"
        doc = Document()
        
        # Add company name (centered, bold)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("TEST COMPANY")
        run.font.bold = True
        run.font.size = Pt(12)
        
        # Add department
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.add_run("DEPARTMENT NAME")
        
        # Add section header
        p3 = doc.add_paragraph()
        run3 = p3.add_run("PROFESSIONAL EXPERIENCE")
        run3.font.bold = True
        run3.font.size = Pt(12)
        
        doc.save(str(doc_path))
        
        # Convert
        template = converter.convert_file(doc_path, ".docx")
        
        assert isinstance(template, TemplateConfig)
        assert template.branding is not None
        assert "TEST COMPANY" in template.branding.company_name.upper()
    
    def test_convert_txt_basic(self, temp_dir):
        """Test converting a TXT template"""
        converter = TemplateConverter()
        
        # Create a simple TXT file
        txt_path = temp_dir / "test_template.txt"
        with open(txt_path, 'w') as f:
            f.write("COMPANY NAME\n")
            f.write("Department\n")
            f.write("\n")
            f.write("Professional Summary\n")
        
        # Convert
        template = converter.convert_file(txt_path, ".txt")
        
        assert isinstance(template, TemplateConfig)
        assert template.branding is not None
    
    def test_convert_pdf_fallback(self, temp_dir):
        """Test converting PDF falls back to default structure"""
        converter = TemplateConverter()
        
        # Create a dummy PDF file (just text for now)
        # In real scenario, would use actual PDF
        pdf_path = temp_dir / "test_template.pdf"
        pdf_path.write_bytes(b"%PDF-1.4\n")
        
        # Convert - should use default structure
        template = converter.convert_file(pdf_path, ".pdf")
        
        assert isinstance(template, TemplateConfig)
        # Should fall back to default branding
        assert template.branding is not None
    
    def test_convert_unsupported_format(self, temp_dir):
        """Test error on unsupported format"""
        converter = TemplateConverter()
        
        file_path = temp_dir / "test.txt"
        file_path.write_text("test")
        
        with pytest.raises(ValueError, match="Unsupported file type"):
            converter.convert_file(file_path, ".xyz")
    
    def test_extract_branding_from_docx(self, temp_dir):
        """Test extracting branding information from DOCX"""
        converter = TemplateConverter()
        
        doc_path = temp_dir / "branding_test.docx"
        doc = Document()
        
        # Company name - bold, centered, large font
        p1 = doc.add_paragraph()
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run1 = p1.add_run("ACME CORPORATION")
        run1.font.bold = True
        run1.font.size = Pt(14)
        
        # Department
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.add_run("HUMAN RESOURCES")
        
        doc.save(str(doc_path))
        
        branding = converter._extract_branding_from_docx(Document(str(doc_path)))
        
        assert branding is not None
        assert "ACME" in branding.company_name.upper()
    
    def test_extract_typography_from_docx(self, temp_dir):
        """Test extracting typography settings from DOCX"""
        converter = TemplateConverter()
        
        doc_path = temp_dir / "typography_test.docx"
        doc = Document()
        
        # Add paragraphs with different font sizes
        p1 = doc.add_paragraph("Name")
        p1.runs[0].font.size = Pt(14)
        p1.runs[0].font.bold = True
        
        p2 = doc.add_paragraph("Section Header")
        p2.runs[0].font.size = Pt(12)
        p2.runs[0].font.bold = True
        
        p3 = doc.add_paragraph("Body text")
        p3.runs[0].font.size = Pt(11)
        
        doc.save(str(doc_path))
        
        typography = converter._extract_typography_from_docx(Document(str(doc_path)))
        
        assert typography is not None
        assert typography.name_font_size_pt == 14
        assert typography.section_header_font_size_pt == 12
    
    def test_extract_sections_from_docx(self, temp_dir):
        """Test extracting sections from DOCX"""
        converter = TemplateConverter()
        
        doc_path = temp_dir / "sections_test.docx"
        doc = Document()
        
        # Add section headers
        for section_name in ["PROFESSIONAL SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS"]:
            p = doc.add_paragraph(section_name)
            p.runs[0].font.bold = True
        
        doc.save(str(doc_path))
        
        sections = converter._extract_sections_from_docx(Document(str(doc_path)))
        
        assert sections is not None
        assert len(sections) > 0
        # Check that expected sections were found
        section_ids = [s.id for s in sections]
        assert "summary" in section_ids or "experience" in section_ids

