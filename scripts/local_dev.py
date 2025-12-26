#!/usr/bin/env python3
"""
Local development script to run the streaming platform without GKE
Uses Docker Compose for local infrastructure
"""

import subprocess
import time
import os
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_command(cmd, cwd=None):
    """Run shell command and return result"""
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.error(f"Command failed: {cmd}")
            logger.error(f"Error: {result.stderr}")
            return False
        return True
    except Exception as e:
        logger.error(f"Error running command {cmd}: {e}")
        return False

def check_docker():
    """Check if Docker is running"""
    return run_command("docker --version")

def start_infrastructure():
    """Start local infrastructure with Docker Compose"""
    logger.info("🚀 Starting local infrastructure...")
    
    if not check_docker():
        logger.error("Docker is not available. Please install Docker Desktop.")
        return False
    
    # Start infrastructure services
    if not run_command("docker-compose up -d zookeeper kafka redis mongodb"):
        return False
    
    logger.info("⏳ Waiting for services to be ready...")
    time.sleep(30)  # Give services time to start
    
    return True

def setup_kafka_topics():
    """Create Kafka topics"""
    logger.info("📝 Creating Kafka topics...")
    
    topics = [
        "user-events",
        "recommendations-updates"
    ]
    
    for topic in topics:
        cmd = f"docker-compose exec kafka kafka-topics --create --topic {topic} --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1"
        run_command(cmd)
    
    logger.info("✅ Kafka topics created")

def start_backend():
    """Start FastAPI backend"""
    logger.info("🔧 Starting backend API...")
    
    # Install dependencies
    if not run_command("pip install -r requirements.txt", cwd="backend"):
        logger.warning("Failed to install backend dependencies")
    
    # Start backend in background
    logger.info("Starting FastAPI server on http://localhost:8000")
    subprocess.Popen([
        sys.executable, "-m", "uvicorn", "main:app", 
        "--host", "0.0.0.0", "--port", "8000", "--reload"
    ], cwd="backend")

def start_frontend():
    """Start React frontend"""
    logger.info("⚛️ Starting React frontend...")
    
    # Install dependencies
    if not run_command("npm install", cwd="frontend"):
        logger.warning("Failed to install frontend dependencies")
    
    # Start frontend in background
    logger.info("Starting React app on http://localhost:3000")
    subprocess.Popen(["npm", "start"], cwd="frontend")

def start_event_processing():
    """Start Kafka consumer for event processing"""
    logger.info("📊 Starting event consumer...")
    
    # Start consumer in background
    subprocess.Popen([sys.executable, "consumer.py"], cwd="kafka")
    
    time.sleep(5)
    
    # Start producer to simulate events
    logger.info("🎬 Starting event producer...")
    subprocess.Popen([sys.executable, "producer.py"], cwd="kafka")

def main():
    """Main function to start the entire platform locally"""
    logger.info("🎬 Starting StreamFlix Local Development Environment")
    
    # Check environment
    if not os.path.exists(".env"):
        logger.info("Creating .env file from template...")
        run_command("cp .env.example .env")
    
    # Start infrastructure
    if not start_infrastructure():
        logger.error("Failed to start infrastructure")
        return
    
    # Setup Kafka topics
    setup_kafka_topics()
    
    # Start services
    start_backend()
    time.sleep(5)
    
    start_frontend()
    time.sleep(5)
    
    start_event_processing()
    
    logger.info("🎉 StreamFlix is running!")
    logger.info("📱 Frontend: http://localhost:3000")
    logger.info("🔧 Backend API: http://localhost:8000")
    logger.info("📊 API Docs: http://localhost:8000/docs")
    
    logger.info("Press Ctrl+C to stop all services")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("🛑 Stopping services...")
        run_command("docker-compose down")

if __name__ == "__main__":
    main()
