import os
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BigQuerySetup:
    def __init__(self, project_id):
        self.project_id = project_id
        self.client = bigquery.Client(project=project_id)
        self.dataset_id = 'streaming_data'
        self.table_id = 'user_events'
        self.metadata_table_id = 'movie_metadata'
        self.model_id = 'recommender_model'
        
    def create_dataset(self):
        """Create BigQuery dataset"""
        dataset_ref = self.client.dataset(self.dataset_id)
        
        try:
            self.client.get_dataset(dataset_ref)
            logger.info(f"Dataset {self.dataset_id} already exists")
        except NotFound:
            dataset = bigquery.Dataset(dataset_ref)
            dataset.location = "US"
            dataset.description = "Streaming platform user events and ML models"
            
            dataset = self.client.create_dataset(dataset)
            logger.info(f"Created dataset {self.dataset_id}")
    
    def create_enhanced_table(self):
        """Create enhanced user events table with QoE features"""
        table_ref = self.client.dataset(self.dataset_id).table(self.table_id)
        
        try:
            # Drop existing table if it exists
            self.client.delete_table(table_ref)
            logger.info(f"Deleted existing table {self.table_id}")
        except NotFound:
            pass
        
        schema = [
            bigquery.SchemaField("event_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("user_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("movie_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("event_type", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("rating", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("timestamp", "TIMESTAMP", mode="REQUIRED"),
            bigquery.SchemaField("device_type", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("bandwidth_mbps", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("session_length_min", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("buffering_rate", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("network_stability", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("user_age_group", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("user_subscription", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("movie_genre", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("movie_duration", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("movie_rating", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("content_size_gb", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("supports_4k", "BOOLEAN", mode="REQUIRED"),
            bigquery.SchemaField("hour_of_day", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("day_of_week", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("is_weekend", "BOOLEAN", mode="REQUIRED"),
        ]
        
        table = bigquery.Table(table_ref, schema=schema)
        table = self.client.create_table(table)
        logger.info(f"Created enhanced table {self.table_id}")
    
    def create_metadata_table(self):
        """Create movie metadata table"""
        table_ref = self.client.dataset(self.dataset_id).table(self.metadata_table_id)
        
        try:
            # Drop existing table if it exists
            self.client.delete_table(table_ref)
            logger.info(f"Deleted existing table {self.metadata_table_id}")
        except NotFound:
            pass
        
        schema = [
            bigquery.SchemaField("movie_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("title", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("genre", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("duration", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("rating", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("release_year", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("content_size_gb", "FLOAT", mode="REQUIRED"),
            bigquery.SchemaField("supports_4k", "BOOLEAN", mode="REQUIRED"),
        ]
        
        table = bigquery.Table(table_ref, schema=schema)
        table = self.client.create_table(table)
        logger.info(f"Created metadata table {self.metadata_table_id}")
    
    def upload_enhanced_dataset(self, csv_file_path='data/clean_user_events.csv'):
        """Upload enhanced synthetic dataset to BigQuery"""
        table_ref = self.client.dataset(self.dataset_id).table(self.table_id)
        
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            autodetect=False,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE
        )
        
        try:
            with open(csv_file_path, "rb") as source_file:
                job = self.client.load_table_from_file(
                    source_file, table_ref, job_config=job_config
                )
            
            job.result()  # Wait for the job to complete
            
            table = self.client.get_table(table_ref)
            logger.info(f"Loaded {table.num_rows} rows into {self.table_id}")
            
        except Exception as e:
            logger.error(f"Error uploading dataset: {e}")
    
    def upload_metadata(self, csv_file_path='data/clean_movie_metadata.csv'):
        """Upload movie metadata to BigQuery"""
        table_ref = self.client.dataset(self.dataset_id).table(self.metadata_table_id)
        
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            autodetect=False,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE
        )
        
        try:
            with open(csv_file_path, "rb") as source_file:
                job = self.client.load_table_from_file(
                    source_file, table_ref, job_config=job_config
                )
            
            job.result()  # Wait for the job to complete
            
            table = self.client.get_table(table_ref)
            logger.info(f"Loaded {table.num_rows} rows into {self.metadata_table_id}")
            
        except Exception as e:
            logger.error(f"Error uploading metadata: {e}")
    
    def create_simple_ml_model(self):
        """Create simple linear regression model (no reservation needed)"""
        model_ref = f"{self.project_id}.{self.dataset_id}.{self.model_id}"
        
        # Check if model exists
        try:
            self.client.get_model(model_ref)
            logger.info(f"Model {self.model_id} already exists")
            return
        except NotFound:
            pass
        
        # Use linear regression instead of matrix factorization
        query = f"""
        CREATE OR REPLACE MODEL `{model_ref}`
        OPTIONS(
            model_type='linear_reg',
            input_label_cols=['rating']
        ) AS
        SELECT 
            user_id,
            movie_id,
            bandwidth_mbps,
            session_length_min,
            buffering_rate,
            CASE 
                WHEN device_type = 'mobile' THEN 1
                WHEN device_type = 'tablet' THEN 2
                WHEN device_type = 'desktop' THEN 3
                WHEN device_type = 'tv' THEN 4
                ELSE 0
            END as device_type_num,
            movie_duration,
            movie_rating,
            rating
        FROM `{self.project_id}.{self.dataset_id}.{self.table_id}`
        WHERE event_type IN ('view', 'like', 'complete')
        """
        
        try:
            query_job = self.client.query(query)
            query_job.result()  # Wait for completion
            logger.info(f"Created simple ML model {self.model_id}")
            
        except Exception as e:
            logger.error(f"Error creating ML model: {e}")
    
    def test_simple_predictions(self, user_id='U1'):
        """Test the simple prediction model"""
        model_ref = f"{self.project_id}.{self.dataset_id}.{self.model_id}"
        
        query = f"""
        SELECT 
            movie_id,
            predicted_rating
        FROM ML.PREDICT(
            MODEL `{model_ref}`,
            (
                SELECT DISTINCT
                    '{user_id}' as user_id,
                    movie_id,
                    10.0 as bandwidth_mbps,
                    60 as session_length_min,
                    0.05 as buffering_rate,
                    3 as device_type_num,
                    movie_duration,
                    movie_rating
                FROM `{self.project_id}.{self.dataset_id}.{self.table_id}`
                WHERE movie_id NOT IN (
                    SELECT DISTINCT movie_id 
                    FROM `{self.project_id}.{self.dataset_id}.{self.table_id}` 
                    WHERE user_id = '{user_id}'
                )
                LIMIT 10
            )
        )
        ORDER BY predicted_rating DESC
        LIMIT 5
        """
        
        try:
            query_job = self.client.query(query)
            results = query_job.result()
            
            recommendations = []
            for row in results:
                recommendations.append({
                    'movie_id': row.movie_id,
                    'score': float(row.predicted_rating)
                })
            
            logger.info(f"Generated {len(recommendations)} predictions for {user_id}")
            for rec in recommendations:
                logger.info(f"  {rec['movie_id']}: {rec['score']:.2f}")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error testing predictions: {e}")
            return []

def main():
    project_id = os.getenv('GCP_PROJECT_ID', 'streaming-platform-demo')
    
    if not project_id:
        logger.error("Please set GCP_PROJECT_ID environment variable")
        return
    
    setup = BigQuerySetup(project_id)
    
    logger.info("Setting up enhanced BigQuery...")
    setup.create_dataset()
    setup.create_enhanced_table()
    setup.create_metadata_table()
    
    logger.info("Uploading enhanced dataset...")
    setup.upload_enhanced_dataset()
    
    logger.info("Uploading metadata...")
    setup.upload_metadata()
    
    logger.info("Creating simple ML model...")
    setup.create_simple_ml_model()
    
    logger.info("Testing predictions...")
    setup.test_simple_predictions()
    
    logger.info("Enhanced BigQuery setup complete!")

if __name__ == "__main__":
    main()