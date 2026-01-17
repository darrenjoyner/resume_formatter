"""Base renderer interface"""

from abc import ABC, abstractmethod
from pathlib import Path
from app.models.resume import ResumeData
from app.models.template import TemplateConfig


class ResumeRenderer(ABC):
    """Base class for resume renderers"""
    
    @abstractmethod
    def render(self, resume_data: ResumeData, template: TemplateConfig, output_path: Path) -> Path:
        """Render resume to output file"""
        pass
    
    @abstractmethod
    def get_output_extension(self) -> str:
        """Get file extension for this renderer"""
        pass

