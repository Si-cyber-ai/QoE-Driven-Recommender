from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from datetime import datetime
from typing import List, Optional
import logging
import os

# Import local modules with graceful fallback
try:
    from database import DatabaseService
    from ml_service import MLRecommendationService
    ML_SERVICE_AVAILABLE = True
except Exception as e:
    logger.warning(f"ML services not available (will use fallback): {e}")
    ML_SERVICE_AVAILABLE = False

# Optional imports (graceful degradation)
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - using in-memory cache")

try:
    from kafka import KafkaProducer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logger.warning("Kafka not available - events will be logged only")

try:
    from google.cloud import bigquery
    BIGQUERY_AVAILABLE = True
except ImportError:
    BIGQUERY_AVAILABLE = False
    logger.warning("BigQuery not available - using mock data")

# Import configurations with fallback
try:
    import sys
    sys.path.append('../kafka')
    from config import REDIS_CONFIG, BIGQUERY_CONFIG, KAFKA_CONFIG, TOPICS
except:
    # Fallback configuration
    REDIS_CONFIG = {'host': 'localhost', 'port': 6379}
    BIGQUERY_CONFIG = {}
    KAFKA_CONFIG = {}
    TOPICS = {}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Streaming Platform API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class EventRequest(BaseModel):
    user_id: str
    movie_id: str
    event_type: str
    rating: Optional[int] = None

class QoEMetricsRequest(BaseModel):
    user_id: str
    device_type: str  # mobile, tablet, desktop, tv
    bandwidth_mbps: float
    session_length_min: float = 0
    buffering_rate: float = 0.0
    network_stability: float = 1.0

class Recommendation(BaseModel):
    movie_id: str
    title: str
    score: float

class Event(BaseModel):
    movie_id: str
    event_type: str
    timestamp: str
    rating: Optional[int] = None

# Global services
db_service = None
ml_service = None
kafka_producer = None

@app.on_event("startup")
async def startup_event():
    global db_service, ml_service, kafka_producer
    
    logger.info("🚀 Starting backend services...")
    
    # Initialize database service (optional)
    if REDIS_AVAILABLE and ML_SERVICE_AVAILABLE:
        try:
            db_service = DatabaseService(REDIS_CONFIG)
            logger.info("✅ Database service initialized")
        except Exception as e:
            logger.warning(f"⚠️ Database service not available (using fallback): {e}")
            db_service = None
    else:
        logger.warning("⚠️ Database service disabled (Redis not available)")
        db_service = None
    
    # Initialize ML service (optional)
    if ML_SERVICE_AVAILABLE and BIGQUERY_AVAILABLE:
        try:
            project_id = os.getenv('GCP_PROJECT_ID', 'event-driven-recommender')
            ml_service = MLRecommendationService(project_id)
            logger.info("✅ ML service initialized")
        except Exception as e:
            logger.warning(f"⚠️ ML service not available (using fallback): {e}")
            ml_service = None
    else:
        logger.warning("⚠️ ML service disabled (will use fallback recommendations)")
        ml_service = None
    
    # Initialize Kafka Producer (optional)
    if KAFKA_AVAILABLE:
        try:
            kafka_producer = KafkaProducer(
                bootstrap_servers=KAFKA_CONFIG.get('bootstrap_servers', ['localhost:9092']),
                value_serializer=lambda x: json.dumps(x).encode('utf-8')
            )
            logger.info("✅ Connected to Kafka")
        except Exception as e:
            logger.warning(f"⚠️ Kafka not available (events will be logged): {e}")
            kafka_producer = None
    else:
        logger.warning("⚠️ Kafka disabled (using event logging)")
        kafka_producer = None
    
    logger.info("🎉 Backend ready! Services running in fallback mode if needed")

@app.get("/")
async def root():
    return {"message": "Streaming Platform API", "status": "running"}

@app.get("/health")
async def health_check():
    """Health check endpoint showing service status"""
    return {
        "status": "healthy",
        "services": {
            "database": "available" if db_service else "fallback",
            "ml_service": "available" if ml_service else "fallback", 
            "kafka": "available" if kafka_producer else "disabled",
            "bigquery": "available" if BIGQUERY_AVAILABLE else "disabled",
            "redis": "available" if REDIS_AVAILABLE else "disabled"
        },
        "message": "Backend is running with graceful fallbacks"
    }

@app.get("/recommendations")
async def get_recommendations(
    user_id: str, 
    limit: int = 10,
    device_type: Optional[str] = None,
    bandwidth_mbps: Optional[float] = None,
    session_length_min: Optional[float] = None
):
    """
    Get personalized recommendations for a user with optional QoE optimization
    
    Parameters:
    - user_id: User identifier
    - limit: Number of recommendations (default: 10)
    - device_type: mobile/tablet/desktop/tv (optional)
    - bandwidth_mbps: Network bandwidth in Mbps (optional)
    - session_length_min: Current session length in minutes (optional)
    """
    
    # Check if QoE parameters provided
    use_qoe = device_type is not None and bandwidth_mbps is not None
    
    if ml_service and db_service:
        try:
            if use_qoe:
                # Import QoEMetrics from ml_service
                from ml_service import QoEMetrics
                
                # Create QoE metrics object
                qoe_metrics = QoEMetrics(
                    device_type=device_type,
                    bandwidth_mbps=bandwidth_mbps,
                    session_length_min=session_length_min or 0,
                    buffering_rate=0.0,  # Not provided in GET, use default
                    network_stability=1.0
                )
                
                # Get QoE-optimized recommendations
                result = ml_service.get_qoe_optimized_recommendations(
                    user_id,
                    db_service.redis_client,
                    qoe_metrics,
                    limit
                )
                
                # Cache recommendations
                db_service.cache_recommendations(user_id, result['recommendations'])
                
                return {
                    "user_id": user_id,
                    "recommendations": result['recommendations'],
                    "qoe_optimization": result['qoe_optimization']
                }
            else:
                # Standard recommendations without QoE
                recommendations = ml_service.get_personalized_recommendations(
                    user_id, 
                    db_service.redis_client, 
                    limit
                )
                
                # Cache recommendations
                db_service.cache_recommendations(user_id, recommendations)
                
                return {
                    "user_id": user_id, 
                    "recommendations": recommendations,
                    "qoe_optimization": {"enabled": False}
                }
            
        except Exception as e:
            logger.error(f"ML service error: {e}")
    
    # Fallback to cached recommendations
    if db_service:
        cached = db_service.get_cached_recommendations(user_id)
        if cached:
            return {
                "user_id": user_id, 
                "recommendations": cached[:limit],
                "qoe_optimization": {"enabled": False, "source": "cache"}
            }
    
    # Final fallback
    fallback_recommendations = [
        {"movie_id": "M101", "title": "Action Hero", "score": 4.5},
        {"movie_id": "M102", "title": "Romance Story", "score": 4.3},
        {"movie_id": "M103", "title": "Sci-Fi Adventure", "score": 4.1},
        {"movie_id": "M104", "title": "Comedy Night", "score": 4.0},
        {"movie_id": "M105", "title": "Horror House", "score": 3.9}
    ]
    
    return {
        "user_id": user_id, 
        "recommendations": fallback_recommendations[:limit],
        "qoe_optimization": {"enabled": False, "source": "fallback"}
    }

@app.post("/qoe-metrics")
async def update_qoe_metrics(metrics: QoEMetricsRequest):
    """
    Update QoE (Quality of Experience) metrics for a user
    Stores current streaming quality metrics in Redis
    """
    
    if not ml_service or not db_service:
        raise HTTPException(status_code=503, detail="Service unavailable")
    
    try:
        from ml_service import QoEMetrics
        
        qoe_metrics = QoEMetrics(
            device_type=metrics.device_type,
            bandwidth_mbps=metrics.bandwidth_mbps,
            session_length_min=metrics.session_length_min,
            buffering_rate=metrics.buffering_rate,
            network_stability=metrics.network_stability
        )
        
        # Cache QoE metrics
        ml_service.cache_qoe_metrics(
            db_service.redis_client,
            metrics.user_id,
            qoe_metrics
        )
        
        # Calculate optimal quality
        optimal_quality = qoe_metrics.get_optimal_quality()
        
        return {
            "status": "success",
            "user_id": metrics.user_id,
            "optimal_quality": optimal_quality.value,
            "should_prioritize_short_content": qoe_metrics.should_prioritize_short_content()
        }
        
    except Exception as e:
        logger.error(f"Error updating QoE metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update QoE metrics: {str(e)}")

@app.get("/qoe-metrics/{user_id}")
async def get_qoe_metrics(user_id: str):
    """Get cached QoE metrics for a user"""
    
    if not ml_service or not db_service:
        raise HTTPException(status_code=503, detail="Service unavailable")
    
    try:
        qoe_metrics = ml_service.get_qoe_metrics(db_service.redis_client, user_id)
        
        if not qoe_metrics:
            return {
                "user_id": user_id,
                "metrics": None,
                "message": "No QoE metrics found"
            }
        
        return {
            "user_id": user_id,
            "metrics": {
                "device_type": qoe_metrics.device_type,
                "bandwidth_mbps": qoe_metrics.bandwidth_mbps,
                "session_length_min": qoe_metrics.session_length_min,
                "buffering_rate": qoe_metrics.buffering_rate,
                "network_stability": qoe_metrics.network_stability,
                "optimal_quality": qoe_metrics.get_optimal_quality().value,
                "should_prioritize_short_content": qoe_metrics.should_prioritize_short_content()
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting QoE metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get QoE metrics: {str(e)}")

@app.get("/history")
async def get_user_history(user_id: str, limit: int = 10):
    """Get user's recent event history"""
    # MongoDB history removed; always return empty
    return {"user_id": user_id, "events": []}

@app.post("/events")
async def create_event(event: EventRequest):
    """Receive user events and publish to Kafka"""
    
    # Create event payload
    event_data = {
        "user_id": event.user_id,
        "movie_id": event.movie_id,
        "event_type": event.event_type,
        "rating": event.rating or 3,
        "timestamp": datetime.now().isoformat(),
        "processed_at": datetime.now().isoformat()
    }
    
    # Publish to Kafka
    if kafka_producer:
        try:
            kafka_producer.send(
                TOPICS['user_events'],
                key=event.user_id.encode('utf-8'),
                value=event_data
            )
            kafka_producer.flush()
            logger.info(f"Published event: {event.user_id} -> {event.movie_id} ({event.event_type})")
            
        except Exception as e:
            logger.error(f"Kafka publish error: {e}")
            raise HTTPException(status_code=500, detail="Failed to publish event")
    
    return {"status": "success", "event": event_data}

@app.get("/users")
async def get_users():
    """Get list of available users"""
    users = [f"U{i+1}" for i in range(50)]
    return {"users": users}

@app.get("/movies")
async def get_movies():
    """Get list of available movies"""
    movies = []
    movie_titles = [
        "Action Hero", "Romance Story", "Sci-Fi Adventure", "Comedy Night", "Horror House",
        "Drama Life", "Thriller Chase", "Fantasy World", "Documentary Truth", "Animation Fun",
        "Mystery Case", "War Story", "Western Ride", "Musical Dance", "Crime Scene",
        "Adventure Quest", "Family Time", "Sports Victory", "Historical Epic", "Superhero Rise",
        "Space Odyssey", "Love Triangle", "Dark Knight", "Ocean Deep", "Mountain High",
        "City Lights", "Country Roads", "Time Travel", "Alien Contact", "Robot Future",
        "Magic Kingdom", "Pirate Treasure", "Ninja Shadow", "Samurai Honor", "Viking Saga",
        "Dragon Fire", "Wizard School", "Vampire Night", "Zombie Apocalypse", "Ghost Story",
        "Detective Work", "Spy Mission", "Heist Plan", "Racing Speed", "Flying High",
        "Deep Sea", "Jungle Wild", "Desert Storm", "Arctic Cold", "Volcano Heat"
    ]
    
    for i in range(50):
        movies.append({
            "movie_id": f"M{i+101}",
            "title": movie_titles[i],
            "genre": ["Action", "Romance", "Sci-Fi", "Comedy", "Horror", "Drama", "Thriller", "Fantasy"][i % 8]
        })
    
    return {"movies": movies}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    services = {
        "database_service": db_service is not None,
        "ml_service": ml_service is not None,
        "kafka": kafka_producer is not None,
        "redis": db_service.redis_client is not None if db_service else False
    }
    return {"status": "healthy", "services": services}

@app.get("/stats/{user_id}")
async def get_user_stats(user_id: str):
    """Get user statistics"""
    # MongoDB stats removed; always return empty
    return {"user_id": user_id, "stats": {}}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
