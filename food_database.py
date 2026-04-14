import sqlite3
from datetime import datetime, timedelta
import food_bot_config as config

def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            subscription_end TIMESTAMP,
            is_blocked BOOLEAN DEFAULT 0,
            daily_analysis_count INTEGER DEFAULT 0,
            last_analysis_date DATE
        )
    ''')
    
    # Таблица истории анализов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            photo_file_id TEXT,
            calories INTEGER,
            proteins REAL,
            fats REAL,
            carbs REAL,
            weight_grams INTEGER,
            ingredients TEXT,
            recipes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Таблица избранных рецептов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS favorite_recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            recipe_name TEXT,
            recipe_description TEXT,
            ingredients TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_or_create_user(user_id, username=None, first_name=None):
    """Получить или создать пользователя"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT * FROM users WHERE user_id = ?',
        (user_id,)
    )
    user = cursor.fetchone()
    
    if not user:
        cursor.execute(
            '''INSERT INTO users (user_id, username, first_name) 
               VALUES (?, ?, ?)''',
            (user_id, username, first_name)
        )
        conn.commit()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
    
    conn.close()
    return user

def check_access(user_id):
    """Проверка доступа к боту"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT subscription_end, is_blocked FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        return False, 'not_found'
    
    subscription_end, is_blocked = result
    
    if is_blocked:
        return False, 'blocked'
    
    if subscription_end:
        end_date = datetime.strptime(subscription_end, '%Y-%m-%d %H:%M:%S.%f')
        if end_date > datetime.now():
            days_left = (end_date - datetime.now()).days
            return True, days_left
        else:
            return False, 'expired'
    
    # Пробный период
    return True, 'trial'

def update_subscription(user_id, days):
    """Продлить подписку"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT subscription_end FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    
    if result and result[0]:
        current_end = datetime.strptime(result[0], '%Y-%m-%d %H:%M:%S.%f')
        if current_end > datetime.now():
            new_end = current_end + timedelta(days=days)
        else:
            new_end = datetime.now() + timedelta(days=days)
    else:
        new_end = datetime.now() + timedelta(days=days)
    
    cursor.execute(
        'UPDATE users SET subscription_end = ? WHERE user_id = ?',
        (new_end.strftime('%Y-%m-%d %H:%M:%S.%f'), user_id)
    )
    conn.commit()
    conn.close()
    
    return new_end

def reset_daily_limit(user_id):
    """Сбросить дневной лимит анализов"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    today = datetime.now().date().isoformat()
    cursor.execute('SELECT last_analysis_date FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    
    if not result or result[0] != today:
        cursor.execute(
            'UPDATE users SET daily_analysis_count = 0, last_analysis_date = ? WHERE user_id = ?',
            (today, user_id)
        )
        conn.commit()
    
    conn.close()

def can_analyze(user_id):
    """Проверка, может ли пользователь сделать анализ сегодня"""
    reset_daily_limit(user_id)
    
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT daily_analysis_count FROM users WHERE user_id = ?',
        (user_id,)
    )
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        return True
    
    return result[0] < config.DAILY_ANALYSIS_LIMIT

def increment_analysis_count(user_id):
    """Увеличить счётчик анализов"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        'UPDATE users SET daily_analysis_count = daily_analysis_count + 1 WHERE user_id = ?',
        (user_id,)
    )
    conn.commit()
    conn.close()

def save_analysis(user_id, photo_file_id, nutrition_data, ingredients, recipes):
    """Сохранить результат анализа"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        '''INSERT INTO analysis_history 
           (user_id, photo_file_id, calories, proteins, fats, carbs, weight_grams, ingredients, recipes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (
            user_id,
            photo_file_id,
            nutrition_data.get('calories', 0),
            nutrition_data.get('proteins', 0),
            nutrition_data.get('fats', 0),
            nutrition_data.get('carbs', 0),
            nutrition_data.get('weight', 0),
            ', '.join(ingredients),
            '\n\n'.join(recipes)
        )
    )
    conn.commit()
    conn.close()

def get_analysis_history(user_id, limit=5):
    """Получить историю анализов пользователя"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        '''SELECT calories, proteins, fats, carbs, ingredients, recipes, created_at 
           FROM analysis_history 
           WHERE user_id = ? 
           ORDER BY created_at DESC 
           LIMIT ?''',
        (user_id, limit)
    )
    results = cursor.fetchall()
    conn.close()
    
    history = []
    for row in results:
        history.append({
            'calories': row[0],
            'proteins': row[1],
            'fats': row[2],
            'carbs': row[3],
            'ingredients': row[4],
            'recipes': row[5],
            'created_at': row[6]
        })
    
    return history

def add_favorite_recipe(user_id, recipe_name, recipe_description, ingredients):
    """Добавить рецепт в избранное"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        '''INSERT INTO favorite_recipes (user_id, recipe_name, recipe_description, ingredients)
           VALUES (?, ?, ?, ?)''',
        (user_id, recipe_name, recipe_description, ', '.join(ingredients))
    )
    conn.commit()
    conn.close()

def get_favorite_recipes(user_id):
    """Получить избранные рецепты"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        'SELECT recipe_name, recipe_description, ingredients, created_at FROM favorite_recipes WHERE user_id = ?',
        (user_id,)
    )
    results = cursor.fetchall()
    conn.close()
    
    recipes = []
    for row in results:
        recipes.append({
            'name': row[0],
            'description': row[1],
            'ingredients': row[2],
            'created_at': row[3]
        })
    
    return recipes
