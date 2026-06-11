from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
from datetime import UTC
import jwt
import bcrypt
from dotenv import load_dotenv
import json
from bson.objectid import ObjectId
import requests
import logging

# Load environment variables
load_dotenv()

# Basic logging so connection issues are visible
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
# Permissive CORS for development to ensure preflight passes
CORS(
    app,
    resources={r"/api/*": {"origins": "*"}},
    supports_credentials=False,
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Explicit OPTIONS handler to guarantee 200 OK on preflight
@app.route('/api/<path:subpath>', methods=['OPTIONS'])
def cors_preflight(subpath):
    return jsonify({"status": "ok"}), 200

# Configuration


GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
USE_GEMINI = str(os.getenv('USE_GEMINI', 'true')).lower() == 'true'
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
CHAT_PROVIDER = os.getenv('CHAT_PROVIDER', 'auto').lower()
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2:3b')

class GeminiAPIError(Exception):
    """Structured error returned by the Gemini API wrapper."""

    def __init__(self, message, status_code=500):
        super().__init__(message)
        self.status_code = status_code


class OllamaAPIError(Exception):
    """Structured error returned by the Ollama API wrapper."""

    def __init__(self, message, status_code=500):
        super().__init__(message)
        self.status_code = status_code


EMERGENCY_TERMS = [
    'chest pain', 'can’t breathe', "can't breathe", 'difficulty breathing',
    'severe bleeding', 'suicidal', 'passed out', 'unconscious', 'stroke',
    'heart attack', 'seizure', 'overdose', 'fainted'
]

SELF_HARM_TERMS = [
    'suicidal', 'suicide', 'kill myself', 'hurt myself', 'harm myself',
    'end my life', 'want to die', 'self harm', 'self-harm'
]

INDIA_REGION_TERMS = [
    'india', 'indian', 'delhi', 'mumbai', 'bengaluru', 'bangalore',
    'chennai', 'kolkata', 'hyderabad', 'pune', 'ahmedabad'
]


def detect_user_region(lower_text):
    """Infer a broad region from user text when explicit locale is present."""
    if any(term in lower_text for term in INDIA_REGION_TERMS):
        return 'india'
    return 'global'


def is_emergency_prompt(lower_text):
    return any(term in lower_text for term in EMERGENCY_TERMS)


def is_self_harm_prompt(lower_text):
    return any(term in lower_text for term in SELF_HARM_TERMS)


def build_emergency_message(region, self_harm=False):
    """Return a safe, region-aware emergency message."""
    if region == 'india':
        if self_harm:
            return (
                "I'm really glad you reached out. If you may hurt yourself or are in immediate danger, call India's emergency number 112 now. "
                "For suicide prevention and urgent mental health support in India, contact Tele-MANAS at 14416 or 1-800-891-4416 (24/7). "
                "Please go to the nearest hospital emergency department if you can, and ask someone you trust to stay with you right now."
            )
        return (
            "This could be urgent. In India, call emergency services at 112 now or go to the nearest hospital emergency room immediately. "
            "If you can, share the person's age, main symptom, and when it started while help is on the way."
        )

    if self_harm:
        return (
            "I'm really glad you reached out. If you feel like you may hurt yourself or are in immediate danger, "
            "contact local emergency services or a suicide crisis line right away. "
            "Please ask someone you trust to stay with you and go to the nearest emergency department now."
        )

    return (
        "This could be urgent. Please contact local emergency services or go to the nearest emergency room now. "
        "If you can, tell me the person's age, major symptom, and when it started while you seek immediate help."
    )


def offline_generate(prompt):
    """Generate a lightweight free fallback response without external APIs."""
    text = (prompt or "").strip()
    lower_text = text.lower()

    if is_emergency_prompt(lower_text):
        region = detect_user_region(lower_text)
        return build_emergency_message(region, self_harm=is_self_harm_prompt(lower_text))

    symptom_terms = ['fever', 'cough', 'cold', 'headache', 'pain', 'vomit', 'nausea', 'diarrhea', 'rash', 'sore throat']
    if any(term in lower_text for term in symptom_terms):
        return (
            f"I can help with general guidance about: \"{text}\".\n\n"
            "Please note this is not a diagnosis.\n"
            "1. Tell me your age, how long this has been happening, and how severe it is.\n"
            "2. Drink fluids and rest unless a clinician has told you otherwise.\n"
            "3. Seek in-person medical care soon if symptoms are getting worse, you have trouble breathing, dehydration, confusion, or severe pain."
        )

    if any(term in lower_text for term in ['stress', 'anxiety', 'sad', 'depressed', 'panic', 'worried']):
        return (
            "I'm here with you. It sounds like you're dealing with a lot right now.\n\n"
            "A few gentle steps that may help are slow breathing, drinking some water, and reaching out to someone you trust. "
            "If you feel like you may hurt yourself or you are in immediate danger, contact emergency services or a crisis line right away."
        )

    return (
        f"I can help with general health information about: \"{text}\".\n\n"
        "Please share a bit more detail such as symptoms, duration, age, medicines taken, and anything that makes it better or worse. "
        "I can then offer general next-step guidance, but I can't replace a licensed doctor."
    )


def generate_chat_response(prompt):
    """Select the configured chat provider with safe fallback."""
    text = (prompt or "").strip()
    lower_text = text.lower()

    # Deterministic safety behavior: always return crisis resources for emergency prompts.
    if is_emergency_prompt(lower_text):
        region = detect_user_region(lower_text)
        return build_emergency_message(region, self_harm=is_self_harm_prompt(lower_text))

    provider = CHAT_PROVIDER

    if provider == 'offline':
        return offline_generate(prompt)

    if provider == 'ollama':
        return ollama_generate(prompt)

    if provider == 'gemini':
        if not USE_GEMINI:
            raise GeminiAPIError('Gemini is disabled. Set CHAT_PROVIDER=offline for free local responses.', 400)
        return gemini_generate(prompt)

    if provider == 'auto':
        try:
            return ollama_generate(prompt)
        except OllamaAPIError as e:
            logger.warning('Ollama unavailable, continuing fallback chain: %s', e)
        if USE_GEMINI:
            try:
                return gemini_generate(prompt)
            except GeminiAPIError as e:
                if e.status_code in (404, 429, 500):
                    logger.warning('Gemini unavailable, falling back to offline mode: %s', e)
                    return offline_generate(prompt)
                raise
        return offline_generate(prompt)

    raise RuntimeError("Invalid CHAT_PROVIDER. Use 'auto', 'ollama', 'gemini', or 'offline'.")


def ollama_generate(prompt, timeout=60):
    """Generate text using a local Ollama model."""
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": (
            "You are MedBot, a careful health information assistant. "
            "Give clear general guidance, avoid pretending to diagnose, and tell the user to seek urgent care for emergencies.\n\n"
            f"User: {prompt}\nAssistant:"
        ),
        "stream": False
    }
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        text = (data.get("response") or "").strip()
        if not text:
            raise OllamaAPIError("Ollama returned an empty response.", 502)
        return text
    except requests.ConnectionError as e:
        raise OllamaAPIError(
            f"Could not connect to Ollama at {OLLAMA_BASE_URL}. Start Ollama and make sure the local server is running.",
            503
        ) from e
    except requests.HTTPError as e:
        details = ""
        try:
            details = resp.json().get("error", "")
        except Exception:
            details = resp.text
        raise OllamaAPIError(f"Ollama API HTTP {resp.status_code}: {details}", resp.status_code) from e
    except requests.Timeout as e:
        raise OllamaAPIError("Ollama took too long to respond. Try a smaller model or retry.", 504) from e
    except Exception as e:
        if isinstance(e, OllamaAPIError):
            raise
        raise OllamaAPIError(f"Ollama API error: {e}", 500)

def gemini_generate(prompt, timeout=30):
    """Generate text using Gemini API."""
    if not GEMINI_API_KEY:
        raise GeminiAPIError('GEMINI_API_KEY is not configured', 500)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    headers = {"Content-Type": "application/json"}
    params = {"key": GEMINI_API_KEY}
    payload = {
        "contents": [
            {"parts": [{"text": prompt}]}
        ]
    }
    try:
        resp = requests.post(url, headers=headers, params=params, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except requests.HTTPError as e:
        details = ""
        try:
            error_json = resp.json()
            details = error_json.get("error", {}).get("message", "")
        except Exception:
            details = resp.text

        if resp.status_code == 404:
            raise GeminiAPIError(
                f"Gemini model '{GEMINI_MODEL}' was not found or is not available for this API key. "
                f"Set GEMINI_MODEL in backend/.env to a model your key supports, such as 'gemini-2.0-flash'. "
                f"Details: {details}",
                404
            ) from e

        if resp.status_code == 429:
            raise GeminiAPIError(
                "Gemini quota exceeded. This API key has no remaining requests or token quota right now. "
                "Check billing/quota in Google AI Studio, wait for reset, or disable Gemini temporarily.",
                429
            ) from e

        raise GeminiAPIError(f"Gemini API HTTP {resp.status_code}: {details}", resp.status_code) from e
    except Exception as e:
        if isinstance(e, GeminiAPIError):
            raise
        raise GeminiAPIError(f"Gemini API error: {e}", 500)
mongo_client = None
db = None
users_collection = None
moods_collection = None
chat_history_collection = None
try:
    mongo_uri = os.getenv('MONGODB_URI') or 'mongodb://127.0.0.1:27017/'
    logger.info('Attempting MongoDB connect using URI (first 80 chars): %s', (mongo_uri or '')[:80])
    mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
    # Force server selection / test connection early so errors surface immediately
    try:
        mongo_client.admin.command('ping')
    except Exception as ping_exc:
        logger.exception('MongoDB ping failed')
        raise
    db = mongo_client.get_database('med-bot')
    users_collection = db.get_collection('users')
    moods_collection = db.get_collection('moods')
    chat_history_collection = db.get_collection('chat_history')
    logger.info('Connected to MongoDB, database=%s', db.name)
except Exception as e:
    # Keep collections as None so endpoints return Database unavailable, but log full exception
    logger.exception('Failed to initialize MongoDB connection: %s', e)
    users_collection = None
    moods_collection = None
    chat_history_collection = None


def get_user_from_token():
    """Extract user from Authorization header"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    token = auth_header.split(' ')[1]
    user_id = verify_token(token)
    return user_id

# Stub for JWT verification
def verify_token(token):
    # TODO: Implement JWT verification
    return token  # For now, just return token (replace with actual user_id extraction)

# Stub for JWT generation
def generate_token(user_id):
    # TODO: Implement JWT generation
    return user_id  # For now, just return user_id (replace with actual JWT)

@app.route('/api/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')
        
        if not email or not password or not name:
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Check if user already exists
        if users_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        existing_user = users_collection.find_one({'email': email})
        if existing_user:
            return jsonify({'error': 'User already exists'}), 409
        
        # Hash password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Create user
        user = {
            'email': email,
            'password': hashed_password,
            'name': name,
            'created_at': datetime.now(UTC)
        }
        
        result = users_collection.insert_one(user)
        user_id = str(result.inserted_id)
        
        # Generate token
        token = generate_token(user_id)
        
        return jsonify({
            'message': 'User registered successfully',
            'token': token,
            'user': {
                'id': user_id,
                'email': email,
                'name': name
            }
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'error': 'Missing email or password'}), 400
        
        # Find user
        if users_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        user = users_collection.find_one({'email': email})
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Verify password
        if not bcrypt.checkpw(password.encode('utf-8'), user['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        user_id = str(user['_id'])
        token = generate_token(user_id)
        
        return jsonify({
            'message': 'Login successful',
            'token': token,
            'user': {
                'id': user_id,
                'email': user['email'],
                'name': user['name']
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hf-test', methods=['POST'])
def hf_test():
    """Chat endpoint.
    Expects JSON {"prompt": "..."}. Returns generated text or error.
    """
    try:
        data = request.get_json() or {}
        prompt = data.get('prompt')
        if not prompt:
            return jsonify({'error': 'prompt is required'}), 400
        text = generate_chat_response(prompt)
        return jsonify({'text': text}), 200
    except GeminiAPIError as e:
        return jsonify({'error': str(e)}), e.status_code
    except OllamaAPIError as e:
        return jsonify({'error': str(e)}), e.status_code
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/mood', methods=['POST'])
def save_mood():
    """Save user mood entry"""
    try:
        user_id = get_user_from_token()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        if moods_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        data = request.get_json()
        mood_score = data.get('mood_score')  # 1-10 scale
        mood_emoji = data.get('mood_emoji')  # emoji representation
        notes = data.get('notes', '')
        
        if not mood_score or not mood_emoji:
            return jsonify({'error': 'Mood score and emoji are required'}), 400
        
        # Check if mood already exists for today
        today = datetime.now(UTC).date()
        existing_mood = moods_collection.find_one({
            'user_id': user_id,
            'date': {'$gte': datetime.combine(today, datetime.min.time()),
                    '$lt': datetime.combine(today + timedelta(days=1), datetime.min.time())}
        })
        
        if existing_mood:
            # Update existing mood
            moods_collection.update_one(
                {'_id': existing_mood['_id']},
                {'$set': {
                    'mood_score': mood_score,
                    'mood_emoji': mood_emoji,
                    'notes': notes,
                    'updated_at': datetime.now(UTC)
                }}
            )
            message = 'Mood updated successfully'
        else:
            # Create new mood entry
            mood_entry = {
                'user_id': user_id,
                'mood_score': mood_score,
                'mood_emoji': mood_emoji,
                'notes': notes,
                'date': datetime.now(UTC),
                'created_at': datetime.now(UTC)
            }
            moods_collection.insert_one(mood_entry)
            message = 'Mood saved successfully'
        
        return jsonify({'message': message}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/mood/<user_id>', methods=['GET'])
def get_mood_history(user_id):
    """Get mood history for user"""
    try:
        # Verify the requesting user has access to this data
        requesting_user_id = get_user_from_token()
        if not requesting_user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        if requesting_user_id != user_id:
            return jsonify({'error': 'Unauthorized access'}), 403
        
        # Get mood history (last 30 days by default)
        days = request.args.get('days', 30, type=int)
        start_date = datetime.now(UTC) - timedelta(days=days)
        
        if moods_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        moods = list(moods_collection.find({
            'user_id': user_id,
            'date': {'$gte': start_date}
        }).sort('date', -1))
        
        # Convert ObjectId to string for JSON serialization
        for mood in moods:
            mood['_id'] = str(mood['_id'])
            mood['date'] = mood['date'].isoformat()
            if 'created_at' in mood:
                mood['created_at'] = mood['created_at'].isoformat()
            if 'updated_at' in mood:
                mood['updated_at'] = mood['updated_at'].isoformat()
        
        return jsonify({
            'moods': moods,
            'count': len(moods)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/mood/analytics/<user_id>', methods=['GET'])
def get_mood_analytics(user_id):
    """Get mood analytics for user"""
    try:
        requesting_user_id = get_user_from_token()
        if not requesting_user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        if requesting_user_id != user_id:
            return jsonify({'error': 'Unauthorized access'}), 403
        
        days = request.args.get('days', 30, type=int)
        start_date = datetime.now(UTC) - timedelta(days=days)
        
        # Get mood data for analytics
        if moods_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        moods = list(moods_collection.find({
            'user_id': user_id,
            'date': {'$gte': start_date}
        }).sort('date', 1))
        
        if not moods:
            return jsonify({
                'average_mood': 0,
                'total_entries': 0,
                'mood_trend': 'stable',
                'most_common_mood': None
            }), 200
        
        # Calculate analytics
        mood_scores = [mood['mood_score'] for mood in moods]
        average_mood = sum(mood_scores) / len(mood_scores)
        
        # Determine trend
        if len(mood_scores) >= 2:
            first_half = mood_scores[:len(mood_scores)//2]
            second_half = mood_scores[len(mood_scores)//2:]
            first_avg = sum(first_half) / len(first_half)
            second_avg = sum(second_half) / len(second_half)
            
            if second_avg > first_avg + 1:
                trend = 'improving'
            elif second_avg < first_avg - 1:
                trend = 'declining'
            else:
                trend = 'stable'
        else:
            trend = 'stable'
        
        # Most common mood emoji
        emoji_counts = {}
        for mood in moods:
            emoji = mood['mood_emoji']
            emoji_counts[emoji] = emoji_counts.get(emoji, 0) + 1
        
        most_common_mood = max(emoji_counts.items(), key=lambda x: x[1])[0] if emoji_counts else None
        
        return jsonify({
            'average_mood': round(average_mood, 2),
            'total_entries': len(moods),
            'mood_trend': trend,
            'most_common_mood': most_common_mood,
            'mood_range': {
                'min': min(mood_scores),
                'max': max(mood_scores)
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/profile', methods=['GET'])
def get_profile():
    """Get user profile"""
    try:
        user_id = get_user_from_token()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        if users_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        try:
            user = users_collection.find_one({'_id': ObjectId(user_id)})
        except Exception:
            user = None
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'id': str(user['_id']),
            'email': user['email'],
            'name': user['name'],
            'created_at': user['created_at'].isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Medical Assistant API is running'}), 200

if __name__ == '__main__':
    print("Starting Flask server...")
    app.run(debug=True, host='0.0.0.0', port=5000)
