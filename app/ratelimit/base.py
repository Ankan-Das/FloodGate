"""
Base Rate Limiter Interface

All rate limiting algorithms implement this interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""
    allowed: bool
    remaining: int
    reset_after: float  # seconds until limit resets
    limit: int


class RateLimiter(ABC):
    """Abstract base class for rate limiters."""
    
    @abstractmethod
    async def check(self, key: str) -> RateLimitResult:
        """
        Check if request should be allowed.
        
        Args:
            key: Unique identifier (e.g., tenant_id, api_key)
            
        Returns:
            RateLimitResult with allowed status and metadata
        """
        pass
    
    @abstractmethod
    async def reset(self, key: str) -> None:
        """Reset the rate limit for a key."""
        pass

