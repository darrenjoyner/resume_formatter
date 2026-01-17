"""Pytest configuration and fixtures"""

import pytest
import tempfile
import shutil
from pathlib import Path
from app.models.template import DEFAULT_TEMPLATE, TemplateConfig


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def sample_template():
    """Sample template configuration"""
    return DEFAULT_TEMPLATE


@pytest.fixture
def test_resume_data():
    """Sample resume data for testing"""
    from app.models.resume import ResumeData, ResumeSection, ContactInfo
    
    return ResumeData(
        contact=ContactInfo(
            name="John Doe",
            email="john.doe@example.com",
            phone="(555) 123-4567",
            location="San Francisco, CA"
        ),
        sections=[
            ResumeSection(
                section_id="summary",
                content="Experienced software engineer with 10+ years in Python development."
            ),
            ResumeSection(
                section_id="experience",
                content="Senior Engineer at Tech Corp\n• Led team of 5 developers\n• Built scalable APIs"
            ),
            ResumeSection(
                section_id="education",
                content="BS Computer Science, University of California, 2010"
            ),
        ]
    )

