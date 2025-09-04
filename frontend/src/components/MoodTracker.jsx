import { useState, useEffect } from 'react';
import { HeartIcon, CalendarIcon } from '@heroicons/react/24/outline';
import axios from 'axios';

const MoodTracker = ({ user }) => {
  const [selectedMood, setSelectedMood] = useState(null);
  const [moodScore, setMoodScore] = useState(5);
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');
  const [todayMood, setTodayMood] = useState(null);

  const moodOptions = [
    { emoji: '😢', label: 'Very Sad', score: 1, color: 'bg-red-500' },
    { emoji: '😔', label: 'Sad', score: 2, color: 'bg-orange-500' },
    { emoji: '😐', label: 'Neutral', score: 3, color: 'bg-yellow-500' },
    { emoji: '🙂', label: 'Okay', score: 4, color: 'bg-blue-500' },
    { emoji: '😊', label: 'Good', score: 5, color: 'bg-green-500' },
    { emoji: '😄', label: 'Great', score: 6, color: 'bg-green-600' },
    { emoji: '🤩', label: 'Excellent', score: 7, color: 'bg-purple-500' },
    { emoji: '🥰', label: 'Amazing', score: 8, color: 'bg-pink-500' },
    { emoji: '🤗', label: 'Fantastic', score: 9, color: 'bg-indigo-500' },
    { emoji: '🤩', label: 'Perfect', score: 10, color: 'bg-red-600' }
  ];

  useEffect(() => {
    checkTodayMood();
  }, []);

  const checkTodayMood = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`http://localhost:5000/api/mood/${user.id}?days=1`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      if (response.data.moods.length > 0) {
        const todayMoodData = response.data.moods[0];
        setTodayMood(todayMoodData);
        setSelectedMood(moodOptions.find(mood => mood.score === todayMoodData.mood_score));
        setMoodScore(todayMoodData.mood_score);
        setNotes(todayMoodData.notes || '');
      }
    } catch (error) {
      console.error('Error checking today\'s mood:', error);
    }
  };

  const handleMoodSelect = (mood) => {
    setSelectedMood(mood);
    setMoodScore(mood.score);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedMood) {
      setError('Please select a mood');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const token = localStorage.getItem('token');
      await axios.post('http://localhost:5000/api/mood', {
        mood_score: moodScore,
        mood_emoji: selectedMood.emoji,
        notes: notes
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });

      setSuccess(todayMood ? 'Mood updated successfully!' : 'Mood saved successfully!');
      setTodayMood({ mood_score: moodScore, mood_emoji: selectedMood.emoji, notes });
      
      // Clear form after successful submission
      setTimeout(() => {
        setSuccess('');
      }, 3000);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to save mood. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const getMoodDescription = (score) => {
    if (score <= 2) return 'I hope tomorrow is better! 💙';
    if (score <= 4) return 'Hang in there! 🌟';
    if (score <= 6) return 'That\'s good! 😊';
    if (score <= 8) return 'Wonderful! 🌈';
    return 'Fantastic! You\'re amazing! ✨';
  };

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="card">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="mx-auto h-16 w-16 bg-pink-100 rounded-full flex items-center justify-center mb-4">
            <HeartIcon className="h-8 w-8 text-pink-600" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900">How are you feeling today?</h1>
          <p className="text-gray-600 mt-2">
            Track your mood to better understand your mental well-being
          </p>
          <div className="flex items-center justify-center mt-2 text-sm text-gray-500">
            <CalendarIcon className="h-4 w-4 mr-1" />
            {new Date().toLocaleDateString('en-US', { 
              weekday: 'long', 
              year: 'numeric', 
              month: 'long', 
              day: 'numeric' 
            })}
          </div>
        </div>

        {/* Success/Error Messages */}
        {success && (
          <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-md mb-6">
            {success}
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-md mb-6">
            {error}
          </div>
        )}

        {/* Today's Mood Display */}
        {todayMood && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
            <h3 className="text-sm font-medium text-blue-900 mb-2">Today's Mood:</h3>
            <div className="flex items-center space-x-3">
              <span className="text-2xl">{todayMood.mood_emoji}</span>
              <span className="text-blue-900 font-medium">
                {moodOptions.find(mood => mood.score === todayMood.mood_score)?.label}
              </span>
              <span className="text-blue-700">({todayMood.mood_score}/10)</span>
            </div>
            {todayMood.notes && (
              <p className="text-blue-800 text-sm mt-2 italic">"{todayMood.notes}"</p>
            )}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {/* Mood Selection */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-3">
              Select your mood:
            </label>
            <div className="grid grid-cols-5 gap-3">
              {moodOptions.map((mood) => (
                <button
                  key={mood.score}
                  type="button"
                  onClick={() => handleMoodSelect(mood)}
                  className={`p-3 rounded-lg border-2 transition-all duration-200 ${
                    selectedMood?.score === mood.score
                      ? 'border-primary-500 bg-primary-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="text-2xl mb-1">{mood.emoji}</div>
                  <div className="text-xs text-gray-600">{mood.label}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Mood Scale */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Mood Scale: {moodScore}/10
            </label>
            <input
              type="range"
              min="1"
              max="10"
              value={moodScore}
              onChange={(e) => {
                const score = parseInt(e.target.value);
                setMoodScore(score);
                setSelectedMood(moodOptions.find(mood => mood.score === score));
              }}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer slider"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>Very Low</span>
              <span>Very High</span>
            </div>
          </div>

          {/* Mood Description */}
          {selectedMood && (
            <div className="mb-6 p-4 bg-gray-50 rounded-lg">
              <p className="text-center text-gray-700">
                {getMoodDescription(moodScore)}
              </p>
            </div>
          )}

          {/* Notes */}
          <div className="mb-6">
            <label htmlFor="notes" className="block text-sm font-medium text-gray-700 mb-2">
              Additional Notes (Optional)
            </label>
            <textarea
              id="notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="How was your day? Any specific events or feelings you'd like to note?"
              className="input-field h-24 resize-none"
              maxLength={500}
            />
            <p className="text-xs text-gray-500 mt-1">
              {notes.length}/500 characters
            </p>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading || !selectedMood}
            className="btn-primary w-full disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? (
              <div className="flex items-center justify-center">
                <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-2"></div>
                Saving...
              </div>
            ) : (
              todayMood ? 'Update Today\'s Mood' : 'Save Today\'s Mood'
            )}
          </button>
        </form>

        {/* Tips */}
        <div className="mt-6 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
          <h4 className="text-sm font-medium text-yellow-800 mb-2">💡 Tips for Mood Tracking:</h4>
          <ul className="text-xs text-yellow-700 space-y-1">
            <li>• Track your mood at the same time each day for consistency</li>
            <li>• Note any patterns or triggers that affect your mood</li>
            <li>• Be honest with yourself - it's okay to have ups and downs</li>
            <li>• Use the notes section to record significant events or feelings</li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default MoodTracker;
