# 💰 Cost-Optimized GCP Deployment Strategy

## 🎯 Your Goal: Use $200 Credit Efficiently for Project Demo

## 💡 Smart Resource Management

### ✅ What You Can Start/Stop to Save Money

#### 1. **Vertex AI Endpoint** (MOST EXPENSIVE - ~$50/month)
**Cost when running:** ~$1.70/day  
**Cost when stopped:** $0/day

```powershell
# ✅ Deploy endpoint when you need it
gcloud ai endpoints deploy-model ENDPOINT_ID `
    --model=MODEL_ID `
    --region=us-central1

# 💰 UNDEPLOY when not using (SAVES $1.70/DAY!)
gcloud ai endpoints undeploy-model ENDPOINT_ID `
    --deployed-model-id=DEPLOYED_MODEL_ID `
    --region=us-central1
```

**Best Practice:**
- Deploy: When testing/demoing
- Undeploy: When sleeping, not working
- **Savings:** $1.70/day × 20 days = $34/month saved!

#### 2. **Redis (Memorystore)** (EXPENSIVE - $30/month fixed)
**Problem:** Can't stop/start - always charges $1/day

**Solution A:** Use local Redis (FREE)
```powershell
# Install Redis locally using WSL or Docker
docker run -d -p 6379:6379 redis:latest
```

**Solution B:** Create/delete as needed
```powershell
# Create when needed (takes 3-5 min)
gcloud redis instances create streaming-cache `
    --size=1 --tier=basic --region=us-central1

# Delete when done (STOPS BILLING!)
gcloud redis instances delete streaming-cache --region=us-central1
```

**Recommendation for $200 credit:**
- Use **local Redis** for development (FREE)
- Use **GCP Redis** only when demoing to professors/judges
- Delete immediately after demo

#### 3. **Pub/Sub** (CHEAP - FREE tier covers most)
**Cost:** First 10 GB/month FREE  
**Action:** Keep it running - it's free for your usage

```powershell
# Create once, use forever (no ongoing cost at your scale)
python scripts/setup_pubsub_gcp.py
```

#### 4. **BigQuery** (CHEAP - FREE tier covers most)
**Cost:** First 1 TB queries/month FREE  
**Action:** Keep it - you're nowhere near the limit

#### 5. **Cloud Run** (CHEAP - FREE tier)
**Cost:** First 2M requests/month FREE  
**Action:** Keep deployed - only charges when used

---

## 💰 Recommended Setup for $200 Credit

### Phase 1: Development (FREE - $5/month)
```powershell
# Use FREE/cheap services
✅ BigQuery (data storage) - $0.50/month
✅ Pub/Sub - FREE
✅ Cloud Run - FREE (pay per request)
✅ Local Redis - FREE
❌ Skip Vertex AI endpoint (use fallback recommendations)
```

**Budget:** ~$5/month = 40 months with your credit!

### Phase 2: Demo Day (Splurge - $10/day)
```powershell
# Deploy everything 1 day before demo
✅ Train Vertex AI model - $30 one-time
✅ Deploy Vertex AI endpoint - $1.70/day
✅ Create Redis instance - $1/day
✅ Everything else running
```

**For a 3-day demo period:** ~$45 total

### Phase 3: After Demo (Back to FREE)
```powershell
# Undeploy expensive stuff
✅ Undeploy Vertex AI endpoint - SAVE $1.70/day
✅ Delete Redis - SAVE $1/day
✅ Keep BigQuery/Pub/Sub (free tier)
```

---

## 🚀 Deployment Scripts

### 1. Deploy Vertex AI On-Demand

<function_calls>
<invoke name="create_file">
<parameter name="content">"""
Deploy/Undeploy Vertex AI Endpoint On-Demand
Use this to save costs - only run endpoint when needed
"""

import os
import sys
from google.cloud import aiplatform
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VertexAIManager:
    def __init__(self, project_id: str, region: str = 'us-central1'):
        self.project_id = project_id
        self.region = region
        aiplatform.init(project=project_id, location=region)
    
    def list_endpoints(self):
        """List all endpoints"""
        endpoints = aiplatform.Endpoint.list()
        
        if not endpoints:
            logger.info("No endpoints found")
            return []
        
        logger.info(f"\n📍 Found {len(endpoints)} endpoint(s):")
        for endpoint in endpoints:
            logger.info(f"  • {endpoint.display_name}")
            logger.info(f"    ID: {endpoint.name}")
            logger.info(f"    Deployed models: {len(endpoint.list_models())}")
        
        return endpoints
    
    def deploy_endpoint(self, model_id: str, endpoint_id: str = None):
        """Deploy model to endpoint"""
        
        if endpoint_id:
            endpoint = aiplatform.Endpoint(endpoint_id)
            logger.info(f"Using existing endpoint: {endpoint.display_name}")
        else:
            # Create new endpoint
            endpoint = aiplatform.Endpoint.create(
                display_name="qoe_recommendation_endpoint"
            )
            logger.info(f"Created new endpoint: {endpoint.resource_name}")
        
        # Get model
        model = aiplatform.Model(model_id)
        
        # Deploy
        logger.info(f"Deploying model {model.display_name}...")
        logger.info("⏳ This takes 10-15 minutes...")
        
        model.deploy(
            endpoint=endpoint,
            deployed_model_display_name="qoe_recommender",
            machine_type="n1-standard-4",
            min_replica_count=1,
            max_replica_count=1,  # Keep at 1 to save costs
        )
        
        logger.info(f"✅ Model deployed!")
        logger.info(f"Endpoint ID: {endpoint.name}")
        logger.info(f"\n💰 COST: ~$1.70/day while running")
        logger.info(f"📝 Save this endpoint ID: {endpoint.name}")
        
        return endpoint
    
    def undeploy_endpoint(self, endpoint_id: str):
        """Undeploy all models from endpoint to STOP BILLING"""
        
        endpoint = aiplatform.Endpoint(endpoint_id)
        deployed_models = endpoint.list_models()
        
        if not deployed_models:
            logger.info("No models deployed - endpoint already inactive")
            return
        
        logger.info(f"Found {len(deployed_models)} deployed model(s)")
        
        for deployed_model in deployed_models:
            logger.info(f"Undeploying {deployed_model.display_name}...")
            endpoint.undeploy(deployed_model_id=deployed_model.id)
            logger.info(f"✅ Undeployed {deployed_model.display_name}")
        
        logger.info(f"\n💰 BILLING STOPPED! Saving $1.70/day")
        logger.info(f"🔄 Endpoint still exists - can redeploy anytime")
    
    def delete_endpoint(self, endpoint_id: str):
        """Completely delete endpoint (can't redeploy without creating new one)"""
        
        endpoint = aiplatform.Endpoint(endpoint_id)
        
        # Undeploy first
        self.undeploy_endpoint(endpoint_id)
        
        # Delete endpoint
        logger.info(f"Deleting endpoint {endpoint.display_name}...")
        endpoint.delete()
        
        logger.info(f"✅ Endpoint deleted completely")
        logger.info(f"💡 To use again, you'll need to create a new endpoint")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Manage Vertex AI Endpoints')
    parser.add_argument('action', choices=['list', 'deploy', 'undeploy', 'delete'])
    parser.add_argument('--model-id', help='Model resource name')
    parser.add_argument('--endpoint-id', help='Endpoint resource name')
    parser.add_argument('--project-id', default=os.getenv('GCP_PROJECT_ID'))
    
    args = parser.parse_args()
    
    if not args.project_id:
        logger.error("Set GCP_PROJECT_ID environment variable")
        sys.exit(1)
    
    manager = VertexAIManager(args.project_id)
    
    if args.action == 'list':
        manager.list_endpoints()
    
    elif args.action == 'deploy':
        if not args.model_id:
            logger.error("--model-id required for deploy")
            sys.exit(1)
        manager.deploy_endpoint(args.model_id, args.endpoint_id)
    
    elif args.action == 'undeploy':
        if not args.endpoint_id:
            logger.error("--endpoint-id required for undeploy")
            sys.exit(1)
        manager.undeploy_endpoint(args.endpoint_id)
    
    elif args.action == 'delete':
        if not args.endpoint_id:
            logger.error("--endpoint-id required for delete")
            sys.exit(1)
        manager.delete_endpoint(args.endpoint_id)

if __name__ == "__main__":
    main()
