"""Parser factory"""

from pathlib import Path
from app.parsers.pdf_parser import PDFParser
from app.parsers.docx_parser import DOCXParser
from app.parsers.txt_parser import TXTParser
from app.parsers.base import ResumeParser


def get_parser(file_path: Path) -> ResumeParser:
    """Get appropriate parser for file type"""
    parsers = [PDFParser(), DOCXParser(), TXTParser()]
    
    for parser in parsers:
        if parser.can_parse(file_path):
            return parser
    
    raise ValueError(f"No parser available for file: {file_path}")

