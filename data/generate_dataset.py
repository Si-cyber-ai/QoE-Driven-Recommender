import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import csv

def generate_synthetic_dataset():
    """Generate synthetic streaming dataset: 50 users × 50 movies → 2,500 events"""
    
    # Set random seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    # Generate users and movies
    users = [f"U{i+1}" for i in range(50)]
    movies = [f"M{i+101}" for i in range(50)]
    
    # Movie metadata for more realistic recommendations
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
    
    # Event types with weights
    event_types = ["play", "like", "complete", "pause", "skip"]
    event_weights = [0.4, 0.2, 0.15, 0.15, 0.1]
    
    # Generate events
    events = []
    start_date = datetime.now() - timedelta(days=30)
    
    for user in users:
        # Each user interacts with 15-25 movies on average
        num_movies = random.randint(15, 25)
        user_movies = random.sample(movies, num_movies)
        
        for movie in user_movies:
            # Generate 2-5 events per user-movie pair
            num_events = random.randint(2, 5)
            
            for _ in range(num_events):
                event_type = np.random.choice(event_types, p=event_weights)
                
                # Rating based on event type (more realistic)
                if event_type == "like":
                    rating = random.randint(4, 5)
                elif event_type == "complete":
                    rating = random.randint(3, 5)
                elif event_type == "play":
                    rating = random.randint(2, 5)
                else:
                    rating = random.randint(1, 4)
                
                # Random timestamp within last 30 days
                timestamp = start_date + timedelta(
                    days=random.randint(0, 29),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
                
                events.append({
                    "user_id": user,
                    "movie_id": movie,
                    "event_type": event_type,
                    "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "rating": rating
                })
    
    # Create DataFrame and save to CSV
    df = pd.DataFrame(events)
    df = df.sort_values(['user_id', 'timestamp'])
    
    # Save main dataset
    df.to_csv('data/synthetic_dataset.csv', index=False)
    
    # Create movie metadata file
    movie_metadata = []
    genres = ["Action", "Romance", "Sci-Fi", "Comedy", "Horror", "Drama", "Thriller", "Fantasy"]
    
    for i, movie in enumerate(movies):
        movie_metadata.append({
            "movie_id": movie,
            "title": movie_titles[i],
            "genre": random.choice(genres),
            "release_year": random.randint(2015, 2024),
            "popularity_score": round(random.uniform(1.0, 5.0), 1)
        })
    
    pd.DataFrame(movie_metadata).to_csv('data/movie_metadata.csv', index=False)
    
    print(f"Generated {len(events)} events for {len(users)} users and {len(movies)} movies")
    print(f"Dataset saved to: data/synthetic_dataset.csv")
    print(f"Movie metadata saved to: data/movie_metadata.csv")
    
    # Print sample data
    print("\nSample events:")
    print(df.head(10).to_string(index=False))

if __name__ == "__main__":
    generate_synthetic_dataset()
