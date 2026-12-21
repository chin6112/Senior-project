"""
Caching module using Redis for improved performance
"""

import json
import hashlib
import logging
from typing import Optional, Any, Callable, Dict
from datetime import datetime, timedelta
from functools import wraps

logger = logging.getLogger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not installed. Install with: pip install redis")


class CacheKey:
    """Helper class for generating cache keys"""

    @staticmethod
    def file_hash(file_bytes: bytes) -> str:
        """Generate hash for file content"""
        return hashlib.sha256(file_bytes).hexdigest()

    @staticmethod
    def validation_result(file_hash: str, config_hash: str) -> str:
        """Cache key for validation results"""
        return f"validation:{file_hash}:{config_hash}"

    @staticmethod
    def anomaly_result(file_hash: str, contamination: float) -> str:
        """Cache key for anomaly detection"""
        return f"anomaly:{file_hash}:{contamination}"

    @staticmethod
    def rule_trend(rule_name: str, limit: int) -> str:
        """Cache key for rule trends"""
        return f"trend:{rule_name}:{limit}"

    @staticmethod
    def history(file_name: str, limit: int) -> str:
        """Cache key for history"""
        return f"history:{file_name}:{limit}"


class RedisCache:
    """Redis-based caching service"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        default_ttl: int = 3600  # 1 hour
    ):
        """Initialize Redis cache
        
        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            password: Redis password (optional)
            default_ttl: Default time-to-live in seconds
        """
        self.default_ttl = default_ttl
        self.connected = False

        if not REDIS_AVAILABLE:
            logger.warning("Redis not available. Caching disabled.")
            return

        try:
            self.client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5
            )
            # Test connection
            self.client.ping()
            self.connected = True
            logger.info(f"Connected to Redis at {host}:{port}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.connected = False

    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        return self.connected

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None
        """
        if not self.connected:
            return None

        try:
            value = self.client.get(key)
            if value is None:
                return None

            # Try to deserialize JSON
            try:
                return json.loads(value)
            except:
                return value
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {e}")
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (default: self.default_ttl)
            
        Returns:
            True if successful
        """
        if not self.connected:
            return False

        try:
            ttl = ttl or self.default_ttl

            # Serialize value
            if isinstance(value, (dict, list)):
                value = json.dumps(value, default=str)
            else:
                value = str(value)

            self.client.setex(key, ttl, value)
            return True
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False

    def delete(self, key: str) -> bool:
        """Delete cache key
        
        Args:
            key: Cache key
            
        Returns:
            True if deleted
        """
        if not self.connected:
            return False

        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists
        
        Args:
            key: Cache key
            
        Returns:
            True if key exists
        """
        if not self.connected:
            return False

        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.error(f"Error checking cache key {key}: {e}")
            return False

    def clear(self) -> int:
        """Clear all cache
        
        Returns:
            Number of keys deleted
        """
        if not self.connected:
            return 0

        try:
            count = self.client.dbsize()
            self.client.flushdb()
            logger.info(f"Cleared {count} cache keys")
            return count
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics
        
        Returns:
            Statistics dictionary
        """
        if not self.connected:
            return {}

        try:
            info = self.client.info('stats')
            return {
                'connected_clients': info.get('connected_clients', 0),
                'total_commands': info.get('total_commands_processed', 0),
                'total_connections': info.get('total_connections_received', 0),
                'db_size': self.client.dbsize(),
                'memory_usage': info.get('used_memory_human', 'N/A')
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}

    def set_many(self, mapping: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set multiple cache keys at once
        
        Args:
            mapping: Dictionary of key-value pairs
            ttl: Time-to-live in seconds
            
        Returns:
            True if successful
        """
        if not self.connected:
            return False

        try:
            ttl = ttl or self.default_ttl
            pipeline = self.client.pipeline()

            for key, value in mapping.items():
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, default=str)
                else:
                    value = str(value)

                pipeline.setex(key, ttl, value)

            pipeline.execute()
            return True
        except Exception as e:
            logger.error(f"Error setting multiple cache keys: {e}")
            return False

    def get_many(self, keys: list) -> Dict[str, Any]:
        """Get multiple cache keys at once
        
        Args:
            keys: List of cache keys
            
        Returns:
            Dictionary of key-value pairs
        """
        if not self.connected:
            return {}

        try:
            values = self.client.mget(keys)
            result = {}

            for key, value in zip(keys, values):
                if value is None:
                    continue

                try:
                    result[key] = json.loads(value)
                except:
                    result[key] = value

            return result
        except Exception as e:
            logger.error(f"Error getting multiple cache keys: {e}")
            return {}

    def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache keys matching pattern
        
        Args:
            pattern: Redis key pattern (e.g., "validation:*")
            
        Returns:
            Number of keys deleted
        """
        if not self.connected:
            return 0

        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error invalidating pattern {pattern}: {e}")
            return 0


class MemoryCache:
    """In-memory cache fallback (when Redis not available)"""

    def __init__(self, default_ttl: int = 3600):
        """Initialize memory cache
        
        Args:
            default_ttl: Default time-to-live in seconds
        """
        self.default_ttl = default_ttl
        self.cache: Dict[str, tuple] = {}  # {key: (value, expiry_time)}

    def is_connected(self) -> bool:
        """Always connected for memory cache"""
        return True

    def _cleanup_expired(self):
        """Remove expired entries"""
        now = datetime.now().timestamp()
        expired_keys = [
            key for key, (_, expiry) in self.cache.items()
            if expiry and expiry < now
        ]
        for key in expired_keys:
            del self.cache[key]

    def get(self, key: str) -> Optional[Any]:
        """Get value from memory cache"""
        self._cleanup_expired()

        if key not in self.cache:
            return None

        value, expiry = self.cache[key]
        if expiry and datetime.now().timestamp() > expiry:
            del self.cache[key]
            return None

        return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in memory cache"""
        ttl = ttl or self.default_ttl
        expiry = datetime.now().timestamp() + ttl if ttl else None
        self.cache[key] = (value, expiry)
        return True

    def delete(self, key: str) -> bool:
        """Delete from memory cache"""
        if key in self.cache:
            del self.cache[key]
            return True
        return False

    def exists(self, key: str) -> bool:
        """Check if key exists"""
        return self.get(key) is not None

    def clear(self) -> int:
        """Clear all cache"""
        count = len(self.cache)
        self.cache.clear()
        return count

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        self._cleanup_expired()
        return {
            'cached_items': len(self.cache),
            'memory_usage': 'N/A (in-memory)'
        }

    def set_many(self, mapping: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set multiple keys"""
        for key, value in mapping.items():
            self.set(key, value, ttl)
        return True

    def get_many(self, keys: list) -> Dict[str, Any]:
        """Get multiple keys"""
        return {key: self.get(key) for key in keys if self.get(key) is not None}

    def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate keys matching pattern"""
        import fnmatch
        matching_keys = [
            key for key in self.cache.keys()
            if fnmatch.fnmatch(key, pattern)
        ]
        count = len(matching_keys)
        for key in matching_keys:
            self.delete(key)
        return count


def cached(ttl: int = 3600, key_generator: Optional[Callable] = None):
    """Decorator for caching function results
    
    Args:
        ttl: Time-to-live in seconds
        key_generator: Function to generate cache key (default: use function name + args)
        
    Returns:
        Decorated function
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, cache_service=None, **kwargs):
            if cache_service is None:
                # No cache service provided, just call function
                return func(*args, **kwargs)

            # Generate cache key
            if key_generator:
                cache_key = key_generator(*args, **kwargs)
            else:
                # Default: use function name + args hash
                args_str = json.dumps({
                    'args': [str(a) for a in args],
                    'kwargs': kwargs
                }, sort_keys=True, default=str)
                args_hash = hashlib.md5(args_str.encode()).hexdigest()
                cache_key = f"{func.__name__}:{args_hash}"

            # Try to get from cache
            cached_result = cache_service.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Cache hit for {cache_key}")
                return cached_result

            # Cache miss - call function
            result = func(*args, **kwargs)

            # Cache result
            cache_service.set(cache_key, result, ttl)
            logger.debug(f"Cached result for {cache_key}")

            return result

        return wrapper
    return decorator


# Factory function to get appropriate cache
def get_cache(use_redis: bool = True) -> Optional[Any]:
    """Get cache instance
    
    Args:
        use_redis: Try to use Redis (fallback to memory if unavailable)
        
    Returns:
        Cache instance or None
    """
    if use_redis and REDIS_AVAILABLE:
        try:
            redis_cache = RedisCache()
            if redis_cache.is_connected():
                return redis_cache
        except:
            pass

    logger.info("Using in-memory cache")
    return MemoryCache()
