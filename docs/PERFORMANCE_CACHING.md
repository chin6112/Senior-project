# Performance Optimization Guide

## Phase 3: Caching & Optimization

### 1. Redis Caching

#### Installation

```bash
# Install Redis Python client
pip install redis

# Or docker (easiest)
docker run -d -p 6379:6379 redis:7-alpine
```

#### Usage in Code

```python
from dq.cache import RedisCache, CacheKey

# Initialize cache
cache = RedisCache(host='localhost', port=6379)

# Check connection
if cache.is_connected():
    print("✅ Redis connected")
else:
    print("⚠️ Redis unavailable, using memory cache")
```

#### Caching Validation Results

```python
from dq.cache import CacheKey, cached

# Generate cache key
file_hash = CacheKey.file_hash(file_bytes)
config_hash = hashlib.md5(json.dumps(config).encode()).hexdigest()
cache_key = CacheKey.validation_result(file_hash, config_hash)

# Check cache
result = cache.get(cache_key)
if result:
    return result

# Not cached - process file
result = service.process_file(file_bytes, file_name)

# Cache for 1 hour
cache.set(cache_key, result, ttl=3600)
return result
```

#### Caching Anomaly Detection

```python
# Generate anomaly cache key
anom_key = CacheKey.anomaly_result(file_hash, contamination=0.1)

# Check cache
anomalies = cache.get(anom_key)
if anomalies is None:
    # Detect anomalies
    anomalies = detector.detect(df)
    cache.set(anom_key, anomalies, ttl=7200)  # 2 hours
```

#### Caching History Queries

```python
# Cache rule trends
trend_key = CacheKey.rule_trend('missing_values', limit=30)
trend = cache.get(trend_key)

if trend is None:
    trend = store.rule_trend(conn, 'missing_values', 30)
    cache.set(trend_key, trend, ttl=3600)

# Cache validation history
hist_key = CacheKey.history('sales_data.csv', limit=50)
history = cache.get(hist_key)

if history is None:
    history = store.history(conn, 50)
    cache.set(hist_key, history, ttl=1800)  # 30 minutes
```

#### Using Decorator

```python
from dq.cache import cached, CacheKey

@cached(ttl=3600)
def process_validation(file_bytes, config):
    """Auto-cached function"""
    return service.process_file(file_bytes, config)

# Use with cache service
result = process_validation(
    file_bytes,
    config,
    cache_service=cache
)
```

#### Cache Statistics

```python
stats = cache.get_stats()
print(f"Cached items: {stats['db_size']}")
print(f"Memory usage: {stats['memory_usage']}")
print(f"Commands processed: {stats['total_commands']}")
```

#### Cache Invalidation

```python
# Invalidate specific file results
cache.invalidate_pattern(f"validation:{file_hash}:*")

# Clear anomaly cache for file
cache.invalidate_pattern(f"anomaly:{file_hash}:*")

# Clear all caches
cache.clear()
```

---

### 2. Docker Compose with Redis

Use `docker-compose.prod.yml`:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

**Services:**
- Streamlit (port 8501)
- API (port 8000)
- Redis (port 6379)
- SQLite Browser (port 8080)

**Environment Variables:**
```
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=dq_redis_password
```

---

### 3. Performance Optimization Tips

#### Streamlit Optimization

```python
import streamlit as st

# 1. Use @st.cache_data for expensive operations
@st.cache_data
def load_config():
    return yaml.safe_load(open('config/rules.yaml'))

# 2. Use @st.cache_resource for initialization
@st.cache_resource
def init_service():
    return ValidationService('config/rules.yaml')

# 3. Use session state to avoid recomputation
if 'validation_results' not in st.session_state:
    st.session_state.validation_results = None

# 4. Limit dataframe display
st.dataframe(df.head(100))  # Not entire dataframe
```

#### API Optimization

```python
from dq.cache import get_cache

# Initialize cache
cache = get_cache(use_redis=True)

@app.post("/validate")
async def validate_file(file: UploadFile):
    file_bytes = await file.read()
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    
    # Check cache first
    cache_key = f"validation:{file_hash}"
    cached_result = cache.get(cache_key)
    if cached_result:
        return cached_result
    
    # Process
    result = service.process_file(file_bytes, file.filename)
    
    # Cache result (1 hour)
    cache.set(cache_key, result, ttl=3600)
    
    return result
```

#### Database Query Optimization

```python
# Cache frequently queried data
def get_history(limit=50):
    cache_key = f"history:{limit}"
    history = cache.get(cache_key)
    
    if history is None:
        # Query database
        history = store.history(conn, limit)
        # Cache for 30 minutes
        cache.set(cache_key, history, ttl=1800)
    
    return history
```

#### Batch Processing Optimization

```python
# Process files in parallel with caching
from concurrent.futures import ThreadPoolExecutor

def process_with_cache(file_path):
    with open(file_path, 'rb') as f:
        file_bytes = f.read()
    
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    cache_key = f"batch:{file_hash}"
    
    # Try cache first
    result = cache.get(cache_key)
    if result:
        return result
    
    # Process and cache
    result = service.process_file(file_bytes, Path(file_path).name)
    cache.set(cache_key, result, ttl=7200)
    return result

# Process in parallel
with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_with_cache, file_paths))
```

---

### 4. Benchmarking

#### Without Cache
```python
import time

start = time.time()
for _ in range(10):
    result = service.process_file(file_bytes, file_name)
elapsed = time.time() - start

print(f"Without cache: {elapsed:.2f}s for 10 runs")
# Typical: 15-30 seconds
```

#### With Cache
```python
cache = RedisCache()

start = time.time()
for _ in range(10):
    # First run: not cached
    result = service.process_file(file_bytes, file_name)
    cache_key = f"test:{file_hash}"
    cache.set(cache_key, result)

for _ in range(10):
    # Subsequent runs: cached
    result = cache.get(cache_key)

elapsed = time.time() - start
print(f"With cache: {elapsed:.2f}s for 20 runs")
# Typical: 0.1-0.5 seconds
```

**Expected Improvements:**
- **First request**: Same speed (must process)
- **Cached requests**: 50-100x faster ✨
- **Average throughput**: 10-50x improvement

---

### 5. Memory Cache Fallback

If Redis is unavailable:

```python
from dq.cache import MemoryCache

# Automatic fallback to memory
cache = MemoryCache(default_ttl=3600)

# Same API as Redis
cache.set('key', value)
result = cache.get('key')
```

**Limitations:**
- Data lost on restart
- Limited by available RAM
- Single process (not shared)

**When to use:**
- Development mode
- When Redis unavailable
- For single-instance deployments

---

### 6. Cache Configuration

Create `config/cache.yaml`:

```yaml
cache:
  # Use Redis or in-memory
  backend: redis  # or 'memory'
  
  redis:
    host: localhost
    port: 6379
    db: 0
    password: null
    timeout: 5
    
  ttl:
    validation_results: 3600      # 1 hour
    anomaly_detection: 7200        # 2 hours
    history: 1800                  # 30 minutes
    rule_trends: 3600              # 1 hour
    batch_results: 86400           # 24 hours
  
  size_limits:
    max_key_size: 1000
    max_value_size: 10485760  # 10 MB
  
  cleanup:
    enabled: true
    interval_hours: 24
    max_age_days: 7
```

Load in code:

```python
import yaml
from dq.cache import RedisCache, MemoryCache

with open('config/cache.yaml') as f:
    config = yaml.safe_load(f)

if config['cache']['backend'] == 'redis':
    cache = RedisCache(
        host=config['cache']['redis']['host'],
        port=config['cache']['redis']['port'],
        default_ttl=config['cache']['ttl']['validation_results']
    )
else:
    cache = MemoryCache(default_ttl=config['cache']['ttl']['validation_results'])
```

---

### 7. Monitoring Cache

```python
# Check cache health
if cache.is_connected():
    stats = cache.get_stats()
    print(f"Cache size: {stats['db_size']} keys")
    print(f"Memory: {stats['memory_usage']}")
    
    # In Streamlit
    st.sidebar.metric("Cached Items", stats['db_size'])
    st.sidebar.metric("Memory Usage", stats['memory_usage'])
```

---

### 8. Best Practices

✅ **DO:**
- Cache expensive operations (ML models, DB queries)
- Use appropriate TTL for data freshness
- Invalidate cache when data changes
- Monitor cache hit/miss ratio
- Use memory cache for development

❌ **DON'T:**
- Cache user-specific data forever
- Forget to invalidate cache on updates
- Cache sensitive data in plain text
- Rely solely on Redis (use fallback)
- Cache very small operations

---

### 9. Troubleshooting

**Redis connection fails:**
```bash
# Check if Redis is running
redis-cli ping
# Should output: PONG

# Check connection details
netstat -an | grep 6379
```

**Cache not working:**
```python
# Check if cache is connected
print(cache.is_connected())

# Manual cache test
cache.set('test', 'value', ttl=10)
print(cache.get('test'))  # Should print 'value'
```

**High memory usage:**
```python
# Clear old cache
deleted = cache.invalidate_pattern("validation:*")

# Or clear everything
cache.clear()
```

**Cache hit ratio low:**
```python
# Check TTL settings
# - Increase TTL for stable data
# - Adjust cache key granularity
# - Monitor actual cache usage
```

---

## Performance Comparison

| Operation | Without Cache | With Cache | Speedup |
|-----------|---------------|-----------|---------|
| Process 1 file | ~1.5s | ~1.5s | 1x (not cached yet) |
| Re-process same file | ~1.5s | ~0.01s | **150x** |
| Process 100 files | ~150s | ~1.5s + N×0.01s | **50-100x** |
| Query history | ~0.5s | ~0.001s | **500x** |
| Anomaly detection | ~2s | ~0.02s | **100x** |

---

## Next Steps

After implementing caching:
1. ✅ Monitor cache hit rate
2. ✅ Adjust TTL based on data freshness needs
3. ✅ Implement cache metrics dashboard
4. ⏳ Implement **Async Processing** (Phase 3.2)

---

## Resources

- [Redis Documentation](https://redis.io/docs/)
- [Redis Python Client](https://github.com/redis/redis-py)
- [Streamlit Caching](https://docs.streamlit.io/library/advanced-features/caching)
- [Performance Optimization](https://en.wikipedia.org/wiki/Cache_(computing))
