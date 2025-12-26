#!/usr/bin/env python3
"""
Minimal test server for troubleshooting
"""
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading

# Load the ML model
try:
    from collaborative_model import CollaborativeFilteringModel
    model = CollaborativeFilteringModel()
    model.load_model('collaborative_model.pkl')
    print("✅ ML Model loaded successfully")
    MODEL_AVAILABLE = True
except Exception as e:
    print(f"❌ ML Model failed to load: {e}")
    MODEL_AVAILABLE = False

# Sample movies database
MOVIES_DB = {
    "M001": {"title": "The Matrix Reloaded", "genre": "Action", "rating": 4.2, "year": 2003, "description": "Neo and the rebels fight against the machines."},
    "M002": {"title": "Inception Dreams", "genre": "Sci-Fi", "rating": 4.8, "year": 2010, "description": "Dreams within dreams in this mind-bending thriller."},
    "M003": {"title": "Quantum Paradox", "genre": "Thriller", "rating": 4.1, "year": 2021, "description": "Quantum mechanics meets reality in this thriller."},
    "M004": {"title": "Digital Uprising", "genre": "Action", "rating": 3.9, "year": 2023, "description": "Hackers vs AI in the digital age."},
    "M005": {"title": "Neural Network", "genre": "Drama", "rating": 4.3, "year": 2022, "description": "An AI questions its existence in this drama."},
    "M006": {"title": "Cyber Revolution", "genre": "Thriller", "rating": 4.0, "year": 2024, "description": "Corporate espionage in the cyber age."}
}

class RequestHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        try:
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            query_params = parse_qs(parsed_path.query)
            
            print(f"🔥 Request: {path}")
            
            # Add CORS headers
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
                    "server": "minimal_test"
                }
                
            elif path.startswith('/recommendations/'):
                user_id = path.split('/')[-1]
                device_type = query_params.get('device_type', ['desktop'])[0]
                bandwidth = float(query_params.get('bandwidth_mbps', ['25'])[0])
                
                print(f"🎯 Getting recommendations for {user_id}, {device_type}, {bandwidth}Mbps")
                
                # Generate recommendations
                if MODEL_AVAILABLE:
                    try:
                        ml_recs = model.get_recommendations(user_id, 6)
                        print(f"🧠 ML model returned {len(ml_recs)} recommendations")
                    except Exception as e:
                        print(f"❌ ML model error: {e}")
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
                
                # Enhance with movie data and QoE
                recommendations = []
                for rec in ml_recs[:6]:
                    movie_info = MOVIES_DB.get(rec["movie_id"], {})
                    
                    # QoE optimization
                    if bandwidth < 5:
                        optimal_quality = "SD"
                        buffer_rate = 0.08
                    elif bandwidth < 15:
                        optimal_quality = "HD"
                        buffer_rate = 0.03
                    else:
                        optimal_quality = "4K"
                        buffer_rate = 0.01
                        
                    enhanced_rec = {
                        "movie_id": rec["movie_id"],
                        "score": rec["score"],
                        "title": movie_info.get("title", f"Movie {rec['movie_id']}"),
                        "genre": movie_info.get("genre", "Action"),
                        "rating": movie_info.get("rating", 4.0),
                        "year": movie_info.get("year", 2024),
                        "description": movie_info.get("description", "No description available"),
                        "optimal_quality": optimal_quality,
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
                
            elif path == '/':
                response_data = {
                    "message": "CNAI Minimal Test Server",
                    "status": "running",
                    "model_status": "available" if MODEL_AVAILABLE else "fallback"
                }
                
            else:
                self.send_response(404)
                response_data = {"error": "Not found"}
            
            # Send response
            response_json = json.dumps(response_data, indent=2)
            self.wfile.write(response_json.encode('utf-8'))
            
        except Exception as e:
            print(f"❌ Server error: {e}")
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

    def do_POST(self):
        try:
            # Handle events endpoint
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            event_data = json.loads(post_data.decode('utf-8'))
            
            print(f"📊 Event logged: {event_data}")
            
            response = {"status": "logged", "event": event_data}
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
        except Exception as e:
            print(f"❌ POST error: {e}")
            self.send_response(500)
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(('localhost', 8001), RequestHandler)
    print("🚀 Starting minimal test server on http://localhost:8001")
    print("✅ Server ready for requests")
    server.serve_forever()