import json
import csv
import time
import random
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError
from config import KAFKA_CONFIG, TOPICS
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EventProducer:
    def __init__(self):
        self.producer = KafkaProducer(
            bootstrap_servers=KAFKA_CONFIG['bootstrap_servers'],
            value_serializer=lambda x: json.dumps(x).encode('utf-8'),
            key_serializer=lambda x: x.encode('utf-8') if x else None
        )
        self.topic = TOPICS['user_events']
        
    def load_dataset(self, file_path='data/synthetic_dataset.csv'):
        """Load synthetic dataset from CSV"""
        events = []
        try:
            with open(file_path, 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    events.append({
                        'user_id': row['user_id'],
                        'movie_id': row['movie_id'],
                        'event_type': row['event_type'],
                        'rating': int(row['rating']),
                        'timestamp': row['timestamp']
                    })
            logger.info(f"Loaded {len(events)} events from {file_path}")
            return events
        except Exception as e:
            logger.error(f"Error loading dataset: {e}")
            return []
    
    def simulate_real_time_events(self, events, speed_multiplier=10):
        """Simulate real-time event streaming"""
        logger.info(f"Starting real-time simulation with {len(events)} events")
        
        for i, event in enumerate(events):
            try:
                # Add current timestamp for real-time simulation
                event['processed_at'] = datetime.now().isoformat()
                
                # Send event to Kafka
                future = self.producer.send(
                    self.topic,
                    key=event['user_id'],
                    value=event
                )
                
                # Log every 100th event
                if i % 100 == 0:
                    logger.info(f"Sent event {i+1}/{len(events)}: {event['user_id']} -> {event['movie_id']} ({event['event_type']})")
                
                # Simulate realistic timing (speed up by multiplier)
                time.sleep(random.uniform(0.1, 0.5) / speed_multiplier)
                
            except KafkaError as e:
                logger.error(f"Failed to send event {i}: {e}")
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
        
        # Ensure all messages are sent
        self.producer.flush()
        logger.info("Finished sending all events")
    
    def simulate_concurrent_users(self, num_users=5, events_per_user=20):
        """Simulate concurrent user activity"""
        logger.info(f"Simulating {num_users} concurrent users")
        
        users = [f"U{i+1}" for i in range(num_users)]
        movies = [f"M{i+101}" for i in range(50)]
        event_types = ["play", "like", "complete", "pause", "skip"]
        
        for round_num in range(events_per_user):
            for user in users:
                event = {
                    'user_id': user,
                    'movie_id': random.choice(movies),
                    'event_type': random.choice(event_types),
                    'rating': random.randint(1, 5),
                    'timestamp': datetime.now().isoformat(),
                    'processed_at': datetime.now().isoformat()
                }
                
                try:
                    self.producer.send(self.topic, key=user, value=event)
                    logger.info(f"Round {round_num+1}: {user} -> {event['movie_id']} ({event['event_type']})")
                except Exception as e:
                    logger.error(f"Error sending event: {e}")
            
            # Wait between rounds
            time.sleep(random.uniform(1, 3))
        
        self.producer.flush()
        logger.info("Finished concurrent user simulation")
    
    def close(self):
        """Close producer connection"""
        self.producer.close()

def main():
    producer = EventProducer()
    
    try:
        # Load and stream historical data
        events = producer.load_dataset()
        if events:
            logger.info("Starting historical data streaming...")
            producer.simulate_real_time_events(events[:500])  # Stream first 500 events
        
        # Simulate live concurrent users
        logger.info("Starting concurrent user simulation...")
        producer.simulate_concurrent_users(num_users=5, events_per_user=10)
        
    except KeyboardInterrupt:
        logger.info("Stopping producer...")
    finally:
        producer.close()

if __name__ == "__main__":
    main()
