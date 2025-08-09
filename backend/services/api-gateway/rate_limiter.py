"""
Rate limiter for API Gateway requests.
"""

import time
import logging
from typing import Dict, Optional
from collections import defaultdict, deque

# Import shared modules
import sys
sys.path.append('/app/shared')
from config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class RateLimiter:
    """Token bucket rate limiter with sliding window."""
    
    def __init__(self):
        self.requests_per_window = settings.rate_limit_requests
        self.window_size = settings.rate_limit_window
        self.client_requests: Dict[str, deque] = defaultdict(deque)
        
    async def allow_request(self, client_id: str) -> bool:
        """Check if request is allowed for client."""
        current_time = time.time()
        
        # Get client's request history
        requests = self.client_requests[client_id]
        
        # Remove requests outside the current window
        while requests and requests[0] <= current_time - self.window_size:
            requests.popleft()
            
        # Check if client has exceeded rate limit
        if len(requests) >= self.requests_per_window:
            logger.warning(f"Rate limit exceeded for client {client_id}")
            return False
            
        # Add current request
        requests.append(current_time)
        return True
        
    def get_client_stats(self, client_id: str) -> Dict[str, int]:
        """Get request statistics for a client."""
        current_time = time.time()
        requests = self.client_requests[client_id]
        
        # Count requests in current window
        recent_requests = sum(1 for req_time in requests 
                            if req_time > current_time - self.window_size)
        
        return {
            'requests_in_window': recent_requests,
            'requests_remaining': max(0, self.requests_per_window - recent_requests),
            'window_reset_time': int(current_time + self.window_size)
        }
        
    def clear_client_history(self, client_id: str):
        """Clear request history for a client."""
        if client_id in self.client_requests:
            del self.client_requests[client_id]
            
    def get_global_stats(self) -> Dict[str, int]:
        """Get global rate limiting statistics."""
        current_time = time.time()
        total_clients = len(self.client_requests)
        active_clients = 0
        total_requests = 0
        
        for client_id, requests in self.client_requests.items():
            recent_requests = sum(1 for req_time in requests 
                                if req_time > current_time - self.window_size)
            if recent_requests > 0:
                active_clients += 1
                total_requests += recent_requests
                
        return {
            'total_clients': total_clients,
            'active_clients': active_clients,
            'total_requests_in_window': total_requests,
            'requests_per_window': self.requests_per_window,
            'window_size': self.window_size
        }
