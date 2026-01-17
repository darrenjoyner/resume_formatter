"""Tests for batch processing"""

import pytest
from pathlib import Path
from app.batch.validator import BatchValidator, BatchValidationError
from app.config import settings


class TestBatchValidator:
    """Test batch validation"""
    
    def test_validate_file_count(self, temp_dir):
        """Test file count validation"""
        validator = BatchValidator()
        
        # Create files for testing
        files = []
        for i in range(settings.max_files_per_batch + 1):
            file_path = temp_dir / f"test_{i}.pdf"
            file_path.write_bytes(b"x" * 1000)  # 1KB file
            files.append((file_path, f"test_{i}.pdf"))
        
        is_valid, errors = validator.validate_batch(files)
        assert not is_valid
        assert any("exceeds maximum" in error for error in errors)
    
    def test_validate_file_size(self, temp_dir):
        """Test file size validation"""
        validator = BatchValidator()
        
        # Create oversized file
        file_path = temp_dir / "large.pdf"
        file_size_bytes = (settings.max_single_file_size_mb + 1) * 1024 * 1024
        file_path.write_bytes(b"x" * file_size_bytes)
        
        files = [(file_path, "large.pdf")]
        is_valid, errors = validator.validate_batch(files)
        assert not is_valid
        assert any("exceeds maximum" in error for error in errors)
    
    def test_validate_file_type(self, temp_dir):
        """Test file type validation"""
        validator = BatchValidator()
        
        assert validator.validate_file_type(Path("test.pdf"))
        assert validator.validate_file_type(Path("test.docx"))
        assert not validator.validate_file_type(Path("test.txt"))
        assert not validator.validate_file_type(Path("test.exe"))

