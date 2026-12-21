# Phase 6: PostgreSQL Migration Guide

## 📊 Overview

Phase 6 migrates from **SQLite to PostgreSQL** with connection pooling, performance optimization, and horizontal scalability.

### ✅ What's Included

1. **PostgreSQL ORM Integration**
   - SQLAlchemy connection pooling
   - Session management
   - Database schema definition
   - Performance optimizations

2. **Data Migration Tools**
   - SQLite to PostgreSQL export/import
   - Data transformation
   - Validation and verification

3. **Docker Integration**
   - PostgreSQL container
   - PgAdmin for database management
   - Redis integration
   - Complete stack orchestration

4. **Performance Optimization**
   - Connection pooling (10 base, 20 overflow)
   - Query result caching
   - Index optimization
   - Query statistics

---

## 🚀 Setup

### 1. Install PostgreSQL Locally

**Windows:**
```bash
# Option 1: Using Chocolatey
choco install postgresql

# Option 2: Download from https://www.postgresql.org/download/windows/
```

**macOS:**
```bash
brew install postgresql
brew services start postgresql
```

**Linux (Ubuntu):**
```bash
sudo apt-get install postgresql postgresql-contrib
sudo systemctl start postgresql
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
# Includes: psycopg2-binary, sqlalchemy, alembic
```

### 3. Configure Environment

Create `.env` file:

```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=dq_validator
DB_USER=postgres
DB_PASSWORD=your_password
DB_ECHO=False  # Set to True for SQL query logging
```

### 4. Create Database

**Using psql:**

```bash
psql -U postgres
CREATE DATABASE dq_validator;
\q
```

**Using Docker Compose (recommended):**

```bash
docker-compose -f docker-compose.postgres.yml up -d
# This starts PostgreSQL + PgAdmin + Redis

# Database will be initialized automatically
# PgAdmin accessible at: http://localhost:5050
# Username: admin@example.com
# Password: admin
```

---

## 📁 Database Schema

### validation_runs Table

```sql
CREATE TABLE validation_runs (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    upload_time TIMESTAMP NOT NULL DEFAULT NOW(),
    rows_checked INTEGER NOT NULL,
    rows_failed INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,  -- 'PASS', 'WARN', 'FAIL'
    dataset VARCHAR(50)
);

CREATE INDEX idx_validation_runs_filename ON validation_runs(filename);
CREATE INDEX idx_validation_runs_upload_time ON validation_runs(upload_time DESC);
CREATE INDEX idx_validation_runs_status ON validation_runs(status);
```

### validation_failures Table

```sql
CREATE TABLE validation_failures (
    id SERIAL PRIMARY KEY,
    validation_run_id INTEGER NOT NULL REFERENCES validation_runs(id),
    csv_row INTEGER NOT NULL,
    rule VARCHAR(255) NOT NULL,
    severity VARCHAR(50) NOT NULL
);
```

### Views

**validation_statistics** - Daily summary statistics:
```sql
SELECT date, total_runs, passed_runs, failed_runs, pass_rate
FROM validation_statistics
ORDER BY date DESC;
```

---

## 🔧 Usage Examples

### A. Basic Database Operations

```python
from dq.postgres import get_database

# Get database instance
db = get_database()

# Insert validation run
run_id = db.insert_validation_run(
    filename="orders.csv",
    rows_checked=1000,
    rows_failed=5,
    status="WARN",
    dataset="orders"
)

# Get history
history = db.get_validation_history(limit=10)
for run in history:
    print(f"{run['filename']}: {run['status']}")

# Get statistics
stats = db.get_validation_stats()
print(f"Pass rate: {stats['pass_rate']:.1f}%")
```

### B. Session Management

```python
from dq.postgres import get_database

db = get_database()

# Use context manager for automatic cleanup
with db.get_session() as session:
    # Query
    runs = session.query(ValidationRun).filter(
        ValidationRun.status == 'FAIL'
    ).limit(10).all()
    
    # Insert
    new_run = ValidationRun(
        filename="data.csv",
        rows_checked=500,
        rows_failed=0,
        status="PASS"
    )
    session.add(new_run)
    # Automatic commit on context exit
```

### C. Connection Pooling

```python
from dq.postgres import PostgresDatabase

db = PostgresDatabase()

# Connection pool automatically manages connections
# Default settings:
# - pool_size=10 (connections in pool)
# - max_overflow=20 (additional connections)
# - pool_recycle=3600 (recycle after 1 hour)
# - pool_pre_ping=True (test before use)

# Perfect for handling concurrent requests
# Multiple threads can safely use get_session()
```

### D. Migration from SQLite

```python
from dq.migrate import migrate_sqlite_to_postgres
from dq.postgres import get_database

db = get_database()

# Migrate existing data
data = migrate_sqlite_to_postgres('dq_history.db', db)
print(f"Migrated {len(data['validation_runs'])} records")
```

### E. Query Statistics

```python
from dq.postgres import get_database

db = get_database()

stats = db.get_validation_stats()
print(f"Total runs: {stats['total_runs']}")
print(f"Passed: {stats['passed']}")
print(f"Failed: {stats['failed']}")
print(f"Warnings: {stats['warned']}")
print(f"Pass rate: {stats['pass_rate']:.1f}%")
```

---

## 🐳 Docker Deployment

### Start Complete Stack

```bash
# Using PostgreSQL+Redis stack
docker-compose -f docker-compose.postgres.yml up -d

# Check status
docker-compose -f docker-compose.postgres.yml ps

# View logs
docker-compose -f docker-compose.postgres.yml logs -f postgres

# Access services
# - Streamlit: http://localhost:8501
# - API: http://localhost:8000
# - PgAdmin: http://localhost:5050 (admin@example.com / admin)
# - Redis: localhost:6379
```

### Stop Stack

```bash
docker-compose -f docker-compose.postgres.yml down

# Remove all data
docker-compose -f docker-compose.postgres.yml down -v
```

### Database Backups

```bash
# Backup database
docker-compose -f docker-compose.postgres.yml exec postgres pg_dump \
  -U postgres dq_validator > backup.sql

# Restore database
docker-compose -f docker-compose.postgres.yml exec postgres psql \
  -U postgres dq_validator < backup.sql
```

---

## ⚡ Performance Optimization

### 1. Connection Pooling

```python
# Automatically handles connection pool
# - Reuses connections instead of creating new ones
# - Reduces overhead: ~50ms saved per query
# - Supports up to 30 concurrent connections (10 + 20 overflow)
```

### 2. Query Optimization

```sql
-- Use EXPLAIN ANALYZE to find slow queries
EXPLAIN ANALYZE
SELECT * FROM validation_runs WHERE status = 'FAIL';

-- Check index usage
SELECT schemaname, tablename, indexname 
FROM pg_indexes 
WHERE tablename = 'validation_runs';
```

### 3. Connection Recycling

```python
# SQLAlchemy automatically recycles connections after 1 hour
# Prevents: stale connections, timeout issues, memory leaks

# Manual recycle if needed:
db.engine.dispose()
```

### 4. Caching Layer

Combine with Redis (from Phase 3):

```python
from dq.cache import get_cache
from dq.postgres import get_database

cache = get_cache()
db = get_database()

# Cache frequent queries
cache_key = "validation_stats"
stats = cache.get(cache_key)

if not stats:
    stats = db.get_validation_stats()
    cache.set(cache_key, stats, ttl=300)  # Cache 5 minutes

return stats
```

---

## 🔐 Security Best Practices

### 1. Connection Security

```bash
# .env file (never commit!)
DB_PASSWORD=strong_password_here

# Use environment variables
export DB_PASSWORD='your_secure_password'
```

### 2. Database Permissions

```sql
-- Create app user (not root)
CREATE USER app_user WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE dq_validator TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app_user;

-- Use app_user instead of postgres for the app
```

### 3. Encrypted Connections

```bash
# Use SSL for remote connections
DB_URL=postgresql+psycopg2://user:pass@host:5432/db?sslmode=require
```

### 4. Row-Level Security

```sql
-- Enable for sensitive data
ALTER TABLE validation_runs ENABLE ROW LEVEL SECURITY;

CREATE POLICY user_access ON validation_runs
  USING (user_id = current_user_id());
```

---

## 🐛 Troubleshooting

### "Cannot connect to PostgreSQL"

**Solution:** Check connection settings
```bash
# Test connection
psql -h localhost -U postgres -d dq_validator

# Check if PostgreSQL is running
# Windows: Services → PostgreSQL
# Linux: sudo systemctl status postgresql
# macOS: brew services list
```

### "psycopg2 not installed"

**Solution:**
```bash
pip install psycopg2-binary
# Or: pip install -r requirements.txt
```

### "Database does not exist"

**Solution:**
```bash
psql -U postgres -c "CREATE DATABASE dq_validator"
```

### "Connection pool exhausted"

**Solution:** Increase pool size
```python
# In postgres.py
pool_size=20,  # Increase from 10
max_overflow=30,  # Increase from 20
```

### "Slow queries"

**Solution:** Check indexes
```sql
-- Analyze query plan
EXPLAIN ANALYZE SELECT * FROM validation_runs WHERE status = 'FAIL';

-- Check missing indexes
SELECT schemaname, tablename, indexname 
FROM pg_indexes 
WHERE tablename = 'validation_runs';
```

---

## 📊 Monitoring

### Check Database Health

```python
from dq.postgres import get_database

db = get_database()

# Connection pool status
print(db.engine.pool.checkedout())  # Active connections
print(db.engine.pool.size())  # Pool size
```

### View Table Statistics

```bash
# Access PgAdmin
# http://localhost:5050
# Server: postgres / host
# Database: dq_validator
# View: Tools → Table Statistics
```

### Query Performance

```sql
-- Top 10 slowest queries (requires pg_stat_statements)
SELECT query, calls, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

---

## 🔄 Migration Checklist

- [ ] Install PostgreSQL
- [ ] Configure `.env` with database credentials
- [ ] Run `pip install -r requirements.txt`
- [ ] Create database with `CREATE DATABASE dq_validator`
- [ ] Export SQLite data: `python -c "from dq.migrate import export_sqlite_data; print(export_sqlite_data('dq_history.db'))"`
- [ ] Run migration: `python scripts/migrate_to_postgres.py`
- [ ] Verify data: `SELECT COUNT(*) FROM validation_runs`
- [ ] Test application
- [ ] Archive SQLite database as backup
- [ ] Deploy to Docker: `docker-compose -f docker-compose.postgres.yml up -d`

---

## 🎓 Key Benefits

| Aspect | SQLite | PostgreSQL |
|--------|--------|-----------|
| **Concurrency** | Single writer | Multiple writers |
| **Scaling** | Limited | Horizontal/vertical |
| **Connections** | Single file | Connection pooling |
| **Performance** | Good for <1GB | Excellent for >1GB |
| **Features** | Basic | Advanced (JSON, arrays, etc.) |
| **Clustering** | None | Multi-node replication |
| **Reliability** | Good | Enterprise-grade |

---

## 📞 Support

- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **SQLAlchemy**: https://docs.sqlalchemy.org/
- **Psycopg2**: https://www.psycopg.org/
- **Docker Compose**: https://docs.docker.com/compose/
- **PgAdmin**: https://www.pgadmin.org/
