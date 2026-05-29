# Master Collector: Project Overview

This document provides a comprehensive technical and functional breakdown of the **Master Collector Movie Discovery Platform** (CineVault Edition). It is designed to help you confidently explain the project architecture, data pipeline, and UI/UX decisions to your teacher or evaluation panel.

---

## 1. Project Goal & Concept
**What is it?** 
Master Collector is a production-grade, highly-performant movie recommendation and discovery engine. Unlike standard movie websites, it specializes in allowing users to filter through highly-specific niche subgenres (e.g., "Cyberpunk", "Isekai", "Art House") using advanced matching logic while bringing heavily awarded, culturally significant films strictly to the top.

**The Problem it Solves:** 
Traditional movie platforms rely on broad, unhelpful genres (like "Action" or "Comedy"). When users try to combine multiple niche queries, standard databases often return 0 results. Master Collector solves this via **N-3 Fallback Search** algorithms and semantic data enrichment.

---

## 2. The Data Engineering Pipeline
*How does it know so much about movies?*

The bedrock of this project relies on massive backend data processing using Python and Pandas.
- **The Core Dataset:** We utilized the millions of data points from the **MovieLens Dataset** (`movies.csv`, `ratings.csv`).
- **Offline TMDB Mapping (`tmdb_mapper.py`):** Because MovieLens natively lacks rich media arrays (posters and metadata), we engineered an offline script. This script connects to the official **The Movie Database (TMDB) API** and uses **RapidFuzz** (String Proximity Matching set to an 80% threshold) to accurately link cold CSV datasets to high-resolution Hollywood poster assets.
- **The Fame & Oscar Bias Matrix:** We algorithmically engineered a "Fame Score" globally sorting the library. Furthermore, we scraped a master ledger of **Best Picture Oscar Winners (1990–2026)** and inherently weighted them mathematically so that the most universally prestigious films forcefully rank above obscure generic titles.

---

## 3. The Backend Architecture (Flask)
*How does the server communicate?*

The system is powered by Python **Flask**.
- **RESTful API Architecture:** The engine operates strictly on RESTful endpoints (`/api/genres`, `/api/movies`) parsing JSON to the vanilla Javascript frontend natively.
- **Security Protocols:** The backend prevents server overload leveraging `Flask-Limiter` (100 requests per minute per IP limitation) and `Flask-CORS` rendering it hardened against malicious exploits.
- **The "N-3 Fallback Engine":** If a user selects 5 highly specific genres (e.g., *Action AND Mecha AND Isekai AND Time Travel*), standard logic might yield 0 results. Our custom backend algorithm dynamically "relaxes" the parameters, dropping constraints recursively (N-1, N-2, N-3) until it finds horizontally related matches, ensuring users NEVER see a harsh "Empty State" without strong algorithmic effort.

---

## 4. The Frontend UI/UX Engineering
*Why does it look so premium?*

The frontend completely abandons generic bootstrap designs in favor of uncompromising **DOM Manipulation via JavaScript** and a highly aesthetic pure-CSS pipeline inspired by Figma wireframes.
- **Absolute Black & Indigo Glassmorphism:** To maintain a premium streaming vibe (like Netflix or Max), the CSS leverages Absolute Black (`#000000`), heavy `backdrop-filter: blur()` glass transparency logic on headers, and dynamic Indigo/Cyan glowing aesthetics. 
- **The Hero Engine Hijack:** The Javascript evaluates the fetched JSON dictionary. The mathematical #1 result of ANY filter dynamically breaks out of the standard grid and is "hijacked" to render as a massive, ultra-widescreen cinematic Hero Banner overlapping the site structure. 
- **Bitmask State Saving:** Every genre you click generates complex Boolean states. The Javascript natively translates these arrays into compressed Hexadecimal Bitmasks and seamlessly modifies the exact URL string (`?filters=1c2a`). This means exact movie combinations can be bookmarked perfectly or shared with teammates identically.
- **Zero-CLS Skeletons:** The code employs strict `aspect-ratio: 2/3` bounding CSS, meaning that regardless of mobile phones, 4K monitors, or throttled network connections, the UI seamlessly renders perfectly locked, un-cropped loading skeletons before resolving the posters—guaranteeing perfect site stability.
