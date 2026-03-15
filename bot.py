import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
# ... остальные импорты

BOT_TOKEN = "8575342470:AAGamldTV2aT_Ijzfcbk3D3OOkuijh3eHJU"  # твой токен

# Включаем логирование (чтобы видеть ошибки в консоли)
logging.basicConfig(level=logging.INFO)

# Создаем объекты бота и диспетчера
# storage MemoryStorage хранит состояние пользователя (этап заказа) в оперативной памяти
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Укажи свой ID, чтобы бот пересылал тебе заказы
# Узнать свой ID можно у бота @userinfobot
ADMIN_ID = 123456789  # <--- ВСТАВЬ СВОЙ ID СЮДА!

# --- Создание кнопок (Клавиатур) ---

# 1. Главное меню (Reply кнопки - они появляются вместо поля ввода)
def get_main_keyboard():
    kb = [
        [types.KeyboardButton(text="🛍 Заказать")],
        [types.KeyboardButton(text="ℹ Информация"), types.KeyboardButton(text="❓ Помощь")]
    ]
    keyboard = types.ReplyKeyboardMarkup(
        keyboard=kb,
        resize_keyboard=True, # Делает кнопки маленькими и удобными
        input_field_placeholder="Нажмите кнопку"
    )
    return keyboard

# 2. Кнопки для выбора города (Inline кнопки - они прикрепляются к сообщению)
def get_city_keyboard():
    # Создаем список кнопок
    buttons = [
        [types.InlineKeyboardButton(text="Москва", callback_data="city_moscow")],
        [types.InlineKeyboardButton(text="Санкт-Петербург", callback_data="city_spb")],
        [types.InlineKeyboardButton(text="Казань", callback_data="city_kazan")],
        [types.InlineKeyboardButton(text="Другой (введу сам)", callback_data="city_other")]
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
    return keyboard


# --- Управление состояниями (Finite State Machine) ---
# Это нужно, чтобы бот "помнил", на каком этапе заказа находится каждый пользователь

class Order(StatesGroup):
    waiting_for_city = State()      # Ждем, когда выберут город
    waiting_for_address = State()   # Ждем, когда напишут адрес
    waiting_for_contact = State()   # Ждем, когда напишут контакт

# Функция для сохранения заказа в файл
def save_order_to_file(order_data):
    # Создаём имя файла с сегодняшней датой
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"orders_{today}.txt"
    
    # Форматируем заказ для записи
    order_text = f"""
--- НОВЫЙ ЗАКАЗ {datetime.now().strftime("%H:%M:%S")} ---
Клиент: {order_data['name']} (@{order_data['username']})
Город: {order_data['city']}
Адрес: {order_data['address']}
Контакт: {order_data['contact']}
Телефон клиента: {order_data['phone']}
----------------------------------------
"""
    # Добавляем в файл (если файла нет - создаётся)
    with open(filename, "a", encoding="utf-8") as f:
        f.write(order_text)
# --- Обработчики команд и сообщений ---

# Команда /start
@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n"
        f"Я — бот для заказа туши.\n"
        f"Чтобы оформить заказ, нажми кнопку 'Заказать'.",
        reply_markup=get_main_keyboard()  # Показываем главное меню
    )

# Кнопка "ℹ Информация"
@dp.message(F.text == "ℹ Информация")
async def send_info(message: Message):
    await message.answer(
        "🛍 <b>О нашей туши:</b>\n"
        "• Гипоаллергенная\n"
        "• Держится 24 часа\n"
        "• Объем и подкручивание\n\n"
        "💰 Цена: 500 руб.\n"
        "🚚 Доставка: 1-3 дня",
        parse_mode="HTML"
    )

# Кнопка "❓ Помощь"
@dp.message(F.text == "❓ Помощь")
async def send_help(message: Message):
    await message.answer(
        "❓ <b>Возникли проблемы?</b>\n"
        "Свяжитесь со мной напрямую:\n"
        "📱 Telegram: @твой_username\n"  # <--- ВСТАВЬ СВОЙ ЮЗЕРНЕЙМ
        "📞 WhatsApp: +79991234567\n",   # <--- ВСТАВЬ СВОЙ ТЕЛЕФОН
        parse_mode="HTML"
    )
# Команда /orders (только для админа)
@dp.message(Command("orders"))
async def show_orders(message: Message):
    # Проверяем, что это админ
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет прав для просмотра заказов.")
        return
    
    # Смотрим заказы за сегодня
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"orders_{today}.txt"
    
    try:
        with open(filename, "r", encoding="utf-8") as f:
            orders = f.read()
        
        if orders.strip():
            # Разбиваем на части, если слишком длинное сообщение
            if len(orders) > 4000:
                parts = [orders[i:i+4000] for i in range(0, len(orders), 4000)]
                for part in parts:
                    await message.answer(f"```\n{part}\n```", parse_mode="Markdown")
            else:
                await message.answer(f"```\n{orders}\n```", parse_mode="Markdown")
        else:
            await message.answer("📭 Сегодня заказов пока нет.")
    except FileNotFoundError:
        await message.answer("📭 Сегодня заказов пока нет.")
# --- Логика оформления заказа ---

# Шаг 1: Пользователь нажал кнопку "🛍 Заказать"
@dp.message(F.text == "🛍 Заказать")
async def order_start(message: Message, state: FSMContext):
    await message.answer(
        "Давайте оформим заказ!\n"
        "Сначала выберите город:",
        reply_markup=get_city_keyboard()  # Показываем инлайн-кнопки с городами
    )
    # Устанавливаем состояние "ожидание выбора города"
    await state.set_state(Order.waiting_for_city)

# Обработка нажатий на инлайн-кнопки (выбор города)
@dp.callback_query(StateFilter(Order.waiting_for_city))
async def process_city(callback: CallbackQuery, state: FSMContext):
    # Убираем "часики" загрузки на кнопке
    await callback.answer()

    city = ""
    # Определяем, какой город выбрал пользователь
    if callback.data == "city_moscow":
        city = "Москва"
    elif callback.data == "city_spb":
        city = "Санкт-Петербург"
    elif callback.data == "city_kazan":
        city = "Казань"
    elif callback.data == "city_other":
        city = "Другой город"

    # Сохраняем город в "память" состояния (FSMContext)
    await state.update_data(chosen_city=city)

    # Если выбран конкретный город, спрашиваем адрес
    if city != "Другой город":
        await callback.message.edit_text(
            f"Вы выбрали: {city}\n"
            f"Теперь напишите ваш адрес (улица, дом, квартира):"
        )
        await state.set_state(Order.waiting_for_address)
    else:
        # Если выбрано "Другой", просим вписать город вручную
        await callback.message.edit_text(
            "Напишите название вашего города:"
        )
        # Оставляем состояние ожидания города, но теперь ждем текст

# Этот обработчик сработает, если мы ждали город, а пришло текстовое сообщение (для варианта "Другой город")
@dp.message(StateFilter(Order.waiting_for_city))
async def process_city_manual(message: Message, state: FSMContext):
    city = message.text
    await state.update_data(chosen_city=city)
    await message.answer(
        f"Город: {city}\n"
        f"Теперь напишите ваш адрес (улица, дом, квартира):"
    )
    await state.set_state(Order.waiting_for_address)

# Шаг 2: Получаем адрес
@dp.message(StateFilter(Order.waiting_for_address))
async def process_address(message: Message, state: FSMContext):
    address = message.text
    await state.update_data(chosen_address=address)
    await message.answer(
        "Отлично! Теперь напишите ваши контактные данные для связи:\n"
        "(Имя и удобный способ: телефон, @username в Telegram или WhatsApp)"
    )
    await state.set_state(Order.waiting_for_contact)

# Шаг 3: Получаем контактные данные и завершаем заказ
@dp.message(StateFilter(Order.waiting_for_contact))
async def process_contact(message: Message, state: FSMContext):
    contact = message.text
    # Сохраняем контакт
    await state.update_data(chosen_contact=contact)

    # Получаем все сохраненные данные
    user_data = await state.get_data()
    city = user_data.get('chosen_city')
    address = user_data.get('chosen_address')
    contact = user_data.get('chosen_contact')

    # --- Отправляем подтверждение пользователю ---
    await message.answer(
        f"✅ <b>Заказ принят!</b>\n"
        f"Спасибо! Скоро я свяжусь с вами для подтверждения.\n\n"
        f"<b>Детали заказа:</b>\n"
        f"🏙 Город: {city}\n"
        f"📍 Адрес: {address}\n"
        f"📞 Контакт: {contact}",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()  # Возвращаем главное меню
    )

    # --- Сохраняем заказ в файл ---
    user_info = f"@{message.from_user.username}" if message.from_user.username else f"ID: {message.from_user.id}"
    
    order_data = {
        'name': message.from_user.full_name,
        'username': message.from_user.username if message.from_user.username else "нет username",
        'phone': "не указан",  # можно добавить позже
        'city': city,
        'address': address,
        'contact': contact
    }
    
    save_order_to_file(order_data)
    
    # --- Отправляем уведомление тебе (администратору) ---
    await bot.send_message(
        ADMIN_ID,
        f"🔔 <b>НОВЫЙ ЗАКАЗ!</b>\n"
        f"От: {message.from_user.full_name} ({user_info})\n"
        f"🏙 Город: {city}\n"
        f"📍 Адрес: {address}\n"
        f"📞 Контакт: {contact}",
        parse_mode="HTML"
    )

# --- Запуск бота ---
async def main():
    print("Бот запущен и готов к работе!")
    # Запускаем поллинг (бот постоянно спрашивает Telegram: "Нет ли мне новых сообщений?")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
