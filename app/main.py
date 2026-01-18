"""
FloodGate - Distributed Rate Limiting API Gateway

Entry point for the FastAPI application.
Run with: uvicorn app.main:app --reload
"""

from fastapi import FastAPI

from app.ratelimit.token_bucket import TokenBucketLimiter
from app.gateway.middleware import RateLimitMiddleware

# Create FastAPI app
app = FastAPI(
    title="FloodGate",
    description="Distributed rate limiting API gateway",
    version="0.1.0",
)

# Initialize rate limiter
# capacity=10 tokens, refill_rate=2 tokens/second
# This means: 10 burst requests, then 2 requests/second sustained
rate_limiter = TokenBucketLimiter(capacity=10, refill_rate=2)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware, limiter=rate_limiter)


@app.get("/health")
async def health_check():
    """Health check endpoint (exempt from rate limiting)."""
    return {"status": "healthy"}


@app.get("/api/resource")
async def get_resource():
    """Example protected resource (rate limited)."""
    return {"message": "Hello, World!", "data": {"example": True}}


@app.get("/api/expensive")
async def expensive_operation():
    """Another rate-limited endpoint."""
    return {"message": "This was an expensive operation", "cost": "high"}
