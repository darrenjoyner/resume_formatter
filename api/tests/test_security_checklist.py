"""Tests for security checklist"""

import pytest
from app.security.checklist import SecurityChecklist, ChecklistStatus


class TestSecurityChecklist:
    """Test security checklist validation"""
    
    def test_checklist_initialization(self):
        """Test checklist initialization"""
        checklist = SecurityChecklist()
        assert len(checklist.items) > 0
    
    def test_run_all_checks(self):
        """Test running all checks"""
        checklist = SecurityChecklist()
        results = checklist.run_all_checks()
        
        assert "summary" in results
        assert "items" in results
        assert "categories" in results
        assert results["summary"]["total"] == len(checklist.items)
    
    def test_is_compliant(self):
        """Test compliance checking"""
        checklist = SecurityChecklist()
        # Compliance depends on configuration
        is_compliant = checklist.is_compliant()
        assert isinstance(is_compliant, bool)
    
    def test_get_failed_required_checks(self):
        """Test getting failed required checks"""
        checklist = SecurityChecklist()
        failed = checklist.get_failed_required_checks()
        assert isinstance(failed, list)

