from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message, User
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.menu.handlers import BANNER
from fluffystaff.menu.keyboards import WORK_BUTTON, reply_menu
from fluffystaff.menu.screens import edit_screen, open_placeholder
from fluffystaff.referrals.worker_links import worker_referral_link
from fluffystaff.work_panel.access.checker import WorkerAccess
from fluffystaff.work_panel.assortment import router as assortment_router
from fluffystaff.work_panel.balance_adjustments import router as balance_adjustments_router
from fluffystaff.work_panel.custom_positions import router as custom_positions_router
from fluffystaff.work_panel.locations import router as locations_router
from fluffystaff.work_panel.profile_settings import router as profile_settings_router
from fluffystaff.work_panel.referral_invites import router as referral_invites_router
from fluffystaff.work_panel.referral_messages import router as referral_messages_router
from fluffystaff.work_panel.referral_summary import router as referral_summary_router

router = Router(name="work_panel")
router.include_routers(
    profile_settings_router, referral_summary_router, balance_adjustments_router, referral_messages_router,
    referral_invites_router,
    locations_router, custom_positions_router, assortment_router,
)

WORKER_HOME = "🛠 Меню воркера"
WORKER_KEYBOARD = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="⚙️ Настроить профиль", callback_data="worker:profile"),
        InlineKeyboardButton(text="🧬 Настроить кастомные позиции", callback_data="worker:custom_positions"),
    ],
    [InlineKeyboardButton(text="👥 Мои мамонты", callback_data="worker:referrals")],
    [InlineKeyboardButton(text="🔗 Привязать мамонта по ID", callback_data="worker:invite_by_id")],
    [
        InlineKeyboardButton(text="🏙 Добавить город", callback_data="worker:add_city"),
        InlineKeyboardButton(text="🏡 Добавить район", callback_data="worker:add_district"),
    ],
    [
        InlineKeyboardButton(text="📦 Изменить товары в районе", callback_data="worker:edit_assortment"),
        InlineKeyboardButton(text="📄 Добавить позицию", callback_data="worker:add_position"),
    ],
    [InlineKeyboardButton(text="↩️ Меню", callback_data="menu:open")],
])


async def worker_home(user: User, bot: Bot, sessions: async_sessionmaker) -> str:
    account = await bot.me()
    if not account.username:
        return WORKER_HOME
    link = await worker_referral_link(user, account.username, sessions)
    username = f"@{user.username}" if user.username else "не указан"
    return (
        f"{WORKER_HOME}\n\n"
        f"ID: {user.id}\n"
        f"Имя пользователя: {username}\n\n"
        f"🔗 Реферальная ссылка\n{link}"
    )


@router.callback_query(F.data == "work:apply")
async def open_work(callback: CallbackQuery) -> None:
    await open_placeholder(callback, "💼 Работа")


@router.callback_query(F.data == "worker:add_position")
async def add_position_placeholder(callback: CallbackQuery, worker_access: WorkerAccess) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await callback.answer("Добавление позиций пока в разработке.", show_alert=True)


@router.message(F.text == WORK_BUTTON)
async def open_worker_menu(
    message: Message, state: FSMContext, worker_access: WorkerAccess, bot: Bot,
    sessions: async_sessionmaker,
) -> None:
    await state.clear()
    if not await worker_access.is_worker(message.from_user.id):
        await message.answer("Панель воркера недоступна.", reply_markup=reply_menu(False))
        return
    caption = await worker_home(message.from_user, bot, sessions)
    await message.answer_photo(FSInputFile(BANNER), caption=caption, reply_markup=WORKER_KEYBOARD)


@router.callback_query(F.data == "worker:menu")
async def back_to_worker_menu(
    callback: CallbackQuery, state: FSMContext, worker_access: WorkerAccess, bot: Bot,
    sessions: async_sessionmaker,
) -> None:
    if not await worker_access.is_worker(callback.from_user.id):
        await callback.answer("Панель воркера недоступна.", show_alert=True)
        return
    await state.clear()
    caption = await worker_home(callback.from_user, bot, sessions)
    if isinstance(callback.message, Message) and callback.message.text is not None:
        await callback.answer()
        await callback.message.answer_photo(FSInputFile(BANNER), caption=caption, reply_markup=WORKER_KEYBOARD)
        return
    await edit_screen(callback, caption, WORKER_KEYBOARD)
