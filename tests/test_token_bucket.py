"""
Tests for Token Bucket Rate Limiter
"""

import pytest
import asyncio
import time
from app.ratelimit.token_bucket import TokenBucketLimiter, Bucket


class TestBucket:
    """Tests for the Bucket dataclass."""
    
    def test_bucket_initialization(self):
        """Bucket should initialize with full tokens."""
        bucket = Bucket(capacity=100, refill_rate=10)
        assert bucket.tokens == 100
        assert bucket.capacity == 100
        assert bucket.refill_rate == 10
        assert bucket.last_refill is not None
    
    def test_bucket_custom_tokens(self):
        """Bucket should accept custom initial tokens."""
        bucket = Bucket(capacity=100, refill_rate=10, tokens=50)
        assert bucket.tokens == 50


class TestTokenBucketLimiter:
    """Tests for the TokenBucketLimiter."""
    
    @pytest.fixture
    def limiter(self):
        """Create a fresh limiter for each test."""
        return TokenBucketLimiter(capacity=10, refill_rate=5)
    
    @pytest.mark.asyncio
    async def test_initial_requests_allowed(self, limiter):
        """First requests up to capacity should be allowed."""
        for i in range(10):
            result = await limiter.check("test-key")
            assert result.allowed is True, f"Request {i+1} should be allowed"
            assert result.remaining == 10 - i - 1
    
    @pytest.mark.asyncio
    async def test_exceeds_capacity_denied(self, limiter):
        """Requests beyond capacity should be denied."""
        # Exhaust all tokens
        for _ in range(10):
            await limiter.check("test-key")
        
        # Next request should be denied
        result = await limiter.check("test-key")
        assert result.allowed is False
        assert result.remaining == 0
        assert result.reset_after > 0
    
    @pytest.mark.asyncio
    async def test_different_keys_separate_buckets(self, limiter):
        """Different keys should have separate buckets."""
        # Exhaust tokens for key1
        for _ in range(10):
            await limiter.check("key1")
        
        # key2 should still have full capacity
        result = await limiter.check("key2")
        assert result.allowed is True
        assert result.remaining == 9
    
    @pytest.mark.asyncio
    async def test_tokens_refill_over_time(self, limiter):
        """Tokens should refill based on elapsed time."""
        # Exhaust all tokens
        for _ in range(10):
            await limiter.check("test-key")
        
        # Wait for refill (0.5 sec = 2.5 tokens at 5/sec)
        await asyncio.sleep(0.5)
        
        # Should have ~2 tokens now
        result = await limiter.check("test-key")
        assert result.allowed is True
    
    @pytest.mark.asyncio
    async def test_limit_metadata(self, limiter):
        """Result should contain correct limit metadata."""
        result = await limiter.check("test-key")
        assert result.limit == 10  # capacity
        assert result.remaining == 9
        assert result.reset_after == 0.0  # no wait needed
    
    @pytest.mark.asyncio
    async def test_reset_refills_bucket(self, limiter):
        """Reset should refill bucket to capacity."""
        # Exhaust all tokens
        for _ in range(10):
            await limiter.check("test-key")
        
        # Verify exhausted
        result = await limiter.check("test-key")
        assert result.allowed is False
        
        # Reset
        await limiter.reset("test-key")
        
        # Should be full again
        result = await limiter.check("test-key")
        assert result.allowed is True
        assert result.remaining == 9
    
    @pytest.mark.asyncio
    async def test_retry_after_calculation(self, limiter):
        """Retry-after should indicate when tokens available."""
        # Exhaust all tokens
        for _ in range(10):
            await limiter.check("test-key")
        
        result = await limiter.check("test-key")
        assert result.allowed is False
        # At 5 tokens/sec, need 0.2 sec for 1 token
        assert 0 < result.reset_after <= 0.3
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, limiter):
        """Limiter should handle concurrent requests safely."""
        # Make 20 concurrent requests
        tasks = [limiter.check("concurrent-key") for _ in range(20)]
        results = await asyncio.gather(*tasks)
        
        # Exactly 10 should be allowed (capacity)
        allowed_count = sum(1 for r in results if r.allowed)
        denied_count = sum(1 for r in results if not r.allowed)
        
        assert allowed_count == 10
        assert denied_count == 10
    
    def test_get_stats_nonexistent_key(self, limiter):
        """Stats for nonexistent key should indicate not exists."""
        stats = limiter.get_stats("nonexistent")
        assert stats["exists"] is False
    
    @pytest.mark.asyncio
    async def test_get_stats_existing_key(self, limiter):
        """Stats for existing key should return bucket info."""
        await limiter.check("test-key")
        stats = limiter.get_stats("test-key")
        
        assert stats["exists"] is True
        assert stats["capacity"] == 10
        assert stats["refill_rate"] == 5
        assert stats["tokens"] == 9  # one consumed

