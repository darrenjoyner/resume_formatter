"""Configuration management for Recruiter Formatter"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings with validation"""
    
    # Application
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # Security
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    data_retention_hours: int = 24
    auto_delete_enabled: bool = True
    
    # Batch Processing Limits (from spec)
    max_files_per_batch: int = 50
    max_batch_size_mb: int = 200
    max_single_file_size_mb: int = 20
    max_pages_soft: int = 4  # Warn if exceeded
    max_pages_hard: int = 6  # Stop if exceeded
    max_output_pdf_size_mb: int = 5
    max_zip_size_mb: int = 250
    
    # Performance
    processing_timeout_seconds: int = 300
    max_concurrent_files: int = 10
    memory_cap_mb: int = 2048
    cpu_cap_percent: int = 80
    
    # Storage
    storage_path: str = "./storage"
    temp_path: str = "./temp"
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def ensure_directories():
    """Ensure required directories exist"""
    os.makedirs(settings.storage_path, exist_ok=True)
    os.makedirs(settings.temp_path, exist_ok=True)
    os.makedirs(f"{settings.storage_path}/uploads", exist_ok=True)
    os.makedirs(f"{settings.storage_path}/outputs", exist_ok=True)
    os.makedirs(f"{settings.storage_path}/templates", exist_ok=True)
    os.makedirs(f"{settings.storage_path}/templates/originals", exist_ok=True)

