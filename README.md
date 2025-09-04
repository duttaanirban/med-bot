# Medical Assistant Chatbot with Mood Tracking

A comprehensive web-based medical assistant chatbot that allows users to interact using natural language, receive health advice, and track their daily moods. The system features a modern, responsive UI and uses AI (via OpenAI API) for conversational responses. Moods are tracked and visualized to help users gain insights into their mental well-being.

## 🚀 Features

### Core Features
- **AI-Powered Medical Chatbot**: Get health advice and answers using OpenAI's GPT model
- **Mood Tracking**: Daily mood tracking with emoji selection and numerical scale (1-10)
- **Mood Analytics**: Visualize mood patterns with charts and analytics
- **User Authentication**: Secure user registration and login with JWT tokens
- **Responsive Design**: Modern UI that works on desktop and mobile devices

### Advanced Features
- **Real-time Chat Interface**: Interactive chat with message history
- **Mood History Visualization**: Multiple chart types (line, bar, pie) for mood analysis
- **Mood Trends**: Automatic trend analysis (improving, declining, stable)
- **Notes & Context**: Add personal notes to mood entries
- **Dashboard Overview**: Quick stats and insights at a glance

## 🛠️ Tech Stack

### Frontend
- **React.js** - Modern UI framework
- **Vite** - Fast build tool and dev server
- **Tailwind CSS** - Utility-first CSS framework
- **React Router** - Client-side routing
- **Axios** - HTTP client for API calls
- **Recharts** - Chart library for data visualization
- **Heroicons** - Beautiful SVG icons

### Backend
- **Python Flask** - Web framework
- **MongoDB** - NoSQL database
- **PyMongo** - MongoDB driver for Python
- **OpenAI API** - AI-powered responses
- **JWT** - Authentication tokens
- **bcrypt** - Password hashing
- **Flask-CORS** - Cross-origin resource sharing

## 📁 Project Structure

```
med-bot/
├── frontend/                 # React frontend application
│   ├── src/
│   │   ├── components/       # React components
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Chat.jsx
│   │   │   ├── MoodTracker.jsx
│   │   │   ├── MoodHistory.jsx
│   │   │   └── Navbar.jsx
│   │   ├── App.jsx
│   │   └── index.css
│   ├── package.json
│   └── tailwind.config.js
├── backend/                  # Flask backend application
│   ├── app.py               # Main Flask application
│   ├── requirements.txt    # Python dependencies
│   └── env.example         # Environment variables template
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Node.js (v16 or higher)
- Python (v3.8 or higher)
- MongoDB (local or cloud instance)
- OpenAI API key

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   cp env.example .env
   ```
   Edit `.env` file with your actual values:
   ```env
   SECRET_KEY=your-secret-key-change-this-in-production
   OPENAI_API_KEY=your-openai-api-key-here
   MONGODB_URI=mongodb://localhost:27017/
   ```

5. **Start the backend server:**
   ```bash
   python app.py
   ```
   The backend will run on `http://localhost:5000`

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start the development server:**
   ```bash
   npm run dev
   ```
   The frontend will run on `http://localhost:5173`

## 📚 API Documentation

### Authentication Endpoints

#### POST `/api/register`
Register a new user.
```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "password": "password123"
}
```

#### POST `/api/login`
Login user.
```json
{
  "email": "john@example.com",
  "password": "password123"
}
```

### Chat Endpoints

#### POST `/api/chat`
Send a message to the AI chatbot.
```json
{
  "message": "What are the symptoms of a cold?"
}
```

### Mood Tracking Endpoints

#### POST `/api/mood`
Save or update today's mood entry.
```json
{
  "mood_score": 7,
  "mood_emoji": "😊",
  "notes": "Had a great day at work!"
}
```

#### GET `/api/mood/{user_id}`
Get mood history for a user.
```
Query parameters:
- days: Number of days to fetch (default: 30)
```

#### GET `/api/mood/analytics/{user_id}`
Get mood analytics for a user.
```
Query parameters:
- days: Number of days to analyze (default: 30)
```

### User Endpoints

#### GET `/api/profile`
Get current user profile.

#### GET `/api/health`
Health check endpoint.

## 🔐 Authentication

The application uses JWT (JSON Web Tokens) for authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## 📊 Mood Tracking Features

### Mood Scale
- **1-2**: Very Sad 😢
- **3-4**: Sad 😔
- **5-6**: Neutral/Okay 😐🙂
- **7-8**: Good/Great 😊😄
- **9-10**: Excellent/Amazing 🤩🥰

### Analytics
- **Average Mood**: Calculated over selected time period
- **Mood Trend**: Automatic trend analysis (improving/declining/stable)
- **Most Common Mood**: Frequently used mood emoji
- **Mood Range**: Min/max mood scores

## 🎨 UI Components

### Dashboard
- Welcome message with user's name
- Quick stats cards (total entries, average mood, trend, last entry)
- Quick action buttons for navigation
- Daily check-in reminder

### Chat Interface
- Real-time message exchange
- Message history with timestamps
- Loading states and error handling
- Medical disclaimer

### Mood Tracker
- Emoji-based mood selection
- Numerical scale slider (1-10)
- Optional notes field
- Today's mood display
- Helpful tips and guidance

### Mood History
- Multiple chart types (line, bar, pie)
- Time range selection
- Analytics summary
- Recent entries list
- Interactive tooltips

## 🔧 Configuration

### Environment Variables

#### Backend (.env)
```env
SECRET_KEY=your-secret-key-change-this-in-production
OPENAI_API_KEY=your-openai-api-key-here
MONGODB_URI=mongodb://localhost:27017/
FLASK_ENV=development
DEBUG=True
```

### Database Schema

#### Users Collection
```json
{
  "_id": "ObjectId",
  "email": "string",
  "password": "hashed_string",
  "name": "string",
  "created_at": "datetime"
}
```

#### Moods Collection
```json
{
  "_id": "ObjectId",
  "user_id": "string",
  "mood_score": "number",
  "mood_emoji": "string",
  "notes": "string",
  "date": "datetime",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### Chat History Collection
```json
{
  "_id": "ObjectId",
  "user_id": "string",
  "user_message": "string",
  "ai_response": "string",
  "timestamp": "datetime"
}
```

## 🚀 Deployment

### Backend Deployment
1. Set up a production MongoDB instance
2. Configure environment variables for production
3. Deploy to your preferred platform (Heroku, AWS, etc.)
4. Set `FLASK_ENV=production` and `DEBUG=False`

### Frontend Deployment
1. Build the production version:
   ```bash
   npm run build
   ```
2. Deploy the `dist` folder to your hosting platform
3. Update API endpoints to point to your production backend

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License.

## ⚠️ Disclaimer

This application provides general health information only and is not a substitute for professional medical advice. Always consult with a healthcare provider for medical concerns or emergencies.

## 🆘 Support

For support or questions, please open an issue on GitHub or contact the development team.

---

**Built with ❤️ using React, Flask, and OpenAI**
