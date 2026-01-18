"""
FastAPI Application Entry Point

This is the main entry point for the rate limiting gateway.
Run with: uvicorn app.main:app --reload
"""

from fastapi import FastAPI

# Create FastAPI app
app = FastAPI(
    title="Rate Limiter Gateway",
    description="Multi-tenant rate limiting API gateway",
    version="0.1.0",
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/api/resource")
async def get_resource():
    """Example protected resource."""
    return {"message": "Hello, World!", "data": {"example": True}}


# TODO Week 1: Add rate limiting middleware
# TODO Week 2: Add Redis integration
# TODO Week 3: Add tenant management
# TODO Week 4: Add circuit breaker

