# Phase 4: Error Tracking & Structured Logging Guide

## 📊 Overview

Phase 4 adds **enterprise-grade error tracking and structured logging** to your Data Quality system:

### ✅ What's Included

1. **Sentry Error Tracking**
   - Real-time error notifications
   - Automatic stack trace capture
   - Performance monitoring
   - User context tracking
   - Custom tags and breadcrumbs

2. **Structured Logging**
   - JSON-formatted logs
   - Rotating file handlers
   - Contextual fields
   - Performance metrics
   - Log aggregation ready

3. **Integrations**
   - Sentry + Streamlit
   - Sentry + FastAPI
   - Redis integration tracking
   - Celery task tracking

---

## 🚀 Setup

### 1. Install Sentry SDK

```bash
pip install sentry-sdk
# Or with specific integrations:
pip install 'sentry-sdk[logging,sqlalchemy,redis,celery]'
```

### 2. Create Sentry Project

1. Go to [sentry.io](https://sentry.io) and sign up (free tier available)
2. Create a new project → Select Python as platform
3. Copy your **DSN** (Data Source Name)

### 3. Configure Environment

Create `.env` file:

```bash
SENTRY_DSN=https://your-key@sentry.io/your-project-id
ENVIRONMENT=development  # or production, staging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

### 4. Initialize in app.py

```python
# At the top of app.py
from dq.logging_config import configure_logging
from dq.monitoring import get_monitor

# Configure logging (before Sentry)
configure_logging(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file=os.getenv("LOG_FILE", "logs/app.log"),
    json_format=True,
)

# Initialize Sentry
monitor = get_monitor()
logger = LoggerFactory.get_logger(__name__)
```

---

## 📝 Usage Examples

### A. Basic Error Tracking

```python
from dq.monitoring import get_monitor
from dq.logging_config import get_logger

monitor = get_monitor()
logger = get_logger("my_app")

try:
    result = process_file(uploaded_file)
except Exception as e:
    # Automatic error capture with context
    monitor.capture_exception(
        e,
        file_name=uploaded_file.name,
        file_size=uploaded_file.size,
        operation="file_processing",
    )
    logger.error(f"Failed to process file: {e}", file=uploaded_file.name)
```

### B. Function Error Monitoring (Decorator)

```python
from dq.monitoring import monitor_errors

@monitor_errors
def validate_csv(filepath: str):
    """Automatically tracks errors in this function"""
    df = pd.read_csv(filepath)
    return service.process_file(df)

# Any exception is automatically captured by Sentry
result = validate_csv("data.csv")
```

### C. Performance Monitoring

```python
from dq.monitoring import monitor_performance

@monitor_performance
def expensive_operation(large_dataset):
    """Tracks execution time and errors"""
    return detector.detect(large_dataset)

# Sentry tracks: duration, success/failure, stack traces
result = expensive_operation(df)
```

### D. Context Manager for Operations

```python
from dq.monitoring import SentryContextManager

with SentryContextManager("batch_processing", batch_id="batch_123"):
    for file in batch:
        result = service.process_file(file)
        # Errors automatically captured with batch_id
```

### E. Structured Logging with Context

```python
from dq.logging_config import get_logger

logger = get_logger("batch_processor")

# Set context for all logs in this operation
logger.set_context(batch_id="batch_123", user_id="user_456")

logger.info("Starting batch", file_count=10)
logger.info("Processing file 1", filename="data_1.csv")
logger.error("Failed on file 2", filename="data_2.csv", reason="Invalid schema")

# All logs include: batch_id, user_id, operation details
```

### F. Performance Logging

```python
from dq.logging_config import PerformanceLogger
import time

perf_logger = PerformanceLogger("file_processor")

start = time.time()
result = service.process_file(df)
duration_ms = (time.time() - start) * 1000

perf_logger.log_file_processing(
    filename="data.csv",
    rows=len(df),
    duration_ms=duration_ms,
    status="success",
)
# Output: "File processing: data.csv" (rows=1000, duration_ms=234.56, rows_per_second=4273.50)
```

### G. Breadcrumbs for Debugging

```python
monitor.add_breadcrumb(
    message="File upload started",
    category="user_action",
    file_size_mb=5.2,
)

try:
    result = service.process_file(df)
    monitor.add_breadcrumb(
        message="Validation complete",
        category="processing",
        anomalies_found=12,
    )
except Exception as e:
    # Breadcrumbs included in Sentry error report
    monitor.capture_exception(e)
```

### H. User Context for Error Reports

```python
# Track which user encountered the error
monitor.set_user_context(
    user_id="user_123",
    email="user@example.com",
    username="john_doe",
)

# Now all errors include user information in Sentry
```

### I. API Request Logging (FastAPI)

```python
from dq.logging_config import PerformanceLogger
from fastapi import FastAPI
import time

app = FastAPI()
perf_logger = PerformanceLogger("api")

@app.post("/api/validate")
async def validate_endpoint(file: UploadFile):
    start = time.time()
    
    try:
        result = service.process_file(await file.read(), file.filename)
        duration = (time.time() - start) * 1000
        
        perf_logger.log_api_request(
            method="POST",
            endpoint="/api/validate",
            status_code=200,
            duration_ms=duration,
            rows=result["rows_processed"],
        )
        return result
    except Exception as e:
        duration = (time.time() - start) * 1000
        perf_logger.log_api_request(
            method="POST",
            endpoint="/api/validate",
            status_code=500,
            duration_ms=duration,
            error=str(e),
        )
        raise
```

---

## 🔍 Monitoring Dashboard (Sentry)

### View Errors

1. Login to [sentry.io](https://sentry.io)
2. Select your project
3. Click "Issues" to see all errors
4. Click on any error to see:
   - Full stack trace
   - Breadcrumbs (operation history)
   - User context
   - Custom tags
   - System information

### Create Alerts

1. Go to "Alerts"
2. Create alert rule:
   - Trigger: When issue is first seen
   - Action: Send email/Slack notification

### Monitor Performance

1. Go to "Performance"
2. View transaction traces
3. Find slow operations
4. See which functions are bottlenecks

### Setup Integrations

1. Go to "Project Settings" → "Integrations"
2. Connect to:
   - **Slack**: Get error notifications in Slack
   - **GitHub**: Link errors to code
   - **Jira**: Auto-create tickets for errors

---

## 📊 Log Aggregation

### View JSON Logs

Logs are saved to `logs/app.log` in JSON format:

```json
{
  "timestamp": "2024-12-21T14:53:41.000Z",
  "level": "INFO",
  "logger": "file_processor",
  "module": "service",
  "function": "process_file",
  "line": 45,
  "message": "File processing: data.csv",
  "process_id": 12345,
  "thread_id": 67890,
  "filename": "data.csv",
  "rows": 1000,
  "duration_ms": 234.56,
  "status": "success"
}
```

### Forward to Log Aggregation Service

**Option 1: Papertrail**
```python
import logging.handlers

handler = logging.handlers.SysLogHandler(
    address=("logs.papertrailapp.com", 12345)
)
logging.root.addHandler(handler)
```

**Option 2: Datadog**
```bash
# In docker-compose.yml
datadog:
  image: datadog/agent:latest
  environment:
    - DD_API_KEY=your_key
    - DD_LOGS_ENABLED=true
```

**Option 3: ELK Stack (Elasticsearch, Logstash, Kibana)**
```bash
# Parse JSON logs and import to Elasticsearch
docker run -d \
  -e LS_JAVA_OPTS="-Xmx256m -Xms256m" \
  -p 5000:5000 \
  -v ./logs:/logs \
  docker.elastic.co/logstash/logstash:latest
```

---

## 🎯 Recommended Configuration

### Development Environment

```python
configure_logging(
    log_level="DEBUG",
    log_file="logs/dev.log",
    json_format=False,  # Human-readable
)
```

### Staging Environment

```python
configure_logging(
    log_level="INFO",
    log_file="logs/staging.log",
    json_format=True,
)
# Sentry: Sample 50% of transactions
```

### Production Environment

```python
configure_logging(
    log_level="WARNING",
    log_file="logs/production.log",
    json_format=True,
)
# Sentry: Sample 10% of transactions, enable profiling
```

---

## 📈 Performance Optimization

### 1. Reduce Sentry Overhead

```python
# Only sample 10% of transactions
traces_sample_rate=0.1

# Only sample 10% of profiles
profiles_sample_rate=0.1

# Ignore noisy errors
ignore_errors=[KeyboardInterrupt, SystemExit]
```

### 2. Rotate Logs Efficiently

```python
# Rotate when log reaches 10 MB
maxBytes=10 * 1024 * 1024

# Keep only 5 backup files
backupCount=5
```

### 3. Buffer Large Datasets

For large batch operations, limit breadcrumb size:

```python
# Max 100 breadcrumbs (default)
max_breadcrumbs=100

# Log summary instead of individual items
logger.info(
    "Processed batch",
    total_files=1000,
    successful=950,
    failed=50,
    # Instead of logging each file
)
```

---

## 🐛 Troubleshooting

### "SENTRY_DSN not configured"

**Solution**: Set environment variable
```bash
export SENTRY_DSN="https://your-key@sentry.io/your-project-id"
```

### No Errors Appearing in Sentry

1. Check SENTRY_DSN is correct
2. Verify internet connection
3. Check firewall/proxy blocks sentry.io
4. Enable debug mode:
   ```python
   sentry_sdk.init(dsn=dsn, debug=True)
   ```

### Logs Not Rotating

**Solution**: Check log file path and permissions
```bash
mkdir -p logs
chmod 755 logs
```

### Too Many Notifications

**Solution**: Adjust Sentry sampling rates
```python
traces_sample_rate=0.01  # 1% instead of 10%
profiles_sample_rate=0.01
```

---

## 📚 Integration Examples

### Streamlit App

```python
import streamlit as st
from dq.monitoring import get_monitor
from dq.logging_config import get_logger

monitor = get_monitor()
logger = get_logger("streamlit_app")

monitor.set_user_context(user_id=st.session_state.user_id)

uploaded_file = st.file_uploader("Upload CSV")
if uploaded_file:
    try:
        result = service.process_file(uploaded_file.read())
        st.success(f"Processed {result['rows']} rows")
        logger.info("File processed successfully", rows=result['rows'])
    except Exception as e:
        monitor.capture_exception(e, file=uploaded_file.name)
        logger.error(f"Processing failed: {e}")
        st.error("Processing failed")
```

### FastAPI Endpoint

```python
from fastapi import FastAPI, UploadFile
from dq.monitoring import monitor_performance, SentryContextManager
from dq.logging_config import PerformanceLogger

@app.post("/validate")
@monitor_performance
async def validate_file(file: UploadFile):
    with SentryContextManager("file_validation", filename=file.filename):
        result = service.process_file(await file.read(), file.filename)
        perf_logger.log_api_request(
            method="POST",
            endpoint="/validate",
            status_code=200,
            duration_ms=100,
        )
        return result
```

### Batch Processing

```python
from dq.monitoring import SentryContextManager, get_monitor

monitor = get_monitor()

with SentryContextManager("batch_processing", batch_id="batch_001"):
    for i, file in enumerate(batch):
        monitor.add_breadcrumb(
            message=f"Processing file {i+1}/{len(batch)}",
            category="batch",
            filename=file.name,
        )
        try:
            result = service.process_file(file)
        except Exception as e:
            monitor.capture_exception(
                e,
                batch_id="batch_001",
                file_index=i,
            )
```

---

## ✨ Key Benefits

| Feature | Benefit | Use Case |
|---------|---------|----------|
| **Error Tracking** | Know immediately when users encounter bugs | Production support |
| **Stack Traces** | Pinpoint exactly where errors occur | Debugging |
| **Breadcrumbs** | See operation history before error | Understanding user flow |
| **Performance Metrics** | Identify slow operations | Optimization |
| **User Context** | Know which users are affected | Support prioritization |
| **Custom Tags** | Categorize errors | Error aggregation |
| **Structured Logs** | Easy searching and filtering | Log analysis |
| **Rotating Logs** | Prevent disk fill-up | Long-term stability |
| **Integrations** | Automatic notifications | Faster response |

---

## 🎓 Next Steps

1. ✅ Set up Sentry account
2. ✅ Configure `.env` with SENTRY_DSN
3. ✅ Initialize monitoring in app.py
4. ✅ Wrap main operations with error tracking
5. ✅ Monitor Sentry dashboard
6. ✅ Set up alerts and integrations
7. ✅ View performance metrics
8. ✅ Continue to Phase 5 (CI/CD)

---

## 📞 Support

- **Sentry Docs**: https://docs.sentry.io
- **Python SDK**: https://docs.sentry.io/platforms/python/
- **Logging Module**: https://docs.python.org/3/library/logging.html
