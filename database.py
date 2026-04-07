import sqlite3
from datetime import datetime, timedelta

def init_db():
    conn = sqlite3.connect('bot.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            telegram_id INTEGER UNIQUE,
            marzban_username TEXT,
            expiry_date DATETIME,
            trial_used BOOLEAN DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def get_user(telegram_id):
    conn = sqlite3.connect('bot.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    conn.close()
    return user

def add_user(telegram_id, marzban_username, expiry_date):
    conn = sqlite3.connect('bot.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO users (telegram_id, marzban_username, expiry_date, trial_used)
        VALUES (?, ?, ?, ?)
    ''', (telegram_id, marzban_username, expiry_date, 0)) # 0 = trial active
    conn.commit()
    conn.close()

def update_expiry(telegram_id, days_to_add):
    conn = sqlite3.connect('bot.db')
    cursor = conn.cursor()
    # Получаем текущую дату
    cursor.execute("SELECT expiry_date FROM users WHERE telegram_id = ?", (telegram_id,))
    row = cursor.fetchone()
    
    current_expiry = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")
    new_expiry = current_expiry + timedelta(days=days_to_add)
    
    cursor.execute("UPDATE users SET expiry_date = ? WHERE telegram_id = ?", 
                   (new_expiry.strftime("%Y-%m-%d %H:%M:%S"), telegram_id))
    conn.commit()
    conn.close()
    return new_expiry