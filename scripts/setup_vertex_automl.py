"""
Vertex AI AutoML Setup for QoE-Aware Recommendations
Trains models directly in GCP using AutoML Tables
"""

import os
import sys
from google.cloud import aiplatform
from google.cloud import bigquery
import logging
import time
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VertexAutoMLSetup:
    def __init__(self, project_id: str, location: str = 'us-central1'):
        self.project_id = project_id
        self.location = location
        self.dataset_display_name = "qoe_recommendations_dataset"
        self.model_display_name = "qoe_recommendation_model"
        
        # Initialize Vertex AI
        aiplatform.init(project=project_id, location=location)
        self.bq_client = bigquery.Client(project=project_id)
        
        logger.info(f"Initialized Vertex AI for project: {project_id}")
    
    def create_training_data_in_bigquery(self):
        """Create training dataset in BigQuery with QoE features"""
        
        dataset_id = "streaming_data"
        table_id = "qoe_training_data"
        
        # Create dataset if not exists
        try:
            self.bq_client.get_dataset(dataset_id)
            logger.info(f"Dataset {dataset_id} already exists")
        except Exception:
            dataset = bigquery.Dataset(f"{self.project_id}.{dataset_id}")
            dataset.location = "US"
            self.bq_client.create_dataset(dataset)
            logger.info(f"Created dataset {dataset_id}")
        
        # Create training table with QoE features
        query = f"""
        CREATE OR REPLACE TABLE `{self.project_id}.{dataset_id}.{table_id}` AS
        WITH user_movie_features AS (
            SELECT 
                ue.user_id,
                ue.movie_id,
                ue.rating,
                ue.event_type,
                mm.genre,
                mm.release_year,
                mm.duration_minutes,
                mm.popularity_score,
                
                -- QoE Features (mock - should come from real data)
                CASE 
                    WHEN MOD(FARM_FINGERPRINT(ue.user_id), 4) = 0 THEN 'mobile'
                    WHEN MOD(FARM_FINGERPRINT(ue.user_id), 4) = 1 THEN 'tablet'
                    WHEN MOD(FARM_FINGERPRINT(ue.user_id), 4) = 2 THEN 'desktop'
                    ELSE 'tv'
                END AS device_type,
                
                ROUND(3 + RAND() * 17, 1) AS bandwidth_mbps,
                ROUND(10 + RAND() * 110, 1) AS session_length_min,
                ROUND(RAND() * 0.15, 3) AS buffering_rate,
                ROUND(0.7 + RAND() * 0.3, 2) AS network_stability,
                
                -- Target: optimal_quality
                CASE
                    WHEN ROUND(3 + RAND() * 17, 1) < 3 THEN 'SD'
                    WHEN ROUND(3 + RAND() * 17, 1) < 5 THEN 'HD'
                    WHEN ROUND(3 + RAND() * 17, 1) < 15 THEN 'FHD'
                    ELSE '4K'
                END AS optimal_quality,
                
                -- Target: should_recommend (binary classification)
                CASE 
                    WHEN ue.rating >= 4 OR ue.event_type = 'complete' THEN 1
                    ELSE 0
                END AS should_recommend
                
            FROM `{self.project_id}.{dataset_id}.user_events` ue
            LEFT JOIN `{self.project_id}.{dataset_id}.movie_metadata` mm
                ON ue.movie_id = mm.movie_id
            WHERE ue.rating IS NOT NULL
        )
        SELECT * FROM user_movie_features
        WHERE user_id IS NOT NULL AND movie_id IS NOT NULL
        """
        
        try:
            query_job = self.bq_client.query(query)
            query_job.result()  # Wait for completion
            logger.info(f"Created training table: {dataset_id}.{table_id}")
            
            # Verify data
            count_query = f"SELECT COUNT(*) as cnt FROM `{self.project_id}.{dataset_id}.{table_id}`"
            count_result = list(self.bq_client.query(count_query).result())[0]
            logger.info(f"Training data rows: {count_result.cnt}")
            
            return f"{self.project_id}.{dataset_id}.{table_id}"
            
        except Exception as e:
            logger.error(f"Error creating training data: {e}")
            raise
    
    def create_tabular_dataset(self, bq_source_uri: str):
        """Create Vertex AI Tabular Dataset from BigQuery"""
        
        try:
            # Check if dataset already exists
            existing_datasets = aiplatform.TabularDataset.list(
                filter=f'display_name="{self.dataset_display_name}"'
            )
            
            if existing_datasets:
                logger.info(f"Dataset '{self.dataset_display_name}' already exists")
                return existing_datasets[0]
            
            # Create new dataset
            logger.info(f"Creating Vertex AI Tabular Dataset from {bq_source_uri}")
            
            dataset = aiplatform.TabularDataset.create(
                display_name=self.dataset_display_name,
                bq_source=bq_source_uri,
            )
            
            logger.info(f"Created dataset: {dataset.resource_name}")
            return dataset
            
        except Exception as e:
            logger.error(f"Error creating tabular dataset: {e}")
            raise
    
    def train_automl_model(self, dataset: aiplatform.TabularDataset, target_column: str = "should_recommend"):
        """Train AutoML model for QoE-aware recommendations"""
        
        try:
            logger.info(f"Starting AutoML training for target: {target_column}")
            logger.info("This will take 1-4 hours depending on data size...")
            
            # Create AutoML training job
            job = aiplatform.AutoMLTabularTrainingJob(
                display_name=f"{self.model_display_name}_job_{int(time.time())}",
                optimization_prediction_type="classification",  # or "regression" for score prediction
                optimization_objective="maximize-au-prc",
                column_specs={
                    "user_id": "categorical",
                    "movie_id": "categorical",
                    "genre": "categorical",
                    "device_type": "categorical",
                    "bandwidth_mbps": "numeric",
                    "session_length_min": "numeric",
                    "buffering_rate": "numeric",
                    "network_stability": "numeric",
                    "duration_minutes": "numeric",
                    "popularity_score": "numeric",
                    "release_year": "numeric",
                },
            )
            
            # Run training
            model = job.run(
                dataset=dataset,
                target_column=target_column,
                training_fraction_split=0.8,
                validation_fraction_split=0.1,
                test_fraction_split=0.1,
                model_display_name=self.model_display_name,
                budget_milli_node_hours=1000,  # 1 hour minimum (adjust for production)
                disable_early_stopping=False,
            )
            
            logger.info(f"Model trained successfully: {model.resource_name}")
            logger.info(f"Model ID: {model.name}")
            
            return model
            
        except Exception as e:
            logger.error(f"Error training AutoML model: {e}")
            raise
    
    def deploy_model(self, model: aiplatform.Model, machine_type: str = "n1-standard-4"):
        """Deploy model to endpoint"""
        
        try:
            logger.info(f"Deploying model to endpoint with {machine_type}")
            
            # Create endpoint
            endpoint_display_name = f"{self.model_display_name}_endpoint"
            
            # Check if endpoint exists
            existing_endpoints = aiplatform.Endpoint.list(
                filter=f'display_name="{endpoint_display_name}"'
            )
            
            if existing_endpoints:
                endpoint = existing_endpoints[0]
                logger.info(f"Using existing endpoint: {endpoint.resource_name}")
            else:
                endpoint = aiplatform.Endpoint.create(
                    display_name=endpoint_display_name
                )
                logger.info(f"Created endpoint: {endpoint.resource_name}")
            
            # Deploy model to endpoint
            deployed_model = model.deploy(
                endpoint=endpoint,
                deployed_model_display_name=self.model_display_name,
                machine_type=machine_type,
                min_replica_count=1,
                max_replica_count=3,
                traffic_percentage=100,
            )
            
            logger.info(f"Model deployed successfully!")
            logger.info(f"Endpoint ID: {endpoint.name}")
            logger.info(f"Endpoint resource name: {endpoint.resource_name}")
            
            return endpoint
            
        except Exception as e:
            logger.error(f"Error deploying model: {e}")
            raise
    
    def test_prediction(self, endpoint: aiplatform.Endpoint):
        """Test model prediction with sample data"""
        
        try:
            # Sample test instance
            test_instance = {
                "user_id": "U1",
                "movie_id": "M101",
                "genre": "Action",
                "device_type": "mobile",
                "bandwidth_mbps": 8.5,
                "session_length_min": 45.0,
                "buffering_rate": 0.03,
                "network_stability": 0.85,
                "duration_minutes": 120,
                "popularity_score": 4.5,
                "release_year": 2024
            }
            
            logger.info("Testing prediction...")
            prediction = endpoint.predict(instances=[test_instance])
            
            logger.info(f"Prediction result: {prediction.predictions}")
            return prediction
            
        except Exception as e:
            logger.error(f"Error testing prediction: {e}")
            raise
    
    def setup_complete_pipeline(self):
        """Run complete setup pipeline"""
        
        logger.info("=" * 50)
        logger.info("Starting Vertex AI AutoML Setup")
        logger.info("=" * 50)
        
        try:
            # Step 1: Create training data in BigQuery
            logger.info("\n[1/5] Creating training data in BigQuery...")
            bq_table = self.create_training_data_in_bigquery()
            bq_source = f"bq://{bq_table}"
            
            # Step 2: Create Vertex AI dataset
            logger.info("\n[2/5] Creating Vertex AI Tabular Dataset...")
            dataset = self.create_tabular_dataset(bq_source)
            
            # Step 3: Train AutoML model
            logger.info("\n[3/5] Training AutoML model...")
            logger.info("⚠️  This step takes 1-4 hours. You can close this script and check progress in GCP Console.")
            logger.info(f"   https://console.cloud.google.com/vertex-ai/training/training-pipelines?project={self.project_id}")
            
            model = self.train_automl_model(dataset)
            
            # Step 4: Deploy model
            logger.info("\n[4/5] Deploying model to endpoint...")
            endpoint = self.deploy_model(model)
            
            # Step 5: Test prediction
            logger.info("\n[5/5] Testing prediction...")
            self.test_prediction(endpoint)
            
            logger.info("\n" + "=" * 50)
            logger.info("✅ Vertex AI AutoML Setup Complete!")
            logger.info("=" * 50)
            logger.info(f"\nEndpoint ID: {endpoint.name}")
            logger.info(f"Set this in your environment:")
            logger.info(f"  export VERTEX_ENDPOINT_ID={endpoint.name}")
            logger.info("\nYou can now use this endpoint in your application!")
            
            return {
                'dataset': dataset,
                'model': model,
                'endpoint': endpoint
            }
            
        except Exception as e:
            logger.error(f"\n❌ Setup failed: {e}")
            raise

def main():
    # Get project ID from environment
    project_id = os.getenv('GCP_PROJECT_ID')
    
    if not project_id:
        logger.error("❌ GCP_PROJECT_ID environment variable not set")
        logger.info("Set it using: export GCP_PROJECT_ID=your-project-id")
        sys.exit(1)
    
    # Check credentials
    credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if not credentials_path or not os.path.exists(credentials_path):
        logger.warning("⚠️  GOOGLE_APPLICATION_CREDENTIALS not set or file not found")
        logger.info("Make sure you're authenticated: gcloud auth application-default login")
    
    # Run setup
    setup = VertexAutoMLSetup(project_id)
    setup.setup_complete_pipeline()

if __name__ == "__main__":
    main()
