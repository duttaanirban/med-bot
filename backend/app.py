from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
import jwt
import bcrypt
from dotenv import load_dotenv
import json
from bson.objectid import ObjectId
import google.generativeai as genai

# Load environment variables
load_dotenv()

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
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['OPENAI_API_KEY'] = os.getenv('OPENAI_API_KEY')
app.config['MONGODB_URI'] = os.getenv('MONGODB_URI')

# Initialize OpenAI client
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')
MOCK_OPENAI = str(os.getenv('MOCK_OPENAI', 'false')).lower() == 'true'

# Initialize MongoDB client with short timeouts to avoid long hangs
mongo_client = None
db = None
try:
    mongo_uri = app.config['MONGODB_URI'] or 'mongodb://127.0.0.1:27017/'
    mongo_client = MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        socketTimeoutMS=5000,
    )
    db = mongo_client.med_bot
except Exception:
    mongo_client = None
    db = None

# Collections
users_collection = db.users if db is not None else None
moods_collection = db.moods if db is not None else None
chat_history_collection = db.chat_history if db is not None else None

def generate_token(user_id):
    """Generate JWT token for user"""
    payload = {
        'user_id': str(user_id),
        'exp': datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def verify_token(token):
    """Verify JWT token and return user_id"""
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_user_from_token():
    """Extract user from Authorization header"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None
    
    token = auth_header.split(' ')[1]
    user_id = verify_token(token)
    return user_id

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
            'created_at': datetime.utcnow()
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

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages with OpenAI"""
    try:
        user_id = get_user_from_token()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        message = data.get('message')
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Get user context
        if users_collection is None:
            return jsonify({'error': 'Database unavailable'}), 503
        try:
            user = users_collection.find_one({'_id': ObjectId(user_id)})
        except Exception:
            user = None
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Prepare system message for medical assistant
        system_message = """You are a helpful medical assistant chatbot. You can provide general health information, 
        answer questions about symptoms, and offer wellness advice. However, you should always remind users that 
        you are not a substitute for professional medical advice and they should consult a healthcare provider 
        for serious health concerns. Be empathetic, clear, and informative in your responses."""
        
        # Call Gemini API (or mock if enabled)
        try:
            if MOCK_OPENAI:
                ai_response = (
                    "This is a mock response (OpenAI disabled). General hydration tip: carry a reusable "
                    "water bottle and sip throughout the day."
                )
            else:
                model = genai.GenerativeModel(GEMINI_MODEL)
                prompt = (
                    f"System: {system_message}\n\n"
                    f"User: {message}"
                )
                result = model.generate_content(prompt)
                ai_response = result.text if hasattr(result, 'text') else str(result)
            
            # Save chat history
            chat_entry = {
                'user_id': user_id,
                'user_message': message,
                'ai_response': ai_response,
                'timestamp': datetime.utcnow()
            }
            if chat_history_collection is not None:
                chat_history_collection.insert_one(chat_entry)
            
            return jsonify({
                'response': ai_response,
                'timestamp': datetime.utcnow().isoformat()
            }), 200
            
        except Exception as e:
            error_text = str(e)
            return jsonify({'error': f'Gemini API error: {error_text}'}), 502
        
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
        today = datetime.utcnow().date()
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
                    'updated_at': datetime.utcnow()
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
                'date': datetime.utcnow(),
                'created_at': datetime.utcnow()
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
        start_date = datetime.utcnow() - timedelta(days=days)
        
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
        start_date = datetime.utcnow() - timedelta(days=days)
        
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
    app.run(debug=True, host='0.0.0.0', port=5000)
