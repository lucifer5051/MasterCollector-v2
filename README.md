# Master Collector: CineVault Edition

A production-ready Movie Discovery Platform built with an uncompromising **Pure Black & Indigo Glassmorphism UI** natively inspired by modern streaming designs. The backend utilizes Flask and a custom N-3 fallback search engine that maps millions of local MovieLens datasets directly to official **TMDB Metadata** for precision recommendation and genre filtering.

![Architecture](https://img.shields.io/badge/Architecture-Vanilla_JS_&_Flask-6366F1?style=for-the-badge)
![Security](https://img.shields.io/badge/Security-Strict_CORS_+_Rate_Limiting-2DD4BF?style=for-the-badge)

## 🌟 Core Features

- **The Hero Engine**: The highest globally-ranked Oscar Winner in your filtered criteria is dynamically hijacked from the grid and presented as a massive Widescreen Hero Banner at the top of the interface.
- **Bitmask Filtering**: Shareable, stateful URL params (e.g. `?filters=1c3a`) mathematically dictate which of the 50+ genres are toggled in either 'Match ALL' or 'Match ANY' modes. 
- **Offline RapidFuzz Data Mapping**: The platform runs purely on local memory with zero runtime disk reads by exploiting a hyper-optimized `genre_to_movie_map.json` generated offline matching your exact criteria using text-distance proximity.
- **Zero-CLS Skeletons**: Exact 2:3 aspect-ratio loading bounds guarantees flawless frame-rates on rendering.

## 🛠️ Installation & Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/lucifer5051/MasterCollector.git
   cd MasterCollector
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Provide TMDB Authorisation (MANDATORY)**:
   In order to run the `tmdb_mapper.py` utility that pulls the precise high-resolution movie posters and media tags you will need a completely free API key.
   
   - Go to [The Movie Database (TMDB) Signup](https://www.themoviedb.org/signup) and create a developer account.
   - Navigate to *Account Settings* > *API* and request a key.
   - Copy your `API Read Access Token (v4 auth)` or standard `API Key v3`.
   - Create a file named `.env` in the root of the project and paste:
     ```env
     TMDB_API_KEY="your_api_key_here"
     ```

4. **Launch the Engine**:
   ```bash
   python server.py
   ```
   Open `http://localhost:5000` to dive into the Discovery Platform!
