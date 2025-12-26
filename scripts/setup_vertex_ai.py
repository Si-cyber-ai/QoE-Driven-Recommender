import os
from google.cloud import aiplatform
from google.cloud.aiplatform import gapic as aip
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VertexAISetup:
    def __init__(self, project_id, location='us-central1'):
        self.project_id = project_id
        self.location = location
        aiplatform.init(project=project_id, location=location)
        
    def create_recommendation_endpoint(self):
        """Create a simple recommendation re-ranking endpoint"""
        
        # For demo purposes, we'll create a simple custom model
        # In production, you'd train a proper model
        
        model_display_name = "recommendation-reranker"
        
        try:
            # List existing models
            models = aiplatform.Model.list(
                filter=f'display_name="{model_display_name}"'
            )
            
            if models:
                logger.info(f"Model {model_display_name} already exists")
                return models[0]
            
            # For this demo, we'll use a pre-trained model or create a simple one
            logger.info("Creating Vertex AI model for recommendation re-ranking...")
            
            # This would typically involve uploading a trained model
            # For demo purposes, we'll create a placeholder
            
        except Exception as e:
            logger.error(f"Error setting up Vertex AI: {e}")
            return None
    
    def rerank_recommendations(self, recommendations, user_features=None):
        """Re-rank recommendations using content-based features"""
        
        # Simple content-based re-ranking logic
        # In production, this would call the Vertex AI endpoint
        
        try:
            # Mock re-ranking based on content features
            for rec in recommendations:
                # Add some noise to simulate AI re-ranking
                content_boost = 0.1 if rec['movie_id'].endswith(('1', '5', '9')) else 0
                rec['score'] = rec['score'] + content_boost
            
            # Sort by updated scores
            recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            logger.info(f"Re-ranked {len(recommendations)} recommendations")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error re-ranking recommendations: {e}")
            return recommendations

def main():
    project_id = os.getenv('GCP_PROJECT_ID', 'streaming-platform-demo')
    
    if not project_id:
        logger.error("Please set GCP_PROJECT_ID environment variable")
        return
    
    setup = VertexAISetup(project_id)
    setup.create_recommendation_endpoint()
    
    # Test re-ranking
    test_recommendations = [
        {"movie_id": "M101", "score": 4.5},
        {"movie_id": "M105", "score": 4.3},
        {"movie_id": "M109", "score": 4.1}
    ]
    
    reranked = setup.rerank_recommendations(test_recommendations)
    logger.info("Test re-ranking complete")
    for rec in reranked:
        logger.info(f"  {rec['movie_id']}: {rec['score']:.2f}")

if __name__ == "__main__":
    main()
