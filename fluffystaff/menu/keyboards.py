from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

MENU_BUTTON = "🏠 Меню"
WORK_BUTTON = "🛠 Меню воркера"

def reply_menu(is_worker: bool) -> ReplyKeyboardMarkup:
    keyboard = [[KeyboardButton(text=MENU_BUTTON)]]
    if is_worker:
        keyboard.append([KeyboardButton(text=WORK_BUTTON)])
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
    )

MAIN_MENU = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🛍 Каталог", callback_data="items:catalog"),
            InlineKeyboardButton(text="👤 Профиль", callback_data="profile:open"),
            InlineKeyboardButton(text="ℹ️ Информация", callback_data="info:open"),
        ],
        [
            InlineKeyboardButton(text="📦 Мои покупки", callback_data="orders:history"),
            InlineKeyboardButton(text="🚚 Доставка", callback_data="orders:delivery"),
        ],
        [
            InlineKeyboardButton(text="⭐ Избранное", callback_data="items:favorites"),
            InlineKeyboardButton(text="🕘 Недавние", callback_data="items:recent"),
        ],
        [
            InlineKeyboardButton(text="💼 Работа", callback_data="work:apply"),
            InlineKeyboardButton(text="💬 Оператор", callback_data="info:support"),
        ],
        [InlineKeyboardButton(text="🤝 Реферальная система", callback_data="referrals:open")],
        [InlineKeyboardButton(text="💳 Пополнить баланс", callback_data="balance:top_up")],
    ],
)

BACK_TO_MENU = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="↩️ В меню", callback_data="menu:open")],
    ],
)
