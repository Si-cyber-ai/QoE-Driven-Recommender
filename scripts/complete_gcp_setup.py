"""
Complete GCP Setup Script for CNAI Streaming Recommendation Platform
Orchestrates setup of all GCP services: BigQuery, Redis, Pub/Sub, Vertex AI
"""

import os
import sys
import logging
import subprocess
import time
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CompleteGCPSetup:
    def __init__(self, project_id: str, region: str = 'us-central1'):
        self.project_id = project_id
        self.region = region
        self.setup_results = {}
        
    def print_header(self, title: str):
        """Print formatted section header"""
        logger.info("\n" + "=" * 70)
        logger.info(f"  {title}")
        logger.info("=" * 70 + "\n")
    
    def check_prerequisites(self) -> bool:
        """Check if all prerequisites are met"""
        self.print_header("Checking Prerequisites")
        
        # Check gcloud CLI
        try:
            result = subprocess.run(['gcloud', 'version'], capture_output=True, text=True)
            logger.info("✓ gcloud CLI is installed")
        except FileNotFoundError:
            logger.error("❌ gcloud CLI not found. Install from: https://cloud.google.com/sdk/docs/install")
            return False
        
        # Check authentication
        try:
            result = subprocess.run(
                ['gcloud', 'auth', 'list', '--filter=status:ACTIVE', '--format=value(account)'],
                capture_output=True, text=True, check=True
            )
            if result.stdout.strip():
                logger.info(f"✓ Authenticated as: {result.stdout.strip()}")
            else:
                logger.warning("⚠️  No active authentication found")
                logger.info("Run: gcloud auth login")
                return False
        except subprocess.CalledProcessError:
            logger.error("❌ Authentication check failed")
            return False
        
        # Check Python packages
        required_packages = ['google-cloud-bigquery', 'google-cloud-aiplatform', 'google-cloud-pubsub', 'redis']
        missing_packages = []
        
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            logger.warning(f"⚠️  Missing Python packages: {', '.join(missing_packages)}")
            logger.info(f"Install with: pip install {' '.join(missing_packages)}")
            return False
        
        logger.info("✓ All Python packages installed")
        
        # Check project ID
        try:
            result = subprocess.run(
                ['gcloud', 'config', 'get-value', 'project'],
                capture_output=True, text=True, check=True
            )
            current_project = result.stdout.strip()
            if current_project != self.project_id:
                logger.warning(f"⚠️  Current project ({current_project}) differs from specified ({self.project_id})")
                logger.info(f"Setting project: gcloud config set project {self.project_id}")
                subprocess.run(['gcloud', 'config', 'set', 'project', self.project_id], check=True)
        except subprocess.CalledProcessError:
            logger.error("❌ Failed to check/set project")
            return False
        
        logger.info(f"✓ Using project: {self.project_id}")
        return True
    
    def enable_apis(self) -> bool:
        """Enable all required GCP APIs"""
        self.print_header("Enabling GCP APIs")
        
        apis = [
            'bigquery.googleapis.com',
            'aiplatform.googleapis.com',
            'redis.googleapis.com',
            'pubsub.googleapis.com',
            'run.googleapis.com',
            'compute.googleapis.com',
            'vpcaccess.googleapis.com'
        ]
        
        logger.info(f"Enabling {len(apis)} APIs...")
        
        cmd = ['gcloud', 'services', 'enable'] + apis + [f'--project={self.project_id}']
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info("✓ All APIs enabled successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to enable APIs: {e.stderr}")
            return False
    
    def setup_bigquery(self) -> bool:
        """Setup BigQuery dataset and tables"""
        self.print_header("Setting Up BigQuery")
        
        try:
            logger.info("Running BigQuery setup script...")
            result = subprocess.run(
                [sys.executable, 'scripts/setup_bigquery.py'],
                env={**os.environ, 'GCP_PROJECT_ID': self.project_id},
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info("✓ BigQuery setup completed")
                self.setup_results['bigquery'] = 'success'
                return True
            else:
                logger.error(f"❌ BigQuery setup failed: {result.stderr}")
                self.setup_results['bigquery'] = 'failed'
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ BigQuery setup timed out")
            self.setup_results['bigquery'] = 'timeout'
            return False
        except Exception as e:
            logger.error(f"❌ BigQuery setup error: {e}")
            self.setup_results['bigquery'] = 'error'
            return False
    
    def setup_redis(self) -> bool:
        """Setup Memorystore for Redis"""
        self.print_header("Setting Up Memorystore for Redis")
        
        try:
            logger.info("Running Redis setup script...")
            logger.info("⏳ This may take 3-5 minutes...")
            
            result = subprocess.run(
                [sys.executable, 'scripts/setup_redis_gcp.py'],
                env={**os.environ, 'GCP_PROJECT_ID': self.project_id, 'GCP_REGION': self.region},
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes
            )
            
            if result.returncode == 0:
                logger.info("✓ Redis setup completed")
                self.setup_results['redis'] = 'success'
                return True
            else:
                logger.warning(f"⚠️  Redis setup warning: {result.stderr}")
                # Redis might already exist, which is OK
                if "already exists" in result.stderr.lower():
                    logger.info("✓ Redis instance already exists")
                    self.setup_results['redis'] = 'already_exists'
                    return True
                self.setup_results['redis'] = 'failed'
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ Redis setup timed out")
            self.setup_results['redis'] = 'timeout'
            return False
        except Exception as e:
            logger.error(f"❌ Redis setup error: {e}")
            self.setup_results['redis'] = 'error'
            return False
    
    def setup_pubsub(self) -> bool:
        """Setup Pub/Sub topics and subscriptions"""
        self.print_header("Setting Up Pub/Sub")
        
        try:
            logger.info("Running Pub/Sub setup script...")
            result = subprocess.run(
                [sys.executable, 'scripts/setup_pubsub_gcp.py'],
                env={**os.environ, 'GCP_PROJECT_ID': self.project_id},
                capture_output=True,
                text=True,
                timeout=180
            )
            
            if result.returncode == 0:
                logger.info("✓ Pub/Sub setup completed")
                self.setup_results['pubsub'] = 'success'
                return True
            else:
                logger.error(f"❌ Pub/Sub setup failed: {result.stderr}")
                self.setup_results['pubsub'] = 'failed'
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ Pub/Sub setup timed out")
            self.setup_results['pubsub'] = 'timeout'
            return False
        except Exception as e:
            logger.error(f"❌ Pub/Sub setup error: {e}")
            self.setup_results['pubsub'] = 'error'
            return False
    
    def setup_vertex_ai(self, skip_training: bool = True) -> bool:
        """Setup Vertex AI (optionally skip model training)"""
        self.print_header("Setting Up Vertex AI AutoML")
        
        if skip_training:
            logger.info("⏭️  Skipping Vertex AI training (takes 1-4 hours)")
            logger.info("   To train model later, run: python scripts/setup_vertex_automl.py")
            self.setup_results['vertex_ai'] = 'skipped'
            return True
        
        try:
            logger.info("Running Vertex AI setup script...")
            logger.info("⏳ This will take 1-4 hours...")
            logger.info("   You can monitor progress in GCP Console:")
            logger.info(f"   https://console.cloud.google.com/vertex-ai/training/training-pipelines?project={self.project_id}")
            
            result = subprocess.run(
                [sys.executable, 'scripts/setup_vertex_automl.py'],
                env={**os.environ, 'GCP_PROJECT_ID': self.project_id, 'GCP_REGION': self.region},
                capture_output=True,
                text=True,
                timeout=18000  # 5 hours
            )
            
            if result.returncode == 0:
                logger.info("✓ Vertex AI setup completed")
                self.setup_results['vertex_ai'] = 'success'
                return True
            else:
                logger.error(f"❌ Vertex AI setup failed: {result.stderr}")
                self.setup_results['vertex_ai'] = 'failed'
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("❌ Vertex AI setup timed out")
            self.setup_results['vertex_ai'] = 'timeout'
            return False
        except Exception as e:
            logger.error(f"❌ Vertex AI setup error: {e}")
            self.setup_results['vertex_ai'] = 'error'
            return False
    
    def create_summary_file(self):
        """Create setup summary file"""
        summary = f"""# GCP Setup Summary
Project ID: {self.project_id}
Region: {self.region}
Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}

## Setup Results

"""
        for service, status in self.setup_results.items():
            emoji = "✅" if status in ['success', 'already_exists'] else "⏭️" if status == 'skipped' else "❌"
            summary += f"- {emoji} **{service.replace('_', ' ').title()}**: {status}\n"
        
        summary += f"""
## Environment Variables

Add these to your `.env` file or export them:

```bash
export GCP_PROJECT_ID={self.project_id}
export GCP_REGION={self.region}
export GOOGLE_APPLICATION_CREDENTIALS=./key.json
```

## Next Steps

1. **Update Backend Configuration**:
   - Get Redis host: `gcloud redis instances describe streaming-cache --region={self.region} --format="value(host)"`
   - Update `kafka/config.py` with Redis host

2. **Test Backend Locally**:
   ```bash
   cd backend
   python main.py
   ```

3. **Deploy to Cloud Run**:
   ```bash
   gcloud run deploy streaming-api --source ./backend --region {self.region}
   ```

4. **Update Frontend**:
   - Edit `frontend/demo.html`
   - Set `API_ENDPOINT` to your Cloud Run URL

5. **Train Vertex AI Model** (if skipped):
   ```bash
   python scripts/setup_vertex_automl.py
   ```

## Useful Commands

- View BigQuery datasets: `bq ls`
- View Redis instances: `gcloud redis instances list`
- View Pub/Sub topics: `gcloud pubsub topics list`
- View Cloud Run services: `gcloud run services list`

## Resources

- [GCP Console]({f"https://console.cloud.google.com/home/dashboard?project={self.project_id}"})
- [BigQuery Console](https://console.cloud.google.com/bigquery)
- [Vertex AI Console](https://console.cloud.google.com/vertex-ai)
- [Cloud Run Console](https://console.cloud.google.com/run)
"""
        
        with open('GCP_SETUP_SUMMARY.md', 'w') as f:
            f.write(summary)
        
        logger.info("\n✓ Created GCP_SETUP_SUMMARY.md")
    
    def run_complete_setup(self, skip_vertex_training: bool = True):
        """Run complete GCP setup"""
        start_time = time.time()
        
        self.print_header("CNAI Streaming Platform - Complete GCP Setup")
        logger.info(f"Project: {self.project_id}")
        logger.info(f"Region: {self.region}")
        logger.info(f"Skip Vertex AI Training: {skip_vertex_training}\n")
        
        # Step 1: Prerequisites
        if not self.check_prerequisites():
            logger.error("❌ Prerequisites not met. Please fix and try again.")
            return False
        
        # Step 2: Enable APIs
        if not self.enable_apis():
            logger.error("❌ Failed to enable APIs")
            return False
        
        # Step 3: Setup BigQuery
        self.setup_bigquery()
        
        # Step 4: Setup Redis
        self.setup_redis()
        
        # Step 5: Setup Pub/Sub
        self.setup_pubsub()
        
        # Step 6: Setup Vertex AI
        self.setup_vertex_ai(skip_training=skip_vertex_training)
        
        # Create summary
        self.create_summary_file()
        
        # Final summary
        elapsed_time = time.time() - start_time
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        
        self.print_header("Setup Complete!")
        logger.info(f"⏱️  Total time: {minutes}m {seconds}s")
        logger.info("\n📋 Setup Results:")
        for service, status in self.setup_results.items():
            emoji = "✅" if status in ['success', 'already_exists'] else "⏭️" if status == 'skipped' else "❌"
            logger.info(f"  {emoji} {service.replace('_', ' ').title()}: {status}")
        
        logger.info("\n📄 Detailed summary saved to: GCP_SETUP_SUMMARY.md")
        logger.info("\n🚀 Your CNAI Streaming Platform is ready!")
        
        return True

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Complete GCP Setup for CNAI Streaming Platform')
    parser.add_argument('--project-id', help='GCP Project ID', default=os.getenv('GCP_PROJECT_ID'))
    parser.add_argument('--region', help='GCP Region', default=os.getenv('GCP_REGION', 'us-central1'))
    parser.add_argument('--train-vertex', action='store_true', help='Train Vertex AI model (takes 1-4 hours)')
    
    args = parser.parse_args()
    
    if not args.project_id:
        logger.error("❌ Project ID required. Set GCP_PROJECT_ID or use --project-id")
        sys.exit(1)
    
    setup = CompleteGCPSetup(args.project_id, args.region)
    success = setup.run_complete_setup(skip_vertex_training=not args.train_vertex)
    
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
