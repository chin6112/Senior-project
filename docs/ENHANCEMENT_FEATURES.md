# Enhancement Features Guide

## Phase 2 Features

### 1. 📄 Export Reports (PDF, Excel, HTML, CSV)
### 2. 📦 Batch Processing (Multiple files)
### 3. 🔗 Custom Webhooks (User-defined integrations)

---

## 1. Export Reports

### Overview
Generate professional reports in multiple formats from validation results.

### Supported Formats

#### PDF Report
```python
from dq.export import ExportService

export = ExportService()
pdf_path = export.export_to_pdf(
    file_name='data.csv',
    validation_results=results,
    anomalies=anomaly_df
)
# Output: ./reports/report_data_20261221_143000.pdf
```

**Features:**
- ✅ Professional styling with colors
- ✅ Summary metrics visualization
- ✅ Validation results table
- ✅ Top anomalies list
- ✅ Automatic pagination

#### Excel Report
```python
excel_path = export.export_to_excel(
    file_name='data.csv',
    validation_results=results,
    anomalies=anomaly_df,
    failures=failures_df
)
# Output: ./reports/report_data_20261221_143000.xlsx
```

**Features:**
- ✅ Multiple sheets (Summary, Validation, Anomalies, Failures)
- ✅ Auto-formatted columns
- ✅ Sortable and filterable
- ✅ Up to 1000 failed rows per sheet

#### HTML Report
```python
html_path = export.export_to_html(
    file_name='data.csv',
    validation_results=results,
    anomalies=anomaly_df
)
# Output: ./reports/report_data_20261221_143000.html
```

**Features:**
- ✅ Responsive design (mobile-friendly)
- ✅ Beautiful color-coded metrics
- ✅ Interactive tables
- ✅ Can be emailed or shared

#### CSV Export
```python
csv_files = export.export_to_csv(
    file_name='data.csv',
    validation_results=results,
    anomalies=anomaly_df,
    failures=failures_df
)
# Output: 
# - ./reports/summary_data_20261221_143000.csv
# - ./reports/anomalies_data_20261221_143000.csv
# - ./reports/failures_data_20261221_143000.csv
```

**Features:**
- ✅ One file per data type
- ✅ Easy to import to other tools
- ✅ Works with Excel/Google Sheets

### Usage in Streamlit

```python
import streamlit as st
from dq.export import ExportService

export = ExportService()

# In UI
format = st.selectbox("Export format", ["PDF", "Excel", "HTML", "CSV"])

if st.button("Generate Report"):
    if format == "PDF":
        pdf_path = export.export_to_pdf(
            file_name=file_name,
            validation_results=results,
            anomalies=anomalies
        )
        with open(pdf_path, 'rb') as f:
            st.download_button(
                label="Download PDF Report",
                data=f,
                file_name=Path(pdf_path).name,
                mime="application/pdf"
            )
```

### Cleanup
```python
# Automatically delete reports older than 7 days
deleted = export.cleanup_old_reports(days=7)
st.info(f"Cleaned up {deleted} old reports")
```

---

## 2. Batch Processing

### Overview
Process multiple CSV files in one job with progress tracking.

### Create Batch Job
```python
from dq.batch import BatchProcessor

processor = BatchProcessor()

# Create job with file list
files = [
    '/data/jan_sales.csv',
    '/data/feb_sales.csv',
    '/data/mar_sales.csv'
]

job = processor.create_job(files)
print(f"Job ID: {job.job_id}")
```

### Process Batch (Synchronous)
```python
from dq.service import ValidationService

service = ValidationService('config/rules.yaml')

def process_file(file_path):
    """Process single file"""
    with open(file_path, 'rb') as f:
        return service.process_file(f.read(), Path(file_path).name)

# Process with progress callback
def on_progress(job):
    print(f"Progress: {job.progress_percentage():.1f}%")

job = processor.process_batch(
    job_id=job.job_id,
    process_func=process_file,
    on_progress=on_progress
)

print(f"Results: {job.success_count} success, {job.failure_count} failed")
```

### Process Batch (Asynchronous)
```python
import asyncio

async def process_file_async(file_path):
    """Async file processing"""
    # Can do async operations here
    return process_file(file_path)

# Run async batch
job = asyncio.run(processor.process_batch_async(
    job_id=job.job_id,
    process_func=process_file_async,
    on_progress=on_progress
))
```

### Get Batch Summary
```python
summary = processor.get_summary(job_id)
print(summary)

# Output:
# {
#   'job_id': 'abc-123',
#   'status': 'completed',
#   'progress': 100.0,
#   'total_files': 3,
#   'processed_files': 3,
#   'success_count': 3,
#   'failure_count': 0,
#   'total_rows': 15000,
#   'total_failed': 342,
#   'average_pass_rate': '97.72%',
#   'status_distribution': {'PASS': 1, 'WARN': 2},
#   'duration': '0:02:34.123456'
# }
```

### Export Batch Results
```python
# Export as CSV
csv_path = processor.export_results(job_id, format='csv')

# Export as JSON
json_path = processor.export_results(job_id, format='json')

# Export as Excel
excel_path = processor.export_results(job_id, format='excel')
```

### List and Manage Jobs
```python
# List all jobs
all_jobs = processor.list_jobs()

# List only completed jobs
completed = processor.list_jobs(status='completed')

# Get specific job
job = processor.get_job(job_id)

# Clean up old jobs (30 days)
deleted = processor.cleanup_old_jobs(days=30)
```

### UI Example (Streamlit)
```python
st.header("Batch Processing")

uploaded_files = st.file_uploader(
    "Upload CSV files",
    accept_multiple_files=True,
    type=['csv']
)

if st.button("Process Batch"):
    # Create job
    file_paths = [f.name for f in uploaded_files]
    job = processor.create_job(file_paths)
    
    # Progress placeholder
    progress_placeholder = st.empty()
    
    # Process
    def show_progress(j):
        with progress_placeholder.container():
            st.progress(j.progress_percentage() / 100)
            st.write(f"Processing {j.processed_files}/{j.total_files}...")
    
    job = processor.process_batch(job.job_id, process_file, show_progress)
    
    # Show results
    st.success(f"Completed! {job.success_count} success, {job.failure_count} failed")
    
    # Export results
    csv_path = processor.export_results(job.job_id, format='csv')
    with open(csv_path, 'rb') as f:
        st.download_button(
            "Download Results",
            f,
            file_name=Path(csv_path).name
        )
```

---

## 3. Custom Webhooks

### Overview
Trigger custom webhooks for external system integration (Zapier, IFTTT, custom APIs, etc.)

### Create Webhook
```python
from dq.webhook import WebhookManager

webhooks = WebhookManager()

# Create webhook to external API
webhook = webhooks.create_webhook(
    name="Slack Notification",
    url="https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
    trigger_events=["validation_failure", "anomaly_detected"],
    headers={"Content-Type": "application/json"},
    timeout=30,
    retry_count=3
)

print(f"Webhook ID: {webhook.webhook_id}")
```

### Manage Webhooks
```python
# List all webhooks
all_hooks = webhooks.list_webhooks()

# List only enabled webhooks
active_hooks = webhooks.list_webhooks(enabled_only=True)

# Get specific webhook
webhook = webhooks.get_webhook(webhook_id)

# Update webhook
webhooks.update_webhook(
    webhook_id,
    enabled=False,  # Disable
    # or
    name="Updated Name",
    url="https://new-url.example.com"
)

# Delete webhook
webhooks.delete_webhook(webhook_id)
```

### Trigger Webhooks
```python
# Trigger for specific event
deliveries = webhooks.trigger_webhooks(
    event_type='validation_failure',
    payload={
        'file_name': 'data.csv',
        'rows_checked': 1000,
        'rows_failed': 234,
        'pass_rate': 76.6,
        'status': 'FAIL'
    }
)

for delivery in deliveries:
    if delivery.status_code == 200:
        print(f"✅ Webhook delivered: {delivery.webhook_id}")
    else:
        print(f"❌ Webhook failed: {delivery.error}")
```

### Webhook Payload Format
```json
{
  "event_type": "anomaly_detected",
  "timestamp": "2026-12-21T14:45:05.994+07:00",
  "data": {
    "file_name": "sales_data.csv",
    "rows_checked": 1000,
    "anomalies_found": 47,
    "confidence_threshold": 0.8,
    "affected_columns": ["price", "quantity"]
  }
}
```

### Test Webhook
```python
# Test with sample payload
result = webhooks.test_webhook(webhook_id)

if result['success']:
    print(f"✅ Webhook test passed ({result['duration_ms']}ms)")
else:
    print(f"❌ Webhook test failed: {result['error']}")
```

### Get Webhook Statistics
```python
stats = webhooks.get_webhook_stats(webhook_id)

# Output:
# {
#   'webhook_id': 'abc-123',
#   'name': 'Slack Notification',
#   'url': 'https://hooks.slack.com/...',
#   'enabled': True,
#   'total_deliveries': 234,
#   'successful': 231,
#   'failed': 3,
#   'success_rate': '98.7%',
#   'last_triggered': '2026-12-21T14:45:05.994+07:00',
#   'created_at': '2026-12-15T10:30:00+07:00'
# }
```

### View Delivery History
```python
# Get recent deliveries
deliveries = webhooks.get_deliveries(limit=50)

# Filter by webhook
deliveries = webhooks.get_deliveries(webhook_id=webhook_id)

# Filter by event type
deliveries = webhooks.get_deliveries(event_type='validation_failure')

for delivery in deliveries:
    print(f"{delivery.timestamp} - {delivery.status_code} ({delivery.duration_ms}ms)")
```

### Cleanup Old Deliveries
```python
# Delete deliveries older than 30 days
deleted = webhooks.cleanup_old_deliveries(days=30)
print(f"Deleted {deleted} old delivery records")
```

### Integration Examples

#### Zapier Integration
```
1. Go to Zapier.com
2. Create new Zap
3. Trigger: "Webhooks by Zapier" → "Catch Raw Hook"
4. Copy webhook URL
5. Use in Data Quality system:

webhooks.create_webhook(
    name="Zapier Integration",
    url="https://hooks.zapier.com/hooks/catch/...",
    trigger_events=["validation_failure"]
)
```

#### IFTTT Integration
```
1. Go to IFTTT.com
2. Create Applet
3. Trigger: "Webhooks" → Set webhook name
4. Get webhook URL
5. Use in Data Quality:

webhooks.create_webhook(
    name="IFTTT Alert",
    url="https://maker.ifttt.com/trigger/{event}/with/key/{key}",
    trigger_events=["anomaly_detected"]
)
```

#### Custom API
```python
webhooks.create_webhook(
    name="Internal API",
    url="https://internal-api.company.com/data-quality-events",
    trigger_events=["validation_failure", "anomaly_detected"],
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer YOUR_API_KEY"
    }
)
```

### Error Handling
```python
# Webhooks automatically retry on failure
# Configuration:
# - retry_count: 3
# - retry_delay: 5 seconds (with exponential backoff)
# - timeout: 30 seconds

# Track failures
webhook = webhooks.get_webhook(webhook_id)
if webhook.failure_count > 5:
    print("⚠️ Webhook has repeated failures!")
    # Could disable and alert admin
    webhooks.update_webhook(webhook_id, enabled=False)
```

---

## Usage in Application

### In Streamlit App
```python
from dq.export import ExportService
from dq.batch import BatchProcessor
from dq.webhook import WebhookManager

# Initialize services
export = ExportService()
batch = BatchProcessor()
webhooks = WebhookManager()

# ... UI code ...

# After validation
if st.button("Export Report"):
    pdf = export.export_to_pdf(...) 
    st.download_button("Download PDF", ...)

# Batch processing
if st.button("Process Multiple Files"):
    job = batch.create_job(file_paths)
    # ... show progress ...

# Manage webhooks
st.sidebar.subheader("Webhooks")
webhooks_list = webhooks.list_webhooks()
st.sidebar.write(f"Active: {len([w for w in webhooks_list if w.enabled])}")
```

### Combined Example
```python
# 1. Process batch
job = processor.process_batch(job_id, process_file)

# 2. Trigger webhooks
webhooks.trigger_webhooks(
    'batch_completed',
    {'job_id': job.job_id, 'results': job.to_dict()}
)

# 3. Export results
excel = export.export_to_excel(...)

# 4. Send via email (with export service)
# (Could extend to include email delivery)
```

---

## Configuration

Add to `config/enhancement.yaml`:

```yaml
export:
  output_dir: ./reports
  cleanup_days: 7
  max_file_size_mb: 100

batch:
  storage_dir: ./batch_jobs
  max_concurrent_files: 3
  cleanup_days: 30

webhooks:
  storage_dir: ./webhooks
  default_timeout: 30
  default_retry_count: 3
  cleanup_days: 30
  
  # Trigger events
  events:
    - validation_failure
    - anomaly_detected
    - batch_completed
    - export_generated
```

---

## Performance Considerations

| Feature | Limitation | Recommendation |
|---------|-----------|-----------------|
| **Export** | Large reports (>50MB) | Stream to file, not memory |
| **Batch** | >1000 files | Use async + chunking |
| **Webhooks** | Slow endpoints | Increase timeout, use queue |

---

## Troubleshooting

### Export Issues
- **PDF not generating**: Check reportlab installed
- **Excel too large**: Limit rows or use CSV
- **HTML not rendering**: Browser compatibility

### Batch Processing
- **Files not processing**: Check file paths exist
- **Slow processing**: Increase max_concurrent_files
- **Memory issues**: Process in smaller batches

### Webhooks
- **Delivery fails**: Check URL is accessible
- **High failure rate**: Review endpoint logs
- **Timeout**: Increase timeout setting

---

## Dependencies

Add to `requirements.txt`:
```
reportlab>=3.6.0  # PDF generation
openpyxl>=3.9.0   # Excel export
requests>=2.28.0  # Webhook HTTP
pandas>=1.5.0     # Data export
```

Install:
```bash
pip install -r requirements.txt
```
