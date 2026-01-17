"""Tests for template configuration"""

import pytest
from app.models.template import TemplateConfig, TypographyConfig, SectionConfig, DEFAULT_TEMPLATE


class TestTemplateConfig:
    """Test template configuration"""
    
    def test_default_template(self):
        """Test default template structure"""
        assert DEFAULT_TEMPLATE.template_id == "tmpl_company_standard_v1"
        assert DEFAULT_TEMPLATE.locked is True
        assert DEFAULT_TEMPLATE.ats_mode is True
        assert len(DEFAULT_TEMPLATE.sections) == 4
    
    def test_get_section_order(self):
        """Test section ordering"""
        order = DEFAULT_TEMPLATE.get_section_order()
        assert "summary" in order
        assert "skills" in order
        assert "experience" in order
        assert "education" in order
    
    def test_get_section_label(self):
        """Test section label retrieval"""
        label = DEFAULT_TEMPLATE.get_section_label("skills")
        assert "SKILLS" in label or "COMPETENCIES" in label  # Updated to TECHNICAL SKILLS
        
        label = DEFAULT_TEMPLATE.get_section_label("summary")
        assert "summary" in label.lower()

