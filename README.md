# Order CSV Quality Monitor

[![CI - Tests & Linting](https://github.com/chin6112/Senior-project/actions/workflows/tests.yml/badge.svg)](https://github.com/chin6112/Senior-project/actions/workflows/tests.yml)
[![Coverage Status](https://codecov.io/gh/chin6112/Senior-project/branch/main/graph/badge.svg)](https://codecov.io/gh/chin6112/Senior-project)
[![Code Quality](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/downloads/release/python-311/)

A production-grade data quality monitoring system that validates order CSV files for completeness, uniqueness, and data integrity. It tracks validation results over time and provides historical trend analysis.

**Live Demo:** (Deploy to Streamlit Cloud — see Deployment section below)

## Features

- **Real-time validation**: Upload CSVs and get instant feedback on data quality
- **Any CSV supported**: files with `order_id`, `order_date`, `amount` use the fixed rules; any other CSV is profiled and checked with rules inferred from its content (rare missing values, non-numeric/invalid-date values in typed columns, duplicate `id`/`*_id` keys, duplicate rows)
- **Configurable rules**: Rules defined in YAML, no code changes needed
- **History tracking**: All validation runs stored in SQLite with trend analysis
- **Comprehensive checks**: Missing values, duplicates, invalid dates, negative amounts
- **Severity levels**: Distinguish between critical and warning-level issues
- **Measurable accuracy**: Dual evaluation (standard test set + edge cases)
- **Test coverage**: Full pytest suite for validation logic
- **Production-ready**: Docker, Heroku, monitoring, CI/CD, error tracking

## Evaluation Results

**Standard Test Set (200 rows):** All rules working as defined
- Precision: 100% | Recall: 100% | F1-Score: **1.000**

**Hard Set (45 rows):** Boundary values (0.00, 999999.99, far-future dates, odd ID formats) plus one fully blank row
- Precision: 50% | Recall: 100% | F1-Score: **0.500**
- The only flagged row is the blank row 26: it is labeled `missing_id` only, but the engine also reports `invalid_date` and `invalid_amount` for it. All other boundary rows are labeled `clean` and are not flagged.
- See `docs/10_ch4_results.md` for the full analysis.

See `evaluate_dual.py` for methodology and future enhancement opportunities.

## Project Structure

```
├── app.py                           # Streamlit UI entry point
├── streamlit_app.py                 # Streamlit Cloud entry point
├── dq/
│   ├── engine.py                    # Validation logic & rule dispatch
│   ├── service.py                   # Orchestration layer
│   ├── policy.py                    # PASS/WARN/FAIL decision logic
│   └── store.py                     # SQLite history storage
├── config/
│   └── rules.yaml                   # Rule definitions + thresholds (configurable)
├── data/
│   ├── samples/                     # Sample CSV files
│   └── labeled/                     # Labeled test set with ground truth
├── tests/
│   ├── test_rules.py                # Validation rule tests
│   └── test_policy.py               # Policy evaluation tests
├── scripts/
│   ├── generate_labeled_data.py     # Generate standard labeled dataset
│   └── generate_hard_cases.py       # Generate hard-case dataset
├── docs/                            # Thesis chapters and diagrams
│   └── chapter3_system_design.md    # Three-tier architecture, requirements, screens, DB
├── evaluate.py                      # Precision/recall metrics
├── .github/workflows/
│   └── tests.yml                    # GitHub Actions CI/CD
└── requirements.txt
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1  # Windows
# or: source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

## Run

### Streamlit app
```bash
streamlit run app.py
```

Upload sample files from `data/samples/`:
- `orders_valid.csv` — clean data, should pass validation
- `orders_with_issues.csv` — data with various issues for testing

### Tests
```bash
pytest tests/ -v
```

19 tests validate:
- **Rule logic** (7 tests): Each validation check (missing_id, duplicate_id, invalid_date, invalid_amount)
- **Policy logic** (6 tests): PASS/WARN/FAIL decision boundaries and thresholds
- **Generic CSV** (6 tests): Inferred rules and fallback for non-order files

### Evaluation: Dual Test Sets

```bash
# Evaluate against standard test set (rules working as designed)
python evaluate.py

# Evaluate against both standard + edge cases (shows boundaries)
python evaluate_dual.py
```

**Standard test set** (200 rows): Validates rules work as coded → F1=1.0
**Edge cases** (45 rows): Validates understanding of rule boundaries → F1=0.5

The gap between perfect (F1=1.0) and realistic (F1=0.5) represents opportunities for future enhancements:

- **Anomaly detection**: Flag zero or penny amounts; detect outliers like 999999.99
- **Date range validation**: Reject dates too far in past/future
- **Format consistency**: Enforce ID format patterns (e.g., only `ORD-XXXX` not `ORD XXXX`)
- **Internationalization**: Support localized date formats (e.g., Thai DD/MM/YYYY)

## Rules (config/rules.yaml)

Rules are defined in `config/rules.yaml`. Each rule has:
- **name**: Internal identifier
- **column**: Target column to check
- **check**: Validation function (not_null, unique, parseable_date, numeric_min)
- **severity**: critical or warning
- **min**: (for numeric_min) Minimum allowed value

Example:
```yaml
rules:
  - name: missing_id
    column: order_id
    check: not_null
    severity: critical
  - name: duplicate_id
    column: order_id
    check: unique
    severity: critical
```

## Validation Checks

| Check | Description |
|-------|-------------|
| **not_null** | Column value is not empty or whitespace |
| **unique** | Value appears only once (ignores blanks) |
| **parseable_date** | Value parses as a valid date |
| **numeric_min** | Value is numeric and >= min (default 0) |

## Database Schema

Two tables track history:

**runs** - Summary of each validation run
```sql
run_id, run_at, file_name, file_hash, dataset, rows_checked, rows_failed, pass_rate, status
```

**rule_results** - Detailed failures per rule per run
```sql
run_id, rule, severity, failed_count
```

## History Tab

The History tab shows:
- All past validation runs (pass rate, rows checked, failures)
- Pass rate trend chart over time
- Aggregate metrics (latest, average pass rates)

Enables detection of:
- Declining data quality trends
- Specific rules that are failing repeatedly
- File-level patterns (e.g., do orders from specific sources have more issues)

## CSV Row Numbers

CSV row numbers in reports count the header as row 1. Multi-line records (with embedded newlines) may shift physical line numbers—the number reported is the logical row in the DataFrame, which is canonical for programmatic fixes.

## Dependencies

- **pandas**: Data processing
- **streamlit**: Web UI
- **pyyaml**: Config file parsing
- **pytest**: Test runner (dev)

## Deployment

### GitHub Actions CI/CD

Every push runs automated tests and evaluation:
- `pytest` validates 19 tests
- `evaluate.py` runs accuracy metrics
- Results uploaded as artifact

[![tests](https://github.com/chin6112/Senior-project/actions/workflows/tests.yml/badge.svg)](https://github.com/chin6112/Senior-project/actions/workflows/tests.yml)

### Streamlit Community Cloud

Deploy the app to Streamlit Cloud for free:

1. Push code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click "New app"
4. Connect GitHub repo
5. Set main file to `streamlit_app.py`
6. Deploy

**Note:** SQLite database (`dq_history.db`) is ephemeral on Streamlit Cloud (resets on app restart). For persistent history, upgrade to a PostgreSQL backend with Supabase or Heroku Postgres.

### Local Deployment (Docker)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "streamlit_app.py"]
```

Build and run:
```bash
docker build -t order-monitor .
docker run -p 8501:8501 order-monitor
```

## Future Extensions

- Alert thresholds (Slack/Discord notifications when critical count > N)
- PostgreSQL backend for persistent history across deployments
- Custom validation functions via plugin system
- Web API endpoint (FastAPI) for programmatic access
- Data profiling reports (distributions, outliers)
- ML-based anomaly detection for data quality trends

---

**CSV row numbers count the header as row 1.** Quoted multiline records may not match physical line numbers.
