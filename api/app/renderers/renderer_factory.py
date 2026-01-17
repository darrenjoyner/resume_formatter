"""Renderer factory"""

from app.renderers.pdf_renderer import PDFRenderer
from app.renderers.docx_renderer import DOCXRenderer
from app.renderers.txt_renderer import TXTRenderer
from app.renderers.base import ResumeRenderer


def get_renderer(output_format: str) -> ResumeRenderer:
    """Get appropriate renderer for output format"""
    format_lower = output_format.lower()
    
    if format_lower == "pdf":
        return PDFRenderer()
    elif format_lower in ["docx", "doc"]:
        return DOCXRenderer()
    elif format_lower == "txt":
        return TXTRenderer()
    else:
        raise ValueError(f"Unsupported output format: {output_format}")

