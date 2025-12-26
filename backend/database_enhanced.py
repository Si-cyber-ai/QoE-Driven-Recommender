import json
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import redis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InMemoryCache:
    """Simple in-memory cache as Redis fallback"""
    def __init__(self):
        self._cache = {}
        self._expiry = {}
    
    def setex(self, key: str, ttl: int, value: str):
        self._cache[key] = value
        self._expiry[key] = datetime.now() + timedelta(seconds=ttl)
    
    def get(self, key: str) -> Optional[str]:
        if key not in self._cache:
            return None
        
        if datetime.now() > self._expiry.get(key, datetime.now()):
            del self._cache[key]
            if key in self._expiry:
                del self._expiry[key]
            return None
        
        return self._cache[key]
    
    def lpush(self, key: str, value: str):
        if key not in self._cache:
            self._cache[key] = []
        self._cache[key].insert(0, value)
    
    def ltrim(self, key: str, start: int, end: int):
        if key in self._cache:
            self._cache[key] = self._cache[key][start:end+1]
    
    def hset(self, key: str, field: str, value):
        if key not in self._cache:
            self._cache[key] = {}
        self._cache[key][field] = value
    
    def expire(self, key: str, ttl: int):
        if key in self._cache:
            self._expiry[key] = datetime.now() + timedelta(seconds=ttl)
    
    def ping(self):
        return True

class DatabaseService:
    def __init__(self, redis_config: Dict):
        self.redis_client = None
        self.fallback_cache = InMemoryCache()
        
        # Try to initialize Redis, fall back to in-memory
        try:
            self.redis_client = redis.Redis(**redis_config)
            self.redis_client.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.warning(f"Redis not available, using in-memory cache: {e}")
            self.redis_client = self.fallback_cache
    
    def cache_recommendations(self, user_id: str, recommendations: List[Dict], ttl: int = 3600):
        """Cache user recommendations in Redis/memory"""
        try:
            cache_key = f"user:{user_id}:recommendations"
            self.redis_client.setex(
                cache_key,
                ttl,
                json.dumps(recommendations)
            )
            logger.debug(f"Cached recommendations for {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error caching recommendations: {e}")
            return False
    
    def get_cached_recommendations(self, user_id: str) -> Optional[List[Dict]]:
        """Get cached recommendations from Redis/memory"""
        try:
            cache_key = f"user:{user_id}:recommendations"
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            return None
        except Exception as e:
            logger.error(f"Error getting cached recommendations: {e}")
            return None
    
    def update_user_profile(self, user_id: str, event: Dict):
        """Update user profile in Redis/memory based on event"""
        try:
            # Update recent events list
            recent_key = f"user:{user_id}:recent_events"
            self.redis_client.lpush(recent_key, json.dumps(event))
            self.redis_client.ltrim(recent_key, 0, 19)  # Keep last 20 events
            self.redis_client.expire(recent_key, 86400)  # 24 hour expiration
            
            # Update movie preferences for significant events
            if event.get('event_type') in ['like', 'complete']:
                pref_key = f"user:{user_id}:movie_preferences"
                self.redis_client.hset(
                    pref_key,
                    event['movie_id'],
                    event.get('rating', 3)
                )
                self.redis_client.expire(pref_key, 86400)
            
        except Exception as e:
            logger.error(f"Error updating user profile: {e}")
    
    def cache_qoe_metrics(self, user_id: str, metrics: Dict, ttl: int = 1800):
        """Cache QoE metrics for a user"""
        try:
            cache_key = f"qoe:{user_id}:current"
            self.redis_client.setex(
                cache_key,
                ttl,
                json.dumps(metrics)
            )
            logger.debug(f"Cached QoE metrics for {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error caching QoE metrics: {e}")
            return False
    
    def get_qoe_metrics(self, user_id: str) -> Optional[Dict]:
        """Get cached QoE metrics for a user"""
        try:
            cache_key = f"qoe:{user_id}:current"
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            return None
        except Exception as e:
            logger.error(f"Error getting QoE metrics: {e}")
            return None
    
    def close(self):
        """Close database connections"""
        if hasattr(self.redis_client, 'close') and callable(self.redis_client.close):
            self.redis_client.close()