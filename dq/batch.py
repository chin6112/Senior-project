"""
Batch processing module for handling multiple files
"""

import os
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
import logging

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class BatchJob:
    """Represents a batch processing job"""
    job_id: str
    file_paths: List[str]
    created_at: str
    status: str = "pending"  # pending, running, completed, failed
    total_files: int = 0
    processed_files: int = 0
    success_count: int = 0
    failure_count: int = 0
    error_message: Optional[str] = None
    results: List[Dict] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None

    def __post_init__(self):
        if self.results is None:
            self.results = []
        self.total_files = len(self.file_paths)

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)

    def progress_percentage(self) -> float:
        """Calculate progress percentage"""
        if self.total_files == 0:
            return 0
        return (self.processed_files / self.total_files) * 100


class BatchProcessor:
    """Process multiple CSV files in batch mode"""

    def __init__(
        self,
        storage_dir: str = "./batch_jobs",
        max_concurrent_files: int = 3
    ):
        """Initialize batch processor
        
        Args:
            storage_dir: Directory to store batch job metadata
            max_concurrent_files: Maximum concurrent file processing
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.max_concurrent = max_concurrent_files
        self.jobs: Dict[str, BatchJob] = {}
        self._load_jobs()

    def _load_jobs(self):
        """Load existing jobs from storage"""
        job_dir = self.storage_dir / "jobs"
        if not job_dir.exists():
            return

        for job_file in job_dir.glob("*.json"):
            try:
                with open(job_file, 'r') as f:
                    job_data = json.load(f)
                    job = BatchJob(**job_data)
                    self.jobs[job.job_id] = job
            except Exception as e:
                logger.error(f"Failed to load job {job_file}: {e}")

    def _save_job(self, job: BatchJob):
        """Save job to storage"""
        job_dir = self.storage_dir / "jobs"
        job_dir.mkdir(parents=True, exist_ok=True)

        job_file = job_dir / f"{job.job_id}.json"
        with open(job_file, 'w') as f:
            json.dump(job.to_dict(), f, indent=2, default=str)

    def create_job(self, file_paths: List[str]) -> BatchJob:
        """Create a new batch job
        
        Args:
            file_paths: List of file paths to process
            
        Returns:
            Created BatchJob
        """
        from uuid import uuid4
        job_id = str(uuid4())
        job = BatchJob(
            job_id=job_id,
            file_paths=file_paths,
            created_at=datetime.now().isoformat()
        )
        self.jobs[job_id] = job
        self._save_job(job)
        return job

    def get_job(self, job_id: str) -> Optional[BatchJob]:
        """Get job by ID"""
        return self.jobs.get(job_id)

    def list_jobs(self, status: Optional[str] = None) -> List[BatchJob]:
        """List all jobs, optionally filtered by status"""
        jobs = list(self.jobs.values())
        if status:
            jobs = [j for j in jobs if j.status == status]
        return sorted(jobs, key=lambda x: x.created_at, reverse=True)

    def process_batch(
        self,
        job_id: str,
        process_func: Callable[[str], Dict[str, Any]],
        on_progress: Optional[Callable[[BatchJob], None]] = None
    ) -> BatchJob:
        """Process all files in a batch job
        
        Args:
            job_id: Job ID
            process_func: Function to process each file (takes filepath, returns result dict)
            on_progress: Callback function called after each file (receives job status)
            
        Returns:
            Updated BatchJob
        """
        job = self.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = "running"
        job.start_time = datetime.now().isoformat()
        self._save_job(job)

        try:
            for file_path in job.file_paths:
                try:
                    logger.info(f"Processing file: {file_path}")
                    result = process_func(file_path)
                    result['file_path'] = file_path
                    result['processed_at'] = datetime.now().isoformat()
                    job.results.append(result)
                    job.success_count += 1
                except Exception as e:
                    logger.error(f"Failed to process {file_path}: {e}")
                    job.results.append({
                        'file_path': file_path,
                        'error': str(e),
                        'processed_at': datetime.now().isoformat()
                    })
                    job.failure_count += 1

                job.processed_files += 1
                self._save_job(job)

                if on_progress:
                    on_progress(job)

            job.status = "completed"
            job.end_time = datetime.now().isoformat()
        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.end_time = datetime.now().isoformat()
            logger.error(f"Batch job {job_id} failed: {e}")

        self._save_job(job)
        return job

    async def process_batch_async(
        self,
        job_id: str,
        process_func: Callable[[str], Dict[str, Any]],
        on_progress: Optional[Callable[[BatchJob], None]] = None
    ) -> BatchJob:
        """Process batch asynchronously
        
        Args:
            job_id: Job ID
            process_func: Async function to process each file
            on_progress: Callback function called after each file
            
        Returns:
            Updated BatchJob
        """
        job = self.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = "running"
        job.start_time = datetime.now().isoformat()
        self._save_job(job)

        try:
            # Create tasks with semaphore for concurrency control
            semaphore = asyncio.Semaphore(self.max_concurrent)

            async def process_with_semaphore(file_path):
                async with semaphore:
                    return await process_func(file_path)

            tasks = [
                self._process_file_async(
                    file_path,
                    process_with_semaphore,
                    job,
                    on_progress
                )
                for file_path in job.file_paths
            ]

            await asyncio.gather(*tasks)
            job.status = "completed"
            job.end_time = datetime.now().isoformat()

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.end_time = datetime.now().isoformat()
            logger.error(f"Batch job {job_id} failed: {e}")

        self._save_job(job)
        return job

    async def _process_file_async(
        self,
        file_path: str,
        process_func: Callable,
        job: BatchJob,
        on_progress: Optional[Callable] = None
    ):
        """Process single file asynchronously"""
        try:
            logger.info(f"Processing file: {file_path}")
            result = await process_func(file_path)
            result['file_path'] = file_path
            result['processed_at'] = datetime.now().isoformat()
            job.results.append(result)
            job.success_count += 1
        except Exception as e:
            logger.error(f"Failed to process {file_path}: {e}")
            job.results.append({
                'file_path': file_path,
                'error': str(e),
                'processed_at': datetime.now().isoformat()
            })
            job.failure_count += 1

        job.processed_files += 1
        self._save_job(job)

        if on_progress:
            on_progress(job)

    def get_summary(self, job_id: str) -> Dict[str, Any]:
        """Get summary of batch job results
        
        Args:
            job_id: Job ID
            
        Returns:
            Summary dictionary
        """
        job = self.get_job(job_id)
        if not job:
            return {}

        # Aggregate results
        total_rows = sum(r.get('rows_checked', 0) for r in job.results if 'rows_checked' in r)
        total_failed = sum(r.get('rows_failed', 0) for r in job.results if 'rows_failed' in r)
        avg_pass_rate = sum(
            r.get('pass_rate', 0) for r in job.results if 'pass_rate' in r
        ) / job.success_count if job.success_count > 0 else 0

        # Count status distribution
        status_counts = {}
        for result in job.results:
            status = result.get('status', 'UNKNOWN')
            status_counts[status] = status_counts.get(status, 0) + 1

        return {
            'job_id': job.job_id,
            'status': job.status,
            'progress': job.progress_percentage(),
            'total_files': job.total_files,
            'processed_files': job.processed_files,
            'success_count': job.success_count,
            'failure_count': job.failure_count,
            'total_rows': total_rows,
            'total_failed': total_failed,
            'average_pass_rate': f"{avg_pass_rate:.2f}%",
            'status_distribution': status_counts,
            'created_at': job.created_at,
            'start_time': job.start_time,
            'end_time': job.end_time,
            'duration': self._calculate_duration(job) if job.start_time and job.end_time else None
        }

    def _calculate_duration(self, job: BatchJob) -> str:
        """Calculate job duration"""
        try:
            start = datetime.fromisoformat(job.start_time)
            end = datetime.fromisoformat(job.end_time)
            duration = end - start
            return str(duration)
        except:
            return None

    def export_results(self, job_id: str, format: str = "csv") -> str:
        """Export batch results to file
        
        Args:
            job_id: Job ID
            format: Output format (csv, json, excel)
            
        Returns:
            Path to exported file
        """
        job = self.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        export_dir = self.storage_dir / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "csv":
            output_file = export_dir / f"batch_{job_id[:8]}_{timestamp}.csv"
            df = pd.DataFrame(job.results)
            df.to_csv(output_file, index=False)

        elif format == "json":
            output_file = export_dir / f"batch_{job_id[:8]}_{timestamp}.json"
            with open(output_file, 'w') as f:
                json.dump({
                    'job': job.to_dict(),
                    'summary': self.get_summary(job_id)
                }, f, indent=2, default=str)

        elif format == "excel":
            output_file = export_dir / f"batch_{job_id[:8]}_{timestamp}.xlsx"
            df = pd.DataFrame(job.results)
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Results', index=False)

                # Add summary sheet
                summary = self.get_summary(job_id)
                summary_df = pd.DataFrame([summary])
                summary_df.to_excel(writer, sheet_name='Summary', index=False)

        else:
            raise ValueError(f"Unsupported format: {format}")

        return str(output_file)

    def cleanup_old_jobs(self, days: int = 30) -> int:
        """Clean up old completed jobs
        
        Args:
            days: Days to keep jobs
            
        Returns:
            Number of jobs deleted
        """
        from datetime import datetime, timedelta

        cutoff_time = datetime.now() - timedelta(days=days)
        deleted_count = 0

        job_ids_to_delete = []
        for job_id, job in self.jobs.items():
            try:
                created_time = datetime.fromisoformat(job.created_at)
                if created_time < cutoff_time and job.status == "completed":
                    job_ids_to_delete.append(job_id)
            except:
                pass

        for job_id in job_ids_to_delete:
            del self.jobs[job_id]
            job_file = self.storage_dir / "jobs" / f"{job_id}.json"
            if job_file.exists():
                job_file.unlink()
            deleted_count += 1

        return deleted_count
