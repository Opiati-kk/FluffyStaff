from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from fluffystaff.menu.screens import edit_screen
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="worker_custom_positions")
TITLE = "🧬 Настройка кастомных позиций"

CUSTOM_POSITIONS_KEYBOARD = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🏙 Изменить города", callback_data="worker:custom_pending:cities"),
        InlineKeyboardButton(text="🏡 Изменить районы", callback_data="worker:custom_pending:districts"),
    ],
    [
        InlineKeyboardButton(text="📦 Изменить товары", callback_data="worker:custom_pending:products"),
        InlineKeyboardButton(text="📄 Изменить позиции", callback_data="worker:custom_pending:positions"),
    ],
    [
        InlineKeyboardButton(text="👁 Видимость городов", callback_data="worker:custom_pending:city_visibility"),
        InlineKeyboardButton(text="👁 Видимость районов", callback_data="worker:custom_pending:district_visibility"),
    ],
    [InlineKeyboardButton(text="🏙 Скрыть базовые города", callback_data="worker:custom_pending:hide_base")],
    [
        InlineKeyboardButton(text="📥 Импортировать всё", callback_data="worker:custom_pending:import"),
        InlineKeyboardButton(text="🗑 Удалить всё", callback_data="worker:custom_pending:delete"),
    ],
    [InlineKeyboardButton(text="↩️ Назад", callback_data="worker:menu")],
])


@router.callback_query(F.data == "worker:custom_positions")
async def open_custom_positions(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess,
) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await state.clear()
    await edit_screen(
        callback,
        f"{TITLE}\n\n"
        "Настройки каталога применяются для вас и привязанных к вам пользователей.",
        CUSTOM_POSITIONS_KEYBOARD,
    )


@router.callback_query(F.data.startswith("worker:custom_pending:"))
@router.callback_query(F.data == "worker:edit_assortment", F.message.caption.startswith(TITLE))
async def pending_custom_setting(callback: CallbackQuery, worker_access: WorkerAccess) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await callback.answer("Эта настройка пока в разработке.", show_alert=True)
