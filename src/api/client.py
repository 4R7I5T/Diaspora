"""
LunarCrush API Client
=====================
Core HTTP client with authentication, rate limiting, caching, and retry logic.
"""

import httpx
import time
import asyncio
from typing import Any, Dict, Optional
from functools import wraps
from datetime import datetime, timedelta
import hashlib
import json


class RateLimiter:
    """Simple rate limiter for API requests."""
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests = []
    
    def wait_if_needed(self):
        """Block until we can make another request."""
        now = time.time()
        # Remove requests older than 1 minute
        self.requests = [r for r in self.requests if now - r < 60]
        
        if len(self.requests) >= self.requests_per_minute:
            # Wait until the oldest request expires
            sleep_time = 60 - (now - self.requests[0]) + 0.1
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        self.requests.append(time.time())


class Cache:
    """Simple in-memory cache with TTL."""
    
    def __init__(self):
        self._cache: Dict[str, tuple] = {}  # key -> (value, expiry_time)
    
    def _make_key(self, endpoint: str, params: Optional[Dict] = None) -> str:
        """Create a cache key from endpoint and params."""
        key_data = f"{endpoint}:{json.dumps(params or {}, sort_keys=True)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Any]:
        """Get cached value if not expired."""
        key = self._make_key(endpoint, params)
        if key in self._cache:
            value, expiry = self._cache[key]
            if time.time() < expiry:
                return value
            del self._cache[key]
        return None
    
    def set(self, endpoint: str, params: Optional[Dict], value: Any, ttl: int = 60):
        """Cache a value with TTL in seconds."""
        key = self._make_key(endpoint, params)
        self._cache[key] = (value, time.time() + ttl)
    
    def clear(self):
        """Clear all cached data."""
        self._cache.clear()


class LunarCrushClient:
    """
    LunarCrush API v4 Client
    
    Usage:
        client = LunarCrushClient(api_key="your_api_key")
        coins = client.get("/public/coins/list/v2", params={"limit": 100})
    """
    
    BASE_URL = "https://lunarcrush.com/api4"
    
    def __init__(
        self,
        api_key: str,
        base_url: Optional[str] = None,
        requests_per_minute: int = 60,
        retry_attempts: int = 3,
        retry_delay: float = 1.0,
        cache_enabled: bool = True,
    ):
        self.api_key = api_key
        self.base_url = base_url or self.BASE_URL
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay
        self.cache_enabled = cache_enabled
        
        self.rate_limiter = RateLimiter(requests_per_minute)
        self.cache = Cache()
        
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
            },
            timeout=30.0,
        )
        
        # Stats
        self.request_count = 0
        self.cache_hits = 0
        self.last_request_time = None
    
    def get(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
        cache_ttl: Optional[int] = 60,
    ) -> Dict[str, Any]:
        """
        Make a GET request to the API.
        
        Args:
            endpoint: API endpoint (e.g., "/public/coins/list/v2")
            params: Query parameters
            cache_ttl: Cache TTL in seconds (None to skip cache)
        
        Returns:
            API response as dictionary
        """
        # Check cache first
        if self.cache_enabled and cache_ttl:
            cached = self.cache.get(endpoint, params)
            if cached is not None:
                self.cache_hits += 1
                return cached
        
        # Rate limit
        self.rate_limiter.wait_if_needed()
        
        # Make request with retries
        last_error = None
        for attempt in range(self.retry_attempts):
            try:
                response = self._client.get(endpoint, params=params)
                response.raise_for_status()
                
                data = response.json()
                self.request_count += 1
                self.last_request_time = datetime.now()
                
                # Cache the result
                if self.cache_enabled and cache_ttl:
                    self.cache.set(endpoint, params, data, cache_ttl)
                
                return data
                
            except httpx.HTTPStatusError as e:
                last_error = e
                if e.response.status_code == 429:
                    # Rate limited, wait longer
                    time.sleep(self.retry_delay * (attempt + 2))
                elif e.response.status_code >= 500:
                    # Server error, retry
                    time.sleep(self.retry_delay * (attempt + 1))
                else:
                    # Client error, don't retry
                    raise
            except httpx.RequestError as e:
                last_error = e
                time.sleep(self.retry_delay * (attempt + 1))
        
        raise last_error or Exception("Request failed after all retries")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get client statistics."""
        return {
            "request_count": self.request_count,
            "cache_hits": self.cache_hits,
            "cache_hit_rate": (
                self.cache_hits / (self.request_count + self.cache_hits)
                if (self.request_count + self.cache_hits) > 0 else 0
            ),
            "last_request": self.last_request_time,
        }
    
    def clear_cache(self):
        """Clear the request cache."""
        self.cache.clear()
    
    def close(self):
        """Close the HTTP client."""
        self._client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
