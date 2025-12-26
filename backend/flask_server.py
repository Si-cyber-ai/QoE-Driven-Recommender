#!/usr/bin/env python3
"""
Robust Flask server for CNAI recommendations with better error handling
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Load the ML model
MODEL_AVAILABLE = False
model = None

try:
    from collaborative_model import CollaborativeFilteringModel
    model = CollaborativeFilteringModel()
    model.load_model('collaborative_model.pkl')
    MODEL_AVAILABLE = True
    logger.info("✅ Collaborative filtering model loaded successfully")
except Exception as e:
    logger.error(f"❌ Failed to load ML model: {e}")
    MODEL_AVAILABLE = False

# Sample movie database
MOVIES_DB = {
    "M001": {"title": "The Matrix Reloaded", "genre": "Action", "rating": 4.2, "year": 2003, "description": "Neo and the rebels fight against the machines."},
    "M002": {"title": "Inception Dreams", "genre": "Sci-Fi", "rating": 4.8, "year": 2010, "description": "Dreams within dreams in this mind-bending thriller."},
    "M003": {"title": "Quantum Paradox", "genre": "Thriller", "rating": 4.1, "year": 2021, "description": "Quantum mechanics meets reality in this thriller."},
    "M004": {"title": "Digital Uprising", "genre": "Action", "rating": 3.9, "year": 2023, "description": "Hackers vs AI in the digital age."},
    "M005": {"title": "Neural Network", "genre": "Drama", "rating": 4.3, "year": 2022, "description": "An AI questions its existence in this drama."},
    "M006": {"title": "Cyber Revolution", "genre": "Thriller", "rating": 4.0, "year": 2024, "description": "Corporate espionage in the cyber age."}
}

def get_recommendations_with_qoe(user_id, device_type='desktop', bandwidth=25.0, num_recs=6):
    """Get ML recommendations with QoE optimization"""
    try:
        # Get ML recommendations
        if MODEL_AVAILABLE and model:
            logger.info(f"🧠 Using ML model for user {user_id}")
            ml_recommendations = model.get_recommendations(user_id, num_recs)
        else:
            logger.info(f"📊 Using fallback recommendations for user {user_id}")
            ml_recommendations = [
                {"movie_id": "M001", "score": 4.2},
                {"movie_id": "M002", "score": 4.8},
                {"movie_id": "M003", "score": 4.1},
                {"movie_id": "M004", "score": 3.9},
                {"movie_id": "M005", "score": 4.3},
                {"movie_id": "M006", "score": 4.0}
            ]
        
        # Apply QoE optimization
        enhanced_recommendations = []
        for rec in ml_recommendations[:num_recs]:
            movie_info = MOVIES_DB.get(rec["movie_id"], {})
            
            # Determine optimal quality based on bandwidth
            if bandwidth < 5:
                optimal_quality = "SD"
                buffer_rate = 0.08
            elif bandwidth < 15:
                optimal_quality = "HD"
                buffer_rate = 0.03
            else:
                optimal_quality = "4K"
                buffer_rate = 0.01
            
            # Device-specific optimization
            if device_type == "mobile" and optimal_quality == "4K":
                optimal_quality = "HD"  # Mobile caps at HD
            
            enhanced_rec = {
                "movie_id": rec["movie_id"],
                "score": rec.get("score", 4.0),
                "title": movie_info.get("title", f"Movie {rec['movie_id']}"),
                "genre": movie_info.get("genre", "Action"),
                "rating": movie_info.get("rating", 4.0),
                "year": movie_info.get("year", 2024),
                "description": movie_info.get("description", "No description available"),
                "optimal_quality": optimal_quality,
                "estimated_buffer_rate": buffer_rate
            }
            enhanced_recommendations.append(enhanced_rec)
        
        return enhanced_recommendations
        
    except Exception as e:
        logger.error(f"❌ Error generating recommendations: {e}")
        return []

@app.route('/')
def root():
    return jsonify({
        "message": "CNAI Streaming Recommendation API v3.0 (Flask)",
        "status": "running",
        "model_status": "available" if MODEL_AVAILABLE else "fallback",
        "ml_model_loaded": MODEL_AVAILABLE
    })

@app.route('/health')
def health_check():
    return jsonify({
        "status": "healthy",
        "model_loaded": MODEL_AVAILABLE,
        "server": "flask",
        "endpoints": ["/", "/health", "/recommendations/<user_id>", "/events"]
    })

@app.route('/recommendations/<user_id>')
def get_recommendations(user_id):
    try:
        # Get query parameters
        device_type = request.args.get('device_type', 'desktop')
        bandwidth = float(request.args.get('bandwidth_mbps', 25.0))
        num_recommendations = int(request.args.get('num_recommendations', 6))
        
        logger.info(f"🎯 Request: {user_id} | {device_type} | {bandwidth}Mbps")
        
        # Get recommendations
        recommendations = get_recommendations_with_qoe(
            user_id, device_type, bandwidth, num_recommendations
        )
        
        response = {
            "user_id": user_id,
            "recommendations": recommendations,
            "qoe_optimization": {
                "bandwidth_adjusted": True,
                "device_optimized": True,
                "quality_selected": recommendations[0]["optimal_quality"] if recommendations else "HD"
            },
            "metadata": {
                "model_used": "collaborative_filtering" if MODEL_AVAILABLE else "fallback",
                "device_type": device_type,
                "bandwidth_mbps": bandwidth,
                "server": "flask_v3"
            }
        }
        
        logger.info(f"✅ Returned {len(recommendations)} recommendations for {user_id}")
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"❌ Error in recommendations: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/events', methods=['POST'])
def log_event():
    try:
        event_data = request.get_json()
        logger.info(f"📊 Event logged: {event_data}")
        return jsonify({"status": "logged", "event": event_data})
    except Exception as e:
        logger.error(f"❌ Event logging error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    logger.info("🚀 Starting Flask CNAI Streaming API...")
    logger.info(f"🤖 ML Model Status: {'✅ Loaded' if MODEL_AVAILABLE else '❌ Fallback mode'}")
    
    # Run Flask app
    app.run(
        host='127.0.0.1',
        port=8001,
        debug=False,
        threaded=True
    )