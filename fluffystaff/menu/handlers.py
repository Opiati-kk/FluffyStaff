from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.config import PROJECT_ROOT
from fluffystaff.menu.keyboards import MAIN_MENU, MENU_BUTTON, reply_menu
from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.repository import save_user
from fluffystaff.referrals.handlers import offer_invitation
from fluffystaff.referrals.worker_links import find_referrer
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="menu")
WELCOME = "Добро пожаловать в FluffyStaff!\n\nВыберите нужный раздел ниже."
BANNER = PROJECT_ROOT / "assets" / "menu.png"


@router.message(CommandStart())
async def start(
    message: Message, sessions: async_sessionmaker, state: FSMContext, worker_access: WorkerAccess,
    command: CommandObject,
) -> None:
    async with sessions.begin() as session:
        profile = await save_user(session, message.from_user)
        is_unlinked = profile.referred_by is None
    await show_menu(message, state, worker_access)
    if not is_unlinked or not command.args:
        return

    referrer = await find_referrer(command.args, sessions)
    if referrer is None:
        return
    inviter, username = referrer
    if inviter != message.from_user.id and await worker_access.is_worker(inviter):
        await offer_invitation(message, state, inviter, username)


@router.message(Command("menu"))
@router.message(F.text == MENU_BUTTON)
async def show_menu(message: Message, state: FSMContext, worker_access: WorkerAccess) -> None:
    await state.clear()
    is_worker = await worker_access.is_worker(message.from_user.id)
    await message.answer(
        "Кнопка «Меню» внизу вернёт вас на главный экран.",
        reply_markup=reply_menu(is_worker),
    )
    await message.answer_photo(FSInputFile(BANNER), caption=WELCOME, reply_markup=MAIN_MENU)


@router.callback_query(F.data == "menu:open")
async def back_to_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await edit_screen(callback, WELCOME, MAIN_MENU)
