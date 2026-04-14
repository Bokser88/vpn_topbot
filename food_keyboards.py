from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    """Главное меню бота"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📸 Анализ блюда", callback_data="analyze_food")],
        [InlineKeyboardButton(text="📊 История анализов", callback_data="history")],
        [InlineKeyboardButton(text="❤️ Избранные рецепты", callback_data="favorites")],
        [InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
    ])
    return keyboard

def back_to_main():
    """Кнопка назад в главное меню"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
    ])
    return keyboard

def save_recipe(recipe_name: str):
    """Кнопка для сохранения рецепта"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Сохранить рецепт", callback_data=f"save_recipe:{recipe_name}")],
        [InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_main")]
    ])
    return keyboard

def analyze_actions():
    """Действия после анализа"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Анализировать ещё", callback_data="analyze_food")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
    ])
    return keyboard

def profile_menu(has_subscription: bool):
    """Меню профиля"""
    if has_subscription:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="stats")],
            [InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
        ])
    else:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Оформить подписку", callback_data="buy_subscription")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
        ])
    return keyboard

def subscription_plans():
    """Тарифы на подписку"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 1 месяц - 149₽", callback_data="pay_month_1")],
        [InlineKeyboardButton(text="📅 3 месяца - 399₽", callback_data="pay_month_3")],
        [InlineKeyboardButton(text="📅 6 месяцев - 699₽", callback_data="pay_month_6")],
        [InlineKeyboardButton(text="📅 12 месяцев - 1199₽", callback_data="pay_year_1")],
        [InlineKeyboardButton(text="🏠 Назад", callback_data="back_to_main")]
    ])
    return keyboard

def payment(payment_url: str):
    """Кнопка оплаты"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Оплатить", url=payment_url)],
        [InlineKeyboardButton(text="✅ Проверить оплату", callback_data="check_payment")],
        [InlineKeyboardButton(text="🏠 Назад", callback_data="back_to_main")]
    ])
    return keyboard

def history_actions():
    """Действия с историей"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑️ Очистить историю", callback_data="clear_history")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_main")]
    ])
    return keyboard
