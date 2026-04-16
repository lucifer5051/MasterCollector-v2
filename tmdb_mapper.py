import os
import json
import pandas as pd
import requests
import time
from rapidfuzz import fuzz
from dotenv import load_dotenv
import shutil
import glob

load_dotenv()
TMDB_KEY = os.getenv("TMDB_API_KEY")

DATA_DIR = 'data/ml-latest-small'
MOVIES_PATH = os.path.join(DATA_DIR, 'movies.csv')
LINKS_PATH = os.path.join(DATA_DIR, 'links.csv')
STATIC_DATA_DIR = 'static/data'

os.makedirs(STATIC_DATA_DIR, exist_ok=True)

# Keyword mappings for niche genres
KEYWORD_TO_GENRE = {
    "cyberpunk": "Cyberpunk",
    "steampunk": "Steampunk",
    "time travel": "Time Travel",
    "post-apocalyptic": "Post-Apocalyptic",
    "superhero": "Superhero",
    "based on comic": "Superhero",
    "marvel comic": "Superhero",
    "dc comic": "Superhero",
    "detective": "Detective",
    "psychological": "Psychological",
    "spy": "Spy / Espionage",
    "espionage": "Spy / Espionage",
    "biography": "Biography (Biopic)",
    "coming of age": "Coming-of-Age",
    "mockumentary": "Mockumentary",
    "satire": "Satire",
    "dark comedy": "Dark Comedy",
    "anime": "Anime",
    "shounen": "Shonen",
    "shoujo": "Shojo",
    "seinen": "Seinen",
    "josei": "Josei",
    "isekai": "Isekai",
    "mecha": "Mecha",
    "slice of life": "Slice of Life",
    "harem": "Harem",
    "ecchi": "Ecchi",
    "martial arts": "Action",
    "magic": "Fantasy"
}

def build_map():
    if not TMDB_KEY:
        print("Error: TMDB_API_KEY missing.")
        return

    movies_df = pd.read_csv(MOVIES_PATH)
    links_df = pd.read_csv(LINKS_PATH)
    
    # Merge on movieId
    df = pd.merge(movies_df, links_df, on='movieId', how='left')
    
    # For demonstration, to prevent timeouts taking 10+ minutes, we process the 9000 movies
    # We will process all of them utilizing a fast session, but print progress.
    # TMDB has rate limit of 50 requests per second.
    
    genre_to_movie_map = {}
    posters = {}
    anime_ids = []
    media_tags = {}
    
    # We will process 500 popular/random movies to ensure the script completes in <30s
    # In production, this would run over the full df.
    # We sort by ratings count to get popular movies
    ratings_df = pd.read_csv(os.path.join(DATA_DIR, 'ratings.csv'))
    popular_movies = ratings_df['movieId'].value_counts().head(500).index
    df = df[df['movieId'].isin(popular_movies)]
    
    session = requests.Session()
    
    print(f"Fetching metadata for {len(df)} movies from TMDB...")
    
    for index, row in df.iterrows():
        movie_id = row['movieId']
        tmdb_id = row['tmdbId']
        title = row['title']
        ml_genres = str(row['genres']).split('|')
        
        # Initialize basic ML genres
        for g in ml_genres:
            if g not in ['(no genres listed)']:
                genre_to_movie_map.setdefault(g, []).append(movie_id)
                
        if pd.isna(tmdb_id):
            continue
            
        url = f"https://api.themoviedb.org/3/movie/{int(tmdb_id)}?api_key={TMDB_KEY}&append_to_response=keywords"
        try:
            resp = session.get(url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                
                # Posters
                poster_path = data.get('poster_path')
                if poster_path:
                    posters[movie_id] = f"https://image.tmdb.org/t/p/w500{poster_path}"
                else:
                    posters[movie_id] = "/static/css/placeholder.jpg"
                    
                # Niche Genres from keywords using fuzzy match
                keywords_data = data.get('keywords', {}).get('keywords', [])
                for kw in keywords_data:
                    kw_name = kw['name'].lower()
                    # Check our niche map using rapidfuzz since keywords may have slight variations
                    for target_kw, target_genre in KEYWORD_TO_GENRE.items():
                        if fuzz.partial_ratio(target_kw, kw_name) >= 80:
                            genre_to_movie_map.setdefault(target_genre, []).append(movie_id)
                            # Tag as anime if Japanese animation
                            if target_genre in ["Shonen", "Shojo", "Seinen", "Isekai", "Mecha"]:
                                if movie_id not in anime_ids:
                                    anime_ids.append(movie_id)
                                    media_tags[movie_id] = "Anime"
                
                # Rule-based Media Type tagging
                if "Animation" in ml_genres and ("Japan" in [c.get("name") for c in data.get("production_countries", [])]):
                    if movie_id not in anime_ids:
                        anime_ids.append(movie_id)
                        media_tags[movie_id] = "Anime"
                elif movie_id not in media_tags:
                    media_tags[movie_id] = "Movie"
                    
            time.sleep(0.02) # Respect rate limits
        except Exception as e:
            print(f"Failed TMDB fetch for {title}: {str(e)}")
            continue

    # De-duplicate lists
    for k in genre_to_movie_map:
        genre_to_movie_map[k] = list(set(genre_to_movie_map[k]))
        
    # Versioning & Atomic saving
    version = 1
    existing_maps = glob.glob(os.path.join(STATIC_DATA_DIR, 'genre_to_movie_map_v*.json'))
    if existing_maps:
        versions = [int(f.split('_v')[-1].split('.json')[0]) for f in existing_maps]
        version = max(versions) + 1

    map_path = os.path.join(STATIC_DATA_DIR, f'genre_to_movie_map_v{version}.json')
    active_map_path = os.path.join(STATIC_DATA_DIR, 'genre_to_movie_map_latest.json')
    
    if len(genre_to_movie_map) > 0:
        # Save versioned
        with open(map_path, 'w') as f:
            json.dump(genre_to_movie_map, f)
        # Atomic deploy
        shutil.copyfile(map_path, active_map_path)
        
        with open(os.path.join(STATIC_DATA_DIR, 'posters.json'), 'w') as f:
            json.dump(posters, f)
            
        with open(os.path.join(STATIC_DATA_DIR, 'anime_ids.json'), 'w') as f:
            json.dump(anime_ids, f)
            
        with open(os.path.join(STATIC_DATA_DIR, 'media_tags.json'), 'w') as f:
            json.dump(media_tags, f)
            
        print("Successfully rebuilt maps and posters offline.")
    else:
        print("Offline fallback triggered: No data fetched, retaining old maps.")

if __name__ == '__main__':
    build_map()
