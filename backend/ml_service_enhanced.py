import os
import logging
from typing import List, Dict, Optional
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
from collaborative_model import CollaborativeFilteringModel
import joblib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MLRecommendationService:
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.bigquery_client = None
        self.local_model = CollaborativeFilteringModel()
        
        # Try to initialize BigQuery
        try:
            self.bigquery_client = bigquery.Client(project=project_id)
            logger.info("Connected to BigQuery")
        except Exception as e:
            logger.warning(f"BigQuery not available: {e}")
        
        # Try to load collaborative filtering model
        try:
            self.local_model.load_model('collaborative_model.pkl')
            logger.info("Loaded collaborative filtering model")
        except Exception as e:
            logger.warning(f"Collaborative model not available: {e}")
            # Try old model as fallback
            try:
                from local_ml_model import LocalMLModel
                self.local_model = LocalMLModel()
                self.local_model.load_model()
                logger.info("Loaded fallback KNN model")
            except Exception as e2:
                logger.warning(f"No ML model available: {e2}")
    
    def get_recommendations(self, user_id: str, num_recommendations: int = 5,
                          device_type: str = 'desktop', bandwidth_mbps: float = 25.0,
                          session_length_min: int = 60) -> List[Dict]:
        """Get QoE-optimized recommendations"""
        
        # Try local model first
        if self.local_model.is_trained:
            try:
                recommendations = self.local_model.get_recommendations(
                    user_id, num_recommendations, device_type, bandwidth_mbps
                )
                # Add QoE optimization
                return self._optimize_for_qoe(recommendations, device_type, bandwidth_mbps)
            except Exception as e:
                logger.warning(f"Local model failed: {e}")
        
        # Fallback to BigQuery
        if self.bigquery_client:
            try:
                return self._get_bigquery_recommendations(
                    user_id, num_recommendations, device_type, bandwidth_mbps
                )
            except Exception as e:
                logger.warning(f"BigQuery failed: {e}")
        
        # Final fallback - mock recommendations
        return self._get_fallback_recommendations(
            user_id, num_recommendations, device_type, bandwidth_mbps
        )
    
    def _optimize_for_qoe(self, recommendations: List[Dict], device_type: str, 
                         bandwidth_mbps: float) -> List[Dict]:
        """Apply QoE optimization to recommendations"""
        optimized = []
        
        for rec in recommendations:
            # Add QoE-specific metadata
            rec_copy = rec.copy()
            
            # Adjust for device capabilities
            if device_type == 'mobile':
                rec_copy['optimal_quality'] = 'HD' if bandwidth_mbps > 10 else 'SD'
                rec_copy['estimated_buffer_rate'] = 0.02 if bandwidth_mbps > 5 else 0.1
            elif device_type == 'tv':
                rec_copy['optimal_quality'] = '4K' if bandwidth_mbps > 25 else 'HD'
                rec_copy['estimated_buffer_rate'] = 0.01 if bandwidth_mbps > 15 else 0.05
            else:  # desktop, tablet
                rec_copy['optimal_quality'] = '4K' if bandwidth_mbps > 20 else 'HD'
                rec_copy['estimated_buffer_rate'] = 0.015 if bandwidth_mbps > 10 else 0.03
            
            # Boost score for device-optimized content
            if device_type == 'mobile' and rec_copy.get('optimal_quality') == 'SD':
                rec_copy['score'] = min(5.0, rec_copy['score'] * 1.05)
            elif device_type == 'tv' and rec_copy.get('optimal_quality') == '4K':
                rec_copy['score'] = min(5.0, rec_copy['score'] * 1.1)
            
            optimized.append(rec_copy)
        
        return optimized
    
    def _get_bigquery_recommendations(self, user_id: str, num_recommendations: int,
                                    device_type: str, bandwidth_mbps: float) -> List[Dict]:
        """Get recommendations from BigQuery ML model"""
        query = f"""
        SELECT 
            movie_id,
            predicted_rating as score,
            CONCAT('Movie ', movie_id) as title
        FROM ML.PREDICT(
            MODEL `{self.project_id}.streaming_data.recommender_model`,
            (
                SELECT DISTINCT
                    '{user_id}' as user_id,
                    movie_id,
                    {bandwidth_mbps} as bandwidth_mbps,
                    60 as session_length_min,
                    0.05 as buffering_rate,
                    CASE 
                        WHEN '{device_type}' = 'mobile' THEN 1
                        WHEN '{device_type}' = 'tablet' THEN 2
                        WHEN '{device_type}' = 'desktop' THEN 3
                        WHEN '{device_type}' = 'tv' THEN 4
                        ELSE 3
                    END as device_type_num,
                    movie_duration,
                    movie_rating
                FROM `{self.project_id}.streaming_data.user_events`
                WHERE movie_id NOT IN (
                    SELECT DISTINCT movie_id 
                    FROM `{self.project_id}.streaming_data.user_events` 
                    WHERE user_id = '{user_id}'
                )
                LIMIT 20
            )
        )
        ORDER BY predicted_rating DESC
        LIMIT {num_recommendations}
        """
        
        query_job = self.bigquery_client.query(query)
        results = query_job.result()
        
        recommendations = []
        for row in results:
            recommendations.append({
                'movie_id': row.movie_id,
                'score': round(float(row.score), 2),
                'title': row.title
            })
        
        return self._optimize_for_qoe(recommendations, device_type, bandwidth_mbps)
    
    def _get_fallback_recommendations(self, user_id: str, num_recommendations: int,
                                    device_type: str, bandwidth_mbps: float) -> List[Dict]:
        """Fallback recommendations when ML services are unavailable"""
        logger.info("Using fallback recommendations")
        
        # Popular movies with device optimization
        popular_movies = [
            {'movie_id': 'M001', 'title': 'Action Hero', 'base_score': 4.2},
            {'movie_id': 'M002', 'title': 'Comedy Central', 'base_score': 4.0},
            {'movie_id': 'M003', 'title': 'Drama Queen', 'base_score': 4.1},
            {'movie_id': 'M004', 'title': 'Sci-Fi Explorer', 'base_score': 3.9},
            {'movie_id': 'M005', 'title': 'Romance Tales', 'base_score': 3.8},
            {'movie_id': 'M006', 'title': 'Horror Nights', 'base_score': 3.7},
            {'movie_id': 'M007', 'title': 'Adventure Quest', 'base_score': 4.0},
            {'movie_id': 'M008', 'title': 'Mystery Box', 'base_score': 3.9},
        ]
        
        recommendations = []
        for i, movie in enumerate(popular_movies[:num_recommendations]):
            rec = {
                'movie_id': movie['movie_id'],
                'title': movie['title'],
                'score': movie['base_score'] - i * 0.05  # Slight score decrease for ranking
            }
            recommendations.append(rec)
        
        return self._optimize_for_qoe(recommendations, device_type, bandwidth_mbps)
    
    def update_user_event(self, user_id: str, event: Dict):
        """Update user event in BigQuery (for future training)"""
        if not self.bigquery_client:
            logger.warning("BigQuery not available for event logging")
            return
        
        try:
            # In a real implementation, this would insert into BigQuery
            logger.debug(f"Event logged for {user_id}: {event.get('event_type', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to log event: {e}")
    
    def get_qoe_optimized_recommendations(self, user_id: str, qoe_metrics: Dict,
                                        num_recommendations: int = 5) -> Dict:
        """Get recommendations optimized for current QoE metrics"""
        device_type = qoe_metrics.get('device_type', 'desktop')
        bandwidth_mbps = qoe_metrics.get('bandwidth_mbps', 25.0)
        session_length_min = qoe_metrics.get('session_length_min', 60)
        
        recommendations = self.get_recommendations(
            user_id, num_recommendations, device_type, bandwidth_mbps, session_length_min
        )
        
        return {
            'user_id': user_id,
            'recommendations': recommendations,
            'qoe_optimization': {
                'device_optimized': True,
                'bandwidth_adjusted': True,
                'current_metrics': qoe_metrics
            },
            'source': 'local_ml' if self.local_model.is_trained else 'bigquery' if self.bigquery_client else 'fallback'
        }