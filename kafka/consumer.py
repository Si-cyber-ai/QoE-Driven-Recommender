import json
import redis
import pymongo
from kafka import KafkaConsumer
from kafka.errors import KafkaError
from google.cloud import bigquery
from config import KAFKA_CONFIG, TOPICS, REDIS_CONFIG, MONGODB_CONFIG, BIGQUERY_CONFIG
import logging
from datetime import datetime
from typing import Dict, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EventConsumer:
    def __init__(self):
        # Initialize Kafka consumer
        self.consumer = KafkaConsumer(
            TOPICS['user_events'],
            bootstrap_servers=KAFKA_CONFIG['bootstrap_servers'],
            group_id=KAFKA_CONFIG['group_id'],
            auto_offset_reset=KAFKA_CONFIG['auto_offset_reset'],
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        
        # Initialize Redis client
        try:
            self.redis_client = redis.Redis(**REDIS_CONFIG)
            self.redis_client.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
        
        # Initialize MongoDB client
        try:
            self.mongo_client = pymongo.MongoClient(
                f"mongodb://{MONGODB_CONFIG['host']}:{MONGODB_CONFIG['port']}"
            )
            self.mongo_db = self.mongo_client[MONGODB_CONFIG['database']]
            self.mongo_collection = self.mongo_db[MONGODB_CONFIG['collection']]
            logger.info("Connected to MongoDB")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.mongo_client = None
        
        # Initialize BigQuery client
        try:
            self.bq_client = bigquery.Client(project=BIGQUERY_CONFIG['project_id'])
            logger.info("Connected to BigQuery")
        except Exception as e:
            logger.error(f"Failed to connect to BigQuery: {e}")
            self.bq_client = None
    
    def update_user_profile_redis(self, user_id: str, event: Dict):
        """Update user profile in Redis cache"""
        if not self.redis_client:
            return
        
        try:
            # Update user's recent events
            recent_key = f"user:{user_id}:recent_events"
            self.redis_client.lpush(recent_key, json.dumps(event))
            self.redis_client.ltrim(recent_key, 0, 9)  # Keep last 10 events
            
            # Update user's preferences based on event type
            if event['event_type'] in ['like', 'complete']:
                pref_key = f"user:{user_id}:preferences"
                self.redis_client.hincrby(pref_key, event['movie_id'], event['rating'])
            
            # Set expiration (24 hours)
            self.redis_client.expire(recent_key, 86400)
            
            logger.debug(f"Updated Redis profile for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error updating Redis for user {user_id}: {e}")
    
    def store_event_mongodb(self, event: Dict):
        """Store event in MongoDB for historical analysis"""
        if not self.mongo_client:
            return
        
        try:
            # Add processing timestamp
            event['processed_at'] = datetime.now().isoformat()
            
            # Insert event
            result = self.mongo_collection.insert_one(event)
            logger.debug(f"Stored event in MongoDB: {result.inserted_id}")
            
        except Exception as e:
            logger.error(f"Error storing event in MongoDB: {e}")
    
    def get_recommendations_bigquery(self, user_id: str, num_recommendations: int = 5) -> List[Dict]:
        """Get recommendations from BigQuery ML model"""
        if not self.bq_client:
            return []
        
        try:
            query = f"""
            SELECT 
                predicted_movie_id as movie_id,
                predicted_rating as score
            FROM ML.RECOMMEND(
                MODEL `{BIGQUERY_CONFIG['project_id']}.{BIGQUERY_CONFIG['dataset_id']}.{BIGQUERY_CONFIG['model_id']}`,
                (SELECT '{user_id}' as user_id),
                STRUCT({num_recommendations} as num_recommendations)
            )
            ORDER BY predicted_rating DESC
            """
            
            query_job = self.bq_client.query(query)
            results = query_job.result()
            
            recommendations = []
            for row in results:
                recommendations.append({
                    'movie_id': row.movie_id,
                    'score': float(row.score)
                })
            
            logger.debug(f"Generated {len(recommendations)} recommendations for user {user_id}")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting BigQuery recommendations for user {user_id}: {e}")
            return []
    
    def update_recommendations_cache(self, user_id: str, recommendations: List[Dict]):
        """Update user recommendations in Redis cache"""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"user:{user_id}:recommendations"
            self.redis_client.set(
                cache_key, 
                json.dumps(recommendations),
                ex=3600  # 1 hour expiration
            )
            logger.debug(f"Cached recommendations for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error caching recommendations for user {user_id}: {e}")
    
    def process_event(self, event: Dict):
        """Process a single event"""
        user_id = event.get('user_id')
        
        if not user_id:
            logger.warning("Event missing user_id")
            return
        
        logger.info(f"Processing event: {user_id} -> {event.get('movie_id')} ({event.get('event_type')})")
        
        # 1. Update user profile in Redis
        self.update_user_profile_redis(user_id, event)
        
        # 2. Store event in MongoDB
        self.store_event_mongodb(event)
        
        # 3. Generate updated recommendations (only for significant events)
        if event.get('event_type') in ['like', 'complete']:
            recommendations = self.get_recommendations_bigquery(user_id)
            if recommendations:
                self.update_recommendations_cache(user_id, recommendations)
                logger.info(f"Updated recommendations for user {user_id}")
    
    def start_consuming(self):
        """Start consuming events from Kafka"""
        logger.info(f"Starting consumer for topic: {TOPICS['user_events']}")
        
        try:
            for message in self.consumer:
                try:
                    event = message.value
                    self.process_event(event)
                    
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
                    
        except KeyboardInterrupt:
            logger.info("Stopping consumer...")
        except Exception as e:
            logger.error(f"Consumer error: {e}")
        finally:
            self.close()
    
    def close(self):
        """Close all connections"""
        if hasattr(self, 'consumer'):
            self.consumer.close()
        if self.redis_client:
            self.redis_client.close()
        if self.mongo_client:
            self.mongo_client.close()
        logger.info("Closed all connections")

def main():
    consumer = EventConsumer()
    consumer.start_consuming()

if __name__ == "__main__":
    main()
