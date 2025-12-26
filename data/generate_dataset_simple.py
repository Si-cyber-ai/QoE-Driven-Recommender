import csv
import random
from datetime import datetime, timedelta

def generate_synthetic_dataset():
    """Generate synthetic streaming dataset: 50 users × 50 movies → 2,500 events"""
    
    # Set random seed for reproducibility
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
    event_weights = [40, 20, 15, 15, 10]  # Percentages
    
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
                # Weighted random choice for event type
                rand_num = random.randint(1, 100)
                cumulative = 0
                event_type = "play"
                for i, weight in enumerate(event_weights):
                    cumulative += weight
                    if rand_num <= cumulative:
                        event_type = event_types[i]
                        break
                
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
    
    # Sort events by user and timestamp
    events.sort(key=lambda x: (x['user_id'], x['timestamp']))
    
    # Save main dataset
    with open('data/synthetic_dataset.csv', 'w', newline='') as csvfile:
        fieldnames = ['user_id', 'movie_id', 'event_type', 'timestamp', 'rating']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(events)
    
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
    
    with open('data/movie_metadata.csv', 'w', newline='') as csvfile:
        fieldnames = ['movie_id', 'title', 'genre', 'release_year', 'popularity_score']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(movie_metadata)
    
    print(f"Generated {len(events)} events for {len(users)} users and {len(movies)} movies")
    print(f"Dataset saved to: data/synthetic_dataset.csv")
    print(f"Movie metadata saved to: data/movie_metadata.csv")
    
    # Print sample data
    print("\nSample events:")
    for i, event in enumerate(events[:10]):
        print(f"{event['user_id']},{event['movie_id']},{event['event_type']},{event['timestamp']},{event['rating']}")

if __name__ == "__main__":
    generate_synthetic_dataset()
