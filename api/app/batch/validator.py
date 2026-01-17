"""Batch validation with performance limits"""

from pathlib import Path
from typing import List, Tuple
from app.config import settings
from app.models.batch import BatchFile


class BatchValidationError(Exception):
    """Batch validation error"""
    pass


class BatchValidator:
    """Validate batch requests against performance limits"""
    
    def validate_batch(self, files: List[Tuple[Path, str]]) -> Tuple[bool, List[str]]:
        """Validate batch of files
        
        Returns:
            (is_valid, error_messages)
        """
        errors = []
        
        # Check file count
        if len(files) > settings.max_files_per_batch:
            errors.append(
                f"Batch size {len(files)} exceeds maximum of {settings.max_files_per_batch} files"
            )
            return False, errors
        
        # Check total size
        total_size = sum(Path(f[0]).stat().st_size for f in files)
        total_size_mb = total_size / (1024 * 1024)
        if total_size_mb > settings.max_batch_size_mb:
            errors.append(
                f"Total batch size {total_size_mb:.2f} MB exceeds maximum of {settings.max_batch_size_mb} MB"
            )
            return False, errors
        
        # Check individual files
        for file_path, filename in files:
            file_path_obj = Path(file_path)
            file_size = file_path_obj.stat().st_size
            file_size_mb = file_size / (1024 * 1024)
            
            if file_size_mb > settings.max_single_file_size_mb:
                errors.append(
                    f"File {filename} size {file_size_mb:.2f} MB exceeds maximum of {settings.max_single_file_size_mb} MB"
                )
        
        return len(errors) == 0, errors
    
    def validate_file_type(self, file_path: Path) -> bool:
        """Validate file type is supported"""
        return file_path.suffix.lower() in [".pdf", ".docx", ".doc", ".dotx", ".txt"]

