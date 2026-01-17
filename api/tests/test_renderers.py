"""Tests for resume renderers"""

import pytest
from pathlib import Path
from app.renderers import TXTRenderer, PDFRenderer, DOCXRenderer, get_renderer
from app.models.template import DEFAULT_TEMPLATE


class TestTXTRenderer:
    """Test TXT renderer"""
    
    def test_render_txt(self, temp_dir, test_resume_data):
        """Test TXT rendering"""
        renderer = TXTRenderer()
        output_path = temp_dir / "output.txt"
        result_path = renderer.render(test_resume_data, DEFAULT_TEMPLATE, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == ".txt"
        
        # Check content
        content = result_path.read_text()
        assert test_resume_data.contact.name.upper() in content
        assert "EXPERIENCE" in content or "experience" in content


class TestPDFRenderer:
    """Test PDF renderer"""
    
    def test_render_pdf(self, temp_dir, test_resume_data):
        """Test PDF rendering"""
        renderer = PDFRenderer()
        output_path = temp_dir / "output.pdf"
        result_path = renderer.render(test_resume_data, DEFAULT_TEMPLATE, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == ".pdf"


class TestDOCXRenderer:
    """Test DOCX renderer"""
    
    def test_render_docx(self, temp_dir, test_resume_data):
        """Test DOCX rendering"""
        renderer = DOCXRenderer()
        output_path = temp_dir / "output.docx"
        result_path = renderer.render(test_resume_data, DEFAULT_TEMPLATE, output_path)
        
        assert result_path.exists()
        assert result_path.suffix == ".docx"


class TestRendererFactory:
    """Test renderer factory"""
    
    def test_get_renderer_pdf(self):
        """Test getting PDF renderer"""
        renderer = get_renderer("pdf")
        assert isinstance(renderer, PDFRenderer)
    
    def test_get_renderer_docx(self):
        """Test getting DOCX renderer"""
        renderer = get_renderer("docx")
        assert isinstance(renderer, DOCXRenderer)
    
    def test_get_renderer_txt(self):
        """Test getting TXT renderer"""
        renderer = get_renderer("txt")
        assert isinstance(renderer, TXTRenderer)
    
    def test_get_renderer_unsupported(self):
        """Test unsupported format"""
        with pytest.raises(ValueError):
            get_renderer("html")

