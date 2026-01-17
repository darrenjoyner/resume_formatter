"""Data retention and auto-delete"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from app.models.security import DataRetention
from app.config import settings
from app.security.audit import SecurityAuditor


class DataRetentionManager:
    """Manage data retention and auto-deletion"""
    
    def __init__(self, audit_logger: Optional[SecurityAuditor] = None):
        self.retention_db = Path(settings.storage_path) / "retention.json"
        self.audit_logger = audit_logger or SecurityAuditor()
        self._ensure_db()
    
    def _ensure_db(self):
        """Ensure retention database exists"""
        if not self.retention_db.exists():
            with open(self.retention_db, 'w') as f:
                json.dump([], f)
    
    def register_resource(
        self,
        resource_id: str,
        resource_type: str,
        retention_hours: Optional[int] = None
    ):
        """Register a resource for retention tracking"""
        if retention_hours is None:
            retention_hours = settings.data_retention_hours
        
        retention = DataRetention(
            resource_id=resource_id,
            resource_type=resource_type,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=retention_hours)
        )
        
        # Load existing records
        records = self._load_records()
        records.append(retention.model_dump())
        self._save_records(records)
        
        return retention
    
    def _load_records(self) -> List[dict]:
        """Load retention records"""
        try:
            with open(self.retention_db, 'r') as f:
                return json.load(f)
        except Exception:
            return []
    
    def _save_records(self, records: List[dict]):
        """Save retention records"""
        with open(self.retention_db, 'w') as f:
            json.dump(records, f, default=str)
    
    async def cleanup_expired(self):
        """Clean up expired resources"""
        if not settings.auto_delete_enabled:
            return
        
        records = self._load_records()
        now = datetime.utcnow()
        remaining = []
        deleted_count = 0
        
        for record_dict in records:
            try:
                record = DataRetention(**record_dict)
                
                if record.deleted:
                    continue  # Already deleted
                
                if now >= record.expires_at:
                    # Delete resource
                    await self._delete_resource(record)
                    record.deleted = True
                    record.deleted_at = now
                    deleted_count += 1
                    self.audit_logger.log_delete(
                        record.resource_id,
                        record.resource_type,
                        details={"auto_deleted": True}
                    )
                else:
                    remaining.append(record.model_dump())
            except Exception as e:
                # Skip invalid records
                continue
        
        self._save_records(remaining)
        return deleted_count
    
    async def _delete_resource(self, retention: DataRetention):
        """Delete a resource based on type"""
        resource_id = retention.resource_id
        
        # Delete files based on resource type
        if retention.resource_type == "upload":
            upload_path = Path(settings.storage_path) / "uploads" / resource_id
            if upload_path.exists():
                if upload_path.is_file():
                    upload_path.unlink()
                else:
                    import shutil
                    shutil.rmtree(upload_path)
        
        elif retention.resource_type == "output":
            output_path = Path(settings.storage_path) / "outputs" / resource_id
            if output_path.exists():
                output_path.unlink()
        
        elif retention.resource_type == "batch":
            # Delete batch files and outputs
            batch_path = Path(settings.storage_path) / "batches" / resource_id
            if batch_path.exists():
                import shutil
                shutil.rmtree(batch_path)
