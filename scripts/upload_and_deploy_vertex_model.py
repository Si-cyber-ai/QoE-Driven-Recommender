import os
import logging
from google.cloud import storage, aiplatform
from google.api_core.exceptions import GoogleAPIError

# Set up basic logging
logging.basicConfig(level=logging.INFO)

# Set these variables before running. These can be set in your terminal.
# $env:GCP_STORAGE_BUCKET="demo-bucket-cnai"
# $env:GCP_PROJECT_ID="your-project-id"
# $env:GCP_REGION="us-central1"
BUCKET_NAME = os.getenv('GCP_STORAGE_BUCKET', 'demo-bucket-cnai')
MODEL_LOCAL_PATH = 'data/model.pkl'
MODEL_GCS_PATH = f'models/recommender_model/model.pkl'
PROJECT_ID = os.getenv('GCP_PROJECT_ID')
REGION = os.getenv('GCP_REGION', 'us-central1')
MODEL_DISPLAY_NAME = 'recommender-model'
MACHINE_TYPE = 'n1-standard-4'

def upload_model_to_gcs():
    """Uploads the local model file to a GCS bucket."""
    try:
        client = storage.Client(project=PROJECT_ID)
        bucket = client.bucket(BUCKET_NAME)
        blob = bucket.blob(MODEL_GCS_PATH)
        blob.upload_from_filename(MODEL_LOCAL_PATH)
        gcs_uri = f'gs://{BUCKET_NAME}/{MODEL_GCS_PATH}'
        logging.info(f'Model uploaded to {gcs_uri}')
        return gcs_uri
    except GoogleAPIError as e:
        logging.error(f"Error uploading model to GCS: {e}")
        return None

def deploy_model_to_vertex_ai(gcs_uri):
    """Deploys the model from GCS to a Vertex AI endpoint."""
    if not gcs_uri:
        return None
    try:
        aiplatform.init(project=PROJECT_ID, location=REGION)

        # 1. Upload the model to the Vertex AI Model Registry.
        artifact_uri = os.path.dirname(gcs_uri)
        logging.info('Creating Model...')
        model = aiplatform.Model.upload(
            display_name=MODEL_DISPLAY_NAME,
            artifact_uri=artifact_uri,
            serving_container_image_uri='us-docker.pkg.dev/vertex-ai/prediction/sklearn-cpu.0-24:latest',
            sync=True  # This waits for the model upload to complete before proceeding
        )
        logging.info(f'Model created. Resource name: {model.resource_name}')

        # 2. Create the Endpoint. This call is synchronous by default and waits until the endpoint is ready.
        logging.info('Creating Endpoint...')
        endpoint = aiplatform.Endpoint.create(
            display_name=f"{MODEL_DISPLAY_NAME}-endpoint",
            project=PROJECT_ID,
            location=REGION,
            # sync=True is the default for Endpoint.create()
        )
        logging.info(f'Endpoint created. Resource name: {endpoint.resource_name}')

        # 3. Deploy the Model to the now-ready Endpoint.
        logging.info(f'Deploying model to Endpoint: {endpoint.resource_name}')
        deploy_operation = endpoint.deploy(
            model=model,
            deployed_model_display_name=MODEL_DISPLAY_NAME,
            machine_type=MACHINE_TYPE,
            traffic_split={"0": 100},
            sync=False # This makes the call non-blocking and returns an Operation object
        )
        logging.info(f'Model deployment in progress. Operation name: {deploy_operation.name}')
        
        # Wait for the deployment to complete.
        deploy_operation.wait()
        
        # Deployment operation completes successfully
        logging.info(f'Deployment complete. Model is live at endpoint: {endpoint.resource_name}')
        
        return endpoint.resource_name
    except Exception as e:
        logging.error(f"Error deploying model to Vertex AI: {e}")
        return None

if __name__ == '__main__':
    gcs_path = upload_model_to_gcs()
    if gcs_path:
        endpoint_id = deploy_model_to_vertex_ai(gcs_path)
        if endpoint_id:
            logging.info(f'Final Endpoint ID: {endpoint_id}. Use this in your .env file.')
