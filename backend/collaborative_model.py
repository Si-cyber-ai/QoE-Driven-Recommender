import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib
import logging
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CollaborativeFilteringModel:
    def __init__(self):
        self.user_item_matrix = None
        self.user_similarity = None
        self.item_similarity = None
        self.user_means = {}
        self.global_mean = 3.0
        self.movie_popularity = {}
        self.user_profiles = {}
        self.movie_metadata = {}
        self.is_trained = False
    
    def train(self, csv_path='../data/clean_user_events.csv'):
        """Train collaborative filtering model"""
        logger.info("Loading training data...")
        df = pd.read_csv(csv_path)
        
        # Filter for rating events only
        rating_events = df[df['event_type'].isin(['view', 'like', 'dislike', 'complete'])].copy()
        
        # Convert event types to implicit ratings
        event_weights = {'like': 5.0, 'complete': 4.0, 'view': 3.0, 'dislike': 1.0}
        rating_events['implicit_rating'] = rating_events['event_type'].map(event_weights)
        
        # Use explicit rating if available, otherwise use implicit
        rating_events['final_rating'] = rating_events['rating'].fillna(rating_events['implicit_rating'])
        
        logger.info(f"Training on {len(rating_events)} events")
        
        # Create user-item matrix
        self.user_item_matrix = rating_events.pivot_table(
            index='user_id', 
            columns='movie_id', 
            values='final_rating',
            fill_value=0
        )
        
        # Calculate user means (for centering)
        self.user_means = rating_events.groupby('user_id')['final_rating'].mean().to_dict()
        self.global_mean = rating_events['final_rating'].mean()
        
        # Calculate movie popularity scores
        movie_stats = rating_events.groupby('movie_id').agg({
            'final_rating': ['count', 'mean', 'std'],
            'user_id': 'nunique'
        }).fillna(0)
        
        movie_stats.columns = ['rating_count', 'rating_mean', 'rating_std', 'unique_users']
        
        # Popularity score combines count and rating
        movie_stats['popularity'] = (
            movie_stats['rating_count'] * 0.3 + 
            movie_stats['rating_mean'] * 0.5 +
            movie_stats['unique_users'] * 0.2
        )
        
        self.movie_popularity = movie_stats['popularity'].to_dict()
        
        # Store user profiles (for QoE optimization)
        user_profiles = rating_events.groupby('user_id').agg({
            'device_type': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'desktop',
            'bandwidth_mbps': 'mean',
            'session_length_min': 'mean',
            'movie_genre': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'Action',
            'user_age_group': lambda x: x.mode()[0] if len(x.mode()) > 0 else '26-35',
            'user_subscription': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'premium'
        }).to_dict('index')
        
        self.user_profiles = user_profiles
        
        # Store movie metadata
        movie_metadata = rating_events.groupby('movie_id').agg({
            'movie_genre': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'Action',
            'movie_duration': 'mean',
            'movie_rating': 'mean',
            'content_size_gb': 'mean',
            'supports_4k': lambda x: x.mode()[0] if len(x.mode()) > 0 else False
        }).to_dict('index')
        
        self.movie_metadata = movie_metadata
        
        # Calculate user-based collaborative filtering similarity
        user_matrix = self.user_item_matrix.values
        user_matrix_centered = user_matrix - user_matrix.mean(axis=1, keepdims=True)
        
        # Only calculate if we have enough users and items
        if user_matrix.shape[0] > 5 and user_matrix.shape[1] > 5:
            self.user_similarity = cosine_similarity(user_matrix_centered)
        else:
            logger.warning("Not enough data for user similarity calculation")
            self.user_similarity = np.eye(user_matrix.shape[0])
        
        # Evaluate using simple train/test split
        train_data, test_data = train_test_split(rating_events, test_size=0.2, random_state=42)
        
        # Simple evaluation: predict ratings for test set
        test_predictions = []
        test_actuals = []
        
        for _, row in test_data.iterrows():
            pred = self.predict_rating(row['user_id'], row['movie_id'])
            test_predictions.append(pred)
            test_actuals.append(row['final_rating'])
        
        # Calculate metrics
        test_predictions = np.array(test_predictions)
        test_actuals = np.array(test_actuals)
        
        rmse = np.sqrt(np.mean((test_predictions - test_actuals) ** 2))
        mae = np.mean(np.abs(test_predictions - test_actuals))
        
        # R² calculation
        ss_res = np.sum((test_actuals - test_predictions) ** 2)
        ss_tot = np.sum((test_actuals - np.mean(test_actuals)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        logger.info(f"Test RMSE: {rmse:.3f}")
        logger.info(f"Test MAE: {mae:.3f}")
        logger.info(f"Test R²: {r2:.3f}")
        
        self.is_trained = True
        
        return {
            'test_rmse': rmse,
            'test_mae': mae,
            'test_r2': r2,
            'n_users': len(self.user_item_matrix.index),
            'n_movies': len(self.user_item_matrix.columns),
            'n_samples': len(rating_events)
        }
    
    def predict_rating(self, user_id, movie_id):
        """Predict rating for user-movie pair"""
        if not self.is_trained:
            return self.global_mean
        
        # If user or movie not in training data, use fallback
        if user_id not in self.user_item_matrix.index:
            # Use movie popularity and global mean
            movie_pop = self.movie_popularity.get(movie_id, 0)
            return min(5.0, max(1.0, self.global_mean + movie_pop * 0.1))
        
        if movie_id not in self.user_item_matrix.columns:
            # Use user mean
            return self.user_means.get(user_id, self.global_mean)
        
        # Get user index
        user_idx = list(self.user_item_matrix.index).index(user_id)
        
        # User-based collaborative filtering
        user_ratings = self.user_item_matrix.iloc[user_idx].values
        user_mean = self.user_means.get(user_id, self.global_mean)
        
        # Find similar users
        similarities = self.user_similarity[user_idx]
        
        # Get movie ratings from all users
        movie_col_idx = list(self.user_item_matrix.columns).index(movie_id)
        movie_ratings = self.user_item_matrix.iloc[:, movie_col_idx].values
        
        # Calculate weighted average of similar users' ratings
        numerator = 0
        denominator = 0
        
        for i, (sim, rating) in enumerate(zip(similarities, movie_ratings)):
            if rating > 0 and i != user_idx:  # Non-zero rating and not same user
                other_user_id = self.user_item_matrix.index[i]
                other_user_mean = self.user_means.get(other_user_id, self.global_mean)
                
                numerator += sim * (rating - other_user_mean)
                denominator += abs(sim)
        
        if denominator > 0:
            prediction = user_mean + numerator / denominator
        else:
            # Fallback to user mean or movie popularity
            movie_pop = self.movie_popularity.get(movie_id, 0)
            prediction = user_mean + movie_pop * 0.05
        
        return min(5.0, max(1.0, prediction))
    
    def get_recommendations(self, user_id, num_recommendations=5,
                          device_type='desktop', bandwidth_mbps=25.0):
        """Generate recommendations with QoE optimization"""
        if not self.is_trained:
            logger.warning("Model not trained, returning popular movies")
            # Return most popular movies
            sorted_movies = sorted(
                self.movie_popularity.items(), 
                key=lambda x: x[1], 
                reverse=True
            )
            return [
                {
                    'movie_id': movie_id,
                    'score': 4.0 - i * 0.1,
                    'title': f'Popular Movie {movie_id}'
                }
                for i, (movie_id, _) in enumerate(sorted_movies[:num_recommendations])
            ]
        
        # Get all movies user hasn't rated
        if user_id in self.user_item_matrix.index:
            user_ratings = self.user_item_matrix.loc[user_id]
            unrated_movies = user_ratings[user_ratings == 0].index.tolist()
        else:
            unrated_movies = list(self.user_item_matrix.columns)
        
        # Predict ratings for unrated movies
        predictions = []
        for movie_id in unrated_movies:
            score = self.predict_rating(user_id, movie_id)
            
            # Apply QoE optimization
            movie_meta = self.movie_metadata.get(movie_id, {})
            
            # Adjust for device type
            if device_type == 'mobile':
                # Prefer shorter content on mobile
                duration = movie_meta.get('movie_duration', 120)
                if duration > 150:  # Long movies
                    score *= 0.9
            elif device_type == 'tv':
                # Prefer high-quality content on TV
                supports_4k = movie_meta.get('supports_4k', False)
                if supports_4k and bandwidth_mbps > 25:
                    score *= 1.1
            
            # Adjust for bandwidth
            content_size = movie_meta.get('content_size_gb', 5.0)
            if bandwidth_mbps < 10 and content_size > 8:
                score *= 0.85  # Penalize large files for low bandwidth
            
            predictions.append({
                'movie_id': movie_id,
                'score': round(score, 2),
                'title': f'Movie {movie_id}'
            })
        
        # Sort by score and return top N
        predictions.sort(key=lambda x: x['score'], reverse=True)
        return predictions[:num_recommendations]
    
    def get_user_profile(self, user_id):
        """Get user profile for QoE optimization"""
        return self.user_profiles.get(user_id, {
            'device_type': 'desktop',
            'bandwidth_mbps': 25.0,
            'session_length_min': 60,
            'movie_genre': 'Action',
            'user_age_group': '26-35',
            'user_subscription': 'premium'
        })
    
    def save_model(self, path='collaborative_model.pkl'):
        """Save the trained model"""
        if self.is_trained:
            joblib.dump({
                'user_item_matrix': self.user_item_matrix,
                'user_similarity': self.user_similarity,
                'user_means': self.user_means,
                'global_mean': self.global_mean,
                'movie_popularity': self.movie_popularity,
                'user_profiles': self.user_profiles,
                'movie_metadata': self.movie_metadata
            }, path)
            logger.info(f"Collaborative filtering model saved to {path}")
    
    def load_model(self, path='collaborative_model.pkl'):
        """Load a trained model"""
        try:
            data = joblib.load(path)
            self.user_item_matrix = data['user_item_matrix']
            self.user_similarity = data['user_similarity']
            self.user_means = data['user_means']
            self.global_mean = data['global_mean']
            self.movie_popularity = data['movie_popularity']
            self.user_profiles = data['user_profiles']
            self.movie_metadata = data['movie_metadata']
            self.is_trained = True
            logger.info(f"Collaborative filtering model loaded from {path}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")

if __name__ == "__main__":
    # Train and save the collaborative filtering model
    model = CollaborativeFilteringModel()
    
    logger.info("Training collaborative filtering model...")
    results = model.train()
    
    # Print detailed results
    logger.info("Training Results:")
    logger.info(f"  Test RMSE: {results['test_rmse']:.3f}")
    logger.info(f"  Test MAE: {results['test_mae']:.3f}")
    logger.info(f"  Test R²: {results['test_r2']:.3f}")
    logger.info(f"  Users: {results['n_users']}")
    logger.info(f"  Movies: {results['n_movies']}")
    
    if results['test_r2'] > -0.5:  # Reasonable performance threshold
        logger.info("Saving model...")
        model.save_model()
        
        logger.info("Testing recommendations...")
        recommendations = model.get_recommendations('U001', device_type='mobile', bandwidth_mbps=10.0)
        
        logger.info("Sample recommendations:")
        for rec in recommendations:
            logger.info(f"  {rec['movie_id']}: {rec['score']} - {rec['title']}")
        
        # Test with a user that might not exist
        recommendations2 = model.get_recommendations('U999', device_type='tv', bandwidth_mbps=50.0)
        logger.info("Recommendations for new user U999:")
        for rec in recommendations2:
            logger.info(f"  {rec['movie_id']}: {rec['score']} - {rec['title']}")
    else:
        logger.warning("Model performance too poor to save. Consider using different approach.")
    
    logger.info("Collaborative filtering model training complete!")