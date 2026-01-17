"""Template configuration models"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class TypographyConfig(BaseModel):
    """Typography configuration for template"""
    font_family: str = Field(default="Calibri", description="Base font family")
    base_font_size_pt: int = Field(default=11, ge=8, le=14, description="Base font size in points")
    name_font_size_pt: int = Field(default=14, ge=12, le=18, description="Name font size in points")
    section_header_font_size_pt: int = Field(default=12, ge=10, le=16, description="Section header font size")
    line_height: float = Field(default=1.15, ge=1.0, le=2.0, description="Line height multiplier")


class CompanyBrandingConfig(BaseModel):
    """Company branding configuration"""
    company_name: str = Field(default="WREN LIVESEY", description="Company name for header")
    department_name: str = Field(default="TALENT ACQUISITION", description="Department name for header")
    template_label: str = Field(default="Resume Template", description="Template label on right side")


class SectionConfig(BaseModel):
    """Section configuration"""
    id: str = Field(description="Section identifier (summary, skills, experience, education)")
    label: Optional[str] = Field(default=None, description="Display label for section")
    order: int = Field(ge=0, description="Display order (lower numbers first)")


class TemplateConfig(BaseModel):
    """Template configuration matching spec"""
    schema_version: str = Field(default="1.0.0")
    template_id: str = Field(default="tmpl_company_standard_v1")
    name: str = Field(default="Company Standard Resume Format")
    locked: bool = Field(default=True, description="Whether template can be modified")
    ats_mode: bool = Field(default=True, description="ATS-safe rendering mode")
    typography: TypographyConfig = Field(default_factory=TypographyConfig)
    branding: CompanyBrandingConfig = Field(default_factory=CompanyBrandingConfig)
    sections: List[SectionConfig] = Field(default_factory=list)
    
    def get_section_order(self) -> List[str]:
        """Get ordered list of section IDs"""
        return [s.id for s in sorted(self.sections, key=lambda x: x.order)]
    
    def get_section_label(self, section_id: str) -> str:
        """Get label for a section, or default based on ID"""
        for section in self.sections:
            if section.id == section_id:
                return section.label or section.id.upper().replace("_", " ")
        return section_id.upper().replace("_", " ")


# Default template from spec - matches WREN LIVESEY template format
DEFAULT_TEMPLATE = TemplateConfig(
    schema_version="1.0.0",
    template_id="tmpl_company_standard_v1",
    name="Company Standard Resume Format",
    locked=True,
    ats_mode=True,
    typography=TypographyConfig(),
    branding=CompanyBrandingConfig(
        company_name="WREN LIVESEY",
        department_name="TALENT ACQUISITION",
        template_label="Resume Template"
    ),
    sections=[
        SectionConfig(id="summary", label="Professional Summary", order=10),
        SectionConfig(id="experience", label="PROFESSIONAL EXPERIENCE", order=20),
        SectionConfig(id="education", label="EDUCATION", order=30),
        SectionConfig(id="skills", label="TECHNICAL SKILLS", order=40),
    ]
)

