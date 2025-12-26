#!/usr/bin/env python3
"""
Simple HTTP server using only standard library - no external dependencies
"""
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import traceback
import threading
import time

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

# Load ML model
try:
    from collaborative_model import CollaborativeFilteringModel
    model = CollaborativeFilteringModel()
    model.load_model('collaborative_model.pkl')
    logger.info("✅ ML Model loaded successfully")
    MODEL_AVAILABLE = True
except Exception as e:
    logger.error(f"❌ Failed to load ML model: {e}")
    MODEL_AVAILABLE = False

# Movie database
MOVIES_DB = {
    "M001": {"title": "The Matrix Reloaded", "genre": "Action", "rating": 4.2, "year": 2003, "description": "Neo and rebels fight machines"},
    "M002": {"title": "Inception Dreams", "genre": "Sci-Fi", "rating": 4.8, "year": 2010, "description": "Dreams within dreams thriller"},
    "M003": {"title": "Quantum Paradox", "genre": "Thriller", "rating": 4.1, "year": 2021, "description": "Quantum mechanics thriller"},
    "M004": {"title": "Digital Uprising", "genre": "Action", "rating": 3.9, "year": 2023, "description": "Hackers vs AI"},
    "M005": {"title": "Neural Network", "genre": "Drama", "rating": 4.3, "year": 2022, "description": "AI consciousness drama"},
    "M006": {"title": "Cyber Revolution", "genre": "Thriller", "rating": 4.0, "year": 2024, "description": "Corporate espionage"}
}

class StableRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Custom logging to avoid cluttering
        pass
        
    def do_OPTIONS(self):
        """Handle CORS preflight"""
        try:
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
        except Exception as e:
            logger.error(f"OPTIONS error: {e}")

    def do_GET(self):
        """Handle GET requests with error handling"""
        try:
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            query_params = parse_qs(parsed_path.query)
            
            logger.info(f"🌐 {path}")
            
            # Set response headers
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            response_data = {}
            
            if path == '/health':
                response_data = {
                    "status": "healthy",
                    "model_loaded": MODEL_AVAILABLE,
                    "server": "standard_lib"
                }
                
            elif path.startswith('/recommendations/'):
                user_id = path.split('/')[-1]
                device_type = query_params.get('device_type', ['desktop'])[0]
                bandwidth = float(query_params.get('bandwidth_mbps', ['25'])[0])
                
                logger.info(f"🎯 {user_id} | {device_type} | {bandwidth}Mbps")
                
                # Get ML recommendations
                if MODEL_AVAILABLE:
                    try:
                        ml_recs = model.get_recommendations(user_id, 6)
                        logger.info(f"🧠 ML: {len(ml_recs)} recs")
                    except Exception as e:
                        logger.error(f"ML error: {e}")
                        ml_recs = [
                            {"movie_id": "M001", "score": 4.2},
                            {"movie_id": "M002", "score": 4.8},
                            {"movie_id": "M003", "score": 4.1}
                        ]
                else:
                    ml_recs = [
                        {"movie_id": "M001", "score": 4.2},
                        {"movie_id": "M002", "score": 4.8},
                        {"movie_id": "M003", "score": 4.1}
                    ]
                
                # QoE optimization
                recommendations = []
                for rec in ml_recs[:6]:
                    movie_info = MOVIES_DB.get(rec["movie_id"], {})
                    
                    # Quality based on bandwidth
                    if bandwidth < 5:
                        quality = "SD"
                        buffer_rate = 0.08
                    elif bandwidth < 15:
                        quality = "HD"
                        buffer_rate = 0.03
                    else:
                        quality = "4K"
                        buffer_rate = 0.01
                    
                    # Device optimization
                    if device_type == "mobile" and quality == "4K":
                        quality = "HD"
                    
                    enhanced_rec = {
                        "movie_id": rec["movie_id"],
                        "score": rec["score"],
                        "title": movie_info.get("title", f"Movie {rec['movie_id']}"),
                        "genre": movie_info.get("genre", "Action"),
                        "rating": movie_info.get("rating", 4.0),
                        "year": movie_info.get("year", 2024),
                        "description": movie_info.get("description", "No description"),
                        "optimal_quality": quality,
                        "estimated_buffer_rate": buffer_rate
                    }
                    recommendations.append(enhanced_rec)
                
                response_data = {
                    "user_id": user_id,
                    "recommendations": recommendations,
                    "qoe_optimization": {
                        "bandwidth_adjusted": True,
                        "device_optimized": True
                    },
                    "metadata": {
                        "model_used": "collaborative_filtering" if MODEL_AVAILABLE else "fallback",
                        "device_type": device_type,
                        "bandwidth_mbps": bandwidth
                    }
                }
                
                logger.info(f"✅ Returning {len(recommendations)} recs")
                
            elif path == '/':
                response_data = {
                    "message": "CNAI Streaming API",
                    "status": "running",
                    "model_loaded": MODEL_AVAILABLE
                }
                
            else:
                self.send_response(404)
                response_data = {"error": "Not found"}
            
            # Send JSON response
            json_str = json.dumps(response_data, indent=2)
            self.wfile.write(json_str.encode('utf-8'))
            
        except Exception as e:
            logger.error(f"❌ GET error: {e}")
            try:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                error_resp = json.dumps({"error": str(e)})
                self.wfile.write(error_resp.encode('utf-8'))
            except:
                pass  # Ignore if we can't send error response

    def do_POST(self):
        """Handle POST requests"""
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            if self.path == '/events':
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length > 0:
                    post_data = self.rfile.read(content_length)
                    event_data = json.loads(post_data.decode('utf-8'))
                    logger.info(f"📊 Event: {event_data.get('event_type')}")
                
                response = {"status": "logged"}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            
        except Exception as e:
            logger.error(f"❌ POST error: {e}")
            try:
                self.send_response(500)
                self.end_headers()
            except:
                pass

def run_server():
    """Run the server with error recovery"""
    server_address = ('localhost', 8001)
    
    try:
        httpd = HTTPServer(server_address, StableRequestHandler)
        logger.info("🚀 Standard Library HTTP Server running on http://localhost:8001")
        logger.info(f"📊 ML Model: {'✅ Loaded' if MODEL_AVAILABLE else '❌ Not Available'}")
        httpd.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("🛑 Server stopped by user")
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
    finally:
        try:
            httpd.shutdown()
        except:
            pass

if __name__ == "__main__":
    run_server()