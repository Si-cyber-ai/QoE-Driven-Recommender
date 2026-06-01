# StreamAI – Real-Time QoE-Aware Streaming Recommendation Platform

A real-time content recommendation platform for streaming services that combines collaborative filtering with QoE (Quality of Experience) optimization. Built on GCP with BigQuery ML, Vertex AI, Redis, and Pub/Sub.

## 🎯 Key Features

- **QoE-Aware Recommendations**: Adapts content suggestions based on device type, bandwidth, session length, and buffering rates
- **Real-time Event Processing**: Pub/Sub streaming for user interactions
- **ML-Powered**: BigQuery ML collaborative filtering + Vertex AI AutoML for re-ranking
- **Fast Caching**: Redis (Memorystore) for sub-second responses
- **Graceful Degradation**: Multiple fallback layers ensure reliability

## Architecture Overview

```
User Event → FastAPI → Pub/Sub → BigQuery
                    ↓
                 Redis Cache (hot recommendations)
                    ↓
BigQuery ML + QoE Features → Vertex AI Re-ranking → API Response
```

**Components:**
- **Frontend**: React demo (`frontend/demo.html`) - Single-file visualization with mock data
- **Backend**: FastAPI (`backend/main.py`) - Recommendation + Event APIs
- **Event Streaming**: Pub/Sub for real-time user events and QoE metrics
- **ML Pipeline**: BigQuery ML → Vertex AI AutoML (trained in GCP, not locally)
- **Caching**: Redis (Memorystore) for recommendations and user profiles
- **Analytics**: BigQuery for historical data and model training

## GCP Services Setup

### Required APIs
```bash
gcloud services enable bigquery.googleapis.com
gcloud services enable aiplatform.googleapis.com
gcloud services enable redis.googleapis.com
gcloud services enable pubsub.googleapis.com
gcloud services enable run.googleapis.com
```

### Service Account Setup
```bash
# Create service account
gcloud iam service-accounts create streaming-platform-sa \
  --display-name="Streaming Platform Service Account"

# Grant permissions
gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:streaming-platform-sa@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/bigquery.admin"

gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:streaming-platform-sa@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:streaming-platform-sa@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/pubsub.editor"

# Download key
gcloud iam service-accounts keys create key.json \
  --iam-account=streaming-platform-sa@$GCP_PROJECT_ID.iam.gserviceaccount.com
```

### Redis (Memorystore) Setup
```bash
# Create Redis instance (NOT local Redis for production)
gcloud redis instances create streaming-cache \
  --size=1 \
  --region=us-central1 \
  --tier=basic

# Get connection info
gcloud redis instances describe streaming-cache \
  --region=us-central1 \
  --format="get(host)"
```

### Pub/Sub Topics
```bash
# User events topic
gcloud pubsub topics create user-events

# QoE metrics topic
gcloud pubsub topics create qoe-metrics

# Create subscriptions
gcloud pubsub subscriptions create event-processor \
  --topic=user-events
```

### BigQuery ML Model
```bash
# Run setup script
python scripts/setup_bigquery.py
```

The script creates:
- Dataset: `streaming_data`
- Tables: `user_events`, `movie_metadata`
- ML Model: `recommender_model` (collaborative filtering)

### Vertex AI AutoML
```bash
# Train model in GCP (not locally)
python scripts/setup_vertex_automl.py
```

Training happens in GCP using AutoML Tables with QoE features.

## Quick Start

### Local Development (No GCP Charges)
```bash
# 1. Install dependencies
cd backend
pip install -r requirements.txt

# 2. Start local demo with mock data
python scripts/local_dev.py

# 3. Open frontend demo
# Open frontend/demo.html in browser (uses mock data)
```

### Full GCP Deployment

#### Prerequisites
1. GCP account with billing enabled ($300 free trial available)
2. Project ID: Update `.env` file with your `GCP_PROJECT_ID`
3. Service account key: Download as `key.json` in root directory

#### One-Command Setup
```bash
# Sets up BigQuery, Pub/Sub, Redis, and Vertex AI
python scripts/complete_gcp_setup.py
```

#### Deploy Backend API
```bash
# Deploy to Cloud Run (auto-scaling serverless)
gcloud run deploy streaming-api \
  --source ./backend \
  --region us-central1 \
  --allow-unauthenticated
```

#### Connect Frontend
Update `frontend/demo.html`:
```javascript
const API_ENDPOINT = 'https://your-cloud-run-url.run.app';
```

## Project Structure

```
├── backend/
│   ├── main.py              # FastAPI entry point, event ingestion
│   ├── ml_service.py        # QoE-aware recommendation logic
│   ├── database.py          # Redis abstraction layer
│   └── requirements.txt
├── frontend/
│   ├── demo.html            # Full UI demo (self-contained, mock data)
│   └── src/                 # React app (optional)
├── data/
│   ├── generate_dataset.py  # Synthetic data generator
│   └── clean_*.csv          # Training datasets
├── scripts/
│   ├── complete_gcp_setup.py      # One-command deployment
│   ├── setup_vertex_automl.py     # AutoML training pipeline
│   ├── setup_bigquery.py          # BigQuery setup
│   ├── setup_pubsub_gcp.py        # Pub/Sub configuration
│   └── local_dev.py               # Local testing (no GCP)
├── kafka/                   # Config (includes Redis/BigQuery settings)
│   └── config.py
├── k8s/                     # Optional on-prem Kafka deployment
│   └── kafka/
├── .env                     # Environment variables
├── key.json                 # GCP service account (DO NOT COMMIT)
└── README.md
```

## Cost Optimization

**Free Tier Usage:**
- BigQuery: 1 TB queries/month, 10 GB storage (keep dataset < 1 GB)
- Pub/Sub: 10 GB messages/month
- Cloud Run: 2 million requests/month, auto-scales to zero
- Vertex AI: Use prediction endpoints sparingly (cache results in Redis)

**Production Tips:**
- Use Redis (Memorystore) caching to reduce BigQuery queries (1 hour TTL)
- Stop Vertex AI endpoints when not in use: `gcloud ai endpoints undeploy-model`
- Batch Pub/Sub messages to reduce costs
- Monitor usage: `gcloud billing accounts list`

**Local Development:**
- Use `scripts/local_dev.py` for testing (NO GCP charges)
- Frontend `demo.html` has mock data built-in

## Monitoring & Debugging

**Local Development:**
- Frontend: `frontend/demo.html` (open in browser)
- Backend API: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`
- Redis: `redis-cli` (if running locally)

**GCP Production:**
- Cloud Run logs: GCP Console → Cloud Run → Logs
- BigQuery queries: BigQuery Console → Query History
- Pub/Sub monitoring: Pub/Sub Console → Topics → Metrics
- Vertex AI: AI Platform → Endpoints → Monitoring

## Troubleshooting

**Common Issues:**

1. **"Service account key not found"**
   - Download `key.json` and place in project root
   - Update `GOOGLE_APPLICATION_CREDENTIALS` in `.env`

2. **"BigQuery ML model not found"**
   ```bash
   python scripts/setup_bigquery.py
   ```

3. **"Redis connection failed"**
   - Local: Start Redis with `redis-server`
   - GCP: Use Memorystore private IP, ensure VPC access

4. **"Vertex AI endpoint not found"**
   ```bash
   python scripts/setup_vertex_automl.py
   # Update VERTEX_ENDPOINT_ID in .env
   ```

5. **"Pub/Sub topic doesn't exist"**
   ```bash
   python scripts/setup_pubsub_gcp.py
   ```

**Graceful Degradation:**
The system has multiple fallback layers:
1. Vertex AI fails → Use BigQuery ML recommendations
2. BigQuery fails → Use cached Redis data
3. Cache fails → Return hardcoded popular content

## QoE Optimization Features

The platform adapts recommendations based on Quality of Experience metrics:

**Device Type Optimization**
- Mobile/Tablet: Filters out 4K content, prioritizes lower bitrates
- Desktop/TV: Allows higher quality content

**Bandwidth Adaptation**
- <5 Mbps: SD content (max 720p)
- 5-15 Mbps: HD content (1080p)
- >15 Mbps: 4K content

**Session Length Awareness**
- <30 min: Recommends short content (clips, episodes)
- 30-90 min: Episode-length content
- >90 min: Movies and longer content

**Buffering Rate Response**
- >5% buffering: Reduces quality, recommends cached content

## API Endpoints

**Backend API** (`http://localhost:8000` or Cloud Run URL)

```bash
# Get QoE-optimized recommendations
GET /recommendations?user_id=U1&device_type=mobile&bandwidth=10&limit=5

# Submit user event
POST /events
{
  "user_id": "U1",
  "movie_id": "M101",
  "event_type": "play",
  "rating": 4,
  "device_type": "mobile",
  "bandwidth_mbps": 10
}

# Get user history
GET /history?user_id=U1&limit=10

# Health check
GET /health
```

**Response Format**
```json
{
  "user_id": "U1",
  "recommendations": [
    {
      "movie_id": "M101",
      "title": "Movie Title",
      "score": 4.5,
      "optimal_quality": "HD",
      "estimated_buffer_rate": 0.02
    }
  ],
  "qoe_optimization": {
    "bandwidth_adjusted": true,
    "device_optimized": true
  }
}
```

## Key Implementation Files

**Backend Core:**
- [backend/main.py](backend/main.py) - API entry point, event ingestion
- [backend/ml_service.py](backend/ml_service.py) - QoE-aware recommendation logic
  - `MLRecommendationService.get_qoe_optimized_recommendations()`
- [backend/database.py](backend/database.py) - Redis abstraction layer

**Frontend:**
- [frontend/demo.html](frontend/demo.html) - Full UI demo (self-contained with mock data)

**Setup Scripts:**
- [scripts/complete_gcp_setup.py](scripts/complete_gcp_setup.py) - One-command full deployment
- [scripts/setup_vertex_automl.py](scripts/setup_vertex_automl.py) - AutoML training pipeline
- [scripts/setup_bigquery.py](scripts/setup_bigquery.py) - BigQuery schemas and ML model
- [scripts/local_dev.py](scripts/local_dev.py) - Local testing without GCP

**Configuration:**
- [.env](.env) - Environment variables (update with your GCP project)
- [kafka/config.py](kafka/config.py) - Service configurations (Redis, BigQuery, Vertex)

## Architecture Benefits

- **Real-time**: Pub/Sub enables event streaming with <100ms latency
- **QoE-Optimized**: Adapts recommendations to device and network conditions
- **Scalable**: Cloud Run auto-scales from 0 to 1000+ instances
- **Fast**: Redis caching provides sub-second response times
- **Resilient**: Multiple fallback layers ensure 99.9% availability
- **Cost-Effective**: Pay-per-use model, scales to zero when idle

## Next Steps

1. **Try Local Demo**: `python scripts/local_dev.py` → Open `frontend/demo.html`
2. **Setup GCP**: Update `.env` with your project ID, download `key.json`
3. **Deploy**: Run `python scripts/complete_gcp_setup.py`
4. **Test API**: Use `/recommendations` endpoint with QoE parameters
5. **Monitor**: Check Cloud Run logs and BigQuery usage

## License

MIT License - See LICENSE file for details

## Support

For issues or questions:
- Check [troubleshooting section](#troubleshooting)
- Review GCP quotas and billing
- Ensure all required APIs are enabled
