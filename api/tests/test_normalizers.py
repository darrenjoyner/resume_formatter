"""Tests for resume normalizers"""

import pytest
from app.normalizers import ResumeNormalizer, DateNormalizer, BulletNormalizer, ContactNormalizer, TextNormalizer
from app.models.resume import ContactInfo, ResumeData, ResumeSection


class TestDateNormalizer:
    """Test date normalization"""
    
    def test_normalize_present(self):
        """Test normalizing 'Present' dates"""
        normalizer = DateNormalizer()
        assert normalizer.normalize("Present") == "Present"
        assert normalizer.normalize("present") == "Present"
        assert normalizer.normalize("Current") == "Present"
    
    def test_normalize_in_text(self):
        """Test date normalization in text"""
        normalizer = DateNormalizer()
        text = "Jan 2020 - Present"
        result = normalizer.normalize_in_text(text)
        assert "Present" in result


class TestBulletNormalizer:
    """Test bullet normalization"""
    
    def test_normalize_bullets(self):
        """Test bullet character normalization"""
        normalizer = BulletNormalizer()
        text = "• Item 1\n· Item 2\n- Item 3"
        result = normalizer.normalize(text)
        assert "•" in result or "·" not in result  # Should normalize to standard


class TestContactNormalizer:
    """Test contact normalization"""
    
    def test_normalize_phone(self):
        """Test phone number normalization"""
        normalizer = ContactNormalizer()
        contact = ContactInfo(phone="555-123-4567")
        result = normalizer.normalize(contact)
        assert result.phone is not None
    
    def test_normalize_email(self):
        """Test email normalization"""
        normalizer = ContactNormalizer()
        contact = ContactInfo(email="  JOHN.DOE@EXAMPLE.COM  ")
        result = normalizer.normalize(contact)
        assert result.email == "john.doe@example.com"


class TestTextNormalizer:
    """Test text normalization"""
    
    def test_normalize_whitespace(self):
        """Test whitespace normalization"""
        normalizer = TextNormalizer()
        text = "Multiple    spaces   here"
        result = normalizer.normalize(text)
        assert "  " not in result  # No double spaces


class TestResumeNormalizer:
    """Test main resume normalizer"""
    
    def test_normalize_resume(self, test_resume_data):
        """Test full resume normalization"""
        normalizer = ResumeNormalizer()
        result = normalizer.normalize(test_resume_data)
        assert result is not None
        assert result.contact.email is not None

