"""
Simplified Vertex AI AutoML Setup - Works with existing data
This version uses only the user_events table that already exists
"""

import os
import sys
import logging
from google.cloud import aiplatform
from google.cloud import bigquery
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleVertexSetup:
    def __init__(self, project_id: str, location: str = 'us-central1'):
        self.project_id = project_id
        self.location = location
        
        # Initialize clients
        aiplatform.init(project=project_id, location=location)
        self.bq_client = bigquery.Client(project=project_id)
        
        logger.info(f"Initialized Vertex AI for project: {project_id}")
    
    def create_simple_training_data(self):
        """Create training data using only existing user_events table"""
        logger.info("\n[1/4] Creating simple training data in BigQuery...")
        
        # Create a simple training view based on user ratings
        training_query = f"""
        CREATE OR REPLACE VIEW `{self.project_id}.streaming_data.simple_training_view` AS
        SELECT 
            user_id,
            movie_id,
            rating,
            event_type,
            EXTRACT(HOUR FROM timestamp) as hour_of_day,
            EXTRACT(DAYOFWEEK FROM timestamp) as day_of_week,
            -- Simple device type simulation based on user_id pattern
            CASE 
                WHEN MOD(CAST(SUBSTR(user_id, 2) AS INT64), 4) = 0 THEN 'mobile'
                WHEN MOD(CAST(SUBSTR(user_id, 2) AS INT64), 4) = 1 THEN 'tablet'
                WHEN MOD(CAST(SUBSTR(user_id, 2) AS INT64), 4) = 2 THEN 'desktop'
                ELSE 'tv'
            END as device_type,
            -- Simple bandwidth simulation
            CASE 
                WHEN MOD(CAST(SUBSTR(user_id, 2) AS INT64), 3) = 0 THEN 2.5
                WHEN MOD(CAST(SUBSTR(user_id, 2) AS INT64), 3) = 1 THEN 5.0
                ELSE 10.0
            END as bandwidth_mbps,
            -- Target: should we recommend this movie to this user?
            CASE 
                WHEN rating >= 4 THEN 1  -- Recommend
                WHEN rating <= 2 THEN 0  -- Don't recommend
                ELSE 1  -- Default to recommend for missing ratings
            END as should_recommend
        FROM `{self.project_id}.streaming_data.user_events`
        WHERE rating IS NOT NULL
        """
        
        try:
            query_job = self.bq_client.query(training_query)
            query_job.result()  # Wait for completion
            
            # Check how many rows we have
            count_query = f"SELECT COUNT(*) as count FROM `{self.project_id}.streaming_data.simple_training_view`"
            result = list(self.bq_client.query(count_query))
            row_count = result[0].count
            
            logger.info(f"✅ Created training view with {row_count} rows")
            
            if row_count < 100:
                logger.warning(f"⚠️ Only {row_count} training rows - may need more data for good results")
            
            return f"{self.project_id}.streaming_data.simple_training_view"
            
        except Exception as e:
            logger.error(f"Error creating training data: {e}")
            raise
    
    def create_tabular_dataset(self, bq_source_uri: str):
        """Create Vertex AI TabularDataset from BigQuery view"""
        logger.info("\n[2/4] Creating Vertex AI TabularDataset...")
        
        try:
            dataset_display_name = f"streaming-recommendations-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            
            dataset = aiplatform.TabularDataset.create(
                display_name=dataset_display_name,
                bq_source=bq_source_uri
            )
            
            logger.info(f"✅ Dataset created: {dataset.display_name}")
            logger.info(f"   Dataset ID: {dataset.name}")
            
            return dataset
            
        except Exception as e:
            logger.error(f"Error creating dataset: {e}")
            raise
    
    def train_automl_model(self, dataset: aiplatform.TabularDataset):
        """Train AutoML classification model"""
        logger.info("\n[3/4] Training AutoML model...")
        logger.info("⏰ This will take 1-4 hours and cost ~$30")
        logger.info("💡 The model will appear in GCP Console: https://console.cloud.google.com/vertex-ai/models")
        
        try:
            model_display_name = f"streaming-recommender-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            target_column = "should_recommend"
            
            # Create training job
            training_job = aiplatform.AutoMLTabularTrainingJob(
                display_name=f"train-{model_display_name}",
                optimization_prediction_type="classification",
                optimization_objective="minimize-log-loss",
            )
            
            logger.info(f"🚀 Starting training job: {training_job.display_name}")
            logger.info("   You can monitor progress in GCP Console")
            
            # Start training (this will take 1-4 hours)
            model = training_job.run(
                dataset=dataset,
                target_column=target_column,
                training_fraction_split=0.8,
                validation_fraction_split=0.1,
                test_fraction_split=0.1,
                model_display_name=model_display_name,
                disable_early_stopping=False,
            )
            
            logger.info(f"✅ Model training completed!")
            logger.info(f"   Model ID: {model.name}")
            logger.info(f"   Display Name: {model.display_name}")
            
            return model
            
        except Exception as e:
            logger.error(f"Error training model: {e}")
            raise
    
    def deploy_model(self, model: aiplatform.Model):
        """Deploy model to endpoint"""
        logger.info("\n[4/4] Deploying model to endpoint...")
        logger.info("💰 This will start billing at $1.70/day")
        
        try:
            endpoint_display_name = f"streaming-endpoint-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            
            endpoint = model.deploy(
                endpoint=None,  # Create new endpoint
                endpoint_display_name=endpoint_display_name,
                machine_type="n1-standard-4",
                min_replica_count=1,
                max_replica_count=1,
                traffic_percentage=100,
                sync=True  # Wait for deployment
            )
            
            logger.info(f"✅ Model deployed to endpoint!")
            logger.info(f"   Endpoint ID: {endpoint.name}")
            logger.info(f"   Endpoint Display Name: {endpoint.display_name}")
            logger.info(f"💰 Billing started: $1.70/day")
            
            return endpoint
            
        except Exception as e:
            logger.error(f"Error deploying model: {e}")
            raise
    
    def run_complete_setup(self):
        """Run complete setup pipeline"""
        logger.info("=" * 50)
        logger.info("Starting Simplified Vertex AI Setup")
        logger.info("=" * 50)
        
        try:
            # Step 1: Create training data
            bq_table = self.create_simple_training_data()
            
            # Step 2: Create dataset
            dataset = self.create_tabular_dataset(f"bq://{bq_table}")
            
            # Step 3: Train model (1-4 hours)
            model = self.train_automl_model(dataset)
            
            # Step 4: Deploy model ($1.70/day)
            endpoint = self.deploy_model(model)
            
            # Success summary
            logger.info("\n" + "=" * 50)
            logger.info("🎉 SETUP COMPLETE!")
            logger.info("=" * 50)
            logger.info(f"✅ Model trained: {model.display_name}")
            logger.info(f"✅ Endpoint deployed: {endpoint.display_name}")
            logger.info(f"")
            logger.info(f"📝 Add to your .env file:")
            logger.info(f"VERTEX_ENDPOINT_ID={endpoint.name}")
            logger.info(f"VERTEX_MODEL_ID={model.name}")
            logger.info(f"")
            logger.info(f"💰 Current cost: $1.70/day (endpoint billing)")
            logger.info(f"")
            logger.info(f"💡 To save money, undeploy when not using:")
            logger.info(f"python scripts/manage_vertex_endpoint.py undeploy --endpoint-id {endpoint.name}")
            logger.info("=" * 50)
            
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
        logger.info("Set it using: $env:GCP_PROJECT_ID='your-project-id'")
        sys.exit(1)
    
    # Check credentials
    credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if not credentials_path or not os.path.exists(credentials_path):
        logger.warning("⚠️ GOOGLE_APPLICATION_CREDENTIALS not set or file not found")
        logger.info("Make sure you're authenticated: gcloud auth application-default login")
    
    # Run setup
    setup = SimpleVertexSetup(project_id)
    setup.run_complete_setup()

if __name__ == "__main__":
    main()