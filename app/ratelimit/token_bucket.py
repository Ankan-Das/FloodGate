"""
Token Bucket Rate Limiter

Algorithm:
- Bucket starts with 'capacity' tokens
- Each request consumes 1 token
- Tokens refill at 'refill_rate' per second
- If no tokens available, request is denied
- Allows bursts up to bucket capacity
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict

from app.ratelimit.base import RateLimiter, RateLimitResult


@dataclass
class Bucket:
    """A single token bucket for one key."""
    capacity: float
    refill_rate: float  # tokens per second
    tokens: float = field(default=None)
    last_refill: float = field(default=None)
    
    def __post_init__(self):
        if self.tokens is None:
            self.tokens = self.capacity
        if self.last_refill is None:
            self.last_refill = time.monotonic()


class TokenBucketLimiter(RateLimiter):
    """
    Token bucket rate limiter with per-key buckets.
    
    Thread-safe for async usage with per-key locks.
    
    Example:
        limiter = TokenBucketLimiter(capacity=100, refill_rate=10)
        result = await limiter.check("user-123")
        if result.allowed:
            # Process request
        else:
            # Return 429 Too Many Requests
    """
    
    def __init__(self, capacity: float = 100, refill_rate: float = 10):
        """
        Initialize the token bucket limiter.
        
        Args:
            capacity: Maximum tokens (burst size)
            refill_rate: Tokens added per second
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self._buckets: Dict[str, Bucket] = {}
        self._locks: Dict[str, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()
    
    async def _get_lock(self, key: str) -> asyncio.Lock:
        """Get or create a lock for a specific key."""
        if key not in self._locks:
            async with self._global_lock:
                if key not in self._locks:
                    self._locks[key] = asyncio.Lock()
        return self._locks[key]
    
    async def _get_bucket(self, key: str) -> Bucket:
        """Get or create a bucket for a specific key."""
        if key not in self._buckets:
            self._buckets[key] = Bucket(
                capacity=self.capacity,
                refill_rate=self.refill_rate
            )
        return self._buckets[key]
    
    def _refill(self, bucket: Bucket) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - bucket.last_refill
        
        # Add tokens based on time elapsed
        tokens_to_add = elapsed * bucket.refill_rate
        bucket.tokens = min(bucket.capacity, bucket.tokens + tokens_to_add)
        bucket.last_refill = now
    
    async def check(self, key: str, tokens: int = 1) -> RateLimitResult:
        """
        Check if request should be allowed.
        
        Args:
            key: Unique identifier (e.g., API key, user ID)
            tokens: Number of tokens to consume (default: 1)
            
        Returns:
            RateLimitResult with allowed status and metadata
        """
        lock = await self._get_lock(key)
        
        async with lock:
            bucket = await self._get_bucket(key)
            
            # Refill tokens based on elapsed time
            self._refill(bucket)
            
            if bucket.tokens >= tokens:
                # Consume tokens
                bucket.tokens -= tokens
                
                return RateLimitResult(
                    allowed=True,
                    remaining=int(bucket.tokens),
                    reset_after=0.0,
                    limit=int(self.capacity)
                )
            else:
                # Calculate time until enough tokens available
                tokens_needed = tokens - bucket.tokens
                reset_after = tokens_needed / self.refill_rate
                
                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    reset_after=reset_after,
                    limit=int(self.capacity)
                )
    
    async def reset(self, key: str) -> None:
        """Reset the bucket for a key (refill to capacity)."""
        lock = await self._get_lock(key)
        
        async with lock:
            if key in self._buckets:
                self._buckets[key].tokens = self.capacity
                self._buckets[key].last_refill = time.monotonic()
    
    def get_stats(self, key: str) -> dict:
        """Get current stats for a key (for debugging)."""
        if key not in self._buckets:
            return {"exists": False}
        
        bucket = self._buckets[key]
        return {
            "exists": True,
            "tokens": bucket.tokens,
            "capacity": bucket.capacity,
            "refill_rate": bucket.refill_rate
        }
