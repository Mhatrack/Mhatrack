import React, { useState, useEffect, createContext, useContext } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      fetchCurrentUser();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchCurrentUser = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setUser(response.data);
    } catch (error) {
      localStorage.removeItem('token');
      setToken(null);
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
    try {
      const response = await axios.post(`${API}/auth/login`, {
        username,
        password
      });
      
      const { access_token, user: userData } = response.data;
      localStorage.setItem('token', access_token);
      setToken(access_token);
      setUser(userData);
      return true;
    } catch (error) {
      throw new Error(error.response?.data?.detail || 'Login failed');
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

// Login Component
const LoginPage = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    
    try {
      await login(username, password);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-900 via-blue-800 to-blue-600 flex items-center justify-center p-4">
      <div className="max-w-md w-full">
        <div className="bg-white rounded-2xl shadow-2xl p-8">
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-4">
              <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z"></path>
              </svg>
            </div>
            <h2 className="text-3xl font-bold text-gray-800">Yaya Sayım Platformu</h2>
            <p className="text-gray-600 mt-2">Hesabınıza giriş yapın</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Kullanıcı Adı
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                placeholder="Kullanıcı adınızı girin"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Şifre
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                placeholder="Şifrenizi girin"
                required
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-300 text-red-700 px-4 py-3 rounded-lg">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors disabled:opacity-50"
            >
              {loading ? 'Giriş yapılıyor...' : 'Giriş Yap'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

// Navigation Component
const Navigation = () => {
  const { user, logout } = useAuth();
  const [currentRoute, setCurrentRoute] = useState(window.location.hash.slice(1) || '/');

  useEffect(() => {
    const handleHashChange = () => {
      setCurrentRoute(window.location.hash.slice(1) || '/');
    };
    
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);

  const navigateTo = (route) => {
    window.location.hash = route;
    setCurrentRoute(route);
  };

  return (
    <header className="bg-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center py-6">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Yaya Sayım Platformu</h1>
            <p className="text-blue-600 mt-1">Hoşgeldiniz, {user?.full_name}</p>
          </div>
          
          {user?.role === 'admin' && (
            <nav className="flex space-x-4">
              <button
                onClick={() => navigateTo('/')}
                className={`px-4 py-2 rounded-lg transition-colors ${
                  currentRoute === '/' ? 'bg-blue-600 text-white' : 'text-gray-600 hover:text-blue-600'
                }`}
              >
                Ana Sayfa
              </button>
              <button
                onClick={() => navigateTo('/admin/users')}
                className={`px-4 py-2 rounded-lg transition-colors ${
                  currentRoute.startsWith('/admin/users') ? 'bg-blue-600 text-white' : 'text-gray-600 hover:text-blue-600'
                }`}
              >
                Kullanıcı Yönetimi
              </button>
              <button
                onClick={() => navigateTo('/admin/points')}
                className={`px-4 py-2 rounded-lg transition-colors ${
                  currentRoute.startsWith('/admin/points') ? 'bg-blue-600 text-white' : 'text-gray-600 hover:text-blue-600'
                }`}
              >
                Nokta Yönetimi
              </button>
              <button
                onClick={() => navigateTo('/reports')}
                className={`px-4 py-2 rounded-lg transition-colors ${
                  currentRoute.startsWith('/reports') ? 'bg-blue-600 text-white' : 'text-gray-600 hover:text-blue-600'
                }`}
              >
                Raporlar
              </button>
            </nav>
          )}

          <div className="flex items-center space-x-4">
            <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
              {user?.role === 'admin' ? 'Yönetici' : 'Kullanıcı'}
            </span>
            <button
              onClick={logout}
              className="bg-red-500 hover:bg-red-600 text-white px-4 py-2 rounded-lg transition-colors"
            >
              Çıkış Yap
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

// Dashboard Component
const Dashboard = () => {
  const { user } = useAuth();
  const [points, setPoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    fetchPoints();
    if (user?.role === 'admin') {
      fetchSummary();
    }
  }, [user]);

  const fetchPoints = async () => {
    try {
      const response = await axios.get(`${API}/points`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setPoints(response.data);
    } catch (error) {
      console.error('Error fetching points:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSummary = async () => {
    try {
      const response = await axios.get(`${API}/reports/summary`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setSummary(response.data);
    } catch (error) {
      console.error('Error fetching summary:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100">
      <Navigation />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Admin Summary */}
        {user?.role === 'admin' && summary && (
          <div className="mb-8">
            <h2 className="text-2xl font-semibold text-gray-800 mb-4">Sistem Özeti</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path>
                      </svg>
                    </div>
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-500">Aktif Noktalar</p>
                    <p className="text-2xl font-semibold text-gray-900">{summary.active_points}</p>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z"></path>
                      </svg>
                    </div>
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-500">Toplam Kullanıcı</p>
                    <p className="text-2xl font-semibold text-gray-900">{summary.total_users}</p>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-purple-500 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path>
                      </svg>
                    </div>
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-500">Bugünkü Sayım</p>
                    <p className="text-2xl font-semibold text-gray-900">{summary.today_counts.total}</p>
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
                      </svg>
                    </div>
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-500">Genel Toplam</p>
                    <p className="text-2xl font-semibold text-gray-900">{summary.all_time_counts.total}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="mb-8">
          <h2 className="text-2xl font-semibold text-gray-800 mb-2">Sayım Noktalarınız</h2>
          <p className="text-gray-600">Çalışacağınız sayım noktasını seçin</p>
        </div>

        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {points.map((point) => (
              <PointCard key={point.id} point={point} />
            ))}
          </div>
        )}

        {!loading && points.length === 0 && (
          <div className="text-center py-12">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 rounded-full mb-4">
              <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"></path>
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">Henüz atanmış sayım noktası yok</h3>
            <p className="text-gray-500">Yöneticinizle iletişime geçin</p>
          </div>
        )}
      </main>
    </div>
  );
};

// Point Card Component
const PointCard = ({ point }) => {
  return (
    <div className="bg-white rounded-xl shadow-lg hover:shadow-xl transition-shadow duration-300 overflow-hidden">
      <div className="bg-gradient-to-r from-blue-500 to-blue-600 px-6 py-4">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="text-xl font-semibold text-white">{point.name}</h3>
            <div className="flex items-center mt-2">
              <svg className="w-4 h-4 text-blue-200 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"></path>
              </svg>
              <p className="text-blue-100 text-sm">{point.address}</p>
            </div>
          </div>
          <div className={`px-2 py-1 rounded-full text-xs ${point.is_active ? 'bg-green-500 text-white' : 'bg-red-500 text-white'}`}>
            {point.is_active ? 'Aktif' : 'Pasif'}
          </div>
        </div>
      </div>
      
      <div className="p-6">
        {point.description && (
          <p className="text-gray-600 mb-4">{point.description}</p>
        )}
        
        <button
          onClick={() => window.location.hash = `#/count/${point.id}`}
          className="inline-flex items-center justify-center w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
        >
          Sayımı Başlat
          <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7"></path>
          </svg>
        </button>
      </div>
    </div>
  );
};

// Counting Interface Component
const CountingInterface = ({ pointId }) => {
  const { user } = useAuth();
  const [point, setPoint] = useState(null);
  const [counts, setCounts] = useState({ male_count: 0, female_count: 0, total_count: 0 });
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);

  useEffect(() => {
    fetchPointDetails();
    fetchTodayCounts();
  }, [pointId]);

  const fetchPointDetails = async () => {
    try {
      const response = await axios.get(`${API}/points/${pointId}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setPoint(response.data);
    } catch (error) {
      console.error('Error fetching point details:', error);
    }
  };

  const fetchTodayCounts = async () => {
    try {
      const response = await axios.get(`${API}/counts/${pointId}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setCounts({
        male_count: response.data.male_count,
        female_count: response.data.female_count,
        total_count: response.data.total_count
      });
    } catch (error) {
      console.error('Error fetching counts:', error);
    } finally {
      setLoading(false);
    }
  };

  const updateCount = async (gender) => {
    setUpdating(true);
    try {
      const response = await axios.post(`${API}/counts`, {
        point_id: pointId,
        gender: gender
      }, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      
      setCounts({
        male_count: response.data.male_count,
        female_count: response.data.female_count,
        total_count: response.data.total_count
      });
    } catch (error) {
      console.error('Error updating count:', error);
    } finally {
      setUpdating(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100">
      <Navigation />

      {/* Main Counting Interface */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Point Info */}
        <div className="mb-8">
          <button 
            onClick={() => window.location.hash = '#/'}
            className="text-blue-600 hover:text-blue-800 font-medium mb-4 inline-flex items-center"
          >
            <svg className="w-5 h-5 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"></path>
            </svg>
            Ana Sayfaya Dön
          </button>
          <h1 className="text-3xl font-bold text-gray-900">{point?.name}</h1>
          <p className="text-gray-600">{point?.address}</p>
        </div>

        {/* Today's Statistics */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
          <h2 className="text-2xl font-bold text-center text-gray-800 mb-8">Bugünkü Sayım</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl p-6 text-white text-center">
              <div className="text-3xl font-bold">{counts.male_count}</div>
              <div className="text-blue-100 mt-2">Erkek</div>
            </div>
            
            <div className="bg-gradient-to-br from-pink-500 to-pink-600 rounded-xl p-6 text-white text-center">
              <div className="text-3xl font-bold">{counts.female_count}</div>
              <div className="text-pink-100 mt-2">Kadın</div>
            </div>
            
            <div className="bg-gradient-to-br from-purple-500 to-purple-600 rounded-xl p-6 text-white text-center">
              <div className="text-3xl font-bold">{counts.total_count}</div>
              <div className="text-purple-100 mt-2">Toplam</div>
            </div>
          </div>

          {/* Counting Buttons */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <button
              onClick={() => updateCount('male')}
              disabled={updating}
              className="group relative bg-gradient-to-br from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white rounded-2xl p-8 transition-all transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <div className="text-center">
                <div className="inline-flex items-center justify-center w-16 h-16 bg-white bg-opacity-20 rounded-full mb-4">
                  <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C13.1 2 14 2.9 14 4C14 5.1 13.1 6 12 6C10.9 6 10 5.1 10 4C10 2.9 10.9 2 12 2ZM21 9V7L15 7V9C15 9.55 14.55 10 14 10S13 9.55 13 9V7H11V9C11 9.55 10.45 10 10 10S9 9.55 9 9V7H3V9C3 10.1 3.9 11 5 11V22H7V16H9V22H11V11C11.55 11 12.05 10.55 12 10C12.55 10.55 13 11 13.55 11V22H15V16H17V22H19V11C20.1 11 21 10.1 21 9Z"/>
                  </svg>
                </div>
                <div className="text-2xl font-bold">Erkek (+1)</div>
                <div className="text-blue-100 mt-2">Erkek sayısını artır</div>
              </div>
            </button>

            <button
              onClick={() => updateCount('female')}
              disabled={updating}
              className="group relative bg-gradient-to-br from-pink-500 to-pink-600 hover:from-pink-600 hover:to-pink-700 text-white rounded-2xl p-8 transition-all transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <div className="text-center">
                <div className="inline-flex items-center justify-center w-16 h-16 bg-white bg-opacity-20 rounded-full mb-4">
                  <svg className="w-8 h-8" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M12 2C13.1 2 14 2.9 14 4C14 5.1 13.1 6 12 6C10.9 6 10 5.1 10 4C10 2.9 10.9 2 12 2ZM8 7C7.45 7 7 7.45 7 8V22H9V15H11V22H13V15H15V22H17V8C17 7.45 16.55 7 16 7H8Z"/>
                  </svg>
                </div>
                <div className="text-2xl font-bold">Kadın (+1)</div>
                <div className="text-pink-100 mt-2">Kadın sayısını artır</div>
              </div>
            </button>
          </div>

          {updating && (
            <div className="text-center mt-6">
              <div className="inline-flex items-center text-blue-600">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600 mr-2"></div>
                Güncelleniyor...
              </div>
            </div>
          )}
        </div>

        {/* Instructions */}
        <div className="bg-gradient-to-r from-blue-50 to-blue-100 rounded-xl p-6">
          <h3 className="font-semibold text-gray-800 mb-2">Kullanım Talimatları:</h3>
          <ul className="text-sm text-gray-600 space-y-1">
            <li>• Alandan geçen her kişi için ilgili butona basın</li>
            <li>• Sayılar otomatik olarak kaydedilir</li>
            <li>• Sayfa yenilense bile verileriniz kaybolmaz</li>
            <li>• Günlük sayım gece yarısında otomatik sıfırlanır</li>
          </ul>
        </div>
      </main>
    </div>
  );
};

// User Management Component
const UserManagement = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [formData, setFormData] = useState({ username: '', password: '', full_name: '', role: 'user' });

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/admin/users`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setUsers(response.data);
    } catch (error) {
      console.error('Error fetching users:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingUser) {
        await axios.put(`${API}/admin/users/${editingUser.id}`, formData, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
      } else {
        await axios.post(`${API}/admin/users`, formData, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
      }
      fetchUsers();
      setShowModal(false);
      setEditingUser(null);
      setFormData({ username: '', password: '', full_name: '', role: 'user' });
    } catch (error) {
      console.error('Error saving user:', error);
      alert('Kullanıcı kaydedilirken hata oluştu: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleEdit = (user) => {
    setEditingUser(user);
    setFormData({ 
      username: user.username, 
      password: '', 
      full_name: user.full_name, 
      role: user.role 
    });
    setShowModal(true);
  };

  const handleDelete = async (userId) => {
    if (confirm('Bu kullanıcıyı silmek istediğinizden emin misiniz?')) {
      try {
        await axios.delete(`${API}/admin/users/${userId}`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        fetchUsers();
      } catch (error) {
        console.error('Error deleting user:', error);
        alert('Kullanıcı silinirken hata oluştu: ' + (error.response?.data?.detail || error.message));
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h2 className="text-3xl font-bold text-gray-900">Kullanıcı Yönetimi</h2>
            <p className="text-gray-600 mt-2">Sistem kullanıcılarını yönetin</p>
          </div>
          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors"
          >
            Yeni Kullanıcı Ekle
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : (
          <div className="bg-white rounded-xl shadow-lg overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Kullanıcı
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Rol
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Durum
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Kayıt Tarihi
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    İşlemler
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {users.map((user) => (
                  <tr key={user.id}>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div>
                        <div className="text-sm font-medium text-gray-900">{user.full_name}</div>
                        <div className="text-sm text-gray-500">{user.username}</div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                        user.role === 'admin' ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'
                      }`}>
                        {user.role === 'admin' ? 'Yönetici' : 'Kullanıcı'}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                        user.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                      }`}>
                        {user.is_active ? 'Aktif' : 'Pasif'}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {new Date(user.created_at).toLocaleDateString('tr-TR')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <button
                        onClick={() => handleEdit(user)}
                        className="text-blue-600 hover:text-blue-900 mr-3"
                      >
                        Düzenle
                      </button>
                      {user.role !== 'admin' && (
                        <button
                          onClick={() => handleDelete(user.id)}
                          className="text-red-600 hover:text-red-900"
                        >
                          Sil
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Modal */}
        {showModal && (
          <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full flex items-center justify-center">
            <div className="bg-white rounded-lg shadow-xl p-6 m-4 max-w-md w-full">
              <h3 className="text-lg font-semibold mb-4">
                {editingUser ? 'Kullanıcı Düzenle' : 'Yeni Kullanıcı Ekle'}
              </h3>
              
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Kullanıcı Adı
                  </label>
                  <input
                    type="text"
                    value={formData.username}
                    onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {editingUser ? 'Yeni Şifre (Boş bırakarak değiştirmeyebilirsiniz)' : 'Şifre'}
                  </label>
                  <input
                    type="password"
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required={!editingUser}
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Ad Soyad
                  </label>
                  <input
                    type="text"
                    value={formData.full_name}
                    onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Rol
                  </label>
                  <select
                    value={formData.role}
                    onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="user">Kullanıcı</option>
                    <option value="admin">Yönetici</option>
                  </select>
                </div>

                <div className="flex justify-end space-x-3 pt-4">
                  <button
                    type="button"
                    onClick={() => {
                      setShowModal(false);
                      setEditingUser(null);
                      setFormData({ username: '', password: '', full_name: '', role: 'user' });
                    }}
                    className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                  >
                    İptal
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
                  >
                    Kaydet
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

// Point Management Component  
const PointManagement = () => {
  const [points, setPoints] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [editingPoint, setEditingPoint] = useState(null);
  const [assigningPoint, setAssigningPoint] = useState(null);
  const [formData, setFormData] = useState({ name: '', address: '', description: '' });
  const [selectedUsers, setSelectedUsers] = useState([]);

  useEffect(() => {
    fetchPoints();
    fetchUsers();
  }, []);

  const fetchPoints = async () => {
    try {
      const response = await axios.get(`${API}/admin/points`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setPoints(response.data);
    } catch (error) {
      console.error('Error fetching points:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/admin/users`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setUsers(response.data.filter(u => u.role !== 'admin'));
    } catch (error) {
      console.error('Error fetching users:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingPoint) {
        await axios.put(`${API}/admin/points/${editingPoint.id}`, formData, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
      } else {
        await axios.post(`${API}/admin/points`, formData, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
      }
      fetchPoints();
      setShowModal(false);
      setEditingPoint(null);
      setFormData({ name: '', address: '', description: '' });
    } catch (error) {
      console.error('Error saving point:', error);
      alert('Nokta kaydedilirken hata oluştu: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleAssign = async () => {
    try {
      await axios.put(`${API}/admin/points/${assigningPoint.id}/assign`, selectedUsers, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      fetchPoints();
      setShowAssignModal(false);
      setAssigningPoint(null);
      setSelectedUsers([]);
    } catch (error) {
      console.error('Error assigning users:', error);
      alert('Kullanıcı atarken hata oluştu: ' + (error.response?.data?.detail || error.message));
    }
  };

  const togglePointStatus = async (pointId) => {
    try {
      await axios.put(`${API}/admin/points/${pointId}/toggle`, {}, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      fetchPoints();
    } catch (error) {
      console.error('Error toggling point status:', error);
      alert('Nokta durumu değiştirilirken hata oluştu: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleDelete = async (pointId) => {
    if (confirm('Bu sayım noktasını silmek istediğinizden emin misiniz? Tüm veriler silinecektir.')) {
      try {
        await axios.delete(`${API}/admin/points/${pointId}`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        fetchPoints();
      } catch (error) {
        console.error('Error deleting point:', error);
        alert('Nokta silinirken hata oluştu: ' + (error.response?.data?.detail || error.message));
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h2 className="text-3xl font-bold text-gray-900">Sayım Noktası Yönetimi</h2>
            <p className="text-gray-600 mt-2">Sayım noktalarını yönetin ve kullanıcı atayın</p>
          </div>
          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors"
          >
            Yeni Nokta Ekle
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {points.map((point) => (
              <div key={point.id} className="bg-white rounded-xl shadow-lg overflow-hidden">
                <div className="bg-gradient-to-r from-blue-500 to-blue-600 px-6 py-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-xl font-semibold text-white">{point.name}</h3>
                      <p className="text-blue-100 text-sm mt-1">{point.address}</p>
                    </div>
                    <div className={`px-2 py-1 rounded-full text-xs ${
                      point.is_active ? 'bg-green-500 text-white' : 'bg-red-500 text-white'
                    }`}>
                      {point.is_active ? 'Aktif' : 'Pasif'}
                    </div>
                  </div>
                </div>
                
                <div className="p-6">
                  {point.description && (
                    <p className="text-gray-600 mb-4">{point.description}</p>
                  )}
                  
                  <div className="mb-4">
                    <p className="text-sm font-medium text-gray-500 mb-2">
                      Atanmış Kullanıcılar ({point.assigned_users.length})
                    </p>
                    <div className="flex flex-wrap gap-1">
                      {point.assigned_users.slice(0, 3).map((userId) => {
                        const user = users.find(u => u.id === userId);
                        return user ? (
                          <span key={userId} className="inline-flex px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded-full">
                            {user.full_name}
                          </span>
                        ) : null;
                      })}
                      {point.assigned_users.length > 3 && (
                        <span className="inline-flex px-2 py-1 text-xs bg-gray-100 text-gray-600 rounded-full">
                          +{point.assigned_users.length - 3} diğer
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex space-x-2">
                    <button
                      onClick={() => {
                        setEditingPoint(point);
                        setFormData({
                          name: point.name,
                          address: point.address,
                          description: point.description || ''
                        });
                        setShowModal(true);
                      }}
                      className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-2 rounded-lg text-sm transition-colors"
                    >
                      Düzenle
                    </button>
                    
                    <button
                      onClick={() => {
                        setAssigningPoint(point);
                        setSelectedUsers(point.assigned_users);
                        setShowAssignModal(true);
                      }}
                      className="flex-1 bg-blue-100 hover:bg-blue-200 text-blue-700 px-3 py-2 rounded-lg text-sm transition-colors"
                    >
                      Ata
                    </button>
                    
                    <button
                      onClick={() => togglePointStatus(point.id)}
                      className={`px-3 py-2 rounded-lg text-sm transition-colors ${
                        point.is_active 
                          ? 'bg-red-100 hover:bg-red-200 text-red-700' 
                          : 'bg-green-100 hover:bg-green-200 text-green-700'
                      }`}
                    >
                      {point.is_active ? 'Pasifle' : 'Aktifle'}
                    </button>
                  </div>

                  <button
                    onClick={() => handleDelete(point.id)}
                    className="w-full mt-2 bg-red-100 hover:bg-red-200 text-red-700 px-3 py-2 rounded-lg text-sm transition-colors"
                  >
                    Sil
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Point Modal */}
        {showModal && (
          <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full flex items-center justify-center">
            <div className="bg-white rounded-lg shadow-xl p-6 m-4 max-w-md w-full">
              <h3 className="text-lg font-semibold mb-4">
                {editingPoint ? 'Sayım Noktası Düzenle' : 'Yeni Sayım Noktası Ekle'}
              </h3>
              
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Nokta Adı
                  </label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Adres
                  </label>
                  <input
                    type="text"
                    value={formData.address}
                    onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Açıklama
                  </label>
                  <textarea
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    rows="3"
                  />
                </div>

                <div className="flex justify-end space-x-3 pt-4">
                  <button
                    type="button"
                    onClick={() => {
                      setShowModal(false);
                      setEditingPoint(null);
                      setFormData({ name: '', address: '', description: '' });
                    }}
                    className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                  >
                    İptal
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
                  >
                    Kaydet
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Assignment Modal */}
        {showAssignModal && (
          <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full flex items-center justify-center">
            <div className="bg-white rounded-lg shadow-xl p-6 m-4 max-w-md w-full">
              <h3 className="text-lg font-semibold mb-4">
                Kullanıcı Atama: {assigningPoint?.name}
              </h3>
              
              <div className="space-y-3 max-h-60 overflow-y-auto">
                {users.map((user) => (
                  <label key={user.id} className="flex items-center">
                    <input
                      type="checkbox"
                      checked={selectedUsers.includes(user.id)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setSelectedUsers([...selectedUsers, user.id]);
                        } else {
                          setSelectedUsers(selectedUsers.filter(id => id !== user.id));
                        }
                      }}
                      className="rounded border-gray-300 text-blue-600 shadow-sm focus:border-blue-300 focus:ring focus:ring-blue-200 focus:ring-opacity-50"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      {user.full_name} ({user.username})
                    </span>
                  </label>
                ))}
              </div>

              <div className="flex justify-end space-x-3 pt-6">
                <button
                  onClick={() => {
                    setShowAssignModal(false);
                    setAssigningPoint(null);
                    setSelectedUsers([]);
                  }}
                  className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                >
                  İptal
                </button>
                <button
                  onClick={handleAssign}
                  className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
                >
                  Ata
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
};

// Reports Component
const Reports = () => {
  const [points, setPoints] = useState([]);
  const [selectedPoint, setSelectedPoint] = useState('');
  const [reportType, setReportType] = useState('daily');
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    fetchPoints();
    fetchSummary();
  }, []);

  const fetchPoints = async () => {
    try {
      const response = await axios.get(`${API}/admin/points`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setPoints(response.data);
      if (response.data.length > 0) {
        setSelectedPoint(response.data[0].id);
      }
    } catch (error) {
      console.error('Error fetching points:', error);
    }
  };

  const fetchSummary = async () => {
    try {
      const response = await axios.get(`${API}/reports/summary`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setSummary(response.data);
    } catch (error) {
      console.error('Error fetching summary:', error);
    }
  };

  const fetchReport = async () => {
    if (!selectedPoint) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`${API}/reports/point/${selectedPoint}?report_type=${reportType}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      setReportData(response.data);
    } catch (error) {
      console.error('Error fetching report:', error);
    } finally {
      setLoading(false);
    }
  };

  const resetDailyCounts = async () => {
    if (confirm('Bugünün sayımlarını sıfırlamak istediğinizden emin misiniz?')) {
      try {
        await axios.post(`${API}/admin/reset-daily-counts`, {}, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        alert('Günlük sayımlar başarıyla sıfırlandı.');
        fetchSummary();
      } catch (error) {
        console.error('Error resetting daily counts:', error);
        alert('Sayımlar sıfırlanırken hata oluştu: ' + (error.response?.data?.detail || error.message));
      }
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100">
      <Navigation />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h2 className="text-3xl font-bold text-gray-900">Raporlar ve İstatistikler</h2>
            <p className="text-gray-600 mt-2">Detaylı sayım raporlarını görüntüleyin</p>
          </div>
          <button
            onClick={resetDailyCounts}
            className="bg-red-500 hover:bg-red-600 text-white px-6 py-3 rounded-lg font-semibold transition-colors"
          >
            Günlük Sayımları Sıfırla
          </button>
        </div>

        {/* System Summary */}
        {summary && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-xl shadow-lg p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                    <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path>
                    </svg>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Bugün Toplam</p>
                  <p className="text-2xl font-semibold text-gray-900">{summary.today_counts.total}</p>
                  <p className="text-xs text-gray-500">E: {summary.today_counts.male} / K: {summary.today_counts.female}</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                    <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
                    </svg>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Genel Toplam</p>
                  <p className="text-2xl font-semibold text-gray-900">{summary.all_time_counts.total}</p>
                  <p className="text-xs text-gray-500">E: {summary.all_time_counts.male} / K: {summary.all_time_counts.female}</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-purple-500 rounded-full flex items-center justify-center">
                    <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"></path>
                    </svg>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Aktif Noktalar</p>
                  <p className="text-2xl font-semibold text-gray-900">{summary.active_points}</p>
                  <p className="text-xs text-gray-500">Toplam: {summary.total_points}</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-6">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                    <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z"></path>
                    </svg>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Toplam Kullanıcı</p>
                  <p className="text-2xl font-semibold text-gray-900">{summary.total_users}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Report Controls */}
        <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
          <h3 className="text-lg font-semibold mb-4">Rapor Parametreleri</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Sayım Noktası
              </label>
              <select
                value={selectedPoint}
                onChange={(e) => setSelectedPoint(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                {points.map((point) => (
                  <option key={point.id} value={point.id}>
                    {point.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Rapor Türü
              </label>
              <select
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="hourly">Saatlik (Bugün)</option>
                <option value="daily">Günlük (Son 7 Gün)</option>
                <option value="weekly">Haftalık (Son 4 Hafta)</option>
                <option value="all">Genel İstatistik</option>
              </select>
            </div>

            <div className="flex items-end">
              <button
                onClick={fetchReport}
                disabled={loading || !selectedPoint}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-semibold transition-colors disabled:opacity-50"
              >
                {loading ? 'Yükleniyor...' : 'Raporu Getir'}
              </button>
            </div>
          </div>
        </div>

        {/* Report Data */}
        {reportData && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h3 className="text-lg font-semibold mb-4">
              {reportData.point_name} - {reportData.report_type === 'hourly' ? 'Saatlik' : 
                reportData.report_type === 'daily' ? 'Günlük' :
                reportData.report_type === 'weekly' ? 'Haftalık' : 'Genel'} Rapor
            </h3>

            {reportData.report_type === 'hourly' && (
              <div>
                {reportData.hourly_data && reportData.hourly_data.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Saat</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Erkek</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Kadın</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Toplam</th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {reportData.hourly_data.map((item) => (
                          <tr key={item.hour}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{item.hour}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.male}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.female}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{item.total}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-gray-500 text-center py-8">Bugün henüz veri bulunmuyor.</p>
                )}
              </div>
            )}

            {reportData.report_type === 'daily' && (
              <div>
                {reportData.daily_data && reportData.daily_data.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Tarih</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Erkek</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Kadın</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Toplam</th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {reportData.daily_data.map((item) => (
                          <tr key={item.date}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                              {new Date(item.date).toLocaleDateString('tr-TR')}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.male_count}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.female_count}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{item.total_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-gray-500 text-center py-8">Son 7 günde veri bulunmuyor.</p>
                )}
              </div>
            )}

            {reportData.report_type === 'weekly' && (
              <div>
                {reportData.weekly_data && reportData.weekly_data.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Hafta Başlangıcı</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Erkek</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Kadın</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Toplam</th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Gün Sayısı</th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {reportData.weekly_data.map((item) => (
                          <tr key={item.week_start}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                              {new Date(item.week_start).toLocaleDateString('tr-TR')}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.male}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.female}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{item.total}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{item.days}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-gray-500 text-center py-8">Son 4 haftada veri bulunmuyor.</p>
                )}
              </div>
            )}

            {reportData.report_type === 'all_time' && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl p-6 text-white text-center">
                  <div className="text-3xl font-bold">{reportData.total_male}</div>
                  <div className="text-blue-100 mt-2">Toplam Erkek</div>
                </div>
                
                <div className="bg-gradient-to-br from-pink-500 to-pink-600 rounded-xl p-6 text-white text-center">
                  <div className="text-3xl font-bold">{reportData.total_female}</div>
                  <div className="text-pink-100 mt-2">Toplam Kadın</div>
                </div>
                
                <div className="bg-gradient-to-br from-purple-500 to-purple-600 rounded-xl p-6 text-white text-center">
                  <div className="text-3xl font-bold">{reportData.total_count}</div>
                  <div className="text-purple-100 mt-2">Genel Toplam</div>
                </div>
                
                <div className="bg-gradient-to-br from-green-500 to-green-600 rounded-xl p-6 text-white text-center">
                  <div className="text-3xl font-bold">{reportData.average_per_day}</div>
                  <div className="text-green-100 mt-2">Günlük Ortalama</div>
                </div>

                {reportData.busiest_day && (
                  <div className="md:col-span-2 bg-gradient-to-br from-orange-500 to-orange-600 rounded-xl p-6 text-white">
                    <div className="text-center">
                      <div className="text-2xl font-bold">En Yoğun Gün</div>
                      <div className="text-orange-100 mt-2">
                        {new Date(reportData.busiest_day.date).toLocaleDateString('tr-TR')}
                      </div>
                      <div className="text-3xl font-bold mt-2">{reportData.busiest_day.count} kişi</div>
                    </div>
                  </div>
                )}
                
                <div className="md:col-span-2 bg-gradient-to-br from-gray-500 to-gray-600 rounded-xl p-6 text-white">
                  <div className="text-center">
                    <div className="text-2xl font-bold">Toplam Aktif Gün</div>
                    <div className="text-3xl font-bold mt-2">{reportData.total_days}</div>
                    <div className="text-gray-100 mt-2">Sayım yapılan gün sayısı</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

// Router Component
const Router = () => {
  const [currentRoute, setCurrentRoute] = useState(window.location.hash.slice(1) || '/');
  
  useEffect(() => {
    const handleHashChange = () => {
      setCurrentRoute(window.location.hash.slice(1) || '/');
    };
    
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, []);
  
  const [route, params] = currentRoute.split('/').filter(Boolean);

  if (route === 'count' && params) {
    return <CountingInterface pointId={params} />;
  } else if (route === 'admin' && params === 'users') {
    return <UserManagement />;
  } else if (route === 'admin' && params === 'points') {
    return <PointManagement />;
  } else if (route === 'reports') {
    return <Reports />;
  }

  return <Dashboard />;
};

// Main App Component
function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-blue-100 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="App">
      {user ? <Router /> : <LoginPage />}
    </div>
  );
}

// Main App with Provider
export default function AppWithProvider() {
  return (
    <AuthProvider>
      <App />
    </AuthProvider>
  );
}