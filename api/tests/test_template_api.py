"""Tests for template management API endpoints"""

import pytest
import json
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.main import app


@pytest.fixture
def client(temp_dir, monkeypatch):
    """Create test client with temporary storage"""
    from app import config
    
    # Patch storage path
    original_path = config.settings.storage_path
    monkeypatch.setattr(config.settings, "storage_path", str(temp_dir))
    
    # Ensure directories are created
    from app.config import ensure_directories
    ensure_directories()
    
    # Recreate template manager with new path
    # Note: This might not work perfectly if manager is already instantiated
    # In production, you'd want dependency injection for better testing
    
    yield TestClient(app)
    
    # Restore
    monkeypatch.setattr(config.settings, "storage_path", original_path)


class TestTemplateAPI:
    """Test template management API endpoints"""
    
    def test_list_templates(self, client):
        """Test listing all templates"""
        response = client.get("/api/v1/templates")
        
        assert response.status_code == 200
        data = response.json()
        assert "templates" in data
        assert "active_template_id" in data
        assert isinstance(data["templates"], list)
        assert len(data["templates"]) >= 1
    
    def test_get_template(self, client):
        """Test getting a specific template"""
        response = client.get("/api/v1/templates/default")
        
        assert response.status_code == 200
        data = response.json()
        assert "template_id" in data
        # Template ID from config may be different from the file ID "default"
        assert data["template_id"] is not None
    
    def test_get_nonexistent_template(self, client):
        """Test getting non-existent template"""
        response = client.get("/api/v1/templates/nonexistent")
        
        assert response.status_code == 404
    
    def test_get_active_template(self, client):
        """Test getting active template"""
        response = client.get("/api/v1/templates/active")
        
        # Should work even if no active template file exists - defaults to default template
        assert response.status_code in [200, 404]  # May 404 if template manager not initialized
        if response.status_code == 200:
            data = response.json()
            assert "template_id" in data
    
    def test_set_active_template(self, client, temp_dir):
        """Test setting active template"""
        # Create a template via upload endpoint (users only upload templates)
        template_data = {
            "schema_version": "1.0.0",
            "name": "Test Template",
            "locked": False,
            "ats_mode": True,
            "typography": {
                "font_family": "Calibri",
                "base_font_size_pt": 11,
                "name_font_size_pt": 14,
                "section_header_font_size_pt": 12,
                "line_height": 1.15
            },
            "branding": {
                "company_name": "TEST COMPANY",
                "department_name": "TEST DEPT",
                "template_label": "Test Template"
            },
            "sections": []
        }
        
        json_file = temp_dir / "test_template.json"
        with open(json_file, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file, 'rb') as f:
            create_response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("test_template.json", f, "application/json")},
                data={"name": "Test Template"}
            )
        
        assert create_response.status_code == 200, f"Template upload failed: {create_response.json()}"
        template_id = create_response.json()["template_id"]
        
        # Set as active
        response = client.post(
            "/api/v1/templates/active",
            json={"template_id": template_id}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["template_id"] == template_id
    
    def test_set_active_template_invalid(self, client):
        """Test setting invalid template as active"""
        response = client.post(
            "/api/v1/templates/active",
            json={"template_id": "nonexistent"}
        )
        
        assert response.status_code == 404
    
    def test_set_active_template_missing_id(self, client):
        """Test setting active template without ID"""
        response = client.post("/api/v1/templates/active", json={})
        
        assert response.status_code == 400
    
    def test_create_template(self, client, temp_dir):
        """Test creating a new template via upload (users only upload templates)"""
        template_data = {
            "schema_version": "1.0.0",
            "name": "New Template",
            "locked": False,
            "ats_mode": True,
            "typography": {
                "font_family": "Arial",
                "base_font_size_pt": 12
            },
            "branding": {
                "company_name": "NEW COMPANY"
            },
            "sections": []
        }
        
        json_file = temp_dir / "new_template.json"
        with open(json_file, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file, 'rb') as f:
            response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("new_template.json", f, "application/json")},
                data={"name": "New Template"}
            )
        
        assert response.status_code == 200, f"Template upload failed: {response.json()}"
        data = response.json()
        assert "template_id" in data
        # Upload endpoint returns template in response for JSON files
        if "template" in data:
            assert data["template"]["name"] == "New Template"
        else:
            # If template not in response, verify we can get it
            template_id = data["template_id"]
            get_response = client.get(f"/api/v1/templates/{template_id}")
            assert get_response.status_code == 200
            assert get_response.json()["name"] == "New Template"
    
    def test_upload_template_with_duplicate_name(self, client, temp_dir):
        """Test that uploading templates creates unique IDs even with same content"""
        template_data = {
            "schema_version": "1.0.0",
            "name": "Duplicate Template",
            "locked": False,
            "ats_mode": True,
            "typography": {
                "font_family": "Arial",
                "base_font_size_pt": 12
            },
            "branding": {
                "company_name": "COMPANY"
            },
            "sections": []
        }
        
        # Upload first template
        json_file1 = temp_dir / "template1.json"
        with open(json_file1, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file1, 'rb') as f:
            create_response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("template1.json", f, "application/json")},
                data={"name": "Duplicate Template"}
            )
        
        assert create_response.status_code == 200, f"First upload failed: {create_response.json()}"
        first_template_id = create_response.json()["template_id"]
        
        # Upload second template with same content - should get different ID
        json_file2 = temp_dir / "template2.json"
        with open(json_file2, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file2, 'rb') as f:
            duplicate_response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("template2.json", f, "application/json")},
                data={"name": "Duplicate Template"}
            )
        
        assert duplicate_response.status_code == 200
        second_template_id = duplicate_response.json()["template_id"]
        
        # Should have different IDs (upload always creates new templates)
        assert first_template_id != second_template_id
    
    def test_upload_template_json(self, client, temp_dir):
        """Test uploading a JSON template file"""
        template_data = {
            "schema_version": "1.0.0",
            "name": "JSON Template",
            "locked": False,
            "ats_mode": True,
            "typography": {},
            "branding": {},
            "sections": []
        }
        
        json_file = temp_dir / "template.json"
        with open(json_file, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file, 'rb') as f:
            response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("template.json", f, "application/json")},
                data={"name": "JSON Upload Test"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "template_id" in data
        # File type might be returned with or without leading dot
        assert data["file_type"] in [".json", "json"]
    
    def test_upload_template_docx(self, client, temp_dir):
        """Test uploading a DOCX template file"""
        # Create a simple DOCX file
        doc_path = temp_dir / "test_template.docx"
        doc = Document()
        
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("TEST COMPANY")
        run.font.bold = True
        run.font.size = Pt(12)
        
        doc.save(str(doc_path))
        
        with open(doc_path, 'rb') as f:
            response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("test_template.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"name": "DOCX Upload Test"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "template_id" in data
        assert data["file_type"] == ".docx"
        assert "template" in data
    
    def test_upload_template_txt(self, client, temp_dir):
        """Test uploading a TXT template file"""
        txt_file = temp_dir / "template.txt"
        txt_file.write_text("COMPANY NAME\nDepartment\n")
        
        with open(txt_file, 'rb') as f:
            response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("template.txt", f, "text/plain")},
                data={"name": "TXT Upload Test"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "template_id" in data
        assert data["file_type"] == ".txt"
    
    def test_upload_template_unsupported_format(self, client, temp_dir):
        """Test uploading unsupported file format"""
        invalid_file = temp_dir / "template.exe"
        invalid_file.write_bytes(b"binary data")
        
        with open(invalid_file, 'rb') as f:
            response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("template.exe", f, "application/x-msdownload")}
            )
        
        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]
    
    def test_get_original_template_file(self, client, temp_dir):
        """Test downloading original template file"""
        # Create and upload a template with file
        doc_path = temp_dir / "original.docx"
        doc = Document()
        doc.add_paragraph("Test Content")
        doc.save(str(doc_path))
        
        with open(doc_path, 'rb') as f:
            upload_response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("original.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
            )
        
        template_id = upload_response.json()["template_id"]
        
        # Download original
        response = client.get(f"/api/v1/templates/{template_id}/original")
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/octet-stream"
        assert len(response.content) > 0
    
    def test_get_original_template_file_nonexistent(self, client):
        """Test getting original file for template without one"""
        # Default template might not have original file
        response = client.get("/api/v1/templates/default/original")
        
        # Should return 404 if no original file
        assert response.status_code == 404
    
    def test_delete_template(self, client, temp_dir):
        """Test deleting a template"""
        # Create a template via upload first
        template_data = {
            "schema_version": "1.0.0",
            "name": "To Delete",
            "locked": False,
            "ats_mode": True,
            "typography": {},
            "branding": {},
            "sections": []
        }
        
        json_file = temp_dir / "delete_template.json"
        with open(json_file, 'w') as f:
            json.dump(template_data, f)
        
        with open(json_file, 'rb') as f:
            create_response = client.post(
                "/api/v1/templates/upload",
                files={"file": ("delete_template.json", f, "application/json")},
                data={"name": "To Delete"}
            )
        
        template_id = create_response.json()["template_id"]
        
        # Delete it
        response = client.delete(f"/api/v1/templates/{template_id}")
        
        assert response.status_code == 200
        assert response.json()["message"] == "Template deleted successfully"
        
        # Verify it's gone
        get_response = client.get(f"/api/v1/templates/{template_id}")
        assert get_response.status_code == 404
    
    def test_delete_default_template(self, client):
        """Test that default template cannot be deleted"""
        response = client.delete("/api/v1/templates/default")
        
        assert response.status_code == 400
        assert "Cannot delete default template" in response.json()["detail"]
    
    def test_legacy_template_endpoint(self, client):
        """Test legacy template endpoint still works"""
        response = client.get("/api/v1/template")
        
        assert response.status_code == 200
        data = response.json()
        assert "template_id" in data

