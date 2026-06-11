import { useState, useEffect } from 'react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { 
  ChartBarIcon, 
  CalendarIcon,
  MinusIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon
} from '@heroicons/react/24/outline';
import axios from 'axios';

const MoodHistory = ({ user }) => {
  const [moodData, setMoodData] = useState([]);
  const [analytics, setAnalytics] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [timeRange, setTimeRange] = useState(30);

  const COLORS = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9'];

  useEffect(() => {
    fetchMoodData();
  }, [timeRange]);

  const fetchMoodData = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      const headers = { Authorization: `Bearer ${token}` };
      
      const [moodHistoryRes, analyticsRes] = await Promise.all([
        axios.get(`http://localhost:5000/api/mood/${user.id}?days=${timeRange}`, { headers }),
        axios.get(`http://localhost:5000/api/mood/analytics/${user.id}?days=${timeRange}`, { headers })
      ]);

      const moods = moodHistoryRes.data.moods;
      const analyticsData = analyticsRes.data;

      // Process mood data for charts
      const processedData = moods.map(mood => ({
        date: new Date(mood.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        score: mood.mood_score,
        emoji: mood.mood_emoji,
        notes: mood.notes,
        fullDate: new Date(mood.date)
      })).sort((a, b) => a.fullDate - b.fullDate);

      setMoodData(processedData);
      setAnalytics(analyticsData);
    } catch (err) {
      setError('Failed to load mood data. Please try again.');
      console.error('Error fetching mood data:', err);
    } finally {
      setLoading(false);
    }
  };

  const getMoodEmojiCounts = () => {
    const emojiCounts = {};
    moodData.forEach(mood => {
      emojiCounts[mood.emoji] = (emojiCounts[mood.emoji] || 0) + 1;
    });

    return Object.entries(emojiCounts).map(([emoji, count]) => ({
      name: emoji,
      value: count
    }));
  };

  const getTrendIcon = (trend) => {
    switch (trend) {
      case 'improving': return <ArrowTrendingUpIcon className="h-5 w-5 text-green-600" />;
      case 'declining': return <ArrowTrendingDownIcon className="h-5 w-5 text-red-600" />;
      default: return <MinusIcon className="h-5 w-5 text-gray-600" />;
    }
  };

  const getTrendColor = (trend) => {
    switch (trend) {
      case 'improving': return 'text-green-600';
      case 'declining': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Mood History & Analytics</h1>
        <p className="text-gray-600 mt-2">
          Track your emotional well-being over time and discover patterns
        </p>
      </div>

      {/* Error Message */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-md mb-6">
          {error}
        </div>
      )}

      {/* Time Range Selector */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Time Range
        </label>
        <select
          value={timeRange}
          onChange={(e) => setTimeRange(parseInt(e.target.value))}
          className="input-field max-w-xs"
        >
          <option value={7}>Last 7 days</option>
          <option value={14}>Last 14 days</option>
          <option value={30}>Last 30 days</option>
          <option value={60}>Last 60 days</option>
          <option value={90}>Last 90 days</option>
        </select>
      </div>

      {/* Analytics Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center">
            <ChartBarIcon className="h-8 w-8 text-blue-500" />
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Entries</p>
              <p className="text-2xl font-semibold text-gray-900">{analytics.total_entries || 0}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="h-8 w-8 bg-green-100 rounded-lg flex items-center justify-center">
              <span className="text-lg">📊</span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Average Mood</p>
              <p className="text-2xl font-semibold text-gray-900">
                {analytics.average_mood ? `${analytics.average_mood}/10` : 'N/A'}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="h-8 w-8 bg-purple-100 rounded-lg flex items-center justify-center">
              {getTrendIcon(analytics.mood_trend)}
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Mood Trend</p>
              <p className={`text-lg font-semibold capitalize ${getTrendColor(analytics.mood_trend)}`}>
                {analytics.mood_trend || 'stable'}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="h-8 w-8 bg-pink-100 rounded-lg flex items-center justify-center">
              <span className="text-lg">{analytics.most_common_mood || '😊'}</span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Most Common</p>
              <p className="text-lg font-semibold text-gray-900">
                {analytics.most_common_mood || 'N/A'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
        {/* Mood Trend Chart */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Mood Trend Over Time</h3>
          {moodData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={moodData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis domain={[0, 10]} />
                <Tooltip 
                  content={({ active, payload, label }) => {
                    if (active && payload && payload.length) {
                      return (
                        <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
                          <p className="font-medium">{label}</p>
                          <p className="text-primary-600">
                            Mood: {payload[0].value}/10 {payload[0].payload.emoji}
                          </p>
                          {payload[0].payload.notes && (
                            <p className="text-sm text-gray-600 mt-1">
                              "{payload[0].payload.notes}"
                            </p>
                          )}
                        </div>
                      );
                    }
                    return null;
                  }}
                />
                <Line 
                  type="monotone" 
                  dataKey="score" 
                  stroke="#3B82F6" 
                  strokeWidth={2}
                  dot={{ fill: '#3B82F6', strokeWidth: 2, r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-300 flex items-center justify-center text-gray-500">
              No mood data available for the selected time range
            </div>
          )}
        </div>

        {/* Mood Distribution Chart */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Mood Distribution</h3>
          {moodData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={getMoodEmojiCounts()}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {getMoodEmojiCounts().map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-300 flex items-center justify-center text-gray-500">
              No mood data available for the selected time range
            </div>
          )}
        </div>
      </div>

      {/* Mood Range Chart */}
      <div className="card mb-8">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Mood Range Analysis</h3>
        {moodData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={moodData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis domain={[0, 10]} />
              <Tooltip 
                content={({ active, payload, label }) => {
                  if (active && payload && payload.length) {
                    return (
                      <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
                        <p className="font-medium">{label}</p>
                        <p className="text-primary-600">
                          Mood: {payload[0].value}/10 {payload[0].payload.emoji}
                        </p>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              <Bar dataKey="score" fill="#10B981" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-300 flex items-center justify-center text-gray-500">
            No mood data available for the selected time range
          </div>
        )}
      </div>

      {/* Recent Mood Entries */}
      <div className="card">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Mood Entries</h3>
        {moodData.length > 0 ? (
          <div className="space-y-4">
            {moodData.slice(-10).reverse().map((mood, index) => (
              <div key={index} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center space-x-4">
                  <span className="text-2xl">{mood.emoji}</span>
                  <div>
                    <p className="font-medium text-gray-900">
                      {mood.fullDate.toLocaleDateString('en-US', { 
                        weekday: 'short', 
                        month: 'short', 
                        day: 'numeric' 
                      })}
                    </p>
                    <p className="text-sm text-gray-600">Mood: {mood.score}/10</p>
                  </div>
                </div>
                {mood.notes && (
                  <p className="text-sm text-gray-600 italic max-w-xs truncate">
                    "{mood.notes}"
                  </p>
                )}
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-500">
            <CalendarIcon className="mx-auto h-12 w-12 text-gray-400 mb-4" />
            <p>No mood entries found for the selected time range</p>
            <p className="text-sm mt-1">Start tracking your mood to see your history here</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default MoodHistory;
