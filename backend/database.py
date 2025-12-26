import redis
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self, redis_config: Dict):
        self.redis_client = None
        # Initialize Redis
        try:
            self.redis_client = redis.Redis(**redis_config)
            self.redis_client.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
    
    def cache_recommendations(self, user_id: str, recommendations: List[Dict], ttl: int = 3600):
        """Cache user recommendations in Redis"""
        if not self.redis_client:
            return False
        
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
        """Get cached recommendations from Redis"""
        if not self.redis_client:
            return None
        
        try:
            cache_key = f"user:{user_id}:recommendations"
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            return None
        except Exception as e:
            logger.error(f"Error getting cached recommendations: {e}")
            return None
    
    # MongoDB methods removed
    
    def update_user_profile(self, user_id: str, event: Dict):
        """Update user profile in Redis based on event"""
        if not self.redis_client:
            return
        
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
            
            # Update genre preferences
            # This would require movie metadata lookup
            
        except Exception as e:
            logger.error(f"Error updating user profile: {e}")
    
    # MongoDB stats method removed
    
    def close(self):
        """Close database connections"""
        if self.redis_client:
            self.redis_client.close()
