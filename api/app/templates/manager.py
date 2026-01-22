"""Template manager for storing, retrieving, and managing templates"""

import json
import re
from pathlib import Path
from typing import List, Optional, Dict
import uuid
from datetime import datetime

from app.models.template import TemplateConfig, DEFAULT_TEMPLATE
from app.config import settings


class TemplateManager:
    """Manages template storage, retrieval, and operations"""
    
    def __init__(self):
        self.templates_dir = Path(settings.storage_path) / "templates"
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.originals_dir = self.templates_dir / "originals"
        self.originals_dir.mkdir(parents=True, exist_ok=True)
        self.active_template_file = Path(settings.storage_path) / "active_template.json"
        self._ensure_default_template()
    
    def _ensure_default_template(self):
        """Ensure default template exists"""
        default_path = self.templates_dir / "default.json"
        if not default_path.exists():
            # Save default template
            default_template = DEFAULT_TEMPLATE.model_dump()
            default_template["created_at"] = datetime.now().isoformat()
            default_template["updated_at"] = datetime.now().isoformat()
            default_template["is_default"] = True
            
            with open(default_path, 'w') as f:
                json.dump(default_template, f, indent=2)
            
            # Set as active if no active template
            if not self.active_template_file.exists():
                self.set_active_template("default")
    
    def list_templates(self) -> List[Dict]:
        """List all available templates"""
        templates = []
        
        # Get default template
        default_path = self.templates_dir / "default.json"
        if default_path.exists():
            with open(default_path, 'r') as f:
                default_data = json.load(f)
                templates.append({
                    "template_id": "default",
                    "name": default_data.get("name", "Default Template"),
                    "created_at": default_data.get("created_at"),
                    "updated_at": default_data.get("updated_at"),
                    "is_default": True,
                    "locked": default_data.get("locked", True),
                    "original_file_type": None,
                    "original_filename": None
                })
        
        # Get custom templates
        for template_file in self.templates_dir.glob("*.json"):
            if template_file.name == "default.json":
                continue
            
            with open(template_file, 'r') as f:
                template_data = json.load(f)
                template_id = template_file.stem
                # Check if original file exists
                original_file_type = None
                original_filename = template_data.get("original_filename")
                if original_filename:
                    original_path = self.originals_dir / f"{template_id}_{original_filename}"
                    if original_path.exists():
                        original_file_type = original_path.suffix.lower()
                
                templates.append({
                    "template_id": template_id,
                    "name": template_data.get("name", "Unnamed Template"),
                    "created_at": template_data.get("created_at"),
                    "updated_at": template_data.get("updated_at"),
                    "is_default": False,
                    "locked": template_data.get("locked", False),
                    "original_file_type": original_file_type,
                    "original_filename": original_filename
                })
        
        return templates
    
    def get_template(self, template_id: str) -> Optional[TemplateConfig]:
        """Get a template by ID"""
        template_path = self.templates_dir / f"{template_id}.json"
        
        if not template_path.exists():
            return None
        
        with open(template_path, 'r') as f:
            template_data = json.load(f)
        
        # Remove metadata fields before parsing
        template_data.pop("created_at", None)
        template_data.pop("updated_at", None)
        template_data.pop("is_default", None)
        
        return TemplateConfig(**template_data)
    
    def get_active_template(self) -> TemplateConfig:
        """Get the currently active template"""
        if self.active_template_file.exists():
            with open(self.active_template_file, 'r') as f:
                active_data = json.load(f)
                template_id = active_data.get("template_id", "default")
                template = self.get_template(template_id)
                if template:
                    return template
        
        # Fallback to default
        return self.get_template("default") or DEFAULT_TEMPLATE
    
    def set_active_template(self, template_id: str) -> bool:
        """Set the active template"""
        # Verify template exists
        if not self.template_exists(template_id):
            return False
        
        active_data = {
            "template_id": template_id,
            "set_at": datetime.now().isoformat()
        }
        
        with open(self.active_template_file, 'w') as f:
            json.dump(active_data, f, indent=2)
        
        return True
    
    def _get_unique_template_name(self, desired_name: str) -> str:
        """Get a unique template name by appending a number if the name already exists"""
        all_templates = self.list_templates()
        existing_names = {t.get("name", "").lower() for t in all_templates}
        
        desired_name_lower = desired_name.lower()
        
        # If name doesn't exist, return as-is
        if desired_name_lower not in existing_names:
            return desired_name
        
        # Find the highest number already used
        base_name = desired_name
        counter = 1
        
        # Check if name already has a number pattern like "Name (1)"
        match = re.match(r'^(.+?)\s*\((\d+)\)$', desired_name)
        if match:
            base_name = match.group(1).strip()
            counter = int(match.group(2))
        
        # Find next available number
        while True:
            test_name = f"{base_name} ({counter})"
            if test_name.lower() not in existing_names:
                return test_name
            counter += 1
    
    def save_template(
        self, 
        template: TemplateConfig, 
        template_id: Optional[str] = None,
        original_file_path: Optional[Path] = None,
        original_filename: Optional[str] = None
    ) -> str:
        """Save a template (creates new or updates existing)"""
        if template_id is None:
            # Generate new ID
            template_id = str(uuid.uuid4())
        
        # Don't allow overwriting default template
        if template_id == "default" and not self.template_exists("default"):
            # Only allow creating default if it doesn't exist
            pass
        elif template_id == "default":
            raise ValueError("Cannot modify default template. Create a new template instead.")
        
        template_path = self.templates_dir / f"{template_id}.json"
        
        # Load existing if updating to preserve metadata
        existing_data = {}
        if template_path.exists():
            with open(template_path, 'r') as f:
                existing_data = json.load(f)
        
        # Ensure unique template name (only for new templates, not updates)
        if not template_path.exists() and template.name:
            template.name = self._get_unique_template_name(template.name)
        
        # Prepare template data
        template_data = template.model_dump()
        template_data["created_at"] = existing_data.get("created_at", datetime.now().isoformat())
        template_data["updated_at"] = datetime.now().isoformat()
        template_data["is_default"] = False
        
        # Store original file info
        if original_filename:
            template_data["original_filename"] = original_filename
        
        # Save original file if provided
        if original_file_path and original_file_path.exists() and original_filename:
            original_dest = self.originals_dir / f"{template_id}_{original_filename}"
            import shutil
            shutil.copy2(original_file_path, original_dest)
            template_data["original_filename"] = original_filename
        
        # Save template
        with open(template_path, 'w') as f:
            json.dump(template_data, f, indent=2)
        
        return template_id
    
    def upload_template(self, template_data: dict, name: Optional[str] = None) -> str:
        """Upload/import a template from JSON data"""
        # Validate template structure
        try:
            template = TemplateConfig(**template_data)
        except Exception as e:
            raise ValueError(f"Invalid template format: {str(e)}")
        
        # Override name if provided
        if name:
            template.name = name
        
        # Generate unique ID
        template_id = str(uuid.uuid4())
        
        return self.save_template(template, template_id)
    
    def delete_template(self, template_id: str) -> bool:
        """Delete a template and its corresponding original file"""
        # Don't allow deleting default template
        if template_id == "default":
            raise ValueError("Cannot delete default template")
        
        template_path = self.templates_dir / f"{template_id}.json"
        
        if not template_path.exists():
            return False
        
        # Load template to get original filename and check if locked
        with open(template_path, 'r') as f:
            template_data = json.load(f)
            original_filename = template_data.get("original_filename")
            is_locked = template_data.get("locked", False)
        
        # Don't allow deleting locked templates
        if is_locked:
            raise ValueError("Cannot delete locked template. Unlock it first to delete.")
        
        # Delete original file if it exists
        if original_filename:
            original_path = self.originals_dir / f"{template_id}_{original_filename}"
            if original_path.exists():
                original_path.unlink()
        
        # If deleting active template, reset to default
        if self.active_template_file.exists():
            with open(self.active_template_file, 'r') as f:
                active_data = json.load(f)
                if active_data.get("template_id") == template_id:
                    self.set_active_template("default")
        
        template_path.unlink()
        return True
    
    def get_original_file_path(self, template_id: str) -> Optional[Path]:
        """Get path to original template file"""
        template_path = self.templates_dir / f"{template_id}.json"
        if not template_path.exists():
            return None
        
        with open(template_path, 'r') as f:
            template_data = json.load(f)
            original_filename = template_data.get("original_filename")
        
        if not original_filename:
            return None
        
        original_path = self.originals_dir / f"{template_id}_{original_filename}"
        if original_path.exists():
            return original_path
        
        return None
    
    def template_exists(self, template_id: str) -> bool:
        """Check if a template exists"""
        template_path = self.templates_dir / f"{template_id}.json"
        return template_path.exists()
    
    def update_template_properties(self, template_id: str, **updates) -> bool:
        """Update specific properties of a template (e.g., locked, name)"""
        # Don't allow modifying default template
        if template_id == "default":
            raise ValueError("Cannot modify default template properties")
        
        template_path = self.templates_dir / f"{template_id}.json"
        if not template_path.exists():
            return False
        
        # Load existing template
        with open(template_path, 'r') as f:
            template_data = json.load(f)
        
        # Update allowed properties
        allowed_properties = ['locked', 'name']
        for key, value in updates.items():
            if key in allowed_properties:
                template_data[key] = value
        
        # Update timestamp
        template_data["updated_at"] = datetime.now().isoformat()
        
        # Save updated template
        with open(template_path, 'w') as f:
            json.dump(template_data, f, indent=2)
        
        return True


# Global template manager instance
template_manager = TemplateManager()

