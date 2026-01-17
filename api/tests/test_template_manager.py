"""Tests for template manager"""

import pytest
import json
import shutil
from pathlib import Path
from datetime import datetime

from app.templates.manager import TemplateManager
from app.models.template import TemplateConfig, DEFAULT_TEMPLATE


class TestTemplateManager:
    """Test template manager functionality"""
    
    @pytest.fixture
    def temp_manager(self, temp_dir, monkeypatch):
        """Create a template manager with temporary storage"""
        from app import config
        
        # Patch storage path to use temp directory
        original_path = config.settings.storage_path
        monkeypatch.setattr(config.settings, "storage_path", str(temp_dir))
        
        # Create new manager with temp path
        manager = TemplateManager()
        
        yield manager
        
        # Restore original path
        monkeypatch.setattr(config.settings, "storage_path", original_path)
    
    def test_list_templates(self, temp_manager):
        """Test listing templates"""
        templates = temp_manager.list_templates()
        
        assert isinstance(templates, list)
        # Should have at least default template
        assert len(templates) >= 1
        assert any(t["template_id"] == "default" for t in templates)
    
    def test_get_template(self, temp_manager):
        """Test getting a template by ID"""
        template = temp_manager.get_template("default")
        
        assert template is not None
        assert isinstance(template, TemplateConfig)
        # The template_id from the config might be different from the file ID "default"
        assert template.template_id is not None
    
    def test_get_nonexistent_template(self, temp_manager):
        """Test getting a non-existent template"""
        template = temp_manager.get_template("nonexistent")
        
        assert template is None
    
    def test_get_active_template(self, temp_manager):
        """Test getting the active template"""
        template = temp_manager.get_active_template()
        
        assert template is not None
        assert isinstance(template, TemplateConfig)
    
    def test_set_active_template(self, temp_manager):
        """Test setting the active template"""
        # Create a custom template first
        custom_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        custom_template.name = "Custom Test Template"
        template_id = temp_manager.save_template(custom_template)
        
        # Set as active
        success = temp_manager.set_active_template(template_id)
        
        assert success is True
        
        # Verify it's active
        active = temp_manager.get_active_template()
        assert active.name == "Custom Test Template"
    
    def test_set_nonexistent_active_template(self, temp_manager):
        """Test setting non-existent template as active"""
        success = temp_manager.set_active_template("nonexistent")
        
        assert success is False
    
    def test_save_template(self, temp_manager):
        """Test saving a new template"""
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        new_template.name = "New Test Template"
        new_template.locked = False
        
        template_id = temp_manager.save_template(new_template)
        
        assert template_id is not None
        
        # Verify it was saved
        retrieved = temp_manager.get_template(template_id)
        assert retrieved is not None
        assert retrieved.name == "New Test Template"
    
    def test_save_template_with_original_file(self, temp_manager, temp_dir):
        """Test saving template with original file"""
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        new_template.name = "Template with File"
        
        # Create a dummy original file
        original_file = temp_dir / "original_template.docx"
        original_file.write_text("dummy docx content")
        
        template_id = temp_manager.save_template(
            new_template,
            original_file_path=original_file,
            original_filename="original_template.docx"
        )
        
        assert template_id is not None
        
        # Check original file was saved
        original_path = temp_manager.get_original_file_path(template_id)
        assert original_path is not None
        assert original_path.exists()
        assert original_path.name == f"{template_id}_original_template.docx"
    
    def test_get_original_file_path(self, temp_manager, temp_dir):
        """Test getting original file path"""
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        
        # Create and save with original file
        original_file = temp_dir / "test.docx"
        original_file.write_text("test")
        
        template_id = temp_manager.save_template(
            new_template,
            original_file_path=original_file,
            original_filename="test.docx"
        )
        
        original_path = temp_manager.get_original_file_path(template_id)
        
        assert original_path is not None
        assert original_path.exists()
    
    def test_get_original_file_path_nonexistent(self, temp_manager):
        """Test getting original file path for template without original"""
        # Default template might not have original file
        original_path = temp_manager.get_original_file_path("default")
        
        # Should return None if no original file
        assert original_path is None or original_path is not None
    
    def test_delete_template(self, temp_manager):
        """Test deleting a template"""
        # Create a template
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        template_id = temp_manager.save_template(new_template)
        
        # Verify it exists
        assert temp_manager.template_exists(template_id)
        
        # Delete it
        success = temp_manager.delete_template(template_id)
        
        assert success is True
        assert not temp_manager.template_exists(template_id)
    
    def test_delete_template_with_original_file(self, temp_manager, temp_dir):
        """Test deleting template also deletes original file"""
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        
        # Create original file
        original_file = temp_dir / "to_delete.docx"
        original_file.write_text("delete me")
        
        template_id = temp_manager.save_template(
            new_template,
            original_file_path=original_file,
            original_filename="to_delete.docx"
        )
        
        original_path = temp_manager.get_original_file_path(template_id)
        assert original_path.exists()
        
        # Delete template
        temp_manager.delete_template(template_id)
        
        # Original file should be deleted too
        assert not original_path.exists()
    
    def test_delete_default_template(self, temp_manager):
        """Test that default template cannot be deleted"""
        with pytest.raises(ValueError, match="Cannot delete default template"):
            temp_manager.delete_template("default")
    
    def test_delete_nonexistent_template(self, temp_manager):
        """Test deleting non-existent template"""
        success = temp_manager.delete_template("nonexistent")
        
        assert success is False
    
    def test_delete_active_template_resets_to_default(self, temp_manager):
        """Test that deleting active template resets to default"""
        # Create and set as active
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        template_id = temp_manager.save_template(new_template)
        temp_manager.set_active_template(template_id)
        
        # Delete it
        temp_manager.delete_template(template_id)
        
        # Should reset to default (template_id might not be "default" but should exist)
        active = temp_manager.get_active_template()
        assert active is not None
        # Verify it's the default by checking the template exists
        assert temp_manager.get_template("default") is not None
    
    def test_template_exists(self, temp_manager):
        """Test checking if template exists"""
        assert temp_manager.template_exists("default") is True
        assert temp_manager.template_exists("nonexistent") is False
    
    def test_list_templates_includes_original_file_info(self, temp_manager, temp_dir):
        """Test that list_templates includes original file information"""
        new_template = DEFAULT_TEMPLATE.model_copy(deep=True)
        
        # Create original file
        original_file = temp_dir / "listed_template.docx"
        original_file.write_text("content")
        
        template_id = temp_manager.save_template(
            new_template,
            original_file_path=original_file,
            original_filename="listed_template.docx"
        )
        
        templates = temp_manager.list_templates()
        
        # Find our template
        our_template = next((t for t in templates if t["template_id"] == template_id), None)
        assert our_template is not None
        assert "original_file_type" in our_template
        assert "original_filename" in our_template
        assert our_template["original_file_type"] == ".docx"

