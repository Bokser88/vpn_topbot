import os
from dotenv import load_dotenv

load_dotenv()

# --- TELEGRAM ---
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

# --- MARZBAN ---
# IP адрес вашего VPS сервера
MARZBAN_HOST = os.getenv("MARZBAN_HOST", "http://123.45.67.89:8000") 
MARZBAN_USER = os.getenv("MARZBAN_USER", "admin")
MARZBAN_PASS = os.getenv("MARZBAN_PASS", "password")

# --- YOOKASSA ---
SHOP_ID = os.getenv("YOOKASSA_SHOP_ID")
SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://ваш-проект.bothost.ru")

# --- ТАРИФЫ ---
TRIAL_DAYS = 3
TARIFFS = {
    "month_1": {"name": "1 месяц", "price": 99, "days": 30},
    "month_3": {"name": "3 месяца", "price": 249, "days": 90},
    "month_6": {"name": "6 месяцев", "price": 449, "days": 180},
    "year_1": {"name": "1 год", "price": 799, "days": 365},
}