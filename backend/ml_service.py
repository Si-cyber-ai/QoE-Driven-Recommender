import json
import logging
from typing import List, Dict, Optional
from google.cloud import bigquery
from google.cloud import aiplatform
import redis
import random
from dataclasses import dataclass
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeviceType(Enum):
    MOBILE = "mobile"
    TABLET = "tablet"
    DESKTOP = "desktop"
    TV = "tv"

class StreamingQuality(Enum):
    SD = "SD"      # 480p
    HD = "HD"      # 720p/1080p
    FHD = "FHD"    # 1080p
    UHD = "4K"     # 4K

@dataclass
class QoEMetrics:
    """Quality of Experience metrics for streaming optimization"""
    device_type: str
    bandwidth_mbps: float
    session_length_min: float = 0
    buffering_rate: float = 0.0  # percentage 0-1
    network_stability: float = 1.0  # 0-1 score
    
    def get_optimal_quality(self) -> StreamingQuality:
        """Determine optimal streaming quality based on metrics"""
        if self.bandwidth_mbps < 3:
            return StreamingQuality.SD
        elif self.bandwidth_mbps < 5:
            return StreamingQuality.HD
        elif self.bandwidth_mbps < 15:
            return StreamingQuality.FHD
        else:
            return StreamingQuality.UHD
    
    def should_prioritize_short_content(self) -> bool:
        """Check if should recommend shorter content"""
        return self.session_length_min < 30 or self.buffering_rate > 0.05

class MLRecommendationService:
    def __init__(self, project_id: str, location: str = 'us-central1'):
        self.project_id = project_id
        self.location = location
        self.bq_client = bigquery.Client(project=project_id)
        
        # Initialize Vertex AI
        try:
            aiplatform.init(project=project_id, location=location)
            self.vertex_ai_available = True
        except Exception as e:
            logger.warning(f"Vertex AI not available: {e}")
            self.vertex_ai_available = False
    
    def get_bigquery_recommendations(self, user_id: str, num_recommendations: int = 10) -> List[Dict]:
        """Get recommendations from BigQuery ML collaborative filtering model"""
        try:
            query = f"""
            SELECT 
                predicted_movie_id as movie_id,
                predicted_rating as score
            FROM ML.RECOMMEND(
                MODEL `{self.project_id}.streaming_data.recommender_model`,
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
                    'score': float(row.score),
                    'source': 'bigquery_ml'
                })
            
            logger.info(f"Generated {len(recommendations)} BigQuery ML recommendations for {user_id}")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting BigQuery recommendations: {e}")
            return self._get_fallback_recommendations(user_id, num_recommendations)
    
    def get_content_features(self, movie_id: str) -> Dict:
        """Get content features for a movie (genre, popularity, etc.)"""
        try:
            query = f"""
            SELECT 
                movie_id,
                title,
                genre,
                release_year,
                popularity_score
            FROM `{self.project_id}.streaming_data.movie_metadata`
            WHERE movie_id = '{movie_id}'
            """
            
            query_job = self.bq_client.query(query)
            results = query_job.result()
            
            for row in results:
                return {
                    'movie_id': row.movie_id,
                    'title': row.title,
                    'genre': row.genre,
                    'release_year': row.release_year,
                    'popularity_score': float(row.popularity_score)
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"Error getting content features for {movie_id}: {e}")
            return {}
    
    def rerank_with_content(self, recommendations: List[Dict], user_preferences: Dict = None) -> List[Dict]:
        """Re-rank recommendations using content-based features"""
        try:
            enhanced_recommendations = []
            
            for rec in recommendations:
                # Get content features
                features = self.get_content_features(rec['movie_id'])
                
                # Apply content-based adjustments
                content_score = rec['score']
                
                # Boost recent movies
                if features.get('release_year', 2020) >= 2022:
                    content_score += 0.1
                
                # Boost popular movies
                if features.get('popularity_score', 3.0) >= 4.0:
                    content_score += 0.05
                
                # Apply user preference boost (if available)
                if user_preferences and features.get('genre') in user_preferences:
                    content_score += user_preferences[features.get('genre')] * 0.1
                
                enhanced_recommendations.append({
                    **rec,
                    'score': content_score,
                    'title': features.get('title', f"Movie {rec['movie_id']}"),
                    'genre': features.get('genre', 'Unknown'),
                    'source': 'content_enhanced'
                })
            
            # Sort by enhanced score
            enhanced_recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            logger.info(f"Re-ranked {len(enhanced_recommendations)} recommendations with content features")
            return enhanced_recommendations
            
        except Exception as e:
            logger.error(f"Error re-ranking with content: {e}")
            return recommendations
    
    def get_user_preferences(self, redis_client, user_id: str) -> Dict:
        """Extract user preferences from Redis cache"""
        try:
            if not redis_client:
                return {}
            
            # Get user's genre preferences from recent activity
            recent_key = f"user:{user_id}:recent_events"
            recent_events = redis_client.lrange(recent_key, 0, -1)
            
            genre_scores = {}
            for event_json in recent_events:
                event = json.loads(event_json)
                if event.get('event_type') in ['like', 'complete']:
                    # Get movie genre and update preference
                    features = self.get_content_features(event['movie_id'])
                    genre = features.get('genre')
                    if genre:
                        genre_scores[genre] = genre_scores.get(genre, 0) + event.get('rating', 3)
            
            # Normalize scores
            if genre_scores:
                max_score = max(genre_scores.values())
                genre_scores = {k: v/max_score for k, v in genre_scores.items()}
            
            return genre_scores
            
        except Exception as e:
            logger.error(f"Error getting user preferences: {e}")
            return {}
    
    def _get_fallback_recommendations(self, user_id: str, num_recommendations: int) -> List[Dict]:
        """Fallback recommendations when ML services are unavailable"""
        movies = [f"M{i+101}" for i in range(50)]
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
        
        # Generate pseudo-random recommendations based on user_id
        random.seed(hash(user_id) % 1000)
        selected_indices = random.sample(range(50), min(num_recommendations, 50))
        
        recommendations = []
        for i in selected_indices:
            recommendations.append({
                'movie_id': movies[i],
                'title': movie_titles[i],
                'score': round(random.uniform(3.5, 5.0), 2),
                'source': 'fallback'
            })
        
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:num_recommendations]

    def get_personalized_recommendations(self, user_id: str, redis_client=None, num_recommendations: int = 10) -> List[Dict]:
        """Get personalized recommendations using ML pipeline"""
        
        # Step 1: Get collaborative filtering recommendations from BigQuery ML
        cf_recommendations = self.get_bigquery_recommendations(user_id, num_recommendations * 2)
        
        if not cf_recommendations:
            return self._get_fallback_recommendations(user_id, num_recommendations)
        
        # Step 2: Get user preferences for content-based enhancement
        user_preferences = self.get_user_preferences(redis_client, user_id)
        
        # Step 3: Re-rank with content features
        enhanced_recommendations = self.rerank_with_content(cf_recommendations, user_preferences)
        
        # Step 4: Apply diversity and return top N
        final_recommendations = self._apply_diversity(enhanced_recommendations, num_recommendations)
        
        return final_recommendations
    
    def _apply_diversity(self, recommendations: List[Dict], num_recommendations: int) -> List[Dict]:
        """Apply diversity to avoid recommending too many similar movies"""
        if len(recommendations) <= num_recommendations:
            return recommendations
        
        # Simple diversity: ensure we don't recommend too many from same genre
        diverse_recs = []
        genre_counts = {}
        
        for rec in recommendations:
            genre = rec.get('genre', 'Unknown')
            if genre_counts.get(genre, 0) < 3:  # Max 3 per genre
                diverse_recs.append(rec)
                genre_counts[genre] = genre_counts.get(genre, 0) + 1
                
                if len(diverse_recs) >= num_recommendations:
                    break
        
        # Fill remaining slots if needed
        while len(diverse_recs) < num_recommendations and len(diverse_recs) < len(recommendations):
            for rec in recommendations:
                if rec not in diverse_recs:
                    diverse_recs.append(rec)
                    break
        
        return diverse_recs[:num_recommendations]
    
    def get_qoe_metrics(self, redis_client, user_id: str) -> Optional[QoEMetrics]:
        """Get QoE metrics from Redis cache"""
        try:
            if not redis_client:
                return None
            
            qoe_key = f"qoe:{user_id}:current"
            qoe_data = redis_client.get(qoe_key)
            
            if qoe_data:
                data = json.loads(qoe_data)
                return QoEMetrics(**data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting QoE metrics: {e}")
            return None
    
    def cache_qoe_metrics(self, redis_client, user_id: str, qoe_metrics: QoEMetrics, ttl: int = 300):
        """Cache QoE metrics in Redis (5 min TTL)"""
        try:
            if not redis_client:
                return False
            
            qoe_key = f"qoe:{user_id}:current"
            qoe_data = {
                'device_type': qoe_metrics.device_type,
                'bandwidth_mbps': qoe_metrics.bandwidth_mbps,
                'session_length_min': qoe_metrics.session_length_min,
                'buffering_rate': qoe_metrics.buffering_rate,
                'network_stability': qoe_metrics.network_stability
            }
            
            redis_client.setex(qoe_key, ttl, json.dumps(qoe_data))
            logger.debug(f"Cached QoE metrics for {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching QoE metrics: {e}")
            return False
    
    def filter_by_streaming_quality(self, recommendations: List[Dict], qoe_metrics: QoEMetrics) -> List[Dict]:
        """Filter recommendations based on streaming quality constraints"""
        try:
            optimal_quality = qoe_metrics.get_optimal_quality()
            
            # Get content metadata with quality requirements
            filtered_recs = []
            
            for rec in recommendations:
                movie_id = rec['movie_id']
                
                # Query content requirements (mock data - should come from BigQuery)
                content_quality = self._get_content_quality_requirements(movie_id)
                
                # Check if content is suitable for current network conditions
                if self._is_quality_compatible(content_quality, optimal_quality, qoe_metrics):
                    rec['optimal_quality'] = optimal_quality.value
                    rec['estimated_buffer_rate'] = self._estimate_buffer_rate(content_quality, qoe_metrics)
                    filtered_recs.append(rec)
            
            logger.info(f"Filtered {len(recommendations)} to {len(filtered_recs)} based on QoE")
            return filtered_recs
            
        except Exception as e:
            logger.error(f"Error filtering by streaming quality: {e}")
            return recommendations
    
    def _get_content_quality_requirements(self, movie_id: str) -> Dict:
        """Get quality requirements for content (mock - should query BigQuery)"""
        # Mock data - in production, query from BigQuery movie_metadata
        return {
            'min_bandwidth_mbps': 3.0,
            'default_quality': 'HD',
            'supports_4k': movie_id.endswith(('1', '3', '5', '7', '9')),
            'average_bitrate_mbps': 5.0,
            'duration_minutes': 120
        }
    
    def _is_quality_compatible(self, content_req: Dict, optimal_quality: StreamingQuality, qoe: QoEMetrics) -> bool:
        """Check if content quality is compatible with network conditions"""
        # Check minimum bandwidth
        if qoe.bandwidth_mbps < content_req['min_bandwidth_mbps']:
            return False
        
        # If network is unstable, avoid high-quality content
        if qoe.network_stability < 0.7 and optimal_quality in [StreamingQuality.UHD, StreamingQuality.FHD]:
            return False
        
        # If mobile device with low bandwidth, prefer SD/HD
        if qoe.device_type == DeviceType.MOBILE.value and qoe.bandwidth_mbps < 8:
            if content_req.get('supports_4k') and not content_req.get('supports_sd', True):
                return False
        
        return True
    
    def _estimate_buffer_rate(self, content_req: Dict, qoe: QoEMetrics) -> float:
        """Estimate buffering rate based on content and network"""
        required_bandwidth = content_req.get('average_bitrate_mbps', 5.0)
        available_bandwidth = qoe.bandwidth_mbps
        
        if available_bandwidth >= required_bandwidth * 1.5:
            return 0.01  # Minimal buffering
        elif available_bandwidth >= required_bandwidth:
            return 0.03  # Low buffering
        elif available_bandwidth >= required_bandwidth * 0.8:
            return 0.08  # Moderate buffering
        else:
            return 0.15  # High buffering (not recommended)
    
    def prioritize_content_length(self, recommendations: List[Dict], qoe_metrics: QoEMetrics) -> List[Dict]:
        """Prioritize content length based on session patterns"""
        try:
            if qoe_metrics.should_prioritize_short_content():
                # Boost shorter content (episodes, short films)
                for rec in recommendations:
                    content_req = self._get_content_quality_requirements(rec['movie_id'])
                    duration = content_req.get('duration_minutes', 120)
                    
                    if duration <= 45:  # Short content
                        rec['score'] += 0.3
                    elif duration <= 90:  # Medium content
                        rec['score'] += 0.1
                    
                # Re-sort by updated scores
                recommendations.sort(key=lambda x: x['score'], reverse=True)
                logger.info("Prioritized short content for user session")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error prioritizing content length: {e}")
            return recommendations
    
    def get_qoe_optimized_recommendations(
        self, 
        user_id: str, 
        redis_client, 
        qoe_metrics: QoEMetrics,
        num_recommendations: int = 10
    ) -> Dict:
        """
        Get recommendations optimized for QoE (Quality of Experience)
        
        Combines collaborative filtering with streaming quality optimization
        """
        try:
            # Cache QoE metrics
            self.cache_qoe_metrics(redis_client, user_id, qoe_metrics)
            
            # Step 1: Get base collaborative filtering recommendations
            cf_recommendations = self.get_bigquery_recommendations(user_id, num_recommendations * 3)
            
            if not cf_recommendations:
                cf_recommendations = self._get_fallback_recommendations(user_id, num_recommendations * 2)
            
            # Step 2: Filter by streaming quality constraints
            quality_filtered = self.filter_by_streaming_quality(cf_recommendations, qoe_metrics)
            
            if not quality_filtered:
                # If filtering removed everything, use fallback with QoE awareness
                quality_filtered = cf_recommendations[:num_recommendations * 2]
            
            # Step 3: Get user preferences for content-based enhancement
            user_preferences = self.get_user_preferences(redis_client, user_id)
            
            # Step 4: Re-rank with content features
            enhanced_recommendations = self.rerank_with_content(quality_filtered, user_preferences)
            
            # Step 5: Prioritize content length based on session patterns
            length_optimized = self.prioritize_content_length(enhanced_recommendations, qoe_metrics)
            
            # Step 6: Apply diversity and return top N
            final_recommendations = self._apply_diversity(length_optimized, num_recommendations)
            
            # Add QoE optimization metadata
            optimization_info = {
                'bandwidth_adjusted': True,
                'device_optimized': True,
                'optimal_quality': qoe_metrics.get_optimal_quality().value,
                'short_content_prioritized': qoe_metrics.should_prioritize_short_content(),
                'estimated_avg_buffer_rate': sum(r.get('estimated_buffer_rate', 0.05) for r in final_recommendations) / len(final_recommendations)
            }
            
            logger.info(f"Generated {len(final_recommendations)} QoE-optimized recommendations for {user_id}")
            
            return {
                'recommendations': final_recommendations,
                'qoe_optimization': optimization_info
            }
            
        except Exception as e:
            logger.error(f"Error getting QoE-optimized recommendations: {e}")
            # Fallback to standard recommendations
            fallback_recs = self._get_fallback_recommendations(user_id, num_recommendations)
            return {
                'recommendations': fallback_recs,
                'qoe_optimization': {'error': str(e), 'fallback_mode': True}
            }

