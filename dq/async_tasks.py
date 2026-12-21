"""
Async processing module using Celery for background tasks
"""

import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    from celery import Celery, group, chain
    from celery.result import AsyncResult
    CELERY_AVAILABLE = True
except ImportError:
    CELERY_AVAILABLE = False
    logger.warning("Celery not installed. Install with: pip install celery[redis]")


class AsyncProcessor:
    """Background task processor using Celery"""

    def __init__(
        self,
        broker_url: str = "redis://localhost:6379/0",
        result_backend: str = "redis://localhost:6379/1",
        app_name: str = "dq_app"
    ):
        """Initialize async processor
        
        Args:
            broker_url: Celery broker URL (Redis)
            result_backend: Celery result backend
            app_name: Celery app name
        """
        if not CELERY_AVAILABLE:
            logger.warning("Celery not available. Async tasks disabled.")
            self.app = None
            return

        self.app = Celery(app_name, broker=broker_url, backend=result_backend)
        self.app.conf.update(
            task_serializer='json',
            accept_content=['json'],
            result_serializer='json',
            timezone='UTC',
            enable_utc=True,
            task_track_started=True,
            task_time_limit=30 * 60,  # 30 minutes hard limit
            task_soft_time_limit=25 * 60,  # 25 minutes soft limit
        )

        logger.info(f"Celery initialized with broker: {broker_url}")

    def is_available(self) -> bool:
        """Check if Celery is available"""
        return self.app is not None

    def register_task(self, name: str, func: callable, bind: bool = False):
        """Register a Celery task
        
        Args:
            name: Task name
            func: Function to register
            bind: Include task instance as first argument
        """
        if not self.is_available():
            return

        @self.app.task(name=name, bind=bind)
        def task(*args, **kwargs):
            return func(*args, **kwargs)

        logger.info(f"Registered task: {name}")

    def process_file_async(
        self,
        file_path: str,
        process_func: callable,
        priority: int = 5
    ) -> str:
        """Process file asynchronously
        
        Args:
            file_path: Path to file
            process_func: Function to process file
            priority: Task priority (0-9, higher = more important)
            
        Returns:
            Task ID
        """
        if not self.is_available():
            # Fallback to sync processing
            return process_func(file_path)

        task = self.app.send_task(
            'dq.tasks.process_file',
            args=(file_path,),
            priority=priority
        )

        logger.info(f"Queued file processing task: {task.id} for {file_path}")
        return task.id

    def process_batch_async(
        self,
        file_paths: List[str],
        process_func: callable,
        callback_func: Optional[callable] = None
    ) -> str:
        """Process multiple files asynchronously in parallel
        
        Args:
            file_paths: List of file paths
            process_func: Function to process each file
            callback_func: Callback function after all files processed
            
        Returns:
            Group task ID
        """
        if not self.is_available():
            # Fallback to sync
            results = [process_func(f) for f in file_paths]
            if callback_func:
                callback_func(results)
            return "sync_process"

        # Create parallel tasks for each file
        job = group(
            self.app.send_task('dq.tasks.process_file', args=(f,))
            for f in file_paths
        )

        # Execute group
        result = job.apply_async()

        logger.info(f"Queued batch job with {len(file_paths)} tasks")
        return result.id

    def get_task_result(self, task_id: str) -> Dict[str, Any]:
        """Get result of async task
        
        Args:
            task_id: Task ID
            
        Returns:
            Task result dictionary
        """
        if not self.is_available():
            return {}

        result = AsyncResult(task_id, app=self.app)

        return {
            'task_id': task_id,
            'state': result.state,
            'result': result.result if result.ready() else None,
            'ready': result.ready(),
            'successful': result.successful() if result.ready() else None,
            'failed': result.failed() if result.ready() else False,
            'info': result.info
        }

    def wait_for_task(self, task_id: str, timeout: int = None) -> Any:
        """Wait for async task to complete
        
        Args:
            task_id: Task ID
            timeout: Maximum wait time in seconds
            
        Returns:
            Task result
        """
        if not self.is_available():
            return None

        result = AsyncResult(task_id, app=self.app)
        return result.get(timeout=timeout)

    def revoke_task(self, task_id: str, terminate: bool = False):
        """Cancel a running task
        
        Args:
            task_id: Task ID
            terminate: Forcefully terminate task
        """
        if not self.is_available():
            return

        self.app.control.revoke(task_id, terminate=terminate)
        logger.info(f"Revoked task: {task_id}")

    def get_active_tasks(self) -> List[Dict[str, Any]]:
        """Get list of active tasks
        
        Returns:
            List of active task info
        """
        if not self.is_available():
            return []

        # Get active tasks from all workers
        inspect = self.app.control.inspect()
        active = inspect.active()

        tasks = []
        if active:
            for worker, task_list in active.items():
                for task in task_list:
                    tasks.append({
                        'worker': worker,
                        'task_id': task['id'],
                        'task_name': task['name'],
                        'started_at': task['time_start']
                    })

        return tasks

    def get_pending_tasks(self) -> List[Dict[str, Any]]:
        """Get list of pending tasks
        
        Returns:
            List of pending task info
        """
        if not self.is_available():
            return []

        inspect = self.app.control.inspect()
        reserved = inspect.reserved()

        tasks = []
        if reserved:
            for worker, task_list in reserved.items():
                for task in task_list:
                    tasks.append({
                        'worker': worker,
                        'task_id': task['id'],
                        'task_name': task['name']
                    })

        return tasks

    def get_worker_stats(self) -> Dict[str, Any]:
        """Get worker pool statistics
        
        Returns:
            Worker statistics
        """
        if not self.is_available():
            return {}

        inspect = self.app.control.inspect()

        stats = inspect.stats()
        active_tasks = inspect.active()
        registered_tasks = inspect.registered()

        return {
            'workers_connected': len(stats) if stats else 0,
            'total_active_tasks': sum(len(tasks) for tasks in active_tasks.values()) if active_tasks else 0,
            'total_registered_tasks': sum(len(tasks) for tasks in registered_tasks.values()) if registered_tasks else 0,
            'worker_details': stats or {}
        }

    def cleanup_results(self, age_hours: int = 24) -> int:
        """Clean up old task results
        
        Args:
            age_hours: Delete results older than N hours
            
        Returns:
            Number of results cleaned
        """
        if not self.is_available():
            return 0

        from datetime import timedelta
        from celery.result import AsyncResult

        # This is handled by Celery's result backend TTL
        # Configure in celery config: result_expires=86400 (24 hours)
        logger.info(f"Results older than {age_hours} hours are auto-expired")
        return 0


class TaskQueue:
    """Queue for managing task submissions"""

    def __init__(self, processor: AsyncProcessor):
        """Initialize task queue
        
        Args:
            processor: AsyncProcessor instance
        """
        self.processor = processor
        self.queue: List[Dict[str, Any]] = []

    def add_task(
        self,
        file_path: str,
        process_func: callable,
        priority: int = 5,
        metadata: Optional[Dict] = None
    ) -> str:
        """Add task to queue
        
        Args:
            file_path: File to process
            process_func: Processing function
            priority: Task priority
            metadata: Custom metadata
            
        Returns:
            Task ID
        """
        task = {
            'file_path': file_path,
            'process_func': process_func,
            'priority': priority,
            'metadata': metadata or {},
            'added_at': datetime.now().isoformat(),
            'status': 'queued'
        }

        self.queue.append(task)
        logger.info(f"Added task to queue: {file_path}")

        # Submit to Celery
        task_id = self.processor.process_file_async(
            file_path,
            process_func,
            priority
        )

        task['task_id'] = task_id
        task['status'] = 'submitted'

        return task_id

    def add_batch(
        self,
        file_paths: List[str],
        process_func: callable,
        callback_func: Optional[callable] = None
    ) -> str:
        """Add batch of tasks
        
        Args:
            file_paths: List of file paths
            process_func: Processing function
            callback_func: Callback after all complete
            
        Returns:
            Batch job ID
        """
        batch_id = self.processor.process_batch_async(
            file_paths,
            process_func,
            callback_func
        )

        logger.info(f"Added batch to queue: {len(file_paths)} files")
        return batch_id

    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status
        
        Returns:
            Queue status dictionary
        """
        active = self.processor.get_active_tasks()
        pending = self.processor.get_pending_tasks()

        return {
            'queued_locally': len(self.queue),
            'active_tasks': len(active),
            'pending_tasks': len(pending),
            'total_tasks': len(active) + len(pending),
            'active_detail': active,
            'pending_detail': pending
        }

    def clear_queue(self):
        """Clear local queue"""
        self.queue.clear()
        logger.info("Cleared local task queue")


# Global task registry
TASKS = {}


def register_dq_tasks(processor: AsyncProcessor):
    """Register standard data quality tasks
    
    Args:
        processor: AsyncProcessor instance
    """
    if not processor.is_available():
        return

    from dq.service import ValidationService

    service = ValidationService('config/rules.yaml')

    @processor.app.task(name='dq.tasks.process_file', bind=True)
    def process_file(self, file_path: str):
        """Process single file"""
        try:
            self.update_state(state='PROGRESS', meta={'current': 'Reading file'})

            with open(file_path, 'rb') as f:
                file_bytes = f.read()

            self.update_state(state='PROGRESS', meta={'current': 'Validating'})
            result = service.process_file(file_bytes, file_path)

            self.update_state(state='PROGRESS', meta={'current': 'Complete'})
            return result

        except Exception as e:
            logger.error(f"Task failed for {file_path}: {e}")
            raise

    @processor.app.task(name='dq.tasks.detect_anomalies', bind=True)
    def detect_anomalies(self, file_path: str, contamination: float = 0.1):
        """Detect anomalies asynchronously"""
        import pandas as pd
        from dq.anomaly import AnomalyDetector

        try:
            self.update_state(state='PROGRESS', meta={'current': 'Loading data'})
            df = pd.read_csv(file_path)

            self.update_state(state='PROGRESS', meta={'current': 'Detecting anomalies'})
            detector = AnomalyDetector(contamination=contamination)
            anomalies = detector.detect(df)

            return anomalies.to_dict()

        except Exception as e:
            logger.error(f"Anomaly detection failed: {e}")
            raise

    logger.info("Registered DQ tasks with Celery")
