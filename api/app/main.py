"""FastAPI main application"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends, Header
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Optional
from pathlib import Path
import uuid
import aiofiles

from app.config import settings, ensure_directories
from app.models.batch import BatchJob, BatchFile
from app.models.template import TemplateConfig, DEFAULT_TEMPLATE
from app.batch.processor import BatchProcessor
from app.batch.validator import BatchValidator
from app.security.audit import SecurityAuditor
from app.security.retention import DataRetentionManager
from app.security.access_control import AccessController
from app.templates.manager import template_manager
from app.templates.converter import template_converter

# Initialize
ensure_directories()
app = FastAPI(title="Recruiter Formatter API", version="1.0.0")

# Security
security = HTTPBearer()
auditor = SecurityAuditor()
retention_manager = DataRetentionManager(auditor)
access_controller = AccessController()
batch_processor = BatchProcessor()
batch_validator = BatchValidator()


# Dependency for authentication (simplified)
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from token (simplified for demo)"""
    # In production, would validate token properly
    token = credentials.credentials
    payload = access_controller.decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid authentication")
    return payload.get("sub", "anonymous")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Recruiter Formatter",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy"}


@app.post("/api/v1/batch/upload")
async def upload_batch(
    files: List[UploadFile] = File(...),
    output_format: str = "pdf",
    template_id: Optional[str] = None,
    user_id: Optional[str] = Header(None, alias="X-User-ID")
):
    """Upload and process a batch of resumes"""
    
    # Get template to use (specified or active)
    if template_id:
        template = template_manager.get_template(template_id)
        if not template:
            raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
    else:
        template = template_manager.get_active_template()
    
    # Validate batch
    file_paths = []
    for file in files:
        # Save uploaded file temporarily
        file_id = str(uuid.uuid4())
        file_path = Path(settings.storage_path) / "uploads" / f"{file_id}_{file.filename}"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        file_paths.append((file_path, file.filename))
        
        # Register for retention
        retention_manager.register_resource(file_id, "upload")
        
        # Audit log
        auditor.log_upload(file_id, file.filename, user_id)
    
    # Validate batch
    is_valid, errors = batch_validator.validate_batch(file_paths)
    if not is_valid:
        raise HTTPException(status_code=400, detail={"errors": errors})
    
    # Create batch job
    batch_job = BatchJob()
    for file_path, filename in file_paths:
        batch_file = BatchFile(
            original_filename=str(file_path),
            file_size=file_path.stat().st_size,
            file_type=Path(filename).suffix[1:].lower()
        )
        batch_job.add_file(batch_file)
    
    # Process batch with selected template
    auditor.log_process(str(batch_job.job_id), len(files), user_id)
    batch_job = await batch_processor.process_batch(batch_job, template, output_format)
    
    # Register batch for retention
    retention_manager.register_resource(str(batch_job.job_id), "batch")
    
    return {
        "job_id": str(batch_job.job_id),
        "status": batch_job.status.value,
        "total_files": batch_job.total_files,
        "successful_files": batch_job.successful_files,
        "failed_files": batch_job.failed_files,
        "files": [
            {
                "file_id": str(f.file_id),
                "filename": f.original_filename,
                "status": f.status.value,
                "error": f.error_message,
                "quality_flags": f.quality_flags
            }
            for f in batch_job.files
        ]
    }


@app.get("/api/v1/batch/{job_id}/download")
async def download_batch(
    job_id: str,
    user_id: Optional[str] = Header(None, alias="X-User-ID")
):
    """Download batch output ZIP"""
    # In real implementation, would load batch from database
    # For demo, assume ZIP exists if job was successful
    
    zip_path = Path(settings.storage_path) / "outputs" / f"{job_id}.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Batch output not found")
    
    # Audit log
    auditor.log_export(job_id, user_id)
    
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=f"resumes_{job_id}.zip"
    )


@app.get("/api/v1/templates")
async def list_templates():
    """List all available templates"""
    templates = template_manager.list_templates()
    active_template_id = None
    
    # Get active template ID
    if template_manager.active_template_file.exists():
        import json
        with open(template_manager.active_template_file, 'r') as f:
            active_data = json.load(f)
            active_template_id = active_data.get("template_id")
    
    return {
        "templates": templates,
        "active_template_id": active_template_id
    }


@app.get("/api/v1/templates/{template_id}")
async def get_template(template_id: str):
    """Get a specific template by ID"""
    template = template_manager.get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
    return template.model_dump()


@app.get("/api/v1/templates/{template_id}/original")
async def get_template_original(template_id: str):
    """Download the original template file"""
    original_path = template_manager.get_original_file_path(template_id)
    if not original_path:
        raise HTTPException(status_code=404, detail="Original template file not found")
    
    return FileResponse(
        original_path,
        media_type="application/octet-stream",
        filename=original_path.name
    )


@app.get("/api/v1/templates/active")
async def get_active_template():
    """Get the currently active template"""
    template = template_manager.get_active_template()
    return template.model_dump()


@app.post("/api/v1/templates/active")
async def set_active_template(request: dict):
    """Set the active template"""
    template_id = request.get("template_id")
    if not template_id:
        raise HTTPException(status_code=400, detail="template_id is required")
    
    success = template_manager.set_active_template(template_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
    
    return {
        "template_id": template_id,
        "message": "Active template updated"
    }


@app.post("/api/v1/templates/upload")
async def upload_template(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None)
):
    """Upload a template from a file (DOCX, PDF, DOTX, TXT, or JSON)"""
    import json
    import tempfile
    
    # Get file extension
    filename = file.filename or "template"
    file_ext = Path(filename).suffix.lower()
    
    # Validate file type
    supported_types = ['.doc', '.docx', '.dotx', '.pdf', '.txt', '.json']
    if file_ext not in supported_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type: {file_ext}. Supported types: {', '.join(supported_types)}"
        )
    
    # Read file content
    content = await file.read()
    
    try:
        # Handle JSON files (legacy support)
        if file_ext == '.json':
            try:
                template_data = json.loads(content.decode('utf-8'))
                template_id = template_manager.upload_template(template_data, name)
                return {
                    "template_id": template_id,
                    "message": "Template uploaded successfully",
                    "file_type": "json"
                }
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid JSON file")
        
        # Handle other file types - convert to template
        # Save to temporary file for conversion
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(content)
        
        try:
            # Convert file to TemplateConfig
            template = template_converter.convert_file(tmp_path, file_ext)
            
            # Override name if provided
            if name:
                template.name = name
            
            # Save template with original file
            template_id = template_manager.save_template(
                template,
                original_file_path=tmp_path,
                original_filename=filename
            )
            
            return {
                "template_id": template_id,
                "message": "Template uploaded and converted successfully",
                "file_type": file_ext,
                "template": template.model_dump()
            }
        finally:
            # Clean up temp file
            if tmp_path.exists():
                tmp_path.unlink()
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing template: {str(e)}")


@app.patch("/api/v1/templates/{template_id}")
async def update_template(template_id: str, updates: dict):
    """Update template properties (e.g., locked, name)"""
    try:
        # Validate template exists
        if not template_manager.template_exists(template_id):
            raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
        
        # Update template properties
        success = template_manager.update_template_properties(template_id, **updates)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to update template")
        
        # Get updated template
        template = template_manager.get_template(template_id)
        return template.model_dump()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating template: {str(e)}")


@app.delete("/api/v1/templates/{template_id}")
async def delete_template(template_id: str):
    """Delete a template"""
    try:
        success = template_manager.delete_template(template_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
        return {
            "template_id": template_id,
            "message": "Template deleted successfully"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Legacy endpoint for backward compatibility
@app.get("/api/v1/template")
async def get_template_legacy():
    """Get active template configuration (legacy endpoint)"""
    template = template_manager.get_active_template()
    return template.model_dump()


@app.get("/api/v1/security/checklist")
async def get_security_checklist():
    """Get security checklist validation results"""
    from app.security.checklist import security_checklist
    results = security_checklist.run_all_checks()
    return results


@app.get("/api/v1/metrics")
async def get_metrics():
    """Get performance metrics"""
    from app.monitoring.metrics import metrics
    return metrics.get_metrics()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

