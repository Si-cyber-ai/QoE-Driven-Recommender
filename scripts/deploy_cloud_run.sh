#!/bin/bash

# Cloud Run Deployment Script for Streaming Platform
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying Streaming Platform to Cloud Run${NC}"


# Load environment variables from .env if present
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Check required environment variables
if [ -z "$GCP_PROJECT_ID" ]; then
    echo -e "${RED}Error: GCP_PROJECT_ID environment variable is required${NC}"
    exit 1
fi

if [ -z "$GCP_REGION" ]; then
    GCP_REGION="us-central1"
fi

echo -e "${YELLOW}Project ID: $GCP_PROJECT_ID${NC}"
echo -e "${YELLOW}Region: $GCP_REGION${NC}"

# Set up gcloud configuration
echo -e "${GREEN}📋 Setting up gcloud configuration...${NC}"
gcloud config set run/region $REGION
gcloud config set project $GCP_PROJECT_ID
gcloud config set run/region $GCP_REGION

# Enable Cloud Run API
echo -e "${GREEN}🔧 Enabling Cloud Run API...${NC}"
gcloud services enable run.googleapis.com

# Deploy backend API
echo -e "${GREEN}🔧 Deploying backend API...${NC}"
gcloud run deploy streaming-backend \
    --source=./backend \
    --region=$GCP_REGION \
    --allow-unauthenticated \
    --memory=1Gi \
    --cpu=1 \
    --max-instances=10 \
    --set-env-vars="KAFKA_BOOTSTRAP_SERVERS=streaming-kafka-kafka-bootstrap.streaming-platform.svc.cluster.local:9092" \
    --set-env-vars="REDIS_HOST=redis-service.streaming-platform.svc.cluster.local" \
    --set-env-vars="MONGODB_HOST=mongodb-service.streaming-platform.svc.cluster.local" \
    --set-env-vars="GCP_PROJECT_ID=$GCP_PROJECT_ID"

# Get backend URL
BACKEND_URL=$(gcloud run services describe streaming-backend --region=$REGION --format="value(status.url)")
echo -e "${GREEN}Backend deployed at: $BACKEND_URL${NC}"

# Deploy frontend
echo -e "${GREEN}⚛️ Deploying frontend...${NC}"
gcloud run deploy streaming-frontend \
    --source=./frontend \
    --region=$REGION \
    --allow-unauthenticated \
    --memory=512Mi \
    --cpu=1 \
    --max-instances=5 \
    --set-env-vars="REACT_APP_API_URL=$BACKEND_URL"

# Get frontend URL
FRONTEND_URL=$(gcloud run services describe streaming-frontend --region=$REGION --format="value(status.url)")
echo -e "${GREEN}Frontend deployed at: $FRONTEND_URL${NC}"

echo -e "${GREEN}✅ Cloud Run deployment complete!${NC}"
echo -e "${YELLOW}URLs:${NC}"
echo -e "🌐 Frontend: $FRONTEND_URL"
echo -e "🔧 Backend API: $BACKEND_URL"
echo -e "📊 API Docs: $BACKEND_URL/docs"
