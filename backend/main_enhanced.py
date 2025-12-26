from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import os
import logging
from datetime import datetime

# Import enhanced services
from database_enhanced import DatabaseService
from ml_service_enhanced import MLRecommendationService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CNAI Streaming Recommendation API",
    description="QoE-Optimized Content Recommendations for Streaming Platforms",
    version="2.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class UserEvent(BaseModel):
    user_id: str
    movie_id: str
    event_type: str  # 'play', 'pause', 'stop', 'like', 'dislike', 'complete'
    timestamp: Optional[str] = None
    rating: Optional[float] = None
    device_type: Optional[str] = "desktop"
    bandwidth_mbps: Optional[float] = 25.0
    session_length_min: Optional[int] = 60

class QoEMetrics(BaseModel):
    device_type: str  # mobile, tablet, desktop, tv
    bandwidth_mbps: float
    session_length_min: int
    buffering_rate: Optional[float] = 0.05
    network_stability: Optional[float] = 0.9

class RecommendationRequest(BaseModel):
    user_id: str
    num_recommendations: Optional[int] = 5
    device_type: Optional[str] = "desktop"
    bandwidth_mbps: Optional[float] = 25.0
    session_length_min: Optional[int] = 60

# Initialize services
try:
    project_id = os.getenv('GCP_PROJECT_ID', 'event-driven-recommender')
    
    # Database service with fallback to in-memory
    redis_config = {
        'host': os.getenv('REDIS_HOST', 'localhost'),
        'port': int(os.getenv('REDIS_PORT', 6379)),
        'decode_responses': True
    }
    db_service = DatabaseService(redis_config)
    
    # ML service with multiple backends
    ml_service = MLRecommendationService(project_id)
    
    logger.info("Services initialized successfully")
    
except Exception as e:
    logger.error(f"Service initialization failed: {e}")
    # Create minimal fallback services
    db_service = None
    ml_service = None

@app.get("/")
async def root():
    return {
        "message": "CNAI Streaming Recommendation API v2.0",
        "status": "running",
        "services": {
            "database": "available" if db_service else "unavailable",
            "ml_service": "available" if ml_service else "unavailable"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "database": "connected" if db_service else "disconnected",
            "ml_service": "ready" if ml_service else "unavailable"
        }
    }
    
    if ml_service:
        health_status["ml_backends"] = {
            "local_model": ml_service.local_model.is_trained,
            "bigquery": ml_service.bigquery_client is not None
        }
    
    return health_status

@app.get("/recommendations/{user_id}")
async def get_recommendations(
    user_id: str,
    num_recommendations: int = 5,
    device_type: str = "desktop",
    bandwidth_mbps: float = 25.0,
    session_length_min: int = 60
):
    """Get QoE-optimized recommendations for a user"""
    try:
        if not ml_service:
            # Fallback recommendations
            return {
                "user_id": user_id,
                "recommendations": [
                    {
                        "movie_id": f"M{i:03d}",
                        "title": f"Popular Movie {i}",
                        "score": 4.0 - i * 0.1,
                        "optimal_quality": "HD",
                        "estimated_buffer_rate": 0.02
                    }
                    for i in range(1, num_recommendations + 1)
                ],
                "qoe_optimization": {
                    "device_optimized": False,
                    "bandwidth_adjusted": False,
                    "source": "fallback"
                }
            }
        
        # Check cache first
        if db_service:
            cached = db_service.get_cached_recommendations(user_id)
            if cached:
                logger.info(f"Returning cached recommendations for {user_id}")
                return cached
        
        # Generate new recommendations
        qoe_metrics = {
            'device_type': device_type,
            'bandwidth_mbps': bandwidth_mbps,
            'session_length_min': session_length_min
        }
        
        result = ml_service.get_qoe_optimized_recommendations(
            user_id, qoe_metrics, num_recommendations
        )
        
        # Cache the result
        if db_service:
            db_service.cache_recommendations(user_id, result, ttl=1800)  # 30 min cache
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/events")
async def log_user_event(event: UserEvent, background_tasks: BackgroundTasks):
    """Log a user event"""
    try:
        event_dict = event.dict()
        if not event_dict.get('timestamp'):
            event_dict['timestamp'] = datetime.now().isoformat()
        
        # Update user profile
        if db_service:
            background_tasks.add_task(
                db_service.update_user_profile, 
                event.user_id, 
                event_dict
            )
        
        # Log to ML service for future training
        if ml_service:
            background_tasks.add_task(
                ml_service.update_user_event,
                event.user_id,
                event_dict
            )
        
        return {
            "status": "success",
            "message": "Event logged successfully",
            "event_id": f"{event.user_id}_{int(datetime.now().timestamp())}"
        }
        
    except Exception as e:
        logger.error(f"Error logging event: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/qoe/update")
async def update_qoe_metrics(user_id: str, metrics: QoEMetrics):
    """Update QoE metrics for a user"""
    try:
        if not db_service:
            return {"status": "success", "message": "QoE metrics received (no cache)"}
        
        metrics_dict = metrics.dict()
        db_service.cache_qoe_metrics(user_id, metrics_dict, ttl=1800)
        
        return {
            "status": "success",
            "message": "QoE metrics updated",
            "user_id": user_id,
            "metrics": metrics_dict
        }
        
    except Exception as e:
        logger.error(f"Error updating QoE metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/qoe/{user_id}")
async def get_qoe_metrics(user_id: str):
    """Get current QoE metrics for a user"""
    try:
        if not db_service:
            return {
                "user_id": user_id,
                "metrics": None,
                "message": "QoE metrics not available"
            }
        
        metrics = db_service.get_qoe_metrics(user_id)
        return {
            "user_id": user_id,
            "metrics": metrics,
            "cached": metrics is not None
        }
        
    except Exception as e:
        logger.error(f"Error getting QoE metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/recommendations/qoe")
async def get_qoe_recommendations(request: RecommendationRequest):
    """Get recommendations with explicit QoE parameters"""
    try:
        if not ml_service:
            raise HTTPException(status_code=503, detail="ML service unavailable")
        
        qoe_metrics = {
            'device_type': request.device_type,
            'bandwidth_mbps': request.bandwidth_mbps,
            'session_length_min': request.session_length_min
        }
        
        result = ml_service.get_qoe_optimized_recommendations(
            request.user_id, qoe_metrics, request.num_recommendations
        )
        
        # Cache the result
        if db_service:
            db_service.cache_recommendations(request.user_id, result, ttl=1800)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting QoE recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_stats():
    """Get API statistics and service status"""
    return {
        "api_version": "2.0.0",
        "services": {
            "database": {
                "status": "connected" if db_service else "disconnected",
                "type": "redis_fallback" if db_service else "unavailable"
            },
            "ml_service": {
                "status": "ready" if ml_service else "unavailable",
                "local_model": ml_service.local_model.is_trained if ml_service else False,
                "bigquery": ml_service.bigquery_client is not None if ml_service else False
            }
        },
        "endpoints": [
            "/recommendations/{user_id}",
            "/events",
            "/qoe/update",
            "/qoe/{user_id}",
            "/recommendations/qoe",
            "/health",
            "/stats"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)