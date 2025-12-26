"""
Simple Pub/Sub Setup - Just creates topics using Python API
"""

import os
import logging
import json
from google.cloud import pubsub_v1
from google.api_core import exceptions

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimplePubSubSetup:
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.publisher = pubsub_v1.PublisherClient()
        self.subscriber = pubsub_v1.SubscriberClient()
        
        # Topic names
        self.topics = [
            'user-events',
            'qoe-metrics', 
            'recommendation-updates'
        ]
        
        # Subscription names
        self.subscriptions = [
            ('event-processor-sub', 'user-events'),
            ('qoe-processor-sub', 'qoe-metrics'),
            ('recommendation-sub', 'recommendation-updates')
        ]
        
    def create_topic(self, topic_name: str) -> bool:
        """Create a Pub/Sub topic"""
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        
        try:
            topic = self.publisher.create_topic(request={"name": topic_path})
            logger.info(f"✓ Created topic: {topic.name}")
            return True
        except exceptions.AlreadyExists:
            logger.info(f"✓ Topic already exists: {topic_name}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create topic {topic_name}: {e}")
            return False
    
    def create_subscription(self, subscription_name: str, topic_name: str) -> bool:
        """Create a Pub/Sub subscription"""
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        subscription_path = self.subscriber.subscription_path(self.project_id, subscription_name)
        
        try:
            request = {
                "name": subscription_path,
                "topic": topic_path,
                "ack_deadline_seconds": 60,
                "message_retention_duration": {"seconds": 604800},  # 7 days
            }
            
            subscription = self.subscriber.create_subscription(request=request)
            logger.info(f"✓ Created subscription: {subscription.name}")
            return True
        except exceptions.AlreadyExists:
            logger.info(f"✓ Subscription already exists: {subscription_name}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create subscription {subscription_name}: {e}")
            return False
    
    def test_publish(self, topic_name: str):
        """Test publishing a message"""
        logger.info(f"\n🧪 Testing message publish to {topic_name}...")
        
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        
        test_message = {
            "user_id": "U1",
            "movie_id": "M001",
            "event_type": "view",
            "timestamp": "2024-01-01T12:00:00Z",
            "rating": 4.0
        }
        
        try:
            message_data = json.dumps(test_message).encode('utf-8')
            future = self.publisher.publish(topic_path, message_data)
            message_id = future.result()
            
            logger.info(f"✓ Published test message. Message ID: {message_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to publish test message: {e}")
            return False
    
    def setup_all(self):
        """Setup all topics and subscriptions"""
        logger.info("=" * 50)
        logger.info("Setting up Pub/Sub Topics and Subscriptions")
        logger.info("=" * 50)
        
        # Create topics
        logger.info("\n📡 Creating Topics...")
        for topic_name in self.topics:
            self.create_topic(topic_name)
        
        # Create subscriptions
        logger.info("\n📬 Creating Subscriptions...")
        for sub_name, topic_name in self.subscriptions:
            self.create_subscription(sub_name, topic_name)
        
        # Test publishing
        logger.info("\n🧪 Testing...")
        self.test_publish('user-events')
        
        # Display summary
        logger.info("\n📋 Summary:")
        logger.info("Topics created:")
        for topic in self.topics:
            logger.info(f"  • {topic}")
        
        logger.info("Subscriptions created:")
        for sub_name, topic_name in self.subscriptions:
            logger.info(f"  • {sub_name} → {topic_name}")
        
        logger.info("\n✅ Pub/Sub setup complete!")
        return True

def main():
    project_id = os.getenv('GCP_PROJECT_ID', 'event-driven-recommender')
    
    if not project_id:
        logger.error("❌ GCP_PROJECT_ID environment variable not set")
        return
    
    logger.info(f"Project: {project_id}")
    
    setup = SimplePubSubSetup(project_id)
    setup.setup_all()

if __name__ == "__main__":
    main()