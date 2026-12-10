import re
from datetime import date

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.balance.formatting import rubles
from fluffystaff.menu.handlers import BANNER
from fluffystaff.menu.screens import edit_screen
from fluffystaff.work_panel.access.checker import WorkerAccess
from fluffystaff.work_panel.models import WorkerProfilePreview

router = Router(name="worker_profile_settings")

PROMPTS = {
    "balance_rub": "Введите баланс для предпросмотра в целых рублях.",
    "order_count": "Введите количество заказов для предпросмотра.",
    "registration_date": "Введите дату для предпросмотра в формате ГГГГ-ММ-ДД.",
}
CALLBACKS = {f"worker:profile:{field}": field for field in PROMPTS}


class PreviewInput(StatesGroup):
    value = State()


PROFILE_KEYBOARD = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="📝 Свой баланс", callback_data="worker:profile:balance_rub"),
        InlineKeyboardButton(text="📝 Дата регистрации", callback_data="worker:profile:registration_date"),
    ],
    [InlineKeyboardButton(text="📝 Количество заказов", callback_data="worker:profile:order_count")],
    [InlineKeyboardButton(text="↩️ Меню воркера", callback_data="worker:menu")],
])
CANCEL_KEYBOARD = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="❌ Отмена", callback_data="worker:profile")],
])


async def settings_caption(telegram_id: int, sessions: async_sessionmaker) -> str:
    async with sessions() as session:
        preview = await session.get(WorkerProfilePreview, telegram_id)
        balance = preview.balance_rub if preview else None
        count = preview.order_count if preview else None
        registration = preview.registration_date if preview else None
    return (
        "🔧 Настройка профиля\n"
        "Предпросмотр для воркера\n\n"
        f"Баланс: {rubles(balance) if balance is not None else 'не задан'}\n"
        f"Количество заказов: {count if count is not None else 'не задано'}\n"
        f"Дата регистрации: {registration.strftime('%d.%m.%Y') if registration else 'не задана'}"
    )


@router.callback_query(F.data == "worker:profile")
async def open_settings(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await state.clear()
    await edit_screen(
        callback, await settings_caption(callback.from_user.id, sessions), PROFILE_KEYBOARD,
    )


@router.callback_query(F.data.in_(CALLBACKS))
async def prompt_for_value(callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess) -> None:
    if not await worker_access.is_worker(callback.from_user.id) or not isinstance(callback.message, Message):
        await callback.answer("Настройки недоступны. Откройте меню заново.", show_alert=True)
        return
    field = CALLBACKS[callback.data]
    await edit_screen(callback, f"📝 {PROMPTS[field]}", CANCEL_KEYBOARD)
    await state.set_data({"field": field, "prompt_id": callback.message.message_id})
    await state.set_state(PreviewInput.value)


def parse_value(field: str, text: str) -> int | date:
    text = text.strip()
    if field == "registration_date" and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return date.fromisoformat(text)
    if field != "registration_date" and re.fullmatch(r"[0-9]{1,12}", text):
        return int(text)
    raise ValueError("Invalid preview value")


@router.message(PreviewInput.value, F.text)
async def save_preview(
    message: Message, state: FSMContext, bot: Bot, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    user_id = message.from_user.id
    if not await worker_access.is_worker(user_id):
        await state.clear()
        await message.answer("Панель воркера недоступна.")
        return

    data = await state.get_data()
    field = data["field"]
    try:
        value = parse_value(field, message.text)
    except ValueError:
        await message.answer(f"Проверьте значение. {PROMPTS[field]}")
        return

    async with sessions.begin() as session:
        statement = insert(WorkerProfilePreview).values(telegram_id=user_id, **{field: value})
        await session.execute(statement.on_conflict_do_update(
            index_elements=[WorkerProfilePreview.telegram_id], set_={field: value},
        ))
    await state.clear()
    caption = await settings_caption(user_id, sessions)
    try:
        await bot.edit_message_caption(
            chat_id=message.chat.id, message_id=data["prompt_id"],
            caption=caption, reply_markup=PROFILE_KEYBOARD,
        )
    except TelegramBadRequest as exc:
        if "message to edit not found" not in exc.message.lower():
            raise
        await message.answer_photo(FSInputFile(BANNER), caption=caption, reply_markup=PROFILE_KEYBOARD)
