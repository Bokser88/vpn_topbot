import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup
import config
import database as db
import payments
import keyboards
from aiohttp import web

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

# Временное хранилище для платежей (в продакшене лучше Redis)
pending_payments = {}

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
        days = status
        text = (
            f"👋 Привет, {first_name}!\n\n"
            f"✅ Ваша подписка активна\n"
            f"⏰ Осталось дней: {days}\n\n"
            f"Нажмите 🔑 для получения ключа:"
        )
    else:
        if status == 'expired':
            text = (
                f"👋 Привет, {first_name}!\n\n"
                f"❌ Ваша подписка истекла\n"
                f"💳 Выберите тариф для продления:"
            )
        elif status == 'blocked':
            text = "🚫 Доступ заблокирован. Обратитесь к поддержке."
        else:
            text = (
                f"👋 Привет, {first_name}!\n\n"
                f"🎁 Вам доступен пробный период на {config.TRIAL_DAYS} дня!\n"
                f"⏰ Пробный период активируется автоматически.\n\n"
                f"Выберите действие:"
            )
    
    await message.answer(text, reply_markup=keyboards.main_menu())

# ============== GET KEY ==============

@dp.callback_query(F.data == "get_key")
async def get_key(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    has_access, status = db.check_access(user_id)
    
    if not has_access:
        if status == 'expired':
            await callback.message.answer(
                "❌ Подписка истекла. Продлите для доступа:",
                reply_markup=keyboards.tariffs()
            )
        else:
            await callback.message.answer(
                "⚠️ У вас нет активной подписки.",
                reply_markup=keyboards.tariffs()
            )
        await callback.answer()
        return
    
    # Получаем или создаём VPN-ключ
    email, uuid = db.get_vpn_credentials(user_id)
    
    if not email:
        # Здесь должна быть логика создания клиента в 3X-UI
        # Для примера генерируем заглушку
        email = f"user{user_id}@vpn.local"
        db.save_vpn_credentials(user_id, email, "demo-uuid")
    
    # Формируем ссылку (замените на реальную из 3X-UI)
    sub_link = f"vless://{uuid}@your-server:443?type=ws&path=/vpn&security=tls&host=your-domain.com#{email}"
    
    await callback.message.answer(
        f"🔑 Ваш ключ доступа:\n\n"
        f"```\n{sub_link}\n```\n\n"
        f"📱 Инструкция:\n"
        f"1. Скачайте v2rayNG (Android) или V2Box (iOS)\n"
        f"2. Нажмите '+' → 'Импорт из ссылки'\n"
        f"3. Вставьте ключ выше и подключитесь\n\n"
        f"⏰ Действует до окончания подписки",
        parse_mode="Markdown"
    )
    await callback.answer()

# ============== BUY SUBSCRIPTION ==============

@dp.callback_query(F.data == "buy")
async def buy_subscription(callback: types.CallbackQuery):
    await callback.message.answer(
        "💳 Выберите тариф:",
        reply_markup=keyboards.tariffs()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("pay_"))
async def process_payment(callback: types.CallbackQuery):
    tariff_key = callback.data.replace("pay_", "")
    user_id = callback.from_user.id
    
    # Создаём платёж
    payment_data = payments.create_payment(user_id, tariff_key)
    
    if payment_
        # Сохраняем в БД и в память
        db.save_payment(
            user_id,
            payment_data['payment_id'],
            tariff_key,
            payment_data['amount']
        )
        pending_payments[payment_data['internal_id']] = {
            'user_id': user_id,
            'tariff_key': tariff_key,
            'payment_id': payment_data['payment_id']
        }
        
        tariff = config.TARIFFS[tariff_key]
        
        await callback.message.answer(
            f"💳 Оплата подписки\n\n"
            f"📦 Тариф: {tariff['name']}\n"
            f"💰 Сумма: {tariff['price']}₽\n\n"
            f"Нажмите кнопку для перехода к оплате:",
            reply_markup=keyboards.payment(payment_data['confirmation_url'])
        )
    else:
        await callback.message.answer("❌ Ошибка создания платежа. Попробуйте позже.")
    
    await callback.answer()

@dp.callback_query(F.data == "check_pay")
async def check_payment(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    
    # Ищем последний неоплаченный платёж
    user_payments = db.get_user_payments(user_id)
    pending = [p for p in user_payments if p['status'] == 'pending']
    
    if not pending:
        await callback.message.answer("❌ Не найдено активных платежей.")
        await callback.answer()
        return
    
    last_payment = pending[0]
    status = payments.get_payment_status(last_payment['payment_id'])
    
    if status == 'succeeded':
        # Активируем подписку
        days = config.TARIFFS[last_payment['tariff_key']]['days']
        new_end = db.update_subscription(user_id, days)
        db.update_payment_status(last_payment['payment_id'], 'completed')
        
        await callback.message.answer(
            f"✅ Оплата подтверждена!\n\n"
            f"📅 Подписка продлена до: {new_end.strftime('%d.%m.%Y')}\n\n"
            f"Теперь вы можете получить ключ доступа 🔑",
            reply_markup=keyboards.main_menu()
        )
    else:
        await callback.message.answer(
            "⏳ Платёж ещё обрабатывается.\n"
            "Пожалуйста, дождитесь подтверждения или проверьте позже."
        )
    
    await callback.answer()

# ============== STATUS & HELP ==============

@dp.callback_query(F.data == "status")
async def check_status(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    has_access, status = db.check_access(user_id)
    
    if has_access:
        text = f"✅ Подписка активна\n⏰ Осталось дней: {status}"
    else:
        text = "❌ Подписка неактивна\n💳 Продлите для доступа:"
    
    await callback.message.answer(
        text,
        reply_markup=keyboards.main_menu() if has_access else keyboards.tariffs()
    )
    await callback.answer()

@dp.callback_query(F.data == "help")
async def help_command(callback: types.CallbackQuery):
    text = (
        "❓ Помощь\n\n"
        "🔑 Как получить ключ:\n"
        "1. Нажмите 'Мой ключ' в главном меню\n"
        "2. Скопируйте ссылку\n"
        "3. Вставьте в приложение v2rayNG/V2Box\n\n"
        "💳 Тарифы:\n"
    )
    for key, tariff in config.TARIFFS.items():
        text += f"• {tariff['name']} — {tariff['price']}₽\n"
    
    text += f"\n🎁 Пробный период: {config.TRIAL_DAYS} дня\n"
    text += "\n📧 Поддержка: @your_support"
    
    await callback.message.answer(text, reply_markup=keyboards.main_menu())
    await callback.answer()

@dp.callback_query(F.data == "back")
async def go_back(callback: types.CallbackQuery):
    await callback.message.answer("📱 Главное меню:", reply_markup=keyboards.main_menu())
    await callback.answer()

# ============== ADMIN COMMANDS ==============

@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != config.ADMIN_ID:
        return
    
    await message.answer("🔧 Админ-панель:", reply_markup=keyboards.admin_menu())

@dp.callback_query(F.data == "admin_users")
async def admin_users(callback: types.CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    
    users = db.get_all_users()
    text = f"👥 Пользователи ({len(users)}):\n\n"
    
    for user in users[:10]:  # Показываем последних 10
        end = user['subscription_end'] or 'нет'
        text += f"• ID {user['user_id']} | @{user['username']} | до: {end[:10] if end else '-'}\n"
    
    await callback.message.answer(text)
    await callback.answer()

# ============== YOOKASSA WEBHOOK ==============

async def yookassa_webhook(request):
    """Обработчик вебхуков от ЮKassa"""
    try:
        data = await request.json()
        logger.info(f"Webhook received: {data}")
        
        result = payments.handle_webhook(data)
        
        if result.get('success'):
            user_id = result['user_id']
            tariff_key = result['tariff_key']
            internal_id = result['internal_id']
            
            # Продлеваем подписку
            days = config.TARIFFS[tariff_key]['days']
            new_end = db.update_subscription(user_id, days)
            db.update_payment_status(result['payment_id'], 'completed')
            
            # Уведомляем пользователя
            try:
                await bot.send_message(
                    user_id,
                    f"✅ Оплата подтверждена!\n"
                    f"Подписка продлена до: {new_end.strftime('%d.%m.%Y')}"
                )
            except Exception as e:
                logger.error(f"Failed to notify user {user_id}: {e}")
            
            return web.Response(status=200)
        
        return web.Response(status=200)  # Всегда 200 для ЮKassa
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return web.Response(status=500)

async def payment_success_handler(request):
    """Обработчик возврата после оплаты (для пользователя)"""
    try:
        user_id = int(request.query.get('uid', 0))
        tariff_key = request.query.get('tid', '')
        internal_id = request.query.get('pid', '')
        
        if not user_id or not tariff_key:
            return web.Response(text="❌ Ошибка параметров", status=400)
        
        # Проверяем статус платежа
        payment_info = pending_payments.get(internal_id)
        if payment_info:
            status = payments.get_payment_status(payment_info['payment_id'])
            if status == 'succeeded':
                days = config.TARIFFS[tariff_key]['days']
                new_end = db.update_subscription(user_id, days)
                db.update_payment_status(payment_info['payment_id'], 'completed')
                
                return web.Response(
                    text=f"✅ Оплата успешна! Подписка до: {new_end.strftime('%d.%m.%Y')}",
                    content_type='text/html'
                )
        
        return web.Response(text="⏳ Ожидайте подтверждения платежа...", content_type='text/html')
        
    except Exception as e:
        logger.error(f"Success handler error: {e}")
        return web.Response(text="❌ Ошибка", status=500)

# ============== HEALTH CHECK ==============

async def health_check(request):
    """Эндпоинт для проверки работоспособности"""
    return web.json_response({'status': 'ok', 'timestamp': datetime.now().isoformat()})

# ============== STARTUP ==============

async def on_startup():
    """Инициализация при запуске"""
    logger.info("🚀 Bot starting...")
    
    # Инициализируем БД
    db.init_db()
    logger.info("✅ Database initialized")
    
    # Устанавливаем webhook для бота (если нужно)
    # webhook_url = f"{config.WEBHOOK_URL}/{config.BOT_TOKEN}/webhook"
    # await bot.set_webhook(webhook_url)
    # logger.info(f"✅ Webhook set: {webhook_url}")
    
    logger.info("✨ Bot is ready!")

# ============== MAIN ==============

async def main():
    """Точка входа"""
    await on_startup()
    
    # Настраиваем веб-сервер для вебхуков
    app = web.Application()
    app.router.add_post('/yookassa/webhook', yookassa_webhook)
    app.router.add_get('/payment/success', payment_success_handler)
    app.router.add_get('/health', health_check)
    
    # Для Telegram webhook (опционально)
    # app.router.add_post(f'/{config.BOT_TOKEN}/webhook', telegram_webhook)
    
    # Запускаем polling + веб-сервер параллельно
    await asyncio.gather(
        dp.start_polling(bot),
        web._run_app(app, host='0.0.0.0', port=8080)
    )

if __name__ == '__main__':
    asyncio.run(main())
