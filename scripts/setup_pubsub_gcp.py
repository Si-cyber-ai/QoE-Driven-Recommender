"""
Google Cloud Pub/Sub Setup
Creates topics, subscriptions, and event processing pipeline
"""

import os
import sys
import subprocess
import logging
import json
from google.cloud import pubsub_v1
from google.api_core import exceptions

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PubSubGCPSetup:
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.publisher = pubsub_v1.PublisherClient()
        self.subscriber = pubsub_v1.SubscriberClient()
        
        # Topic and subscription names
        self.topics = {
            'user_events': 'user-events',
            'qoe_metrics': 'qoe-metrics',
            'recommendation_updates': 'recommendation-updates'
        }
        
        self.subscriptions = {
            'event_processor': 'event-processor-sub',
            'qoe_processor': 'qoe-processor-sub',
            'bigquery_sink': 'bigquery-sink-sub'
        }
        
    def enable_pubsub_api(self):
        """Enable Pub/Sub API"""
        logger.info("Enabling Cloud Pub/Sub API...")
        
        cmd = [
            'gcloud', 'services', 'enable',
            'pubsub.googleapis.com',
            f'--project={self.project_id}'
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info("✓ Pub/Sub API enabled")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to enable API: {e.stderr}")
            return False
    
    def create_topic(self, topic_name: str) -> bool:
        """Create a Pub/Sub topic"""
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        
        try:
            topic = self.publisher.create_topic(request={"name": topic_path})
            logger.info(f"✓ Created topic: {topic.name}")
            return True
        except exceptions.AlreadyExists:
            logger.info(f"✓ Topic already exists: {topic_path}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create topic {topic_name}: {e}")
            return False
    
    def create_subscription(self, subscription_name: str, topic_name: str, 
                           enable_exactly_once: bool = False) -> bool:
        """Create a Pub/Sub subscription"""
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        subscription_path = self.subscriber.subscription_path(self.project_id, subscription_name)
        
        try:
            request = {
                "name": subscription_path,
                "topic": topic_path,
                "ack_deadline_seconds": 60,
                "enable_exactly_once_delivery": enable_exactly_once,
                "message_retention_duration": {"seconds": 604800},  # 7 days
            }
            
            subscription = self.subscriber.create_subscription(request=request)
            logger.info(f"✓ Created subscription: {subscription.name}")
            return True
        except exceptions.AlreadyExists:
            logger.info(f"✓ Subscription already exists: {subscription_path}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to create subscription {subscription_name}: {e}")
            return False
    
    def create_bigquery_subscription(self, subscription_name: str, topic_name: str, 
                                     dataset_id: str, table_id: str) -> bool:
        """Create subscription with BigQuery sink"""
        logger.info(f"Creating BigQuery subscription: {subscription_name}")
        
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        subscription_path = self.subscriber.subscription_path(self.project_id, subscription_name)
        table_path = f"projects/{self.project_id}/datasets/{dataset_id}/tables/{table_id}"
        
        cmd = [
            'gcloud', 'pubsub', 'subscriptions', 'create',
            subscription_name,
            f'--topic={topic_name}',
            f'--bigquery-table={table_path}',
            f'--project={self.project_id}'
        ]
        
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info(f"✓ Created BigQuery subscription: {subscription_name}")
            return True
        except subprocess.CalledProcessError as e:
            if "already exists" in e.stderr.lower():
                logger.info(f"✓ BigQuery subscription already exists: {subscription_name}")
                return True
            logger.error(f"❌ Failed to create BigQuery subscription: {e.stderr}")
            return False
    
    def setup_topics(self):
        """Create all topics"""
        logger.info("\n📡 Setting up Pub/Sub Topics...")
        logger.info("=" * 50)
        
        success = True
        for topic_key, topic_name in self.topics.items():
            if not self.create_topic(topic_name):
                success = False
        
        return success
    
    def setup_subscriptions(self):
        """Create all subscriptions"""
        logger.info("\n📬 Setting up Subscriptions...")
        logger.info("=" * 50)
        
        success = True
        
        # Event processor subscription (for user events)
        if not self.create_subscription(
            self.subscriptions['event_processor'],
            self.topics['user_events'],
            enable_exactly_once=True
        ):
            success = False
        
        # QoE processor subscription
        if not self.create_subscription(
            self.subscriptions['qoe_processor'],
            self.topics['qoe_metrics']
        ):
            success = False
        
        # BigQuery sink subscription (streams events directly to BigQuery)
        if not self.create_bigquery_subscription(
            self.subscriptions['bigquery_sink'],
            self.topics['user_events'],
            'streaming_data',
            'user_events'
        ):
            logger.warning("⚠️  BigQuery subscription creation failed - make sure BigQuery dataset/table exists")
        
        return success
    
    def test_publish(self, topic_name: str):
        """Test publishing a message"""
        logger.info(f"\n🧪 Testing message publish to {topic_name}...")
        
        topic_path = self.publisher.topic_path(self.project_id, topic_name)
        
        test_message = {
            "user_id": "U1",
            "movie_id": "M101",
            "event_type": "view",
            "timestamp": "2024-01-01T12:00:00Z",
            "rating": 4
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
    
    def create_python_publisher_example(self):
        """Create example Python publisher code"""
        code = '''"""
Example: Publishing events to Pub/Sub
"""
from google.cloud import pubsub_v1
import json
import os

# Initialize publisher
project_id = os.getenv('GCP_PROJECT_ID')
publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(project_id, 'user-events')

# Publish an event
event_data = {
    "user_id": "U1",
    "movie_id": "M101",
    "event_type": "view",
    "rating": 4,
    "timestamp": "2024-01-01T12:00:00Z"
}

message_data = json.dumps(event_data).encode('utf-8')
future = publisher.publish(topic_path, message_data)
message_id = future.result()

print(f"Published message ID: {message_id}")
'''
        
        with open('examples/pubsub_publisher_example.py', 'w') as f:
            f.write(code)
        
        logger.info("\n✓ Created examples/pubsub_publisher_example.py")
    
    def create_python_subscriber_example(self):
        """Create example Python subscriber code"""
        code = '''"""
Example: Subscribing to Pub/Sub events
"""
from google.cloud import pubsub_v1
import json
import os

# Initialize subscriber
project_id = os.getenv('GCP_PROJECT_ID')
subscriber = pubsub_v1.SubscriberClient()
subscription_path = subscriber.subscription_path(project_id, 'event-processor-sub')

def callback(message):
    """Process received message"""
    try:
        event_data = json.loads(message.data.decode('utf-8'))
        print(f"Received event: {event_data}")
        
        # Process event (e.g., update cache, trigger recommendations)
        # ... your processing logic ...
        
        message.ack()  # Acknowledge message
    except Exception as e:
        print(f"Error processing message: {e}")
        message.nack()  # Negative acknowledge (requeue)

# Start listening
streaming_pull_future = subscriber.subscribe(subscription_path, callback=callback)
print(f"Listening for messages on {subscription_path}...")

try:
    streaming_pull_future.result()
except KeyboardInterrupt:
    streaming_pull_future.cancel()
    print("Stopped listening")
'''
        
        with open('examples/pubsub_subscriber_example.py', 'w') as f:
            f.write(code)
        
        logger.info("✓ Created examples/pubsub_subscriber_example.py")
    
    def display_summary(self):
        """Display setup summary"""
        logger.info("\n" + "=" * 50)
        logger.info("📋 Pub/Sub Configuration Summary")
        logger.info("=" * 50)
        
        logger.info("\n📡 Topics:")
        for key, name in self.topics.items():
            logger.info(f"  • {name} ({key})")
        
        logger.info("\n📬 Subscriptions:")
        for key, name in self.subscriptions.items():
            logger.info(f"  • {name} ({key})")
        
        logger.info("\n🔧 Environment Variables:")
        logger.info(f"  export PUBSUB_USER_EVENTS_TOPIC={self.topics['user_events']}")
        logger.info(f"  export PUBSUB_QOE_METRICS_TOPIC={self.topics['qoe_metrics']}")
        
        logger.info("\n💡 Usage in your application:")
        logger.info("  1. Publish events: See examples/pubsub_publisher_example.py")
        logger.info("  2. Subscribe to events: See examples/pubsub_subscriber_example.py")
        logger.info("  3. Events automatically stream to BigQuery via bigquery-sink-sub")
        
        logger.info("\n📊 View messages in GCP Console:")
        logger.info(f"  https://console.cloud.google.com/cloudpubsub/topic/list?project={self.project_id}")
    
    def setup_complete(self):
        """Run complete Pub/Sub setup"""
        logger.info("=" * 50)
        logger.info("Google Cloud Pub/Sub Setup")
        logger.info("=" * 50)
        
        # Enable API
        if not self.enable_pubsub_api():
            return False
        
        # Create topics
        if not self.setup_topics():
            logger.error("❌ Failed to create some topics")
            return False
        
        # Create subscriptions
        if not self.setup_subscriptions():
            logger.warning("⚠️  Some subscriptions failed to create")
        
        # Test publishing
        self.test_publish(self.topics['user_events'])
        
        # Create example files
        os.makedirs('examples', exist_ok=True)
        self.create_python_publisher_example()
        self.create_python_subscriber_example()
        
        # Display summary
        self.display_summary()
        
        logger.info("\n" + "=" * 50)
        logger.info("✅ Pub/Sub Setup Complete!")
        logger.info("=" * 50)
        
        return True

def main():
    # Get project ID
    project_id = os.getenv('GCP_PROJECT_ID')
    
    if not project_id:
        logger.error("❌ GCP_PROJECT_ID environment variable not set")
        logger.info("Set it using: export GCP_PROJECT_ID=your-project-id")
        sys.exit(1)
    
    logger.info(f"Project: {project_id}\n")
    
    # Run setup
    setup = PubSubGCPSetup(project_id)
    success = setup.setup_complete()
    
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
