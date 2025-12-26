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
    
    def create_table(self):
        """Create user events table"""
        table_ref = self.client.dataset(self.dataset_id).table(self.table_id)
        
        try:
            self.client.get_table(table_ref)
            logger.info(f"Table {self.table_id} already exists")
            return
        except NotFound:
            pass
        
        schema = [
            bigquery.SchemaField("user_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("movie_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("event_type", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("rating", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("timestamp", "TIMESTAMP", mode="REQUIRED"),
        ]
        
        table = bigquery.Table(table_ref, schema=schema)
        table = self.client.create_table(table)
        logger.info(f"Created table {self.table_id}")
    
    def upload_dataset(self, csv_file_path='data/synthetic_dataset.csv'):
        """Upload synthetic dataset to BigQuery"""
        table_ref = self.client.dataset(self.dataset_id).table(self.table_id)
        
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            autodetect=False,
            schema=[
                bigquery.SchemaField("user_id", "STRING"),
                bigquery.SchemaField("movie_id", "STRING"),
                bigquery.SchemaField("event_type", "STRING"),
                bigquery.SchemaField("timestamp", "TIMESTAMP"),
                bigquery.SchemaField("rating", "INTEGER"),
            ],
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
    
    def create_ml_model(self):
        """Create BigQuery ML collaborative filtering model"""
        model_ref = f"{self.project_id}.{self.dataset_id}.{self.model_id}"
        
        # Check if model exists
        try:
            self.client.get_model(model_ref)
            logger.info(f"Model {self.model_id} already exists")
            return
        except NotFound:
            pass
        
        query = f"""
        CREATE OR REPLACE MODEL `{model_ref}`
        OPTIONS(
            model_type='matrix_factorization',
            user_col='user_id',
            item_col='movie_id',
            rating_col='rating',
            num_factors=10
        ) AS
        SELECT 
            user_id,
            movie_id,
            rating
        FROM `{self.project_id}.{self.dataset_id}.{self.table_id}`
        WHERE event_type IN ('like', 'complete', 'play')
        """
        
        try:
            query_job = self.client.query(query)
            query_job.result()  # Wait for completion
            logger.info(f"Created ML model {self.model_id}")
            
        except Exception as e:
            logger.error(f"Error creating ML model: {e}")
    
    def test_recommendations(self, user_id='U1', num_recommendations=5):
        """Test the recommendation model"""
        model_ref = f"{self.project_id}.{self.dataset_id}.{self.model_id}"
        
        query = f"""
        SELECT 
            predicted_movie_id,
            predicted_rating
        FROM ML.RECOMMEND(
            MODEL `{model_ref}`,
            (SELECT '{user_id}' as user_id),
            STRUCT({num_recommendations} as num_recommendations)
        )
        ORDER BY predicted_rating DESC
        """
        
        try:
            query_job = self.client.query(query)
            results = query_job.result()
            
            recommendations = []
            for row in results:
                recommendations.append({
                    'movie_id': row.predicted_movie_id,
                    'score': float(row.predicted_rating)
                })
            
            logger.info(f"Generated {len(recommendations)} recommendations for {user_id}")
            for rec in recommendations:
                logger.info(f"  {rec['movie_id']}: {rec['score']:.2f}")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error testing recommendations: {e}")
            return []

def main():
    project_id = os.getenv('GCP_PROJECT_ID', 'streaming-platform-demo')
    
    if not project_id:
        logger.error("Please set GCP_PROJECT_ID environment variable")
        return
    
    setup = BigQuerySetup(project_id)
    
    logger.info("Setting up BigQuery...")
    setup.create_dataset()
    setup.create_table()
    
    logger.info("Uploading dataset...")
    setup.upload_dataset()
    
    logger.info("Creating ML model...")
    setup.create_ml_model()
    
    logger.info("Testing recommendations...")
    setup.test_recommendations()
    
    logger.info("BigQuery setup complete!")

if __name__ == "__main__":
    main()
