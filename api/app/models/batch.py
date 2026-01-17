"""Batch processing models"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4


class BatchStatus(str, Enum):
    """Batch job status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FileStatus(str, Enum):
    """Individual file processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class BatchFile(BaseModel):
    """A file in a batch"""
    file_id: UUID = Field(default_factory=uuid4)
    original_filename: str
    file_size: int = Field(description="Size in bytes")
    file_type: str = Field(description="File type (pdf, docx)")
    status: FileStatus = Field(default=FileStatus.PENDING)
    error_message: Optional[str] = None
    output_path: Optional[str] = None
    output_size: Optional[int] = None
    processing_time_ms: Optional[int] = None
    quality_flags: List[str] = Field(default_factory=list)


class BatchJob(BaseModel):
    """Batch processing job"""
    job_id: UUID = Field(default_factory=uuid4)
    status: BatchStatus = Field(default=BatchStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    files: List[BatchFile] = Field(default_factory=list)
    total_files: int = 0
    successful_files: int = 0
    failed_files: int = 0
    output_zip_path: Optional[str] = None
    error_summary: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def add_file(self, file: BatchFile):
        """Add a file to the batch"""
        self.files.append(file)
        self.total_files = len(self.files)
    
    def update_status(self):
        """Update batch status based on file statuses"""
        if not self.files:
            self.status = BatchStatus.PENDING
            return
        
        success_count = sum(1 for f in self.files if f.status == FileStatus.SUCCESS)
        failed_count = sum(1 for f in self.files if f.status == FileStatus.FAILED)
        processing_count = sum(1 for f in self.files if f.status == FileStatus.PROCESSING)
        pending_count = sum(1 for f in self.files if f.status == FileStatus.PENDING)
        
        self.successful_files = success_count
        self.failed_files = failed_count
        
        if processing_count > 0 or pending_count > 0:
            self.status = BatchStatus.PROCESSING
        elif failed_count == self.total_files:
            self.status = BatchStatus.FAILED
        elif success_count == self.total_files:
            self.status = BatchStatus.COMPLETED
        elif success_count > 0:
            self.status = BatchStatus.PARTIAL_SUCCESS
        else:
            self.status = BatchStatus.FAILED

