"""
Rate Limiting Middleware

Intercepts all requests and applies rate limiting based on API key.
"""

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.ratelimit.base import RateLimiter


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that applies rate limiting to all requests.
    
    Extracts API key from X-API-Key header (or uses 'anonymous').
    Adds rate limit headers to response.
    Returns 429 when rate limit exceeded.
    """
    
    # Paths that bypass rate limiting
    EXEMPT_PATHS = {"/health", "/docs", "/openapi.json", "/redoc"}
    
    def __init__(self, app, limiter: RateLimiter):
        super().__init__(app)
        self.limiter = limiter
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for exempt paths
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)
        
        # Extract API key from header (default to 'anonymous')
        api_key = request.headers.get("X-API-Key", "anonymous")
        
        # Check rate limit
        result = await self.limiter.check(api_key)
        
        if not result.allowed:
            # Return 429 Too Many Requests
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "retry_after": round(result.reset_after, 2)
                },
                headers={
                    "X-RateLimit-Limit": str(result.limit),
                    "X-RateLimit-Remaining": str(result.remaining),
                    "X-RateLimit-Reset": str(round(result.reset_after, 2)),
                    "Retry-After": str(int(result.reset_after) + 1)
                }
            )
        
        # Process the request
        response = await call_next(request)
        
        # Add rate limit headers to successful responses
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        
        return response

