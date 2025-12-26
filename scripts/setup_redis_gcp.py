"""
Google Cloud Memorystore for Redis Setup
Provisions and configures Redis cache for streaming recommendations
"""

import os
import sys
import subprocess
import logging
import time
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RedisGCPSetup:
    def __init__(self, project_id: str, region: str = 'us-central1'):
        self.project_id = project_id
        self.region = region
        self.instance_name = "streaming-cache"
        self.network = "default"
        
    def check_gcloud_cli(self):
        """Check if gcloud CLI is installed"""
        try:
            result = subprocess.run(['gcloud', 'version'], capture_output=True, text=True)
            logger.info("✓ gcloud CLI is installed")
            return True
        except FileNotFoundError:
            logger.error("❌ gcloud CLI not found. Install it from: https://cloud.google.com/sdk/docs/install")
            return False
    
    def enable_redis_api(self):
        """Enable Redis API"""
        logger.info("Enabling Cloud Memorystore for Redis API...")
        
        cmd = [
            'gcloud', 'services', 'enable',
            'redis.googleapis.com',
            f'--project={self.project_id}'
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info("✓ Redis API enabled")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to enable API: {e.stderr}")
            return False
    
    def check_existing_instance(self):
        """Check if Redis instance already exists"""
        logger.info(f"Checking for existing Redis instance: {self.instance_name}")
        
        cmd = [
            'gcloud', 'redis', 'instances', 'describe',
            self.instance_name,
            f'--region={self.region}',
            f'--project={self.project_id}',
            '--format=json'
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            instance_info = json.loads(result.stdout)
            logger.info(f"✓ Found existing instance: {instance_info.get('name')}")
            return instance_info
        except subprocess.CalledProcessError:
            logger.info("No existing instance found")
            return None
    
    def create_redis_instance(self, tier: str = 'basic', size_gb: int = 1):
        """
        Create Memorystore for Redis instance
        
        Tiers:
        - basic: Single zone, no replication (cheaper, good for dev/test)
        - standard-ha: Multi-zone with replication (production)
        
        Size: 1-300 GB
        """
        logger.info(f"Creating Redis instance: {self.instance_name}")
        logger.info(f"  Tier: {tier}")
        logger.info(f"  Size: {size_gb} GB")
        logger.info(f"  Region: {self.region}")
        logger.info("⏳ This typically takes 3-5 minutes...")
        
        cmd = [
            'gcloud', 'redis', 'instances', 'create',
            self.instance_name,
            f'--region={self.region}',
            f'--tier={tier}',
            f'--size={size_gb}',
            '--redis-version=redis_6_x',
            f'--network={self.network}',
            f'--project={self.project_id}'
        ]
        
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info("✓ Redis instance created successfully!")
            
            # Wait a moment for instance to be ready
            time.sleep(10)
            
            return self.get_instance_details()
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to create instance: {e.stderr}")
            return None
    
    def get_instance_details(self):
        """Get Redis instance connection details"""
        logger.info("Fetching instance details...")
        
        cmd = [
            'gcloud', 'redis', 'instances', 'describe',
            self.instance_name,
            f'--region={self.region}',
            f'--project={self.project_id}',
            '--format=json'
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            instance_info = json.loads(result.stdout)
            
            host = instance_info.get('host')
            port = instance_info.get('port', 6379)
            
            logger.info("\n" + "=" * 50)
            logger.info("Redis Instance Details:")
            logger.info("=" * 50)
            logger.info(f"Name: {instance_info.get('name')}")
            logger.info(f"Host: {host}")
            logger.info(f"Port: {port}")
            logger.info(f"Tier: {instance_info.get('tier')}")
            logger.info(f"Size: {instance_info.get('memorySizeGb')} GB")
            logger.info(f"Redis Version: {instance_info.get('redisVersion')}")
            logger.info(f"State: {instance_info.get('state')}")
            logger.info("=" * 50)
            
            return {
                'host': host,
                'port': port,
                'instance_info': instance_info
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to get instance details: {e.stderr}")
            return None
    
    def configure_vpc_access(self):
        """Configure VPC access for Cloud Run / GKE"""
        logger.info("\n📝 VPC Configuration Notes:")
        logger.info("=" * 50)
        logger.info("To connect from Cloud Run:")
        logger.info("1. Create VPC Connector:")
        logger.info(f"   gcloud compute networks vpc-access connectors create redis-connector \\")
        logger.info(f"     --region={self.region} \\")
        logger.info(f"     --network={self.network} \\")
        logger.info(f"     --range=10.8.0.0/28")
        logger.info("")
        logger.info("2. Deploy Cloud Run with VPC connector:")
        logger.info(f"   gcloud run deploy streaming-api \\")
        logger.info(f"     --vpc-connector=redis-connector \\")
        logger.info(f"     --set-env-vars REDIS_HOST=<host>,REDIS_PORT=6379")
        logger.info("")
        logger.info("For GKE: No additional config needed if in same VPC")
        logger.info("=" * 50)
    
    def create_env_file(self, host: str, port: int = 6379):
        """Create .env file with Redis configuration"""
        env_content = f"""# Redis Configuration (Memorystore)
REDIS_HOST={host}
REDIS_PORT={port}
REDIS_DB=0

# GCP Configuration
GCP_PROJECT_ID={self.project_id}
GCP_REGION={self.region}
"""
        
        env_file = '.env.redis'
        with open(env_file, 'w') as f:
            f.write(env_content)
        
        logger.info(f"\n✓ Created {env_file} with Redis configuration")
        logger.info(f"  Source it with: source {env_file}")
    
    def setup_complete(self):
        """Run complete Redis setup"""
        logger.info("=" * 50)
        logger.info("Google Cloud Memorystore for Redis Setup")
        logger.info("=" * 50)
        
        # Check prerequisites
        if not self.check_gcloud_cli():
            return False
        
        # Enable API
        if not self.enable_redis_api():
            return False
        
        # Check for existing instance
        existing = self.check_existing_instance()
        
        if existing:
            logger.info("\n✓ Using existing Redis instance")
            details = self.get_instance_details()
        else:
            # Create new instance
            logger.info("\n📦 Creating new Redis instance...")
            details = self.create_redis_instance(tier='basic', size_gb=1)
        
        if not details:
            logger.error("❌ Failed to setup Redis")
            return False
        
        # Configure VPC access
        self.configure_vpc_access()
        
        # Create env file
        self.create_env_file(details['host'], details['port'])
        
        logger.info("\n" + "=" * 50)
        logger.info("✅ Redis Setup Complete!")
        logger.info("=" * 50)
        logger.info("\nNext Steps:")
        logger.info("1. Update your backend/main.py to use REDIS_HOST environment variable")
        logger.info("2. For Cloud Run, create VPC connector (see notes above)")
        logger.info("3. Test connection from your application")
        logger.info("\n💡 Tip: Redis is accessible only from within your VPC")
        logger.info("   Use Cloud Shell or GCE instance to test connection:")
        logger.info(f"   redis-cli -h {details['host']} -p {details['port']} ping")
        
        return True

def main():
    # Get project ID
    project_id = os.getenv('GCP_PROJECT_ID')
    
    if not project_id:
        logger.error("❌ GCP_PROJECT_ID environment variable not set")
        logger.info("Set it using: export GCP_PROJECT_ID=your-project-id")
        sys.exit(1)
    
    # Get region (optional)
    region = os.getenv('GCP_REGION', 'us-central1')
    
    logger.info(f"Project: {project_id}")
    logger.info(f"Region: {region}\n")
    
    # Run setup
    setup = RedisGCPSetup(project_id, region)
    success = setup.setup_complete()
    
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
