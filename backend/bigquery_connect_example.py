import os
from google.cloud import bigquery

# Load environment variables
project_id = os.getenv("GCP_PROJECT_ID")
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
dataset_id = os.getenv("BIGQUERY_DATASET_ID")
table_id = os.getenv("BIGQUERY_TABLE_ID")

# Do NOT set the environment variable again inside the script.
# The client will automatically use the variable you set in the terminal.
# The original code had a line here that caused the error.

# Initialize BigQuery client
client = bigquery.Client(project=project_id)

def list_tables():
    # The client will automatically use the environment variable set in the terminal
    # for authentication and the project and dataset IDs you provided.
    tables = list(client.list_tables(dataset_id))
    print(f"Tables in dataset '{dataset_id}':")
    for table in tables:
        print(table.table_id)

if __name__ == "__main__":
    list_tables()