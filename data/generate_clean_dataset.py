import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

def generate_clean_dataset(num_events=3000):
    """Generate a clean dataset compatible with BigQuery"""
    
    # Generate base data
    user_ids = [f"U{i:03d}" for i in range(1, 101)]  # 100 users
    movie_ids = [f"M{i:03d}" for i in range(1, 51)]  # 50 movies
    event_types = ['view', 'like', 'dislike', 'complete', 'skip']
    device_types = ['mobile', 'tablet', 'desktop', 'tv']
    age_groups = ['18-25', '26-35', '36-45', '46-55', '56+']
    subscriptions = ['basic', 'premium', 'family']
    genres = ['Action', 'Comedy', 'Drama', 'Horror', 'Romance', 'Sci-Fi', 'Adventure', 'Documentary']
    
    events = []
    start_date = datetime.now() - timedelta(days=30)
    
    for i in range(num_events):
        user_id = random.choice(user_ids)
        movie_id = random.choice(movie_ids)
        event_type = random.choice(event_types)
        device_type = random.choice(device_types)
        
        # Generate consistent rating based on event type
        if event_type == 'like':
            rating = random.uniform(3.5, 5.0)
        elif event_type == 'dislike':
            rating = random.uniform(1.0, 2.5)
        elif event_type == 'complete':
            rating = random.uniform(3.0, 5.0)
        else:  # view, skip
            rating = random.uniform(2.0, 4.0)
        
        # QoE metrics based on device type
        if device_type == 'mobile':
            bandwidth = random.uniform(2, 20)
            session_length = random.randint(10, 60)
        elif device_type == 'tablet':
            bandwidth = random.uniform(5, 30)
            session_length = random.randint(20, 90)
        elif device_type == 'desktop':
            bandwidth = random.uniform(10, 50)
            session_length = random.randint(30, 180)
        else:  # tv
            bandwidth = random.uniform(15, 60)
            session_length = random.randint(60, 240)
        
        buffering_rate = max(0.001, min(0.3, np.random.exponential(0.05)))
        network_stability = random.uniform(0.7, 1.0)
        
        timestamp = start_date + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        
        movie_duration = random.randint(90, 180)
        movie_rating = random.uniform(2.0, 5.0)
        content_size = random.uniform(1.5, 15.0)
        supports_4k = bandwidth > 25 and device_type in ['desktop', 'tv']
        
        events.append({
            'event_id': f'E{i+1:06d}',
            'user_id': user_id,
            'movie_id': movie_id,
            'event_type': event_type,
            'rating': round(rating, 1),
            'timestamp': timestamp.isoformat(),
            'device_type': device_type,
            'bandwidth_mbps': round(bandwidth, 1),
            'session_length_min': session_length,
            'buffering_rate': round(buffering_rate, 3),
            'network_stability': round(network_stability, 2),
            'user_age_group': random.choice(age_groups),
            'user_subscription': random.choice(subscriptions),
            'movie_genre': random.choice(genres),
            'movie_duration': movie_duration,
            'movie_rating': round(movie_rating, 1),
            'content_size_gb': round(content_size, 1),
            'supports_4k': supports_4k,
            'hour_of_day': timestamp.hour,
            'day_of_week': timestamp.weekday() + 1,
            'is_weekend': timestamp.weekday() >= 5
        })
    
    return pd.DataFrame(events)

def generate_movie_metadata():
    """Generate movie metadata table"""
    movies = []
    genres = ['Action', 'Comedy', 'Drama', 'Horror', 'Romance', 'Sci-Fi', 'Adventure', 'Documentary']
    
    for i in range(1, 51):  # 50 movies
        movies.append({
            'movie_id': f'M{i:03d}',
            'title': f'Movie {i:03d}',
            'genre': random.choice(genres),
            'duration': random.randint(90, 180),
            'rating': round(random.uniform(2.0, 5.0), 1),
            'release_year': random.randint(2015, 2024),
            'content_size_gb': round(random.uniform(1.5, 15.0), 1),
            'supports_4k': random.choice([True, False])
        })
    
    return pd.DataFrame(movies)

if __name__ == "__main__":
    print("Generating clean datasets...")
    
    # Generate user events
    events_df = generate_clean_dataset(3000)
    events_df.to_csv('clean_user_events.csv', index=False)
    print(f"Generated {len(events_df)} user events")
    
    # Generate movie metadata
    metadata_df = generate_movie_metadata()
    metadata_df.to_csv('clean_movie_metadata.csv', index=False)
    print(f"Generated {len(metadata_df)} movie records")
    
    print("Clean datasets saved!")
    print("Files created:")
    print("- data/clean_user_events.csv")
    print("- data/clean_movie_metadata.csv")