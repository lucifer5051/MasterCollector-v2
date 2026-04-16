const API_BASE = 'http://localhost:5000/api';

// State
let allGenres = [];
let selectedGenres = new Set();
let currentQuery = '';
let currentPage = 1;
let isLoading = false;
let hasMore = true;
let isMatchAll = true;

// 8 Logic Groups as requested
const GENRE_GROUPS = {
    "Core": ["Action", "Adventure", "Comedy", "Drama", "Horror", "Romance", "Thriller"],
    "Speculative": ["Science Fiction", "Fantasy", "Superhero", "Cyberpunk", "Steampunk", "Time Travel", "Post-Apocalyptic"],
    "Crime/Mystery": ["Crime", "Mystery", "Noir", "Detective", "Psychological", "Legal Drama", "Spy / Espionage"],
    "Human/Real": ["Biography (Biopic)", "Historical", "War", "Family", "Coming-of-Age", "Sports"],
    "Artistic": ["Musical", "Experimental", "Art House", "Mockumentary", "Dark Comedy", "Satire"],
    "Anime": ["Anime", "Shonen", "Shojo", "Seinen", "Josei", "Isekai", "Mecha", "Slice of Life", "Harem", "Ecchi", "Iyashikei"]
};

document.addEventListener('DOMContentLoaded', init);

async function init() {
    setupListeners();
    await fetchGenres();
    
    // Parse URL params
    const params = new URLSearchParams(window.location.search);
    if(params.has('mode')) isMatchAll = params.get('mode') === 'and';
    document.getElementById('logic-toggle').checked = isMatchAll;
    
    if(params.has('filters')) {
        decodeBitmask(params.get('filters'));
    }
    
    updateFilterCount();
    await loadMovies(true);
}

// --- API Interactions ---

function encodeBitmask() {
    // Convert selected genres boolean array to Hex string based on allGenres order
    let binaryStr = '';
    allGenres.forEach(g => {
        binaryStr += selectedGenres.has(g) ? '1' : '0';
    });
    // Convert binary string to BigInt hex (handle 50+ bits)
    if(binaryStr === '') return '';
    try {
        let hex = BigInt('0b' + binaryStr).toString(16);
        return hex;
    } catch { return ''; }
}

function decodeBitmask(hex) {
    if(!hex) return;
    try {
        let binaryStr = BigInt('0x' + hex).toString(2);
        // Pad to length
        while(binaryStr.length < allGenres.length) binaryStr = '0' + binaryStr;
        for(let i=0; i<binaryStr.length; i++) {
            if(binaryStr[i] === '1') selectedGenres.add(allGenres[i]);
        }
    } catch (e) { console.warn("Invalid filter hash"); }
}

function updateURL() {
    const mask = encodeBitmask();
    const mode = isMatchAll ? 'and' : 'or';
    const newUrl = window.location.pathname + (mask ? `?filters=${mask}&mode=${mode}` : '');
    window.history.pushState({}, '', newUrl || window.location.pathname);
}

async function fetchGenres() {
    try {
        const res = await fetch(`${API_BASE}/genres`);
        if(!res.ok) throw new Error();
        allGenres = await res.json();
        // Sort for stable bitmask mapping
        allGenres.sort(); 
        renderAccordion();
    } catch (e) {
        showError("Failed to load Master Collector catalog.");
    }
}

// --- UI Rendering ---

function renderAccordion() {
    const nav = document.getElementById('accordion-nav');
    nav.innerHTML = '';
    
    let isFirst = true;
    for(const [group, genres] of Object.entries(GENRE_GROUPS)) {
        // Only include genres that the API knows about
        const validGenres = genres.filter(g => allGenres.includes(g));
        if(validGenres.length === 0) continue;

        const item = document.createElement('div');
        item.className = 'accordion-item';
        
        const openStyle = isFirst ? 'max-height: 500px;' : '';
        const rotStyle = isFirst ? 'transform: rotate(180deg);' : '';
        
        item.innerHTML = `
            <div class="accordion-header">
                <span>${group}</span>
                <span class="accordion-icon" style="${rotStyle}">▼</span>
            </div>
            <div class="accordion-content" style="${openStyle}">
                <div class="genre-grid"></div>
            </div>
        `;
        
        const grid = item.querySelector('.genre-grid');
        validGenres.forEach(g => {
            const btn = document.createElement('button');
            btn.className = `genre-btn ${selectedGenres.has(g) ? 'active' : ''}`;
            btn.textContent = g;
            btn.setAttribute('tabindex', '0');
            btn.onclick = () => toggleGenre(g, btn);
            grid.appendChild(btn);
        });
        
        const header = item.querySelector('.accordion-header');
        const content = item.querySelector('.accordion-content');
        const icon = item.querySelector('.accordion-icon');
        
        header.onclick = () => {
            const isOpen = content.style.maxHeight;
            content.style.maxHeight = isOpen ? null : content.scrollHeight + "px";
            icon.style.transform = isOpen ? "rotate(0deg)" : "rotate(180deg)";
        };
        
        nav.appendChild(item);
        isFirst = false; // Only first opens defaults
    }
}

function toggleGenre(genre, btn) {
    if(selectedGenres.has(genre)) {
        selectedGenres.delete(genre);
        btn.classList.remove('active');
    } else {
        selectedGenres.add(genre);
        btn.classList.add('active');
    }
    updateFilterCount();
    updateURL();
    loadMovies(true);
}

function updateFilterCount() {
    const count = selectedGenres.size;
    document.getElementById('filter-count').textContent = count === 1 ? '1 filter' : `${count} filters`;
}

// --- Data Fetching ---

function getSkeletons(count=8) {
    return Array(count).fill(0).map(() => `
        <div class="skeleton">
            <div class="skel-poster"></div>
            <div class="skel-body">
                <div class="skel-line"></div>
                <div class="skel-line short"></div>
            </div>
        </div>
    `).join('');
}

async function loadMovies(reset = false) {
    if(isLoading || (!hasMore && !reset)) return;
    isLoading = true;
    hideError();
    
    if(reset) {
        currentPage = 1;
        document.getElementById('movie-grid').innerHTML = getSkeletons(12);
        document.getElementById('empty-state').classList.add('hidden');
    }
    
    const mode = isMatchAll ? 'and' : 'or';
    const genres = Array.from(selectedGenres).join(',');
    
    let url = `${API_BASE}/search?q=${encodeURIComponent(currentQuery)}`;
    if(!currentQuery) {
        url = `${API_BASE}/movies?page=${currentPage}&mode=${mode}&genres=${encodeURIComponent(genres)}`;
    }

    try {
        const res = await fetch(url);
        if(!res.ok) {
            if(res.status === 429) throw new Error("Rate limit exceeded. Please wait a minute.");
            throw new Error("API Error");
        }
        
        const data = await res.json();
        const movies = currentQuery ? data : data.movies;
        
        if(reset) document.getElementById('movie-grid').innerHTML = '';
        
        if(movies.length === 0 && reset) {
            document.getElementById('empty-state').classList.remove('hidden');
            document.getElementById('hero-banner').classList.add('hidden');
        } else {
            let startIndex = (currentPage === 1 && !currentQuery) ? 1 : ((currentPage - 1) * 24);
            if(reset && !currentQuery && movies.length > 0) {
                const heroMovie = movies.shift();
                populateHeroBanner(heroMovie);
                startIndex = 1; // Grid starts at rank 2
            } else if (reset && currentQuery) {
                document.getElementById('hero-banner').classList.add('hidden');
                startIndex = 0;
            }
            renderMovieCards(movies, document.getElementById('movie-grid'), startIndex);
        }
        
        if(!currentQuery) {
            hasMore = currentPage < data.total_pages;
            currentPage++;
        } else {
            hasMore = false;
        }
    } catch (e) {
        showError(e.message || "Unable to reach the Master Collector database.");
    } finally {
        isLoading = false;
    }
}

function populateHeroBanner(movie) {
    const banner = document.getElementById('hero-banner');
    document.getElementById('hero-bg').style.backgroundImage = `url('${movie.poster_path}')`;
    document.getElementById('hero-title').textContent = movie.title;
    document.getElementById('hero-category').textContent = movie.category;
    banner.classList.remove('hidden');
}

function renderMovieCards(movies, container, startIndex = 0) {
    if(movies.length === 0) return;
    
    const html = movies.map((movie, index) => {
        const globalRank = startIndex + index + 1;
        const showBadge = globalRank <= 10 && !currentQuery && startIndex > 0;
        const badgeHtml = showBadge ? `<div class="rank-corner-badge">#${globalRank}</div>` : '';
        
        return `
        <div class="movie-card" tabindex="0">
            ${badgeHtml}
            <div class="card-poster">
                <img src="${movie.poster_path}" alt="${movie.title}" loading="lazy" onerror="this.src='/static/css/placeholder.jpg'">
            </div>
            <div class="card-info">
                <div class="movie-title">${movie.title}</div>
                <div class="movie-meta">
                    <span style="color:var(--accent);">${movie.category}</span>
                </div>
            </div>
        </div>
        `;
    }).join('');
    
    if(container.innerHTML.includes('skeleton')) {
        container.innerHTML = html;
    } else {
        container.innerHTML += html;
    }
}

// --- Utils & Listeners ---

function showError(msg) {
    document.getElementById('error-message').textContent = msg;
    document.getElementById('error-boundary').classList.remove('hidden');
}
function hideError() {
    document.getElementById('error-boundary').classList.add('hidden');
}

function setupListeners() {
    // Debounced Search
    let timeout = null;
    document.getElementById('search-input').addEventListener('input', (e) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => {
            currentQuery = e.target.value.trim();
            loadMovies(true);
        }, 300);
    });
    
    // AND/OR Toggle
    document.getElementById('logic-toggle').addEventListener('change', (e) => {
        isMatchAll = e.target.checked;
        updateURL();
        loadMovies(true);
    });
    
    // Clear Filters
    document.getElementById('clear-filters').addEventListener('click', () => {
        selectedGenres.clear();
        updateFilterCount();
        document.querySelectorAll('.genre-btn').forEach(btn => btn.classList.remove('active'));
        updateURL();
        loadMovies(true);
    });
    
    // Mobile Menu
    document.getElementById('mobile-menu-btn').addEventListener('click', () => {
        const sb = document.querySelector('.sidebar');
        sb.classList.toggle('open');
    });
    
    // Intersecion Observer for Lazy Pagination
    const observer = new IntersectionObserver((entries) => {
        if(entries[0].isIntersecting && hasMore && !isLoading && !currentQuery) {
            loadMovies();
        }
    }, { rootMargin: '200px' });
    observer.observe(document.getElementById('scroll-target'));
    
    // Error Retry
    document.getElementById('retry-btn').addEventListener('click', () => {
        hideError();
        loadMovies(true);
    });

    // API Modal Handlers
    const apiModal = document.getElementById('api-modal');
    document.getElementById('api-setup-btn').addEventListener('click', () => {
        apiModal.classList.remove('hidden');
        apiModal.style.display = 'flex';
        apiModal.style.alignItems = 'center';
        apiModal.style.justifyContent = 'center';
        apiModal.style.background = 'rgba(0,0,0,0.8)';
        apiModal.style.position = 'fixed';
        apiModal.style.top = '0';
        apiModal.style.bottom = '0';
        apiModal.style.left = '0';
        apiModal.style.right = '0';
        apiModal.style.zIndex = '9999';
    });
    document.querySelector('.close-api-modal').addEventListener('click', () => {
        apiModal.classList.add('hidden');
        apiModal.style.display = 'none';
    });
}
