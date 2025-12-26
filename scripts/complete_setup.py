#!/usr/bin/env python3
"""
Complete setup script for the streaming platform
Handles both local and GCP deployment scenarios
"""

import os
import subprocess
import sys
import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_prerequisites():
    """Check if required tools are installed"""
    tools = {
        'docker': 'docker --version',
        'gcloud': 'gcloud --version',
        'kubectl': 'kubectl version --client'
    }
    
    missing_tools = []
    for tool, cmd in tools.items():
        try:
            subprocess.run(cmd.split(), capture_output=True, check=True)
            logger.info(f"✅ {tool} is installed")
        except (subprocess.CalledProcessError, FileNotFoundError):
            missing_tools.append(tool)
            logger.warning(f"❌ {tool} is not installed")
    
    return missing_tools

def setup_environment():
    """Set up environment file"""
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists() and env_example.exists():
        logger.info("Creating .env file from template...")
        with open(env_example) as src, open(env_file, 'w') as dst:
            content = src.read()
            dst.write(content)
        logger.info("✅ Created .env file - please update with your GCP project details")
    else:
        logger.info("✅ .env file already exists")

def create_movie_metadata():
    """Create movie metadata CSV if it doesn't exist"""
    metadata_file = Path('data/movie_metadata.csv')
    
    if metadata_file.exists():
        logger.info("✅ Movie metadata already exists")
        return
    
    logger.info("Creating movie metadata...")
    
    movie_titles = [
        "Action Hero", "Romance Story", "Sci-Fi Adventure", "Comedy Night", "Horror House",
        "Drama Life", "Thriller Chase", "Fantasy World", "Documentary Truth", "Animation Fun",
        "Mystery Case", "War Story", "Western Ride", "Musical Dance", "Crime Scene",
        "Adventure Quest", "Family Time", "Sports Victory", "Historical Epic", "Superhero Rise",
        "Space Odyssey", "Love Triangle", "Dark Knight", "Ocean Deep", "Mountain High",
        "City Lights", "Country Roads", "Time Travel", "Alien Contact", "Robot Future",
        "Magic Kingdom", "Pirate Treasure", "Ninja Shadow", "Samurai Honor", "Viking Saga",
        "Dragon Fire", "Wizard School", "Vampire Night", "Zombie Apocalypse", "Ghost Story",
        "Detective Work", "Spy Mission", "Heist Plan", "Racing Speed", "Flying High",
        "Deep Sea", "Jungle Wild", "Desert Storm", "Arctic Cold", "Volcano Heat"
    ]
    
    genres = ["Action", "Romance", "Sci-Fi", "Comedy", "Horror", "Drama", "Thriller", "Fantasy"]
    
    with open(metadata_file, 'w') as f:
        f.write("movie_id,title,genre,release_year,popularity_score\n")
        for i in range(50):
            movie_id = f"M{i+101}"
            title = movie_titles[i]
            genre = genres[i % len(genres)]
            release_year = 2015 + (i % 10)
            popularity_score = round(3.0 + (i % 20) * 0.1, 1)
            
            f.write(f"{movie_id},{title},{genre},{release_year},{popularity_score}\n")
    
    logger.info("✅ Created movie metadata")

def show_deployment_options():
    """Show deployment options to user"""
    print("\n" + "="*60)
    print("🎬 StreamFlix Deployment Options")
    print("="*60)
    print("\n1. 🏠 Local Development (Docker Compose)")
    print("   - Quick setup for testing")
    print("   - All services run locally")
    print("   - Command: python scripts/local_dev.py")
    
    print("\n2. ☁️  Full GCP Deployment")
    print("   - Production-ready setup")
    print("   - Uses GKE, Cloud Run, BigQuery ML")
    print("   - Requires GCP project and billing")
    
    print("\n3. 🔧 Manual Setup")
    print("   - Step-by-step deployment")
    print("   - Full control over configuration")
    
    print("\nRecommended: Start with option 1 for testing")
    print("="*60)

def main():
    logger.info("🎬 StreamFlix Setup Script")
    
    # Check prerequisites
    missing_tools = check_prerequisites()
    if missing_tools:
        logger.warning(f"Missing tools: {', '.join(missing_tools)}")
        logger.info("Please install missing tools before proceeding")
    
    # Setup environment
    setup_environment()
    
    # Create movie metadata
    create_movie_metadata()
    
    # Show deployment options
    show_deployment_options()
    
    logger.info("\n🚀 Setup complete! Choose your deployment option above.")

if __name__ == "__main__":
    main()
