# Async Processing with Celery Guide

## Phase 3.2: Background Task Processing

### Overview

Process long-running tasks in the background without blocking the UI:
- Large file processing
- Batch validation jobs
- Anomaly detection
- Report generation

### Installation

```bash
pip install celery[redis]
```

### Quick Start

#### 1. Initialize Processor

```python
from dq.async_tasks import AsyncProcessor, register_dq_tasks

# Initialize with Redis broker
processor = AsyncProcessor(
    broker_url="redis://localhost:6379/0",
    result_backend="redis://localhost:6379/1"
)

# Register standard DQ tasks
register_dq_tasks(processor)
```

#### 2. Submit Task

```python
# Process file asynchronously
task_id = processor.process_file_async(
    file_path='./data/large_file.csv',
    process_func=service.process_file,
    priority=5
)

print(f"Task ID: {task_id}")
```

#### 3. Check Status

```python
# Poll task status
result_info = processor.get_task_result(task_id)

print(f"State: {result_info['state']}")  # PENDING, STARTED, SUCCESS, FAILURE
print(f"Ready: {result_info['ready']}")
print(f"Result: {result_info['result']}")
```

#### 4. Wait for Result

```python
# Wait up to 60 seconds for result
try:
    result = processor.wait_for_task(task_id, timeout=60)
    print(f"✅ Result: {result}")
except Exception as e:
    print(f"❌ Task failed or timed out: {e}")
```

---

### Use Cases

#### Single File Processing

```python
# Large file (500 MB+) would block Streamlit
# Use async instead

processor = AsyncProcessor()

# Submit task
task_id = processor.process_file_async(file_path)

# Return task ID to user
st.info(f"Processing started. Task ID: {task_id}")

# User can check status later
if st.button("Check Status"):
    info = processor.get_task_result(task_id)
    if info['ready']:
        st.success("Processing complete!")
        st.json(info['result'])
    else:
        st.info(f"Processing... {info['state']}")
```

#### Batch Processing

```python
from dq.async_tasks import AsyncProcessor

processor = AsyncProcessor()

file_paths = [
    './data/jan.csv',
    './data/feb.csv',
    './data/mar.csv',
]

# Process all files in parallel
batch_id = processor.process_batch_async(
    file_paths=file_paths,
    process_func=service.process_file
)

print(f"Batch ID: {batch_id}")

# Check batch progress
result_info = processor.get_task_result(batch_id)
# state will be 'GROUP' or final state when all complete
```

#### Task Queue

```python
from dq.async_tasks import AsyncProcessor, TaskQueue

processor = AsyncProcessor()
queue = TaskQueue(processor)

# Add multiple tasks to queue
for file in uploaded_files:
    task_id = queue.add_task(
        file_path=file,
        process_func=service.process_file,
        priority=5
    )

# Check queue status
status = queue.get_queue_status()
print(f"Active tasks: {status['active_tasks']}")
print(f"Pending tasks: {status['pending_tasks']}")
```

---

### Worker Setup

#### Start Celery Worker

```bash
# In separate terminal, start worker
celery -A dq.async_tasks worker --loglevel=info

# Or with Redis connection string
celery -A dq.async_tasks worker \
  --broker=redis://localhost:6379/0 \
  --loglevel=info
```

#### Multiple Workers (Parallel Processing)

```bash
# Terminal 1: Worker 1 (4 processes)
celery -A dq.async_tasks worker -c 4 --loglevel=info

# Terminal 2: Worker 2 (4 processes)
celery -A dq.async_tasks worker -c 4 --loglevel=info

# Now handling 8 tasks in parallel
```

#### Docker

Add to `docker-compose.prod.yml`:

```yaml
celery-worker:
  build: .
  container_name: dq-celery-worker
  command: celery -A dq.async_tasks worker --loglevel=info
  environment:
    - CELERY_BROKER_URL=redis://redis:6379/0
    - CELERY_RESULT_BACKEND=redis://redis:6379/1
  depends_on:
    - redis
  networks:
    - dq-network
```

---

### Progress Tracking

#### Update Progress

```python
@app.task(bind=True)
def process_large_file(self, file_path):
    total_steps = 100
    
    for i in range(total_steps):
        # Do work
        process_step(i)
        
        # Update progress
        self.update_state(
            state='PROGRESS',
            meta={
                'current': i,
                'total': total_steps,
                'percent': int((i / total_steps) * 100)
            }
        )
    
    return 'Complete'
```

#### Display Progress in UI

```python
import streamlit as st
from dq.async_tasks import AsyncProcessor

processor = AsyncProcessor()

# Start task
task_id = processor.process_file_async(file_path)

# Real-time progress display
progress_bar = st.progress(0)
status_text = st.empty()

while True:
    result_info = processor.get_task_result(task_id)
    
    if result_info['state'] == 'PROGRESS':
        meta = result_info.get('info', {})
        percent = meta.get('percent', 0) / 100
        progress_bar.progress(percent)
        status_text.text(f"{meta.get('current', 0)}/{meta.get('total', 0)}")
    
    elif result_info['state'] == 'SUCCESS':
        progress_bar.progress(1.0)
        status_text.text("✅ Complete!")
        st.success("Processing finished")
        st.json(result_info['result'])
        break
    
    elif result_info['state'] == 'FAILURE':
        status_text.text("❌ Failed")
        st.error(f"Task failed: {result_info['info']}")
        break
    
    # Wait before polling
    time.sleep(1)
```

---

### Worker Monitoring

#### Get Active Tasks

```python
active = processor.get_active_tasks()

for task in active:
    print(f"Worker: {task['worker']}")
    print(f"Task: {task['task_name']}")
    print(f"Started: {task['started_at']}")
```

#### Worker Statistics

```python
stats = processor.get_worker_stats()

print(f"Workers: {stats['workers_connected']}")
print(f"Active tasks: {stats['total_active_tasks']}")
print(f"Registered: {stats['total_registered_tasks']}")
```

#### Flower Monitoring Dashboard

```bash
# Install Flower
pip install flower

# Run dashboard
celery -A dq.async_tasks flower

# Access at http://localhost:5555
```

---

### Error Handling

#### Retry Failed Tasks

```python
@app.task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 3})
def process_file_with_retry(self, file_path):
    """Auto-retry up to 3 times on failure"""
    return service.process_file(file_path)
```

#### Custom Error Handling

```python
# Submit with error callback
task = processor.process_file_async(
    file_path,
    process_func,
    priority=5
)

# Check result with error handling
try:
    result = processor.wait_for_task(task, timeout=30)
    print("✅ Success:", result)
except Exception as e:
    print("❌ Failed:", str(e))
    # Notify user, log error, retry, etc.
```

---

### Canceling Tasks

```python
# Cancel task
processor.revoke_task(task_id, terminate=False)

# Or forcefully terminate
processor.revoke_task(task_id, terminate=True)
```

---

### Configuration

Create `config/celery.yaml`:

```yaml
celery:
  broker_url: redis://localhost:6379/0
  result_backend: redis://localhost:6379/1
  
  task_config:
    task_serializer: json
    accept_content: [json]
    result_serializer: json
    timezone: UTC
    enable_utc: true
    
  timeouts:
    soft_limit: 1500  # 25 minutes
    hard_limit: 1800  # 30 minutes
  
  retry:
    max_retries: 3
    countdown: 60  # Seconds between retries
  
  result_expires: 86400  # Keep results 24 hours
  
  worker:
    concurrency: 4
    prefetch: 4
    pool: prefork
```

Load in code:

```python
import yaml
from dq.async_tasks import AsyncProcessor

with open('config/celery.yaml') as f:
    config = yaml.safe_load(f)

processor = AsyncProcessor(
    broker_url=config['celery']['broker_url'],
    result_backend=config['celery']['result_backend']
)
```

---

### Performance Comparison

| Task | Sync | Async | Benefit |
|------|------|-------|---------|
| Process 100 MB file | 10s (blocks UI) | 10s (background) | ✅ No UI freeze |
| Batch 10 files | 100s (sequential) | 25s (parallel) | ✅ 4x faster |
| Large anomaly detect | 30s (blocks) | 30s (background) | ✅ No wait |

---

### Troubleshooting

**Workers not connecting:**
```bash
# Check Redis is running
redis-cli ping

# Check broker URL
celery -A dq.async_tasks inspect ping
```

**Tasks stuck in queue:**
```bash
# Restart worker
pkill -f "celery worker"
celery -A dq.async_tasks worker --loglevel=info

# Or clear queue
redis-cli FLUSHALL  # ⚠️ Clears all Redis data
```

**High memory usage:**
```bash
# Reduce worker processes
celery -A dq.async_tasks worker -c 2

# Increase result expiration
celery config: result_expires=3600 (1 hour instead of 24)
```

---

### Next Steps

1. ✅ Implement async file processing
2. ✅ Add progress tracking
3. ✅ Monitor workers with Flower
4. ⏳ Add Sentry error tracking (Phase 4)

---

## Resources

- [Celery Documentation](https://docs.celeryproject.io/)
- [Celery + Redis](https://docs.celeryproject.io/en/stable/getting-started/brokers/redis.html)
- [Flower Monitoring](https://flower.readthedocs.io/)
- [Task Routing](https://docs.celeryproject.io/en/stable/userguide/routing.html)
