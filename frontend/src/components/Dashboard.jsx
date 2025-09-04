import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ChatBubbleLeftRightIcon,
  HeartIcon,
  ChartBarIcon,
  UserIcon,
  CalendarIcon,
  ChatBubbleLeftIcon
} from '@heroicons/react/24/outline';
import axios from 'axios';


const Dashboard = ({ user }) => {
  const [stats, setStats] = useState({
    totalMoods: 0,
    averageMood: 0,
    moodTrend: 'stable',
    lastMoodDate: null
  });
  const [loading, setLoading] = useState(true);
  const [dailyQuote, setDailyQuote] = useState(null);

  // Collection of health and wellness quotes
  const quotes = [
    {
      text: "Health is not just about what you're eating. It's about what you're thinking and saying.",
      author: "Anonymous"
    },
    {
      text: "The greatest wealth is health.",
      author: "Virgil"
    },
    {
      text: "Take care of your body. It's the only place you have to live.",
      author: "Jim Rohn"
    },
    {
      text: "Your health is an investment, not an expense.",
      author: "Anonymous"
    },
    {
      text: "The body achieves what the mind believes.",
      author: "Anonymous"
    },
    {
      text: "Health is a relationship between you and your body.",
      author: "Terri Guillemets"
    },
    {
      text: "Wellness is the complete integration of body, mind, and spirit.",
      author: "Greg Anderson"
    },
    {
      text: "The only bad workout is the one that didn't happen.",
      author: "Anonymous"
    },
    {
      text: "Your body hears everything your mind says.",
      author: "Naomi Judd"
    },
    {
      text: "Health is not valued till sickness comes.",
      author: "Thomas Fuller"
    },
    {
      text: "The mind and body are not separate. What affects one, affects the other.",
      author: "Anonymous"
    },
    {
      text: "Every day is a new beginning. Take a deep breath and start again.",
      author: "Anonymous"
    },
    {
      text: "Self-care is not selfish. You cannot serve from an empty vessel.",
      author: "Eleanor Brown"
    },
    {
      text: "The greatest healing therapy is friendship and love.",
      author: "Hubert H. Humphrey"
    },
    {
      text: "Happiness is the highest form of health.",
      author: "Dalai Lama"
    },
    {
      text: "Your health is what you make of it. Everything you do and think either adds to the vitality, energy, and spirit you possess or takes away from it.",
      author: "Ann Wigmore"
    },
    {
      text: "The doctor of the future will give no medicine, but will instruct his patient in the care of the human frame, in diet, and in the cause and prevention of disease.",
      author: "Thomas Edison"
    },
    {
      text: "Health and cheerfulness naturally beget each other.",
      author: "Joseph Addison"
    },
    {
      text: "The first wealth is health.",
      author: "Ralph Waldo Emerson"
    },
    {
      text: "A healthy outside starts from the inside.",
      author: "Robert Urich"
    },
    {
      text: "Don't count the days, make the days count.",
      author: "Muhammad Ali"
    },
    {
      text: "The only way to do great work is to love what you do.",
      author: "Steve Jobs"
    },
    {
      text: "Life is not about waiting for the storm to pass but learning to dance in the rain.",
      author: "Vivian Greene"
    },
    {
      text: "The best time to plant a tree was 20 years ago. The second best time is now.",
      author: "Chinese Proverb"
    },
    {
      text: "Small progress is still progress.",
      author: "Anonymous"
    },
    {
      text: "You are never too old to set another goal or to dream a new dream.",
      author: "C.S. Lewis"
    },
    {
      text: "The only person you are destined to become is the person you decide to be.",
      author: "Ralph Waldo Emerson"
    },
    {
      text: "Believe you can and you're halfway there.",
      author: "Theodore Roosevelt"
    }
  ];

  useEffect(() => {
    fetchDashboardStats();
    getDailyQuote();
  }, []);

  const getDailyQuote = () => {
    const today = new Date();
    const dayOfYear = Math.floor((today - new Date(today.getFullYear(), 0, 0)) / (1000 * 60 * 60 * 24));
    const quoteIndex = dayOfYear % quotes.length;
    setDailyQuote(quotes[quoteIndex]);
  };

  const fetchDashboardStats = async () => {
    try {
      const token = localStorage.getItem('token');
      const headers = { Authorization: `Bearer ${token}` };
      
      const [moodHistoryRes, analyticsRes] = await Promise.all([
        axios.get(`http://localhost:5000/api/mood/${user.id}?days=30`, { headers }),
        axios.get(`http://localhost:5000/api/mood/analytics/${user.id}?days=30`, { headers })
      ]);

      const moodHistory = moodHistoryRes.data.moods;
      const analytics = analyticsRes.data;

      setStats({
        totalMoods: analytics.total_entries,
        averageMood: analytics.average_mood,
        moodTrend: analytics.mood_trend,
        lastMoodDate: moodHistory.length > 0 ? new Date(moodHistory[0].date) : null
      });
    } catch (error) {
      console.error('Error fetching dashboard stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const getMoodTrendColor = (trend) => {
    switch (trend) {
      case 'improving': return 'text-green-600';
      case 'declining': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  const getMoodTrendIcon = (trend) => {
    switch (trend) {
      case 'improving': return '↗️';
      case 'declining': return '↘️';
      default: return '→';
    }
  };

  const quickActions = [
    {
      title: 'Chat with MedBot',
      description: 'Get health advice and answers',
      icon: ChatBubbleLeftRightIcon,
      href: '/chat',
      color: 'bg-blue-500'
    },
    {
      title: 'Track Your Mood',
      description: 'Record how you\'re feeling today',
      icon: HeartIcon,
      href: '/mood',
      color: 'bg-pink-500'
    },
    {
      title: 'View Mood History',
      description: 'See your mood patterns over time',
      icon: ChartBarIcon,
      href: '/mood-history',
      color: 'bg-green-500'
    }
  ];

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Welcome Section */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">
          Welcome back, {user.name}! 👋
        </h1>
        <p className="text-gray-600 mt-2">
          How are you feeling today? Let's check in on your health and mood.
        </p>
      </div>

      {/* Daily Quote Section */}
      {dailyQuote && (
        <div className="mb-8">
          <div className="card bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <ChatBubbleLeftIcon className="h-6 w-6 text-blue-500 mt-1" />
              </div>
              <div className="ml-4">
                <blockquote className="text-lg italic text-gray-800 mb-2">
                  "{dailyQuote.text}"
                </blockquote>
                <cite className="text-sm text-gray-600">
                  — {dailyQuote.author}
                </cite>
                <p className="text-xs text-gray-500 mt-2">
                  Daily inspiration • Refreshes every day
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <HeartIcon className="h-8 w-8 text-pink-500" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Mood Entries</p>
              <p className="text-2xl font-semibold text-gray-900">{stats.totalMoods}</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <ChartBarIcon className="h-8 w-8 text-green-500" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Average Mood</p>
              <p className="text-2xl font-semibold text-gray-900">
                {stats.averageMood > 0 ? `${stats.averageMood}/10` : 'N/A'}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <span className="text-2xl">{getMoodTrendIcon(stats.moodTrend)}</span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Mood Trend</p>
              <p className={`text-lg font-semibold capitalize ${getMoodTrendColor(stats.moodTrend)}`}>
                {stats.moodTrend}
              </p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <CalendarIcon className="h-8 w-8 text-blue-500" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Last Entry</p>
              <p className="text-lg font-semibold text-gray-900">
                {stats.lastMoodDate ? 
                  stats.lastMoodDate.toLocaleDateString() : 
                  'No entries yet'
                }
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="mb-8">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {quickActions.map((action) => (
            <Link
              key={action.title}
              to={action.href}
              className="card hover:shadow-lg transition-shadow duration-200 cursor-pointer"
            >
              <div className="flex items-center">
                <div className={`flex-shrink-0 ${action.color} rounded-lg p-3`}>
                  <action.icon className="h-6 w-6 text-white" />
                </div>
                <div className="ml-4">
                  <h3 className="text-lg font-medium text-gray-900">{action.title}</h3>
                  <p className="text-sm text-gray-500">{action.description}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* Daily Check-in Reminder */}
      <div className="card bg-gradient-to-r from-primary-50 to-secondary-50 border-primary-200">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-medium text-gray-900">Daily Mood Check-in</h3>
            <p className="text-gray-600 mt-1">
              Track your mood to better understand your mental well-being patterns.
            </p>
          </div>
          <Link
            to="/mood"
            className="btn-primary"
          >
            Check In Now
          </Link>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
