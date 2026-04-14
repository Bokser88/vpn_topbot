import os
from dotenv import load_dotenv

load_dotenv()

# --- TELEGRAM ---
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

# --- OPENAI / AI API ---
# Можно использовать OpenAI или альтернативы (DeepSeek, Qwen и т.д.)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # или gpt-4-vision-preview

# Альтернативные API (если не хотите использовать OpenAI)
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")

# --- DATABASE ---
DATABASE_PATH = os.getenv("DATABASE_PATH", "food_bot.db")

# --- LIMITS ---
MAX_PHOTO_SIZE_MB = 10  # Максимальный размер фото в МБ
DAILY_ANALYSIS_LIMIT = int(os.getenv("DAILY_ANALYSIS_LIMIT", "10"))  # Лимит анализов в день
