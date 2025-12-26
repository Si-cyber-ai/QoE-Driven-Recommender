import React, { useState, useEffect } from 'react';
import './App.css';

// Configuration for API endpoints
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const USE_MOCK_DATA = process.env.REACT_APP_USE_MOCK === 'true' || true; // Default to mock for now

// Mock data for development
const MOCK_USERS = ['U1', 'U2', 'U3', 'U4', 'U5'];

const MOCK_MOVIES = [
  { movie_id: 'M101', title: 'Quantum Nexus', genre: 'Action', year: 2024, rating: 8.7, duration: '2h 15m', description: 'A mind-bending action thriller that pushes the boundaries of reality.', featured: true },
  { movie_id: 'M102', title: 'Eternal Hearts', genre: 'Romance', year: 2023, rating: 8.2, duration: '1h 58m', description: 'A timeless love story that transcends dimensions.' },
  { movie_id: 'M103', title: 'Stellar Odyssey', genre: 'Sci-Fi', year: 2024, rating: 9.1, duration: '2h 42m', description: 'An epic journey through the cosmos that redefines space exploration.' },
  { movie_id: 'M104', title: 'Midnight Laughs', genre: 'Comedy', year: 2023, rating: 7.8, duration: '1h 32m', description: 'The funniest comedy of the year that will leave you in stitches.' },
  { movie_id: 'M105', title: 'Shadow Realm', genre: 'Horror', year: 2024, rating: 8.5, duration: '1h 47m', description: 'A terrifying descent into supernatural horror.' },
  { movie_id: 'M106', title: 'Life Unscripted', genre: 'Drama', year: 2023, rating: 8.9, duration: '2h 8m', description: 'A powerful drama about family, loss, and redemption.' },
  { movie_id: 'M107', title: 'Velocity', genre: 'Thriller', year: 2024, rating: 8.3, duration: '1h 54m', description: 'A high-octane thriller that never slows down.' },
  { movie_id: 'M108', title: 'Mystic Realms', genre: 'Fantasy', year: 2024, rating: 8.6, duration: '2h 28m', description: 'Enter a world where magic and reality collide.' },
  { movie_id: 'M109', title: 'The Last Clue', genre: 'Mystery', year: 2023, rating: 8.1, duration: '1h 43m', description: 'A detective story that will keep you guessing until the end.' },
  { movie_id: 'M110', title: 'Cosmic Dawn', genre: 'Sci-Fi', year: 2024, rating: 8.8, duration: '2h 18m', description: 'Humanity\'s first contact with an alien civilization.' },
  { movie_id: 'M111', title: 'Hearts Divided', genre: 'Romance', year: 2023, rating: 7.9, duration: '1h 51m', description: 'A complex love triangle set in modern-day Paris.' },
  { movie_id: 'M112', title: 'Iron Justice', genre: 'Action', year: 2024, rating: 8.4, duration: '2h 5m', description: 'A vigilante fights corruption in a dystopian future.' },
  { movie_id: 'M113', title: 'Deep Blue', genre: 'Adventure', year: 2023, rating: 8.0, duration: '1h 56m', description: 'An underwater adventure like no other.' },
  { movie_id: 'M114', title: 'Summit', genre: 'Adventure', year: 2024, rating: 8.2, duration: '2h 12m', description: 'The ultimate mountain climbing expedition.' },
  { movie_id: 'M115', title: 'Neon Dreams', genre: 'Drama', year: 2023, rating: 8.7, duration: '1h 49m', description: 'A cyberpunk drama about identity and technology.' }
];

const MOCK_USER_DATA = {
  U1: {
    recommendations: [
      { movie_id: 'M101', score: 4.8 },
      { movie_id: 'M103', score: 4.6 },
      { movie_id: 'M107', score: 4.4 },
      { movie_id: 'M112', score: 4.2 },
      { movie_id: 'M108', score: 4.0 },
      { movie_id: 'M110', score: 3.9 }
    ],
    history: [
      { movie_id: 'M102', event_type: 'play', timestamp: new Date(Date.now() - 3600000).toISOString() },
      { movie_id: 'M102', event_type: 'like', timestamp: new Date(Date.now() - 3500000).toISOString() },
      { movie_id: 'M104', event_type: 'play', timestamp: new Date(Date.now() - 7200000).toISOString() },
      { movie_id: 'M106', event_type: 'play', timestamp: new Date(Date.now() - 10800000).toISOString() },
      { movie_id: 'M106', event_type: 'complete', timestamp: new Date(Date.now() - 10000000).toISOString() }
    ]
  },
  U2: {
    recommendations: [
      { movie_id: 'M102', score: 4.7 },
      { movie_id: 'M111', score: 4.5 },
      { movie_id: 'M106', score: 4.3 },
      { movie_id: 'M115', score: 4.1 }
    ],
    history: [
      { movie_id: 'M101', event_type: 'play', timestamp: new Date(Date.now() - 1800000).toISOString() },
      { movie_id: 'M103', event_type: 'play', timestamp: new Date(Date.now() - 5400000).toISOString() }
    ]
  }
};

function App() {
  const [selectedUser, setSelectedUser] = useState('U1');
  const [users, setUsers] = useState(MOCK_USERS);
  const [movies, setMovies] = useState(MOCK_MOVIES);
  const [recommendations, setRecommendations] = useState([]);
  const [history, setHistory] = useState([]);
  const [continueWatching, setContinueWatching] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadUserData();
  }, [selectedUser]);

  const loadUserData = async () => {
    setLoading(true);
    
    if (USE_MOCK_DATA) {
      // Simulate API loading delay for mock data
      setTimeout(() => {
        const userData = MOCK_USER_DATA[selectedUser] || { recommendations: [], history: [] };
        
        setRecommendations(userData.recommendations || []);
        setHistory(userData.history || []);
        
        // Extract continue watching from history (last played movies)
        const playedMovies = userData.history
          ?.filter(event => event.event_type === 'play')
          .slice(0, 5) || [];
        setContinueWatching(playedMovies);
        
        setLoading(false);
      }, 500);
    } else {
      // Real API calls
      try {
        const [recommendationsRes, historyRes] = await Promise.all([
          fetch(`${API_BASE_URL}/recommendations?user_id=${selectedUser}&limit=10`),
          fetch(`${API_BASE_URL}/history?user_id=${selectedUser}&limit=10`)
        ]);
        
        const recommendations = await recommendationsRes.json();
        const history = await historyRes.json();
        
        setRecommendations(recommendations.recommendations || []);
        setHistory(history.events || []);
        
        // Extract continue watching from history
        const playedMovies = history.events
          ?.filter(event => event.event_type === 'play')
          .slice(0, 5) || [];
        setContinueWatching(playedMovies);
        
      } catch (error) {
        console.error('Error loading user data:', error);
        // Fallback to mock data on error
        const userData = MOCK_USER_DATA[selectedUser] || { recommendations: [], history: [] };
        setRecommendations(userData.recommendations || []);
        setHistory(userData.history || []);
      } finally {
        setLoading(false);
      }
    }
  };

  const handleMovieAction = async (movieId, eventType) => {
    const newEvent = {
      movie_id: movieId,
      event_type: eventType,
      timestamp: new Date().toISOString()
    };
    
    if (USE_MOCK_DATA) {
      // Add to local state for demo
      setHistory(prev => [newEvent, ...prev]);
      alert(`${eventType} action recorded for ${movieId}!`);
    } else {
      // Send to real API
      try {
        await fetch(`${API_BASE_URL}/events`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            user_id: selectedUser,
            movie_id: movieId,
            event_type: eventType,
            rating: eventType === 'like' ? 5 : 3
          })
        });
        
        // Refresh user data after action
        setTimeout(() => loadUserData(), 1000);
        
      } catch (error) {
        console.error('Error sending event:', error);
        alert('Error recording action. Please try again.');
      }
    }
  };

  const HeroBanner = () => {
    const featuredMovie = movies.find(m => m.featured) || movies[0];
    
    return (
      <div className="relative h-screen overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-purple-900 via-blue-900 to-indigo-900">
          <div className="absolute inset-0 bg-black opacity-40"></div>
        </div>
        
        <div className="hero-gradient absolute inset-0"></div>
        
        <div className="relative z-10 flex items-center h-full max-w-7xl mx-auto px-4">
          <div className="max-w-2xl">
            <h1 className="text-6xl md:text-8xl font-black mb-6 bg-gradient-to-r from-white to-gray-300 bg-clip-text text-transparent">
              {featuredMovie.title}
            </h1>
            <div className="flex items-center gap-4 mb-6">
              <span className="bg-yellow-500 text-black px-3 py-1 rounded font-bold">
                {featuredMovie.rating}
              </span>
              <span className="text-gray-300">{featuredMovie.year}</span>
              <span className="text-gray-300">{featuredMovie.duration}</span>
              <span className="bg-red-600 px-3 py-1 rounded text-sm font-semibold">
                {featuredMovie.genre}
              </span>
            </div>
            <p className="text-xl text-gray-200 mb-8 leading-relaxed">
              {featuredMovie.description}
            </p>
            <div className="flex gap-4">
              <button 
                onClick={() => handleMovieAction(featuredMovie.movie_id, 'play')}
                className="bg-red-600 hover:bg-red-700 text-white px-8 py-4 rounded-lg font-semibold text-lg flex items-center gap-3 hover:scale-105 transition-transform"
              >
                <i className="fas fa-play"></i>
                Play Now
              </button>
              <button 
                onClick={() => handleMovieAction(featuredMovie.movie_id, 'like')}
                className="bg-gray-700 bg-opacity-80 text-white px-8 py-4 rounded-lg font-semibold text-lg flex items-center gap-3 hover:bg-opacity-100 transition-all"
              >
                <i className="fas fa-plus"></i>
                My List
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  const MovieCard = ({ movie, showActions = true, isRecommendation = false, size = 'normal' }) => {
    const movieData = movies.find(m => m.movie_id === movie.movie_id) || 
                     { title: movie.title || `Movie ${movie.movie_id}`, genre: 'Unknown', rating: 7.5, year: 2023 };
    
    const cardWidth = size === 'large' ? 'w-80' : 'w-64';
    const cardHeight = size === 'large' ? 'h-44' : 'h-36';
    
    return (
      <div className={`${cardWidth} ${cardHeight} flex-shrink-0 movie-card relative group`}>
        <div className="relative w-full h-full rounded-lg overflow-hidden bg-gradient-to-br from-gray-800 to-gray-900">
          <div className="absolute inset-0 bg-gradient-to-t from-black via-transparent to-transparent z-10"></div>
          
          {/* Movie Poster Placeholder */}
          <div className="w-full h-full bg-gradient-to-br from-indigo-600 via-purple-600 to-pink-600 flex items-center justify-center">
            <div className="text-center">
              <i className="fas fa-film text-4xl mb-2 opacity-60"></i>
              <div className="text-sm font-bold">{movieData.title}</div>
            </div>
          </div>
          
          {/* Movie Info Overlay */}
          <div className="movie-overlay absolute inset-0 bg-black bg-opacity-90 p-4 flex flex-col justify-end z-20">
            <h3 className="font-bold text-lg mb-2">{movieData.title}</h3>
            <div className="flex items-center gap-2 mb-2">
              <span className="bg-yellow-500 text-black px-2 py-1 rounded text-xs font-bold">
                {movieData.rating}
              </span>
              <span className="text-gray-300 text-sm">{movieData.year}</span>
              <span className="bg-gray-700 px-2 py-1 rounded text-xs">{movieData.genre}</span>
            </div>
            {isRecommendation && (
              <div className="text-green-400 text-sm mb-2">
                <i className="fas fa-thumbs-up mr-1"></i>
                {(movie.score * 20).toFixed(0)}% Match
              </div>
            )}
            {showActions && (
              <div className="flex gap-2">
                <button
                  onClick={() => handleMovieAction(movie.movie_id, 'play')}
                  className="bg-white text-black px-4 py-2 rounded-full font-semibold text-sm hover:bg-gray-200 transition-colors flex items-center gap-2"
                >
                  <i className="fas fa-play"></i>
                  Play
                </button>
                <button
                  onClick={() => handleMovieAction(movie.movie_id, 'like')}
                  className="bg-gray-700 text-white px-3 py-2 rounded-full hover:bg-gray-600 transition-colors"
                >
                  <i className="fas fa-plus"></i>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  const MovieRow = ({ title, movies: rowMovies, isRecommendation = false, size = 'normal' }) => {
    return (
      <div className="mb-8">
        <h2 className="text-2xl font-bold mb-4 px-4">{title}</h2>
        <div className="movie-row flex gap-4 overflow-x-auto pb-4 px-4 scroll-container">
          {rowMovies.map((movie, index) => (
            <MovieCard 
              key={index} 
              movie={movie} 
              showActions={true} 
              isRecommendation={isRecommendation}
              size={size}
            />
          ))}
        </div>
      </div>
    );
  };

  const EventItem = ({ event }) => {
    const movieData = movies.find(m => m.movie_id === event.movie_id) || 
                     { title: `Movie ${event.movie_id}` };
    
    const eventColors = {
      play: 'bg-blue-100 text-blue-800',
      like: 'bg-green-100 text-green-800',
      complete: 'bg-purple-100 text-purple-800',
      pause: 'bg-yellow-100 text-yellow-800',
      skip: 'bg-red-100 text-red-800'
    };

    return (
      <div className="flex items-center justify-between p-3 border-b border-gray-200">
        <div>
          <span className="font-medium">{movieData.title}</span>
          <span className={`ml-2 px-2 py-1 rounded-full text-xs ${eventColors[event.event_type] || 'bg-gray-100 text-gray-800'}`}>
            {event.event_type}
          </span>
        </div>
        <span className="text-sm text-gray-500">
          {new Date(event.timestamp).toLocaleTimeString()}
        </span>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Netflix-style Header */}
      <header className="fixed top-0 w-full z-50 bg-black bg-opacity-90 backdrop-blur-lg transition-all duration-300">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-8">
              <h1 className="text-3xl font-black text-red-600">STREAMFLIX</h1>
              <nav className="hidden md:flex items-center gap-6">
                <a href="#" className="hover:text-gray-300 transition-colors">Home</a>
                <a href="#" className="hover:text-gray-300 transition-colors">TV Shows</a>
                <a href="#" className="hover:text-gray-300 transition-colors">Movies</a>
                <a href="#" className="hover:text-gray-300 transition-colors">New & Popular</a>
                <a href="#" className="hover:text-gray-300 transition-colors">My List</a>
              </nav>
            </div>
            <div className="flex items-center gap-4">
              <i className="fas fa-search text-xl hover:text-gray-300 cursor-pointer"></i>
              <select
                value={selectedUser}
                onChange={(e) => setSelectedUser(e.target.value)}
                className="bg-gray-800 border border-gray-600 rounded px-3 py-2 text-white"
              >
                {users.map(user => (
                  <option key={user} value={user}>{user}</option>
                ))}
              </select>
              <button
                onClick={loadUserData}
                disabled={loading}
                className="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded transition-colors disabled:opacity-50"
              >
                {loading ? <i className="fas fa-spinner fa-spin"></i> : <i className="fas fa-sync"></i>}
              </button>
              <div className="w-8 h-8 bg-red-600 rounded flex items-center justify-center font-bold">
                {selectedUser}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Hero Banner */}
      <HeroBanner />

      {/* Content Rows */}
      <div className="relative z-10 -mt-32 pb-20">
        {/* Continue Watching */}
        {continueWatching.length > 0 && (
          <MovieRow 
            title="📺 Continue Watching" 
            movies={continueWatching} 
            size="large"
          />
        )}

        {/* Recommended For You */}
        {recommendations.length > 0 && (
          <MovieRow 
            title="⭐ Recommended For You" 
            movies={recommendations} 
            isRecommendation={true}
          />
        )}

        {/* Trending Now */}
        <MovieRow 
          title="🔥 Trending Now" 
          movies={movies.slice(0, 8)} 
        />

        {/* Action Movies */}
        <MovieRow 
          title="💥 Action & Adventure" 
          movies={movies.filter(m => m.genre === 'Action' || m.genre === 'Adventure')} 
        />

        {/* Sci-Fi */}
        <MovieRow 
          title="🚀 Sci-Fi Spectaculars" 
          movies={movies.filter(m => m.genre === 'Sci-Fi')} 
        />

        {/* Romance */}
        <MovieRow 
          title="💕 Romance & Drama" 
          movies={movies.filter(m => m.genre === 'Romance' || m.genre === 'Drama')} 
        />
      </div>

      {/* Activity Sidebar - Fixed Position */}
      <div className="fixed right-4 top-24 w-80 max-h-96 bg-gray-900 bg-opacity-95 rounded-lg backdrop-blur-lg border border-gray-700 z-40">
        <div className="p-4 border-b border-gray-700">
          <h3 className="font-semibold flex items-center gap-2">
            <i className="fas fa-history text-red-500"></i>
            Recent Activity
          </h3>
        </div>
        <div className="max-h-64 overflow-y-auto scroll-container">
          {history.length > 0 ? (
            history.slice(0, 8).map((event, index) => (
              <div key={index} className="p-3 border-b border-gray-800 hover:bg-gray-800 transition-colors">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-medium text-sm">
                      {movies.find(m => m.movie_id === event.movie_id)?.title || event.movie_id}
                    </div>
                    <div className="flex items-center gap-2 mt-1">
                      <span className={`px-2 py-1 rounded-full text-xs ${
                        event.event_type === 'play' ? 'bg-blue-600' :
                        event.event_type === 'like' ? 'bg-green-600' :
                        event.event_type === 'complete' ? 'bg-purple-600' :
                        'bg-gray-600'
                      }`}>
                        {event.event_type === 'play' ? '▶️' : 
                         event.event_type === 'like' ? '👍' :
                         event.event_type === 'complete' ? '✅' : '⏸️'}
                        {event.event_type}
                      </span>
                    </div>
                  </div>
                  <span className="text-xs text-gray-400">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              </div>
            ))
          ) : (
            <div className="p-4 text-gray-400 text-center text-sm">
              No recent activity
            </div>
          )}
        </div>
        
        {/* User Stats */}
        <div className="p-4 border-t border-gray-700">
          <div className="grid grid-cols-3 gap-4 text-center">
            <div>
              <div className="text-2xl font-bold text-red-500">{history.length}</div>
              <div className="text-xs text-gray-400">Events</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-blue-500">
                {new Set(history.filter(e => e.event_type === 'play').map(e => e.movie_id)).size}
              </div>
              <div className="text-xs text-gray-400">Watched</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-green-500">
                {history.filter(e => e.event_type === 'like').length}
              </div>
              <div className="text-xs text-gray-400">Liked</div>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-8">
            {/* Continue Watching */}
            <section>
              <h2 className="text-xl font-semibold mb-4">Continue Watching</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {continueWatching.slice(0, 6).map((event, index) => (
                  <MovieCard key={index} movie={event} showActions={true} />
                ))}
              </div>
            </section>

            {/* Recommended For You */}
            <section>
              <h2 className="text-xl font-semibold mb-4">Recommended For You</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {recommendations.slice(0, 9).map((movie, index) => (
                  <MovieCard key={index} movie={movie} showActions={true} isRecommendation={true} />
                ))}
              </div>
            </section>

            {/* Trending */}
            <section>
              <h2 className="text-xl font-semibold mb-4">Trending Now</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {movies.slice(0, 6).map((movie, index) => (
                  <MovieCard key={index} movie={movie} showActions={true} />
                ))}
              </div>
            </section>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Recent Activity */}
            <section className="bg-white rounded-lg shadow-md">
              <div className="p-4 border-b border-gray-200">
                <h3 className="font-semibold text-gray-800">Recent Activity</h3>
              </div>
              <div className="max-h-96 overflow-y-auto">
                {history.length > 0 ? (
                  history.map((event, index) => (
                    <EventItem key={index} event={event} />
                  ))
                ) : (
                  <div className="p-4 text-gray-500 text-center">
                    No recent activity
                  </div>
                )}
              </div>
            </section>

            {/* User Stats */}
            <section className="bg-white rounded-lg shadow-md p-4">
              <h3 className="font-semibold text-gray-800 mb-3">User Stats</h3>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-600">Total Events:</span>
                  <span className="font-medium">{history.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Movies Watched:</span>
                  <span className="font-medium">
                    {new Set(history.filter(e => e.event_type === 'play').map(e => e.movie_id)).size}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Liked Movies:</span>
                  <span className="font-medium">
                    {history.filter(e => e.event_type === 'like').length}
                  </span>
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
