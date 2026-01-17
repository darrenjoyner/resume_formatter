"""Security and compliance models"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum


class AuditEventType(str, Enum):
    """Types of security audit events"""
    UPLOAD = "upload"
    PROCESS = "process"
    EXPORT = "export"
    DELETE = "delete"
    ACCESS = "access"
    AUTH_FAILURE = "auth_failure"
    SECURITY_VIOLATION = "security_violation"


class SecurityAudit(BaseModel):
    """Security audit log entry"""
    event_id: UUID = Field(default_factory=UUID)
    event_type: AuditEventType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    resource_id: Optional[str] = None
    action: str
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool = True


class DataRetention(BaseModel):
    """Data retention tracking"""
    resource_id: str
    resource_type: str  # "upload", "output", "batch"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime
    deleted: bool = False
    deleted_at: Optional[datetime] = None

