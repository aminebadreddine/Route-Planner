"""
Redis cache manager for SmartRoute Planner
Handles caching of optimized routes and performance metrics
"""

import json
import hashlib
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import redis
from dotenv import load_dotenv
import os

load_dotenv()

logger = logging.getLogger(__name__)

class CacheManager:
    """Manages Redis caching for routes and metrics"""
    
    def __init__(self):
        """Initialize Redis connection"""
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        self.cache_ttl = 3600  # 1 hour TTL for route cache
        
    def generate_route_key(self, stops: List[Dict[str, float]]) -> str:
        """
        Generate a cache key for a route based on stops coordinates
        """
        # Sort stops by lat,lon to ensure consistent cache keys for same route
        sorted_stops = sorted(stops, key=lambda x: (x['lat'], x['lon']))
        route_data = json.dumps(sorted_stops, sort_keys=True)
        return f"route:{hashlib.md5(route_data.encode()).hexdigest()}"
    
    def get_route(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached route data
        """
        try:
            cached_data = self.redis_client.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
            return None
        except Exception as e:
            logger.error(f"Failed to get route from cache: {e}")
            return None
    
    def cache_route(self, cache_key: str, route_data: Dict[str, Any]) -> bool:
        """
        Cache route data with TTL
        """
        try:
            self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps(route_data, default=str)
            )
            return True
        except Exception as e:
            logger.error(f"Failed to cache route: {e}")
            return False
    
    def record_metric(self, start_time: datetime, cache_hit: bool, osrm_success: bool, latency_ms: float = None) -> bool:
        """
        Record performance metrics in Redis for monitoring
        """
        try:
            if latency_ms is None:
                latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            metric_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'latency_ms': latency_ms,
                'cache_hit': cache_hit,
                'osrm_success': osrm_success
            }
            
            # Store in Redis with 24 hour TTL
            metric_key = f"metric:{datetime.utcnow().timestamp()}"
            self.redis_client.setex(metric_key, 86400, json.dumps(metric_data))
            
            # Also maintain a sliding window of recent metrics
            self.redis_client.lpush('recent_metrics', json.dumps(metric_data))
            self.redis_client.ltrim('recent_metrics', 0, 999)  # Keep last 1000 metrics
            self.redis_client.expire('recent_metrics', 86400)
            
            return True
        except Exception as e:
            logger.error(f"Failed to record metric: {e}")
            return False
    
    def get_recent_metrics(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recent performance metrics
        """
        try:
            metrics_data = self.redis_client.lrange('recent_metrics', 0, limit - 1)
            return [json.loads(metric) for metric in metrics_data]
        except Exception as e:
            logger.error(f"Failed to get recent metrics: {e}")
            return []
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics
        """
        try:
            info = self.redis_client.info()
            return {
                'used_memory': info.get('used_memory_human'),
                'connected_clients': info.get('connected_clients'),
                'total_commands_processed': info.get('total_commands_processed'),
                'keyspace_hits': info.get('keyspace_hits'),
                'keyspace_misses': info.get('keyspace_misses')
            }
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {}
    
    def clear_cache(self) -> bool:
        """
        Clear all cached routes (keep metrics)
        """
        try:
            # Get all route keys
            route_keys = self.redis_client.keys('route:*')
            if route_keys:
                self.redis_client.delete(*route_keys)
            return True
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
            return False
    
    def cleanup_expired_cache(self) -> int:
        """
        Manually cleanup expired cache entries
        Returns number of keys cleaned up
        """
        try:
            # Redis automatically handles TTL, but we can clean up manually if needed
            route_keys = self.redis_client.keys('route:*')
            cleaned = 0
            for key in route_keys:
                if not self.redis_client.exists(key):
                    cleaned += 1
            return cleaned
        except Exception as e:
            logger.error(f"Failed to cleanup expired cache: {e}")
            return 0
