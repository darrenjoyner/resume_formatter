"""Tests for security and compliance"""

import pytest
from pathlib import Path
from datetime import datetime, timedelta
from app.security.audit import SecurityAuditor, AuditEventType
from app.security.retention import DataRetentionManager
from app.security.access_control import AccessController


class TestSecurityAuditor:
    """Test security audit logging"""
    
    def test_log_event(self, temp_dir):
        """Test audit event logging"""
        auditor = SecurityAuditor(log_dir=temp_dir / "audit_logs")
        
        event = auditor.log_event(
            AuditEventType.UPLOAD,
            "Upload resume",
            user_id="user123",
            resource_id="file123"
        )
        
        assert event.event_type == AuditEventType.UPLOAD
        assert event.user_id == "user123"
        assert event.resource_id == "file123"
    
    def test_log_upload(self, temp_dir):
        """Test upload logging"""
        auditor = SecurityAuditor(log_dir=temp_dir / "audit_logs")
        event = auditor.log_upload("file123", "resume.pdf", "user123")
        assert event.event_type == AuditEventType.UPLOAD


class TestDataRetentionManager:
    """Test data retention management"""
    
    def test_register_resource(self, temp_dir):
        """Test resource registration"""
        import os
        os.environ["STORAGE_PATH"] = str(temp_dir)
        
        from app.config import Settings
        test_settings = Settings(storage_path=str(temp_dir))
        
        manager = DataRetentionManager()
        retention = manager.register_resource("resource123", "upload", retention_hours=24)
        
        assert retention.resource_id == "resource123"
        assert retention.resource_type == "upload"
        assert retention.expires_at > datetime.utcnow()


class TestAccessController:
    """Test access control"""
    
    def test_password_hashing(self):
        """Test password hashing"""
        controller = AccessController()
        password = "test_password"
        hashed = controller.get_password_hash(password)
        
        assert hashed != password
        assert controller.verify_password(password, hashed)
        assert not controller.verify_password("wrong_password", hashed)
    
    def test_jwt_token(self):
        """Test JWT token creation and verification"""
        controller = AccessController()
        
        data = {"sub": "user123"}
        token = controller.create_access_token(data)
        
        assert token is not None
        
        payload = controller.decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"

