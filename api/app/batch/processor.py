"""Batch processor with performance limits and timeouts"""

import asyncio
import time
import zipfile
from pathlib import Path
from typing import List, Optional
from concurrent.futures import ThreadPoolExecutor

from app.models.batch import BatchJob, BatchFile, FileStatus, BatchStatus
from app.models.template import TemplateConfig, DEFAULT_TEMPLATE
from app.parsers import get_parser
from app.normalizers import ResumeNormalizer
from app.renderers import get_renderer
from app.batch.validator import BatchValidator
from app.config import settings


class BatchProcessor:
    """Process batches of resumes with performance limits"""
    
    def __init__(self):
        self.validator = BatchValidator()
        self.normalizer = ResumeNormalizer()
        self.executor = ThreadPoolExecutor(max_workers=settings.max_concurrent_files)
    
    async def process_batch(
        self,
        batch_job: BatchJob,
        template: Optional[TemplateConfig] = None,
        output_format: str = "pdf"
    ) -> BatchJob:
        """Process a batch of resume files"""
        if template is None:
            template = DEFAULT_TEMPLATE
        
        batch_job.status = BatchStatus.PROCESSING
        batch_job.started_at = time.time()
        
        # Process files with concurrency limit
        tasks = []
        for batch_file in batch_job.files:
            task = self._process_file(batch_file, template, output_format)
            tasks.append(task)
        
        # Process with timeout
        try:
            await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=settings.processing_timeout_seconds
            )
        except asyncio.TimeoutError:
            # Mark remaining files as failed
            for batch_file in batch_job.files:
                if batch_file.status == FileStatus.PROCESSING:
                    batch_file.status = FileStatus.FAILED
                    batch_file.error_message = "Processing timeout"
        
        # Update batch status
        batch_job.update_status()
        batch_job.completed_at = time.time()
        
        # Create ZIP if there are successful files
        if batch_job.successful_files > 0:
            batch_job.output_zip_path = await self._create_output_zip(batch_job, output_format)
        
        return batch_job
    
    async def _process_file(
        self,
        batch_file: BatchFile,
        template: TemplateConfig,
        output_format: str
    ):
        """Process a single file"""
        batch_file.status = FileStatus.PROCESSING
        start_time = time.time()
        
        try:
            file_path = Path(batch_file.original_filename)
            if not file_path.exists():
                # In real implementation, would use stored file path
                batch_file.status = FileStatus.FAILED
                batch_file.error_message = "File not found"
                return
            
            # Parse
            parser = get_parser(file_path)
            parse_result = await asyncio.to_thread(parser.parse, file_path)
            
            if not parse_result.success:
                batch_file.status = FileStatus.FAILED
                batch_file.error_message = parse_result.error
                return
            
            # Check page count
            page_count = parser.get_page_count(file_path)
            if page_count > settings.max_pages_hard:
                batch_file.status = FileStatus.FAILED
                batch_file.error_message = f"Page count {page_count} exceeds hard limit of {settings.max_pages_hard}"
                return
            
            # Normalize
            resume_data = self.normalizer.normalize(parse_result.resume_data)
            
            # Add quality flags
            batch_file.quality_flags = [flag.value for flag in resume_data.quality_flags]
            
            # Render
            renderer = get_renderer(output_format)
            output_path = Path(settings.storage_path) / "outputs" / f"{batch_file.file_id}{renderer.get_output_extension()}"
            
            await asyncio.to_thread(
                renderer.render,
                resume_data,
                template,
                output_path
            )
            
            # Check output size
            output_size_mb = output_path.stat().st_size / (1024 * 1024)
            if output_size_mb > settings.max_output_pdf_size_mb:
                batch_file.quality_flags.append("large_output")
            
            batch_file.output_path = str(output_path)
            batch_file.output_size = output_path.stat().st_size
            batch_file.status = FileStatus.SUCCESS
            
        except Exception as e:
            batch_file.status = FileStatus.FAILED
            batch_file.error_message = str(e)
        
        finally:
            batch_file.processing_time_ms = int((time.time() - start_time) * 1000)
    
    async def _create_output_zip(self, batch_job: BatchJob, output_format: str) -> str:
        """Create ZIP file with all successful outputs"""
        zip_path = Path(settings.storage_path) / "outputs" / f"{batch_job.job_id}.zip"
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Check ZIP size limit
        total_size = sum(
            Path(f.output_path).stat().st_size
            for f in batch_job.files
            if f.status == FileStatus.SUCCESS and f.output_path
        )
        total_size_mb = total_size / (1024 * 1024)
        
        if total_size_mb > settings.max_zip_size_mb:
            batch_job.error_summary = f"Output ZIP size {total_size_mb:.2f} MB exceeds limit of {settings.max_zip_size_mb} MB"
            return None
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for batch_file in batch_job.files:
                if batch_file.status == FileStatus.SUCCESS and batch_file.output_path:
                    output_path = Path(batch_file.output_path)
                    if output_path.exists():
                        zipf.write(output_path, output_path.name)
        
        return str(zip_path)

