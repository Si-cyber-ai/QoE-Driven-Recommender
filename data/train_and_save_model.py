import pandas as pd
import numpy as np
from sklearn.neighbors import NearestNeighbors
import pickle

# Load synthetic dataset
df = pd.read_csv('data/synthetic_dataset.csv')

# Pivot to user-item matrix
user_item_matrix = df.pivot_table(index='user_id', columns='movie_id', values='rating', fill_value=0)

# Train a simple collaborative filtering model
model = NearestNeighbors(metric='cosine', algorithm='brute')
model.fit(user_item_matrix)

# Save the model as a pickle file (Vertex AI expects model.pkl)
with open('data/model.pkl', 'wb') as f:
    pickle.dump(model, f)

print('Model trained and saved as model.pkl')
