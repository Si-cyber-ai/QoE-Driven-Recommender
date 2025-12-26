#!/bin/bash

# GKE Deployment Script for Streaming Platform
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying Streaming Platform to GKE${NC}"


# Load environment variables from .env if present
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Check required environment variables
if [ -z "$GCP_PROJECT_ID" ]; then
    echo -e "${RED}Error: GCP_PROJECT_ID environment variable is required${NC}"
    exit 1
fi

if [ -z "$CLUSTER_NAME" ]; then
    CLUSTER_NAME="streaming-cluster"
fi

if [ -z "$GCP_REGION" ]; then
    GCP_REGION="us-central1"
fi

echo -e "${YELLOW}Project ID: $GCP_PROJECT_ID${NC}"
echo -e "${YELLOW}Cluster: $CLUSTER_NAME${NC}"
echo -e "${YELLOW}Region: $GCP_REGION${NC}"

# Set up gcloud configuration
echo -e "${GREEN}📋 Setting up gcloud configuration...${NC}"
gcloud config set compute/region $REGION
gcloud config set project $GCP_PROJECT_ID
gcloud config set compute/region $GCP_REGION

# Enable required APIs
echo -e "${GREEN}🔧 Enabling required APIs...${NC}"
gcloud services enable container.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable bigquery.googleapis.com
gcloud services enable aiplatform.googleapis.com

# Create GKE Autopilot cluster
echo -e "${GREEN}🏗️ Creating GKE Autopilot cluster...${NC}"
if ! gcloud container clusters describe $CLUSTER_NAME --region=$REGION &>/dev/null; then
    gcloud container clusters create-auto $CLUSTER_NAME \
        --region=$REGION \
        --num-nodes=2 \
        --machine-type=e2-small \
        --disk-size=20GB
else
    echo -e "${YELLOW}Cluster $CLUSTER_NAME already exists${NC}"
fi

# Get cluster credentials
echo -e "${GREEN}🔑 Getting cluster credentials...${NC}"
gcloud container clusters get-credentials $CLUSTER_NAME --region=$REGION

# Install Strimzi operator
echo -e "${GREEN}📦 Installing Strimzi Kafka operator...${NC}"
kubectl create namespace kafka --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f k8s/rbac.yaml
kubectl apply -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka

# Wait for operator to be ready
echo -e "${GREEN}⏳ Waiting for Strimzi operator to be ready...${NC}"
kubectl wait --for=condition=Ready pod -l name=strimzi-cluster-operator -n kafka --timeout=300s

# Create streaming platform namespace
echo -e "${GREEN}🏗️ Creating streaming platform namespace...${NC}"
kubectl create namespace streaming-platform --dry-run=client -o yaml | kubectl apply -f -

# Deploy Kafka cluster
echo -e "${GREEN}☕ Deploying Kafka cluster...${NC}"
kubectl apply -f k8s/kafka/kafka-deployment.yaml

# Deploy Redis
echo -e "${GREEN}🔴 Deploying Redis...${NC}"
kubectl apply -f k8s/redis/redis-deployment.yaml

# Deploy MongoDB
echo -e "${GREEN}🍃 Deploying MongoDB...${NC}"
kubectl apply -f k8s/mongodb/mongodb-deployment.yaml

# Wait for services to be ready
echo -e "${GREEN}⏳ Waiting for services to be ready...${NC}"
kubectl wait --for=condition=Ready kafka/streaming-kafka -n streaming-platform --timeout=600s
kubectl wait --for=condition=Ready pod -l app=redis -n streaming-platform --timeout=300s
kubectl wait --for=condition=Ready pod -l app=mongodb -n streaming-platform --timeout=300s

echo -e "${GREEN}✅ GKE deployment complete!${NC}"
echo -e "${YELLOW}Next steps:${NC}"
echo -e "1. Set up BigQuery: python scripts/setup_bigquery.py"
echo -e "2. Deploy backend: gcloud run deploy streaming-backend --source=./backend --region=$REGION"
echo -e "3. Deploy frontend: gcloud run deploy streaming-frontend --source=./frontend --region=$REGION"
echo -e "4. Start event processing: python kafka/consumer.py"
