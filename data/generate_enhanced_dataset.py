"""
Enhanced Synthetic Data Generator for CNAI Streaming Platform
Generates 3000 rows of realistic user events with QoE metadata
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import json

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_enhanced_dataset():
    """Generate comprehensive synthetic dataset with QoE features"""
    
    # Configuration
    num_users = 100
    num_movies = 50
    total_events = 3000
    
    # User profiles
    users = []
    for i in range(1, num_users + 1):
        user_profile = {
            'user_id': f'U{i}',
            'age_group': random.choice(['18-25', '26-35', '36-45', '46-55', '55+']),
            'preferred_genres': random.sample(['Action', 'Romance', 'Sci-Fi', 'Comedy', 'Horror', 'Drama', 'Thriller'], 
                                            random.randint(2, 4)),
            'subscription_tier': random.choice(['basic', 'standard', 'premium']),
            'typical_device': random.choice(['mobile', 'tablet', 'desktop', 'tv']),
            'typical_bandwidth': random.choice([2.5, 5.0, 10.0, 25.0, 50.0])
        }
        users.append(user_profile)
    
    # Movie catalog with QoE metadata
    movies = []
    genres = ['Action', 'Romance', 'Sci-Fi', 'Comedy', 'Horror', 'Drama', 'Thriller', 'Adventure', 'Mystery', 'Fantasy']
    
    for i in range(1, num_movies + 1):
        movie = {
            'movie_id': f'M{i:03d}',
            'title': f'Movie {i}',
            'genre': random.choice(genres),
            'release_year': random.randint(2020, 2024),
            'duration_min': random.randint(90, 180),
            'avg_rating': round(random.uniform(3.0, 5.0), 1),
            'min_bandwidth_mbps': random.choice([2.0, 3.0, 4.0, 5.0, 6.0, 8.0]),
            'supports_4k': random.choice([True, False]),
            'content_size_gb': round(random.uniform(2.0, 15.0), 1),
            'age_rating': random.choice(['G', 'PG', 'PG-13', 'R']),
            'popularity_score': random.randint(1, 100)
        }
        movies.append(movie)
    
    # Generate events
    events = []
    start_date = datetime.now() - timedelta(days=30)
    
    for event_id in range(1, total_events + 1):
        # Select random user and movie
        user = random.choice(users)
        movie = random.choice(movies)
        
        # Generate realistic timestamp
        days_offset = random.randint(0, 30)
        hour = random.choices(
            range(24), 
            weights=[2, 1, 1, 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 20, 16, 12, 8, 6, 4]
        )[0]
        timestamp = start_date + timedelta(days=days_offset, hours=hour, 
                                         minutes=random.randint(0, 59))
        
        # Generate QoE metrics based on user profile and context
        device_type = user['typical_device'] if random.random() < 0.7 else random.choice(['mobile', 'tablet', 'desktop', 'tv'])
        
        # Bandwidth varies by device and time
        base_bandwidth = user['typical_bandwidth']
        if hour in [19, 20, 21]:  # Peak hours
            bandwidth_multiplier = random.uniform(0.6, 0.9)
        else:
            bandwidth_multiplier = random.uniform(0.8, 1.2)
        bandwidth_mbps = round(base_bandwidth * bandwidth_multiplier, 1)
        
        # Session length varies by device and content
        if device_type == 'mobile':
            session_length_min = random.randint(5, 45)
        elif device_type == 'tablet':
            session_length_min = random.randint(15, 90)
        else:  # desktop/tv
            session_length_min = random.randint(30, 180)
        
        # Buffering rate based on bandwidth vs content requirements
        if bandwidth_mbps < movie['min_bandwidth_mbps']:
            buffering_rate = random.uniform(0.05, 0.25)  # High buffering
        elif bandwidth_mbps >= movie['min_bandwidth_mbps'] * 2:
            buffering_rate = random.uniform(0.0, 0.02)   # Low buffering
        else:
            buffering_rate = random.uniform(0.01, 0.08)  # Medium buffering
        
        # Network stability
        network_stability = random.uniform(0.7, 1.0)
        
        # Event type distribution
        event_type = random.choices(
            ['view', 'like', 'dislike', 'share', 'bookmark'],
            weights=[70, 15, 5, 7, 3]
        )[0]
        
        # Rating logic based on user preferences and QoE
        rating = None
        if event_type in ['view', 'like', 'dislike']:
            # Base rating from user preference
            if movie['genre'] in user['preferred_genres']:
                base_rating = random.uniform(3.5, 5.0)
            else:
                base_rating = random.uniform(2.0, 4.0)
            
            # Adjust for QoE
            qoe_adjustment = 0
            if buffering_rate > 0.1:
                qoe_adjustment -= random.uniform(0.5, 1.5)
            if bandwidth_mbps < movie['min_bandwidth_mbps']:
                qoe_adjustment -= random.uniform(0.3, 1.0)
            if session_length_min < movie['duration_min'] * 0.3:
                qoe_adjustment -= random.uniform(0.2, 0.8)
            
            final_rating = max(1, min(5, base_rating + qoe_adjustment))
            rating = round(final_rating)
        
        # Create event record
        event = {
            'event_id': f'E{event_id:06d}',
            'user_id': user['user_id'],
            'movie_id': movie['movie_id'],
            'event_type': event_type,
            'rating': rating,
            'timestamp': timestamp.isoformat(),
            'device_type': device_type,
            'bandwidth_mbps': bandwidth_mbps,
            'session_length_min': session_length_min,
            'buffering_rate': round(buffering_rate, 3),
            'network_stability': round(network_stability, 2),
            'user_age_group': user['age_group'],
            'user_subscription': user['subscription_tier'],
            'movie_genre': movie['genre'],
            'movie_duration': movie['duration_min'],
            'movie_rating': movie['avg_rating'],
            'content_size_gb': movie['content_size_gb'],
            'supports_4k': movie['supports_4k'],
            'hour_of_day': hour,
            'day_of_week': timestamp.weekday() + 1,
            'is_weekend': timestamp.weekday() >= 5
        }
        
        events.append(event)
    
    # Convert to DataFrames
    events_df = pd.DataFrame(events)
    movies_df = pd.DataFrame(movies)
    users_df = pd.DataFrame(users)
    
    return events_df, movies_df, users_df

def save_datasets():
    """Generate and save all datasets"""
    print("🔄 Generating enhanced synthetic dataset...")
    
    events_df, movies_df, users_df = generate_enhanced_dataset()
    
    # Save main dataset
    events_df.to_csv('data/synthetic_dataset_enhanced.csv', index=False)
    print(f"✅ Saved {len(events_df)} events to data/synthetic_dataset_enhanced.csv")
    
    # Save movie metadata
    movies_df.to_csv('data/movie_metadata.csv', index=False)
    print(f"✅ Saved {len(movies_df)} movies to data/movie_metadata.csv")
    
    # Save user profiles
    users_df.to_csv('data/user_profiles.csv', index=False)
    print(f"✅ Saved {len(users_df)} users to data/user_profiles.csv")
    
    # Create simplified version for compatibility
    simple_events = events_df[['user_id', 'movie_id', 'event_type', 'rating', 'timestamp']].copy()
    simple_events.to_csv('data/synthetic_dataset.csv', index=False)
    print(f"✅ Saved simple format to data/synthetic_dataset.csv")
    
    # Print statistics
    print("\n📊 Dataset Statistics:")
    print(f"   • Total events: {len(events_df)}")
    print(f"   • Unique users: {events_df['user_id'].nunique()}")
    print(f"   • Unique movies: {events_df['movie_id'].nunique()}")
    print(f"   • Event types: {list(events_df['event_type'].unique())}")
    print(f"   • Rating distribution: {dict(events_df['rating'].value_counts().sort_index())}")
    print(f"   • Device types: {dict(events_df['device_type'].value_counts())}")
    print(f"   • Average bandwidth: {events_df['bandwidth_mbps'].mean():.1f} Mbps")
    print(f"   • Average buffering rate: {events_df['buffering_rate'].mean():.3f}")
    
    return events_df, movies_df, users_df

if __name__ == "__main__":
    # Create data directory if it doesn't exist
    import os
    os.makedirs('data', exist_ok=True)
    
    # Generate datasets
    events_df, movies_df, users_df = save_datasets()
    
    print("\n🎉 Dataset generation complete!")
    print("Files created:")
    print("  • data/synthetic_dataset_enhanced.csv (full dataset)")
    print("  • data/synthetic_dataset.csv (simple format)")
    print("  • data/movie_metadata.csv")
    print("  • data/user_profiles.csv")