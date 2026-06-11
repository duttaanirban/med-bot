# MedBot Project

## Overview
MedBot is a full-stack medical chatbot application with a React frontend and Flask backend. The backend supports free local chat through Ollama, optional Gemini support, and a simple offline fallback, plus MongoDB Atlas for user and mood data.

## Prerequisites
- Python 3.10+
- Node.js 18+
- MongoDB Atlas account
- Ollama for free local chat, or a Gemini API key if you want cloud chat

## Backend Setup
1. **Install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
2. **Configure environment:**
   - Create `backend/.env`
   - Fill in:
     - `CHAT_PROVIDER=ollama`
     - `OLLAMA_BASE_URL=http://127.0.0.1:11434`
     - `OLLAMA_MODEL=llama3.2:3b`
     - `MONGODB_URI=your_mongodb_atlas_uri`
     - `SECRET_KEY=your_flask_secret_key`
3. **Run the backend server:**
   ```bash
   python app.py
   ```
   The server will start at `http://127.0.0.1:5000`.

## Ollama Setup
1. Install Ollama from `https://ollama.com/download`
2. Pull a model:
   ```bash
   ollama pull llama3.2:3b
   ```
3. Start Ollama and keep it running while using chat.

## Frontend Setup
1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```
2. **Start the frontend dev server:**
   ```bash
   npm run dev
   ```
   The app will be available at `http://localhost:5173`.

## Usage
- Register and log in from the frontend.
- Chat with MedBot using Ollama, Gemini, or offline fallback mode.
- Track and view mood history.

## API Endpoints
- `POST /api/register` - Register a new user
- `POST /api/login` - Log in
- `POST /api/hf-test` - Chatbot response
- `POST /api/mood` - Save mood
- `GET /api/mood/<user_id>` - Get mood history
- `GET /api/mood/analytics/<user_id>` - Mood analytics
- `GET /api/profile` - Get user profile
- `GET /api/health` - Health check

## Notes
- Do not commit `.env` or sensitive data files to Git.
- Make sure your MongoDB Atlas cluster allows connections from your IP.
- Ollama is free for local use on your machine.

## Troubleshooting
- If you see "database unavailable", check your `.env` and MongoDB Atlas IP whitelist.
- If chat is using Ollama and not responding, make sure Ollama is installed, running, and the configured model has been pulled.
- If you switch back to Gemini and see errors, verify your API key, model name, billing, and quota.

## License
MIT
