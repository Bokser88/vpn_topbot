import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile
import food_bot_config as config
import food_database as db
import food_keyboards as kb
from food_analyzer import FoodAnalyzer

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()
analyzer = FoodAnalyzer()

# ============== START ==============

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "User"
    first_name = message.from_user.first_name or "Пользователь"
    
    # Регистрируем пользователя
    user = db.get_or_create_user(user_id, username, first_name)
    
    # Проверяем доступ
    has_access, status = db.check_access(user_id)
    
    if has_access:
        if isinstance(status, int):
            days = status
            text = (
                f"👋 Привет, {first_name}!\n\n"
                f"✅ Ваша подписка активна\n"
                f"⏰ Осталось дней: {days}\n\n"
                f"Отправьте мне фото еды, и я:\n"
                f"• 📊 Определю калорийность\n"
                f"• 🥗 Покажу состав БЖУ\n"
                f"• 👨‍🍳 Предложу рецепты\n"
            )
        else:
            text = (
                f"👋 Привет, {first_name}!\n\n"
                f"🎁 Вам доступен пробный период!\n"
                f"Отправьте фото еды для анализа:\n"
            )
    else:
        text = (
            f"👋 Привет, {first_name}!\n\n"
            f"Я бот для анализа еды! 🍽️\n\n"
            f"📸 Отправьте фото блюда, и я:\n"
            f"• Определю калории и БЖУ\n"
            f"• Покажу ингредиенты\n"
            f"• Предложу что приготовить\n\n"
            f"💳 Оформите подписку для доступа:"
        )
    
    await message.answer(text, reply_markup=kb.main_menu())

# ============== ANALYZE FOOD ==============

@dp.callback_query(F.data == "analyze_food")
async def analyze_food_callback(callback: types.CallbackQuery):
    await callback.message.answer(
        "📸 Отправьте мне фото еды!\n\n"
        "Я определю:\n"
        "• Калорийность блюда\n"
        "• Содержание белков, жиров, углеводов\n"
        "• Ингредиенты\n"
        "• И подскажу что можно приготовить\n\n"
        "⚠️ Лимит: 10 анализов в день",
        reply_markup=kb.back_to_main()
    )
    await callback.answer()

@dp.message(F.photo)
async def handle_photo(message: types.Message):
    user_id = message.from_user.id
    
    # Проверяем доступ
    has_access, _ = db.check_access(user_id)
    if not has_access:
        await message.answer(
            "❌ Для использования бота нужна подписка\n\n"
            "Оформите её в разделе профиля:",
            reply_markup=kb.profile_menu(False)
        )
        return
    
    # Проверяем дневной лимит
    if not db.can_analyze(user_id):
        await message.answer(
            f"⚠️ Вы исчерпали дневной лимит анализов ({config.DAILY_ANALYSIS_LIMIT})\n\n"
            "Попробуйте завтра!",
            reply_markup=kb.back_to_main()
        )
        return
    
    # Получаем фото в максимальном качестве
    photo = message.photo[-1]
    
    # Проверка размера
    if photo.file_size > config.MAX_PHOTO_SIZE_MB * 1024 * 1024:
        await message.answer(
            f"❌ Фото слишком большое (макс. {config.MAX_PHOTO_SIZE_MB} МБ)\n\n"
            "Отправьте фото меньшего размера."
        )
        return
    
    # Скачиваем фото
    photo_file = await bot.get_file(photo.file_id)
    photo_bytes = await bot.download_file(photo_file.file_path)
    
    # Отправляем статус "анализирую"
    analyzing_msg = await message.answer("🔍 Анализирую фото... Пожалуйста, подождите.")
    
    try:
        # Анализируем через AI
        result = await analyzer.analyze_photo(photo_bytes)
        
        if result:
            # Увеличиваем счётчик
            db.increment_analysis_count(user_id)
            
            # Сохраняем в БД
            nutrition_data = {
                'calories': result.get('nutrition', {}).get('calories', 0),
                'proteins': result.get('nutrition', {}).get('proteins', 0),
                'fats': result.get('nutrition', {}).get('fats', 0),
                'carbs': result.get('nutrition', {}).get('carbs', 0),
                'weight': result.get('nutrition', {}).get('weight_grams', 0)
            }
            
            db.save_analysis(
                user_id=user_id,
                photo_file_id=photo.file_id,
                nutrition_data=nutrition_data,
                ingredients=result.get('ingredients', []),
                recipes=[r.get('name', '') for r in result.get('recipes', [])]
            )
            
            # Формируем ответ
            response_text = analyzer.format_nutrition_info(result)
            response_text += analyzer.format_recipes(result)
            response_text += analyzer.format_health_tips(result)
            
            # Удаляем сообщение "анализирую"
            await analyzing_msg.delete()
            
            # Отправляем результат
            await message.answer(
                response_text,
                parse_mode="Markdown",
                reply_markup=kb.analyze_actions()
            )
        else:
            await analyzing_msg.edit_text(
                "❌ Не удалось проанализировать фото\n\n"
                "Возможные причины:\n"
                "• На фото нет еды\n"
                "• Плохое качество изображения\n"
                "• Попробуйте сделать более чёткое фото"
            )
    except Exception as e:
        logger.error(f"Error analyzing photo: {e}")
        await analyzing_msg.edit_text(
            "❌ Произошла ошибка при анализе\n\n"
            "Попробуйте ещё раз позже."
        )

# ============== HISTORY ==============

@dp.callback_query(F.data == "history")
async def show_history(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    history = db.get_analysis_history(user_id, limit=5)
    
    if not history:
        await callback.message.answer(
            "📊 История пуста\n\n"
            "Отправьте фото еды для первого анализа!",
            reply_markup=kb.back_to_main()
        )
    else:
        text = "📊 **Ваши последние анализы:**\n\n"
        for i, item in enumerate(history, 1):
            date = item['created_at'][:10] if item['created_at'] else '?'
            text += f"{i}. 🍽️ {item['calories']} ккал | Б:{item['proteins']}г Ж:{item['fats']}г У:{item['carbs']}г\n"
            text += f"   📅 {date}\n\n"
        
        await callback.message.answer(
            text,
            parse_mode="Markdown",
            reply_markup=kb.history_actions()
        )
    
    await callback.answer()

# ============== FAVORITES ==============

@dp.callback_query(F.data == "favorites")
async def show_favorites(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    favorites = db.get_favorite_recipes(user_id)
    
    if not favorites:
        await callback.message.answer(
            "❤️ Избранное пусто\n\n"
            "Сохраняйте понравившиеся рецепты!",
            reply_markup=kb.back_to_main()
        )
    else:
        text = "❤️ **Ваши избранные рецепты:**\n\n"
        for i, recipe in enumerate(favorites, 1):
            text += f"{i}. **{recipe['name']}**\n"
            text += f"{recipe['description'][:100]}...\n\n"
        
        await callback.message.answer(
            text,
            parse_mode="Markdown",
            reply_markup=kb.back_to_main()
        )
    
    await callback.answer()

# ============== PROFILE ==============

@dp.callback_query(F.data == "profile")
async def show_profile(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    has_access, status = db.check_access(user_id)
    
    if has_access:
        if isinstance(status, int):
            days_left = status
            text = (
                f"👤 **Ваш профиль**\n\n"
                f"✅ Подписка активна\n"
                f"⏰ Дней осталось: {days_left}\n\n"
                f"📊 Анализов сегодня: {db.can_analyze(user_id)}\n"
                f"(лимит: {config.DAILY_ANALYSIS_LIMIT})"
            )
        else:
            text = (
                f"👤 **Ваш профиль**\n\n"
                f"🎁 Пробный период активен\n"
                f"📊 Доступно анализов в день: {config.DAILY_ANALYSIS_LIMIT}"
            )
    else:
        text = (
            f"👤 **Ваш профиль**\n\n"
            f"❌ Подписка не активна\n\n"
            f"Оформите подписку для доступа ко всем функциям!"
        )
    
    await callback.message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=kb.profile_menu(has_access)
    )
    await callback.answer()

# ============== HELP ==============

@dp.callback_query(F.data == "help")
async def show_help(callback: types.CallbackQuery):
    text = (
        "❓ **Помощь**\n\n"
        "📸 **Как использовать:**\n"
        "1. Нажмите «Анализ блюда»\n"
        "2. Отправьте фото еды\n"
        "3. Получите информацию о калориях и рецепты\n\n"
        "📊 **История анализов:**\n"
        "Все ваши анализы сохраняются в истории\n\n"
        "❤️ **Избранное:**\n"
        "Сохраняйте понравившиеся рецепты\n\n"
        "⚠️ **Ограничения:**\n"
        f"• {config.DAILY_ANALYSIS_LIMIT} анализов в день\n"
        f"• Макс. размер фото: {config.MAX_PHOTO_SIZE_MB} МБ\n\n"
        "📧 Поддержка: @your_support"
    )
    
    await callback.message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=kb.back_to_main()
    )
    await callback.answer()

# ============== BACK TO MAIN ==============

@dp.callback_query(F.data == "back_to_main")
async def back_to_main_menu(callback: types.CallbackQuery):
    await callback.message.answer(
        "🏠 Главное меню:",
        reply_markup=kb.main_menu()
    )
    await callback.answer()

# ============== SUBSCRIPTION ==============

@dp.callback_query(F.data == "buy_subscription")
async def buy_subscription(callback: types.CallbackQuery):
    await callback.message.answer(
        "💳 Выберите тариф:",
        reply_markup=kb.subscription_plans()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("pay_"))
async def process_payment(callback: types.CallbackQuery):
    tariff = callback.data.replace("pay_", "")
    
    # Здесь должна быть логика создания платежа
    # Для примера просто уведомляем
    await callback.message.answer(
        f"💳 Тариф: {tariff}\n\n"
        "Платёжная система в разработке.\n"
        "Обратитесь к администратору.",
        reply_markup=kb.back_to_main()
    )
    await callback.answer()

# ============== STARTUP ==============

async def on_startup():
    """Инициализация при запуске"""
    logger.info("🚀 Food Bot starting...")
    
    # Инициализируем БД
    db.init_db()
    logger.info("✅ Database initialized")
    
    logger.info("✨ Bot is ready!")

async def main():
    """Точка входа"""
    await on_startup()
    
    # Запускаем polling
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
