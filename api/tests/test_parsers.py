"""Tests for resume parsers"""

import pytest
from pathlib import Path
from app.parsers.pdf_parser import PDFParser
from app.parsers.docx_parser import DOCXParser
from app.parsers.parser_factory import get_parser


class TestPDFParser:
    """Test PDF parser"""
    
    def test_can_parse_pdf(self, temp_dir):
        """Test PDF detection"""
        parser = PDFParser()
        pdf_file = temp_dir / "test.pdf"
        pdf_file.touch()
        assert parser.can_parse(pdf_file)
        assert not parser.can_parse(temp_dir / "test.docx")
    
    def test_get_page_count(self, temp_dir):
        """Test page count extraction"""
        # Note: Would need actual PDF file for real test
        parser = PDFParser()
        # This test would require a real PDF file
        pass


class TestDOCXParser:
    """Test DOCX parser"""
    
    def test_can_parse_docx(self, temp_dir):
        """Test DOCX detection"""
        parser = DOCXParser()
        docx_file = temp_dir / "test.docx"
        docx_file.touch()
        assert parser.can_parse(docx_file)
        assert parser.can_parse(temp_dir / "test.doc")
        assert not parser.can_parse(temp_dir / "test.pdf")


class TestParserFactory:
    """Test parser factory"""
    
    def test_get_parser_pdf(self, temp_dir):
        """Test getting PDF parser"""
        pdf_file = temp_dir / "test.pdf"
        pdf_file.touch()
        parser = get_parser(pdf_file)
        assert isinstance(parser, PDFParser)
    
    def test_get_parser_docx(self, temp_dir):
        """Test getting DOCX parser"""
        docx_file = temp_dir / "test.docx"
        docx_file.touch()
        parser = get_parser(docx_file)
        assert isinstance(parser, DOCXParser)
    
    def test_get_parser_unsupported(self, temp_dir):
        """Test unsupported file type"""
        txt_file = temp_dir / "test.txt"
        txt_file.touch()
        with pytest.raises(ValueError):
            get_parser(txt_file)

