"""Security audit logging"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from app.models.security import SecurityAudit, AuditEventType
from app.config import settings


class SecurityAuditor:
    """Security audit logging"""
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.log_dir = log_dir or Path(settings.storage_path) / "audit_logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def log_event(
        self,
        event_type: AuditEventType,
        action: str,
        user_id: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True
    ):
        """Log a security audit event"""
        event = SecurityAudit(
            event_id=uuid4(),
            event_type=event_type,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            resource_id=resource_id,
            action=action,
            details=details or {},
            ip_address=ip_address,
            user_agent=user_agent,
            success=success
        )
        
        # Write to log file (JSONL format)
        log_file = self.log_dir / f"audit_{datetime.utcnow().strftime('%Y-%m-%d')}.jsonl"
        with open(log_file, 'a') as f:
            f.write(event.model_dump_json() + '\n')
        
        return event
    
    def log_upload(self, file_id: str, filename: str, user_id: Optional[str] = None, **kwargs):
        """Log file upload"""
        return self.log_event(
            AuditEventType.UPLOAD,
            f"Upload resume: {filename}",
            user_id=user_id,
            resource_id=file_id,
            details={"filename": filename},
            **kwargs
        )
    
    def log_process(self, batch_id: str, file_count: int, user_id: Optional[str] = None, **kwargs):
        """Log batch processing"""
        return self.log_event(
            AuditEventType.PROCESS,
            f"Process batch: {file_count} files",
            user_id=user_id,
            resource_id=batch_id,
            details={"file_count": file_count},
            **kwargs
        )
    
    def log_export(self, batch_id: str, user_id: Optional[str] = None, **kwargs):
        """Log export/download"""
        return self.log_event(
            AuditEventType.EXPORT,
            f"Export batch: {batch_id}",
            user_id=user_id,
            resource_id=batch_id,
            **kwargs
        )
    
    def log_delete(self, resource_id: str, resource_type: str, user_id: Optional[str] = None, **kwargs):
        """Log deletion"""
        return self.log_event(
            AuditEventType.DELETE,
            f"Delete {resource_type}: {resource_id}",
            user_id=user_id,
            resource_id=resource_id,
            details={"resource_type": resource_type},
            **kwargs
        )

