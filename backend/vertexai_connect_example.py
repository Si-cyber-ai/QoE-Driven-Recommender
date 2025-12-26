import os
from google.cloud import aiplatform

# Load environment variables
project_id = os.getenv("GCP_PROJECT_ID")
region = os.getenv("GCP_REGION")
endpoint_id = os.getenv("VERTEX_ENDPOINT_ID")
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

# Initialize Vertex AI
# If you have a model name, you can use os.getenv("VERTEX_MODEL_NAME")
aiplatform.init(project=project_id, location=region, credentials=credentials_path)

if endpoint_id:
    endpoint = aiplatform.Endpoint(endpoint_id=endpoint_id)
    # Example prediction
    instances = [{"feature1": 1, "feature2": 2}]
    response = endpoint.predict(instances=instances)
    print("Prediction response:", response)
else:
    print("Please set VERTEX_ENDPOINT_ID in your .env file.")
