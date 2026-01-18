"""
Tests for Rate Limiting Middleware
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.ratelimit.token_bucket import TokenBucketLimiter
from app.gateway.middleware import RateLimitMiddleware


@pytest.fixture
def app_with_limiter():
    """Create a FastAPI app with rate limiting middleware."""
    app = FastAPI()
    limiter = TokenBucketLimiter(capacity=5, refill_rate=2)
    app.add_middleware(RateLimitMiddleware, limiter=limiter)
    
    @app.get("/health")
    async def health():
        return {"status": "healthy"}
    
    @app.get("/api/resource")
    async def resource():
        return {"data": "success"}
    
    @app.get("/docs")
    async def docs():
        return {"docs": "page"}
    
    return app


@pytest.fixture
def client(app_with_limiter):
    """Create a test client."""
    return TestClient(app_with_limiter)


class TestRateLimitMiddleware:
    """Tests for the rate limiting middleware."""
    
    def test_health_endpoint_exempt(self, client):
        """Health endpoint should not be rate limited."""
        # Make more requests than capacity
        for _ in range(10):
            response = client.get("/health")
            assert response.status_code == 200
    
    def test_docs_endpoint_exempt(self, client):
        """Docs endpoint should not be rate limited."""
        for _ in range(10):
            response = client.get("/docs")
            assert response.status_code == 200
    
    def test_api_endpoint_rate_limited(self, client):
        """API endpoints should be rate limited."""
        # First 5 requests should succeed (capacity=5)
        for i in range(5):
            response = client.get(
                "/api/resource",
                headers={"X-API-Key": "test-key"}
            )
            assert response.status_code == 200, f"Request {i+1} should succeed"
        
        # 6th request should be rate limited
        response = client.get(
            "/api/resource",
            headers={"X-API-Key": "test-key"}
        )
        assert response.status_code == 429
    
    def test_rate_limit_headers_on_success(self, client):
        """Successful responses should include rate limit headers."""
        response = client.get(
            "/api/resource",
            headers={"X-API-Key": "header-test"}
        )
        
        assert response.status_code == 200
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert response.headers["X-RateLimit-Limit"] == "5"
        assert response.headers["X-RateLimit-Remaining"] == "4"
    
    def test_rate_limit_429_response(self, client):
        """429 response should include proper headers and body."""
        # Exhaust rate limit
        for _ in range(5):
            client.get("/api/resource", headers={"X-API-Key": "exhaust-key"})
        
        # Check 429 response
        response = client.get(
            "/api/resource",
            headers={"X-API-Key": "exhaust-key"}
        )
        
        assert response.status_code == 429
        assert "X-RateLimit-Limit" in response.headers
        assert "Retry-After" in response.headers
        
        body = response.json()
        assert "error" in body
        assert "retry_after" in body
        assert body["error"] == "Rate limit exceeded"
    
    def test_different_api_keys_separate_limits(self, client):
        """Different API keys should have separate rate limits."""
        # Exhaust limit for key1
        for _ in range(5):
            client.get("/api/resource", headers={"X-API-Key": "key1"})
        
        # key1 should be limited
        response = client.get("/api/resource", headers={"X-API-Key": "key1"})
        assert response.status_code == 429
        
        # key2 should still work
        response = client.get("/api/resource", headers={"X-API-Key": "key2"})
        assert response.status_code == 200
    
    def test_anonymous_requests_share_bucket(self, client):
        """Requests without API key should share 'anonymous' bucket."""
        # Make requests without API key
        for _ in range(5):
            response = client.get("/api/resource")
            assert response.status_code == 200
        
        # Next anonymous request should be limited
        response = client.get("/api/resource")
        assert response.status_code == 429
    
    def test_remaining_decrements(self, client):
        """X-RateLimit-Remaining should decrement with each request."""
        for i in range(5):
            response = client.get(
                "/api/resource",
                headers={"X-API-Key": "decrement-test"}
            )
            expected_remaining = 5 - i - 1
            assert response.headers["X-RateLimit-Remaining"] == str(expected_remaining)

