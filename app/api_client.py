"""API client for Recruiter Formatter backend"""

import requests
from typing import List, Optional, Dict, Any
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()


class APIClient:
    """Client for interacting with Recruiter Formatter API"""
    
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv("API_BASE_URL", "http://localhost:8000")
        self.session = requests.Session()
    
    def health_check(self) -> bool:
        """Check if API is available"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception:
            return False
    
    def upload_batch(
        self,
        file_paths: List[Path],
        output_format: str = "pdf",
        template_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Upload and process a batch of resume files"""
        url = f"{self.base_url}/api/v1/batch/upload"
        params = {"output_format": output_format}
        if template_id:
            params["template_id"] = template_id
        
        files = []
        file_handles = []
        try:
            for file_path in file_paths:
                if file_path.exists():
                    file_handle = open(file_path, "rb")
                    file_handles.append(file_handle)
                    files.append(
                        ("files", (file_path.name, file_handle, "application/octet-stream"))
                    )
            
            headers = {}
            if user_id:
                headers["X-User-ID"] = user_id
            
            response = self.session.post(url, params=params, files=files, headers=headers)
            response.raise_for_status()
            return response.json()
        finally:
            # Close file handles
            for file_handle in file_handles:
                try:
                    file_handle.close()
                except Exception:
                    pass
    
    def download_batch(self, job_id: str, output_path: Path, user_id: Optional[str] = None) -> bool:
        """Download batch output ZIP file"""
        url = f"{self.base_url}/api/v1/batch/{job_id}/download"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        try:
            response = self.session.get(url, headers=headers, stream=True)
            response.raise_for_status()
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        except Exception:
            return False
    
    def get_template(self) -> Dict[str, Any]:
        """Get active template configuration (uses new endpoint instead of legacy)"""
        url = f"{self.base_url}/api/v1/templates/active"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()
    
    def list_templates(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """List all available templates"""
        url = f"{self.base_url}/api/v1/templates"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def get_template_by_id(self, template_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get specific template by ID"""
        url = f"{self.base_url}/api/v1/templates/{template_id}"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def set_active_template(self, template_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Set which template should be used for processing batches"""
        url = f"{self.base_url}/api/v1/templates/active"
        
        headers = {"Content-Type": "application/json"}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.post(url, json={"template_id": template_id}, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def get_security_checklist(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get security compliance checklist validation results"""
        url = f"{self.base_url}/api/v1/security/checklist"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def get_metrics(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get performance and operational metrics"""
        url = f"{self.base_url}/api/v1/metrics"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def upload_template(self, file_path: Path, name: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Upload a template file (DOCX, PDF, DOTX, TXT, or JSON)"""
        url = f"{self.base_url}/api/v1/templates/upload"
        
        files = []
        file_handle = None
        try:
            if file_path.exists():
                file_handle = open(file_path, "rb")
                files.append(("file", (file_path.name, file_handle, "application/octet-stream")))
            
            data = {}
            if name:
                data["name"] = name
            
            headers = {}
            if user_id:
                headers["X-User-ID"] = user_id
            
            response = self.session.post(url, files=files, data=data, headers=headers)
            response.raise_for_status()
            return response.json()
        finally:
            if file_handle:
                try:
                    file_handle.close()
                except Exception:
                    pass
    
    def delete_template(self, template_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Delete a template (cannot delete default template)"""
        url = f"{self.base_url}/api/v1/templates/{template_id}"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.delete(url, headers=headers)
        response.raise_for_status()
        return response.json()
    
    def download_template_original(self, template_id: str, output_path: Path, user_id: Optional[str] = None) -> bool:
        """Download the original template file as it was uploaded"""
        url = f"{self.base_url}/api/v1/templates/{template_id}/original"
        
        headers = {}
        if user_id:
            headers["X-User-ID"] = user_id
        
        try:
            response = self.session.get(url, headers=headers, stream=True)
            response.raise_for_status()
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        except Exception:
            return False
    
    def update_template(self, template_id: str, locked: Optional[bool] = None, name: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Update template properties (e.g., locked, name)"""
        url = f"{self.base_url}/api/v1/templates/{template_id}"
        
        updates = {}
        if locked is not None:
            updates["locked"] = locked
        if name is not None:
            updates["name"] = name
        
        if not updates:
            raise ValueError("At least one property (locked or name) must be provided")
        
        headers = {"Content-Type": "application/json"}
        if user_id:
            headers["X-User-ID"] = user_id
        
        response = self.session.patch(url, json=updates, headers=headers)
        response.raise_for_status()
        return response.json()

