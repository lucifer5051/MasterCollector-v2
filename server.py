import os
import json
import pandas as pd
import numpy as np
from flask import Flask, request, jsonify, render_template, abort
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)
# Add CORS specifically for localhost origin (and 127.0.0.1)
CORS(app, origins=["http://localhost:5000", "http://127.0.0.1:5000"])

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["100 per minute"],
    storage_uri="memory://"
)

DATA_DIR = 'data/ml-latest-small'
STATIC_DATA_DIR = 'static/data'

MOVIES_PATH = os.path.join(DATA_DIR, 'movies.csv')
RATINGS_PATH = os.path.join(DATA_DIR, 'ratings.csv')

movies_df = None
ratings_df = None
user_item_matrix = None
genre_map = {}
posters = {}
media_tags = {}

def load_data():
    global movies_df, ratings_df, user_item_matrix
    global genre_map, posters, media_tags
    
    if not os.path.exists(MOVIES_PATH):
        raise Exception("MovieLens data missing.")
        
    movies_df = pd.read_csv(MOVIES_PATH)
    ratings_df = pd.read_csv(RATINGS_PATH)
    
    # 1. Load Oscar Winners database
    oscar_path = os.path.join(STATIC_DATA_DIR, 'oscar_winners.json')
    oscar_titles = []
    if os.path.exists(oscar_path):
        with open(oscar_path, 'r') as f:
            oscar_titles = json.load(f)
            
    # 2. Assign Oscar flag by substring match (ignoring years like '(1994)')
    def check_oscar(title):
        clean_title = title.split(' (')[0].lower()
        for osc in oscar_titles:
            if osc.lower() == clean_title:
                return True
        return False
    movies_df['is_oscar'] = movies_df['title'].apply(check_oscar)
    
    # 3. Calculate Fame Score (total rating counts)
    rating_counts = ratings_df.groupby('movieId').size().reset_index(name='fame_score')
    movies_df = pd.merge(movies_df, rating_counts, on='movieId', how='left').fillna({'fame_score': 0})
    
    # 4. Global Priority Sort: Oscar Winners First, then Most Famous Overall
    movies_df = movies_df.sort_values(by=['is_oscar', 'fame_score'], ascending=[False, False])
    
    # Load offline generated maps
    map_path = os.path.join(STATIC_DATA_DIR, 'genre_to_movie_map_latest.json')
    if os.path.exists(map_path):
        with open(map_path, 'r') as f:
            genre_map = json.load(f)
            
    poster_path = os.path.join(STATIC_DATA_DIR, 'posters.json')
    if os.path.exists(poster_path):
        with open(poster_path, 'r') as f:
            # json dict keys are strings, movies_df id is int
            posters = {int(k): v for k, v in json.load(f).items()}
            
    media_path = os.path.join(STATIC_DATA_DIR, 'media_tags.json')
    if os.path.exists(media_path):
        with open(media_path, 'r') as f:
            media_tags = {int(k): v for k, v in json.load(f).items()}

    print("Building similarity matrix...")
    user_item_matrix = ratings_df.pivot(index='userId', columns='movieId', values='rating').fillna(0)
    print("Backend ready.")

def get_recommendations_for_user(user_id, top_n=20):
    if user_id not in user_item_matrix.index:
        popular = ratings_df.groupby('movieId')['rating'].count().sort_values(ascending=False).head(top_n).index
        return movies_df[movies_df['movieId'].isin(popular)]

    user_ratings = user_item_matrix.loc[user_id]
    similarities = user_item_matrix.corrwith(user_ratings, axis=1)
    similar_users = similarities.sort_values(ascending=False).head(10).index
    
    recommendations = user_item_matrix.loc[similar_users].mean().sort_values(ascending=False)
    watched_movies = user_item_matrix.loc[user_id][user_item_matrix.loc[user_id] > 0].index
    recommendations = recommendations.drop(watched_movies, errors='ignore')
    
    top_movie_ids = recommendations.head(top_n).index
    result = movies_df[movies_df['movieId'].isin(top_movie_ids)].copy()
    if 'predicted_rating' not in result.columns:
        result['predicted_rating'] = result['movieId'].map(recommendations)
    return result

def format_movie(row):
    m_id = row['movieId']
    return {
        "movieId": m_id,
        "title": row['title'],
        "genres": row['genres'],
        "poster_path": posters.get(m_id, "/static/css/placeholder.jpg"),
        "category": media_tags.get(m_id, "Movie"),
        "predicted_rating": row.get('predicted_rating', None)
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/genres', methods=['GET'])
@limiter.limit("100 per minute")
def get_genres():
    # Return all known genres from the map
    return jsonify(list(genre_map.keys()))

@app.route('/api/recommend', methods=['GET'])
@limiter.limit("100 per minute")
def recommend_api():
    try:
        user_id = int(request.args.get('user_id', 1))
        recs = get_recommendations_for_user(user_id)
        return jsonify([format_movie(row) for _, row in recs.iterrows()])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/movies', methods=['GET'])
@limiter.limit("100 per minute")
def list_movies():
    try:
        page = int(request.args.get('page', 1))
        per_page = 24
        mode = request.args.get('mode', 'and').lower()
        selected_genres = request.args.get('genres', '').split(',')
        if selected_genres == ['']: selected_genres = []
        
        # Determine applicable movie IDs from genre_map
        if selected_genres and len(genre_map) > 0:
            genre_sets = [set(genre_map.get(g, [])) for g in selected_genres if g in genre_map]
            if not genre_sets:
                # Genres requested but none exist in map
                valid_ids = set()
            else:
                if mode == 'or':
                    valid_ids = set.union(*genre_sets)
                else: # 'and'
                    valid_ids = set.intersection(*genre_sets)
                    # N-Fallback logic (Max depth N-3)
                    if len(valid_ids) == 0 and len(genre_sets) > 1:
                        target_len = max(1, len(genre_sets) - 3)
                        # We find all movies that appear in at least 'target_len' genre sets
                        all_movie_occurences = {}
                        for s in genre_sets:
                            for m_id in s:
                                all_movie_occurences[m_id] = all_movie_occurences.get(m_id, 0) + 1
                        valid_ids = {m_id for m_id, count in all_movie_occurences.items() if count >= target_len}

            filtered_df = movies_df[movies_df['movieId'].isin(valid_ids)].copy()
        else:
            filtered_df = movies_df.copy()
        
        start = (page - 1) * per_page
        end = start + per_page
        
        response_data = [format_movie(row) for _, row in filtered_df.iloc[start:end].iterrows()]
        
        return jsonify({
            "movies": response_data,
            "total": len(filtered_df),
            "page": page,
            "total_pages": int(np.ceil(len(filtered_df) / per_page))
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/search', methods=['GET'])
@limiter.limit("100 per minute")
def search_movies():
    try:
        q = request.args.get('q', '').lower()
        if not q:
            return jsonify([])
            
        filtered_df = movies_df[movies_df['title'].str.lower().str.contains(q)].head(24)
        return jsonify([format_movie(row) for _, row in filtered_df.iterrows()])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify(error="Rate limit exceeded", message=str(e.description)), 429

@app.after_request
def add_header(response):
    # Force browser to clear its cache immediately
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, public, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

if __name__ == '__main__':
    load_data()
    app.run(host='0.0.0.0', port=5000)
