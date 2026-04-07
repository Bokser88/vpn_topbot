import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
import config
import database as db
import marzban_api
import payments

# Logging
logging.basicConfig(level=logging.INFO)
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

# Init Marzban
mz = marzban_api.Marzban(config.MARZBAN_HOST, config.MARZBAN_USER, config.MARZBAN_PASS)

# --- KEYBOARDS ---
kb_main = types.InlineKeyboardMarkup(inline_keyboard=[
    [types.InlineKeyboardButton(text="🔑 Мой ключ", callback_data="get_key")],
    [types.InlineKeyboardButton(text="💳 Купить подписку", callback_data="buy")]
])

kb_tariffs = types.InlineKeyboardMarkup(inline_keyboard=[
    [types.InlineKeyboardButton(text="1 мес - 99₽", callback_data="pay_month_1")],
    [types.InlineKeyboardButton(text="3 мес - 249₽", callback_data="pay_month_3")],
    [types.InlineKeyboardButton(text="6 мес - 449₽", callback_data="pay_month_6")],
    [types.InlineKeyboardButton(text="1 год - 799₽", callback_data="pay_year_1")]
])

# --- HANDLERS ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        await message.answer("Добро пожаловать! Вам доступен тестовый период на 3 дня.")
        # Создаем в Marzban
        username = f"user{message.from_user.id}"
        sub_link = mz.create_user(username, config.TRIAL_DAYS)
        
        if sub_link:
            import datetime
            expiry = datetime.datetime.now() + datetime.timedelta(days=config.TRIAL_DAYS)
            db.add_user(message.from_user.id, username, expiry.strftime("%Y-%m-%d %H:%M:%S"))
            await message.answer(f"🎁 Тестовый доступ активирован.\nВаша ссылка:\n`{sub_link}`", parse_mode="Markdown")
        else:
            await message.answer("Ошибка подключения к серверу.")
    else:
        await message.answer("С возвращением!", reply_markup=kb_main)

@dp.callback_query(F.data == "buy")
async def buy(call: types.CallbackQuery):
    await call.message.answer("Выберите тариф:", reply_markup=kb_tariffs)
    await call.answer()

@dp.callback_query(F.data.startswith("pay_"))
async def pay(call: types.CallbackQuery):
    tariff_key = call.data.split("_")[1] + "_" + call.data.split("_")[2] # pay_month_1 -> month_1
    
    url = payments.create_payment(call.from_user.id, tariff_key)
    if url:
        await call.message.answer(f"Перейдите по ссылке для оплаты: {url}")
    await call.answer()

# --- WEBHOOK HANDLER FOR YOOKASSA ---
# Bothost требует отдельный веб-сервер для вебхуков
from aiohttp import web

async def handle_yookassa(request):
    data = await request.json()
    event = data.get('event')
    obj = data.get('object', {})
    
    if event == 'payment.succeeded':
        meta = obj.get('metadata', {})
        user_id = int(meta.get('user_id'))
        tariff_key = meta.get('tariff_key')
        
        days = config.TARIFFS[tariff_key]['days']
        user = db.get_user(user_id)
        
        if user:
            mz.extend_user(user['marzban_username'], days)
            db.update_expiry(user_id, days)
            try:
                await bot.send_message(user_id, "✅ Оплата прошла! Подписка продлена.")
            except: pass
            
    return web.Response(text="ok")

async def start_web_server():
    app = web.Application()
    app.router.add_post('/webhook', handle_yookassa)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()

async def main():
    db.init_db()
    # Настройка вебхука телеграма не нужна, если используем polling на bothost, 
    # но для юкассы нужен веб-сервер.
    # Запускаем polling и веб-сервер параллельно
    await asyncio.gather(
        dp.start_polling(bot),
        start_web_server()
    )

if __name__ == '__main__':
    asyncio.run(main())