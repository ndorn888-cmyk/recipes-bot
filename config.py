import os
from dotenv import load_dotenv

load_dotenv()

# Токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN', 'YOUR_BOT_TOKEN')

# API ключи (если понадобятся)
SPOONACULAR_API_KEY = os.getenv('SPOONACULAR_API_KEY', '')

# Настройки API
API_CONFIG = {
    'themealdb': {
        'base_url': 'https://www.themealdb.com/api/json/v1/1/',
        'random': 'random.php',
        'search': 'search.php?s=',
        'by_id': 'lookup.php?i='
    }
}

# Состояния для ConversationHandler
(
    SEARCHING,
    RATING,
    VIEWING_FAVORITES
) = range(3)