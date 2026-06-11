from pymongo import MongoClient
import os
from dotenv import load_dotenv
import logging

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mongo_uri = os.getenv('MONGODB_URI') or 'mongodb://127.0.0.1:27017/'
logger.info('Testing MongoDB connection using URI (first 120 chars): %s', mongo_uri[:120])
try:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
    client.admin.command('ping')
    db = client.get_database('med-bot')
    logger.info('Ping succeeded. Database available: %s', db.name)
    print('OK')
except Exception as e:
    logger.exception('MongoDB connection test failed: %s', e)
    print('FAIL:', str(e))
