import pandas as pd
import numpy as np
from sklearn.neighbors import KNeighborsRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_squared_error, r2_score
import joblib
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LocalMLModel:
    def __init__(self):
        # Use KNN with optimal parameters to prevent overfitting
        self.model = KNeighborsRegressor(n_neighbors=15, weights='distance', metric='euclidean')
        self.scaler = StandardScaler()  # KNN needs feature scaling
        self.user_encoder = LabelEncoder()
        self.movie_encoder = LabelEncoder()
        self.device_encoder = LabelEncoder()
        self.genre_encoder = LabelEncoder()
        self.age_encoder = LabelEncoder()
        self.subscription_encoder = LabelEncoder()
        self.is_trained = False
    
    def prepare_features(self, df):
        """Prepare features for ML model"""
        features = df.copy()
        
        # Encode categorical variables
        features['user_id_encoded'] = self.user_encoder.fit_transform(features['user_id'])
        features['movie_id_encoded'] = self.movie_encoder.fit_transform(features['movie_id'])
        features['device_type_encoded'] = self.device_encoder.fit_transform(features['device_type'])
        features['movie_genre_encoded'] = self.genre_encoder.fit_transform(features['movie_genre'])
        features['user_age_group_encoded'] = self.age_encoder.fit_transform(features['user_age_group'])
        features['user_subscription_encoded'] = self.subscription_encoder.fit_transform(features['user_subscription'])
        
        # Select numeric features
        numeric_features = [
            'user_id_encoded', 'movie_id_encoded', 'device_type_encoded',
            'movie_genre_encoded', 'user_age_group_encoded', 'user_subscription_encoded',
            'bandwidth_mbps', 'session_length_min', 'buffering_rate',
            'network_stability', 'movie_duration', 'movie_rating',
            'content_size_gb', 'hour_of_day', 'day_of_week'
        ]
        
        # Add boolean features as integers
        features['supports_4k_int'] = features['supports_4k'].astype(int)
        features['is_weekend_int'] = features['is_weekend'].astype(int)
        
        numeric_features.extend(['supports_4k_int', 'is_weekend_int'])
        
        return features[numeric_features]
    
    def train(self, csv_path='data/clean_user_events.csv'):
        """Train the model on user events data"""
        logger.info("Loading training data...")
        df = pd.read_csv(csv_path)
        
        # Filter for rating events only
        rating_events = df[df['event_type'].isin(['view', 'like', 'dislike', 'complete'])].copy()
        
        logger.info(f"Training on {len(rating_events)} events")
        
        # Prepare features
        X = self.prepare_features(rating_events)
        y = rating_events['rating'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.3, random_state=42, stratify=None  # Larger test set
        )
        
        # Scale features for KNN
        logger.info("Scaling features for KNN...")
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train KNN model
        logger.info("Training KNN model...")
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate with cross-validation to prevent overfitting
        cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5, scoring='r2')
        
        # Test set evaluation
        y_train_pred = self.model.predict(X_train_scaled)
        y_test_pred = self.model.predict(X_test_scaled)
        
        train_score = r2_score(y_train, y_train_pred)
        test_score = r2_score(y_test, y_test_pred)
        train_rmse = np.sqrt(mean_squared_error(y_train, y_train_pred))
        test_rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
        
        logger.info(f"Cross-validation R² score: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")
        logger.info(f"Training R² score: {train_score:.3f}")
        logger.info(f"Test R² score: {test_score:.3f}")
        logger.info(f"Training RMSE: {train_rmse:.3f}")
        logger.info(f"Test RMSE: {test_rmse:.3f}")
        
        self.is_trained = True
        
        return {
            'cv_score_mean': cv_scores.mean(),
            'cv_score_std': cv_scores.std(),
            'train_score': train_score,
            'test_score': test_score,
            'train_rmse': train_rmse,
            'test_rmse': test_rmse,
            'n_samples': len(rating_events)
        }
    
    def predict_rating(self, user_id, movie_id, device_type='desktop', 
                      bandwidth_mbps=25.0, session_length_min=60,
                      buffering_rate=0.05, network_stability=0.9):
        """Predict rating for a user-movie pair with QoE context"""
        if not self.is_trained:
            logger.warning("Model not trained yet")
            return 3.0  # Default rating
        
        # Get movie metadata (mock for now)
        movie_features = self._get_movie_features(movie_id)
        user_features = self._get_user_features(user_id)
        
        # Create feature vector
        import datetime
        now = datetime.datetime.now()
        
        try:
            feature_dict = {
                'user_id': user_id,
                'movie_id': movie_id,
                'device_type': device_type,
                'movie_genre': movie_features.get('genre', 'Action'),
                'user_age_group': user_features.get('age_group', '26-35'),
                'user_subscription': user_features.get('subscription', 'premium'),
                'bandwidth_mbps': bandwidth_mbps,
                'session_length_min': session_length_min,
                'buffering_rate': buffering_rate,
                'network_stability': network_stability,
                'movie_duration': movie_features.get('duration', 120),
                'movie_rating': movie_features.get('rating', 3.5),
                'content_size_gb': movie_features.get('content_size_gb', 5.0),
                'supports_4k': movie_features.get('supports_4k', False),
                'hour_of_day': now.hour,
                'day_of_week': now.weekday() + 1,
                'is_weekend': now.weekday() >= 5
            }
            
            # Create DataFrame for transformation
            feature_df = pd.DataFrame([feature_dict])
            X = self.prepare_features(feature_df)
            
            # Scale features for prediction
            X_scaled = self.scaler.transform(X)
            
            # Predict
            prediction = self.model.predict(X_scaled)[0]
            return max(1.0, min(5.0, prediction))  # Clamp to valid rating range
            
        except Exception as e:
            logger.error(f"Error in prediction: {e}")
            return 3.0  # Fallback rating
    
    def _get_movie_features(self, movie_id):
        """Get movie features (mock implementation)"""
        # In a real implementation, this would query the movie metadata
        return {
            'genre': 'Action',
            'duration': 120,
            'rating': 3.5,
            'content_size_gb': 5.0,
            'supports_4k': True
        }
    
    def _get_user_features(self, user_id):
        """Get user features (mock implementation)"""
        return {
            'age_group': '26-35',
            'subscription': 'premium'
        }
    
    def get_recommendations(self, user_id, num_recommendations=5,
                          device_type='desktop', bandwidth_mbps=25.0):
        """Generate recommendations for a user"""
        if not self.is_trained:
            logger.warning("Model not trained, returning mock recommendations")
            return [
                {'movie_id': f'M{i:03d}', 'score': 4.0 - i*0.1, 
                 'title': f'Movie {i:03d}'}
                for i in range(1, num_recommendations + 1)
            ]
        
        # Generate candidates (all movies not seen by user)
        candidates = [f'M{i:03d}' for i in range(1, 51)]  # 50 movies
        
        recommendations = []
        for movie_id in candidates[:20]:  # Limit candidates for speed
            score = self.predict_rating(
                user_id, movie_id, device_type, bandwidth_mbps
            )
            recommendations.append({
                'movie_id': movie_id,
                'score': round(score, 2),
                'title': f'Movie {movie_id}'
            })
        
        # Sort by score and return top N
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:num_recommendations]
    
    def save_model(self, path='backend/local_ml_model.pkl'):
        """Save the trained model"""
        if self.is_trained:
            joblib.dump({
                'model': self.model,
                'scaler': self.scaler,
                'user_encoder': self.user_encoder,
                'movie_encoder': self.movie_encoder,
                'device_encoder': self.device_encoder,
                'genre_encoder': self.genre_encoder,
                'age_encoder': self.age_encoder,
                'subscription_encoder': self.subscription_encoder
            }, path)
            logger.info(f"Model saved to {path}")
    
    def load_model(self, path='backend/local_ml_model.pkl'):
        """Load a trained model"""
        try:
            data = joblib.load(path)
            self.model = data['model']
            self.scaler = data.get('scaler', StandardScaler())  # Backward compatibility
            self.user_encoder = data['user_encoder']
            self.movie_encoder = data['movie_encoder']
            self.device_encoder = data['device_encoder']
            self.genre_encoder = data['genre_encoder']
            self.age_encoder = data['age_encoder']
            self.subscription_encoder = data['subscription_encoder']
            self.is_trained = True
            logger.info(f"Model loaded from {path}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")

if __name__ == "__main__":
    # Train and save the model
    model = LocalMLModel()
    
    logger.info("Training KNN ML model...")
    results = model.train()
    
    # Print detailed results
    logger.info("Training Results:")
    logger.info(f"  Cross-validation R²: {results['cv_score_mean']:.3f} ± {results['cv_score_std']:.3f}")
    logger.info(f"  Test R²: {results['test_score']:.3f}")
    logger.info(f"  Test RMSE: {results['test_rmse']:.3f}")
    
    if results['test_score'] > 0.1:  # Only save if model is performing reasonably
        logger.info("Saving model...")
        model.save_model()
        
        logger.info("Testing recommendations...")
        recommendations = model.get_recommendations('U001', device_type='mobile', bandwidth_mbps=10.0)
        
        logger.info("Sample recommendations:")
        for rec in recommendations:
            logger.info(f"  {rec['movie_id']}: {rec['score']} - {rec['title']}")
    else:
        logger.warning("Model performance too poor to save. Consider using more data or different approach.")
    
    logger.info("KNN ML model training complete!")