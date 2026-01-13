"""Caching utilities."""
import hashlib
import json
from typing import Any, Optional
from functools import wraps
import time

from config import settings

# Simple in-memory cache (use Redis in production)
_cache: dict[str, tuple[Any, float]] = {}


def _generate_key(*args, **kwargs) -> str:
    """Generate cache key from arguments."""
    key_data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
    return hashlib.md5(key_data.encode()).hexdigest()


def cache_result(ttl: Optional[int] = None):
    """Decorator to cache function results."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not settings.enable_caching:
                return await func(*args, **kwargs)
            
            cache_key = f"{func.__name__}:{_generate_key(*args, **kwargs)}"
            ttl_seconds = ttl or settings.cache_ttl
            
            # Check cache
            if cache_key in _cache:
                result, expiry = _cache[cache_key]
                if time.time() < expiry:
                    return result
                else:
                    del _cache[cache_key]
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            _cache[cache_key] = (result, time.time() + ttl_seconds)
            
            return result
        
        return wrapper
    return decorator


def clear_cache(pattern: Optional[str] = None):
    """Clear cache entries."""
    global _cache
    if pattern:
        keys_to_delete = [k for k in _cache.keys() if pattern in k]
        for key in keys_to_delete:
            del _cache[key]
    else:
        _cache.clear()






