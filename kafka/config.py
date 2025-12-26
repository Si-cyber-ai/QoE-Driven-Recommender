import os
from typing import Dict, Any

# Kafka Configuration
KAFKA_CONFIG = {
    'bootstrap_servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092'),
    'client_id': 'streaming-platform',
    'auto_offset_reset': 'earliest',
    'enable_auto_commit': True,
    'group_id': 'streaming-consumers',
    'value_serializer': lambda x: json.dumps(x).encode('utf-8'),
    'value_deserializer': lambda m: json.loads(m.decode('utf-8'))
}

# Topics
TOPICS = {
    'user_events': 'user-events',
    'recommendations_updates': 'recommendations-updates'
}

# Redis Configuration
REDIS_CONFIG = {
    'host': os.getenv('REDIS_HOST', 'localhost'),
    'port': int(os.getenv('REDIS_PORT', 6379)),
    'db': 0,
    'decode_responses': True
}

# MongoDB Configuration
MONGODB_CONFIG = {
    'host': os.getenv('MONGODB_HOST', 'localhost'),
    'port': int(os.getenv('MONGODB_PORT', 27017)),
    'database': 'streaming_platform',
    'collection': 'user_events'
}

# BigQuery Configuration
BIGQUERY_CONFIG = {
    'project_id': os.getenv('GCP_PROJECT_ID', 'streaming-platform-demo'),
    'dataset_id': 'streaming_data',
    'table_id': 'user_events',
    'model_id': 'recommender_model'
}

# Vertex AI Configuration
VERTEX_AI_CONFIG = {
    'project_id': os.getenv('GCP_PROJECT_ID', 'streaming-platform-demo'),
    'location': os.getenv('GCP_REGION', 'us-central1'),
    'endpoint_id': os.getenv('VERTEX_ENDPOINT_ID', '')
}

import json
