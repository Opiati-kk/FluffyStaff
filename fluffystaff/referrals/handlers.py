from secrets import token_urlsafe
from typing import Literal

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from fluffystaff.menu.screens import edit_screen
from fluffystaff.profile.models import User
from fluffystaff.referrals.id_invites import resolve_invitation
from fluffystaff.referrals.models import ManualReferralInvitation
from fluffystaff.work_panel.access.checker import WorkerAccess

router = Router(name="referrals")
PROFILE_VISIBILITY_LINK = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Доступ воркеру", callback_data="referrals:open")],
])


class InvitationResponse(CallbackData, prefix="referrals"):
    choice: Literal["accept", "decline"]
    token: str


class ManualInvitationResponse(CallbackData, prefix="referrals"):
    choice: Literal["accept_id", "decline_id"]
    token: str


async def offer_invitation(
    message: Message, state: FSMContext, inviter: int, username: str | None,
) -> None:
    token = token_urlsafe(9)
    await state.update_data(referral_invitation={"inviter": inviter, "token": token})
    contact = f"@{username}" if username else f"Telegram ID {inviter}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="Принять приглашение", callback_data=InvitationResponse(choice="accept", token=token).pack(),
        )],
        [InlineKeyboardButton(
            text="Пропустить", callback_data=InvitationResponse(choice="decline", token=token).pack(),
        )],
    ])
    await message.answer(
        f"Вы открыли FluffyStaff по приглашению {contact}. "
        "Если примете его, магазин сохранит, кто вас пригласил. Вы можете пропустить этот шаг.",
        reply_markup=keyboard,
    )


@router.callback_query(F.data.in_({"referrals:accept", "referrals:decline"}))
async def expired_invitation(callback: CallbackQuery) -> None:
    await callback.answer("Откройте реферальную ссылку заново.", show_alert=True)


@router.callback_query(InvitationResponse.filter())
async def respond_to_invitation(
    callback: CallbackQuery, callback_data: InvitationResponse, state: FSMContext, worker_access: WorkerAccess,
    sessions: async_sessionmaker,
) -> None:
    invitation = (await state.get_data()).get("referral_invitation")
    if invitation is None or invitation["token"] != callback_data.token:
        await expired_invitation(callback)
        return

    inviter = invitation["inviter"]
    linked = None
    if callback_data.choice == "decline":
        caption = "Приглашение пропущено."
    elif inviter == callback.from_user.id or not await worker_access.is_worker(inviter):
        caption = "Приглашение больше недоступно."
    else:
        async with sessions.begin() as session:
            linked = await session.scalar(
                update(User)
                .where(User.telegram_id == callback.from_user.id, User.referred_by.is_(None))
                .values(referred_by=inviter)
                .returning(User.telegram_id)
            )
            if linked:
                await session.execute(delete(ManualReferralInvitation).where(
                    ManualReferralInvitation.recipient_id == callback.from_user.id,
                ))
        caption = "Приглашение принято." if linked else "Для вашего профиля приглашение уже учтено."

    await state.update_data(referral_invitation=None)
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            caption, reply_markup=PROFILE_VISIBILITY_LINK if linked else None,
        )


@router.callback_query(ManualInvitationResponse.filter())
async def respond_to_manual_invitation(
    callback: CallbackQuery, callback_data: ManualInvitationResponse,
    worker_access: WorkerAccess, sessions: async_sessionmaker,
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer("Откройте меню заново.", show_alert=True)
        return
    accept = callback_data.choice == "accept_id"
    if not await resolve_invitation(callback.from_user.id, callback_data.token, accept, worker_access, sessions):
        await callback.answer("Приглашение больше недоступно.", show_alert=True)
        return
    await open_referrals(callback, sessions, "Приглашение принято." if accept else "Приглашение пропущено.")


@router.callback_query(F.data.in_({
    "referrals:open",
    "referrals:grant_access",
    "referrals:revoke_access",
    "referrals:share_profile",
    "referrals:hide_profile",
    "referrals:share_orders",
    "referrals:hide_orders",
    "referrals:grant_activity",
    "referrals:revoke_activity",
    "referrals:share_clicks",
    "referrals:hide_clicks",
    "referrals:share_topup_amount",
    "referrals:hide_topup_amount",
    "referrals:allow_messages",
    "referrals:deny_messages",
}))
async def open_referrals(
    callback: CallbackQuery, sessions: async_sessionmaker, notice: str = "",
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer("Откройте меню заново.", show_alert=True)
        return

    caption = f"🤝 Реферальная система\n\n{notice}" if notice else "🤝 Реферальная система"
    buttons = []
    async with sessions.begin() as session:
        profile = await session.get(
            User, callback.from_user.id, with_for_update=callback.data != "referrals:open",
        )
        inviter = await session.get(User, profile.referred_by) if profile and profile.referred_by else None
        if inviter:
            if callback.data == "referrals:grant_access":
                profile.share_referral_profile = True
                profile.share_referral_orders = True
            elif callback.data == "referrals:share_profile":
                profile.share_referral_profile = True
            elif callback.data in {"referrals:revoke_access", "referrals:hide_profile"}:
                profile.share_referral_profile = False
                profile.share_referral_orders = False
                profile.worker_order_notifications = False
                profile.share_referral_clicks = False
                profile.share_referral_topup_amount = False
                profile.allow_referrer_messages = False
            elif callback.data == "referrals:share_orders" and profile.share_referral_profile:
                profile.share_referral_orders = True
            elif callback.data == "referrals:hide_orders":
                profile.share_referral_orders = False
                profile.worker_order_notifications = False
            elif callback.data in {"referrals:grant_activity", "referrals:revoke_activity"}:
                enabled = callback.data == "referrals:grant_activity"
                profile.share_referral_clicks = enabled
                profile.share_referral_topup_amount = enabled
            elif callback.data == "referrals:share_clicks":
                profile.share_referral_clicks = True
            elif callback.data == "referrals:hide_clicks":
                profile.share_referral_clicks = False
            elif callback.data == "referrals:share_topup_amount":
                profile.share_referral_topup_amount = True
            elif callback.data == "referrals:hide_topup_amount":
                profile.share_referral_topup_amount = False
            elif callback.data == "referrals:allow_messages" and profile.share_referral_profile:
                profile.allow_referrer_messages = True
            elif callback.data == "referrals:deny_messages":
                profile.allow_referrer_messages = False
            contact = f"@{inviter.username}" if inviter.username else f"Telegram ID {inviter.telegram_id}"
            caption += (
                f"\n\nПригласивший воркер: {contact}.\n"
                "Разрешение откроет воркеру ваше имя, Telegram ID, юзернейм и дату регистрации "
                "во FluffyStaff. Также он сможет включить уведомления о ваших оформленных заказах. "
                "Доступ можно отозвать здесь. Уже показанные сведения могут остаться в переписке."
            )
            if profile.share_referral_profile:
                if profile.share_referral_orders:
                    caption += "\n\nДоступ к профилю и уведомлениям разрешён."
                else:
                    caption += (
                        "\n\nСейчас открыт доступ к профилю. Чтобы разрешить также уведомления "
                        "о заказах, отзовите и выдайте доступ заново."
                    )
                buttons.append([InlineKeyboardButton(
                    text="Отозвать доступ", callback_data="referrals:revoke_access",
                )])
            else:
                buttons.append([InlineKeyboardButton(
                    text="Разрешить доступ и уведомления", callback_data="referrals:grant_access",
                )])
            activity_shared = profile.share_referral_clicks or profile.share_referral_topup_amount
            caption += (
                f"\n\nЕсли разрешите уведомления о действиях, {contact} будет получать ваш Telegram ID, "
                "названия нажатых кнопок под сообщениями бота и введённые суммы пополнения."
            )
            if profile.share_referral_clicks and profile.share_referral_topup_amount:
                caption += "\nУведомления о действиях разрешены."
            elif activity_shared:
                caption += "\nРазрешена только часть уведомлений. Чтобы включить оба типа, отзовите разрешение и выдайте его заново."

            buttons.append([InlineKeyboardButton(
                text="Отозвать разрешение на действия" if activity_shared else "Разрешить уведомления о действиях",
                callback_data="referrals:revoke_activity" if activity_shared else "referrals:grant_activity",
            )])
            if profile.share_referral_profile:
                caption += (
                    f"\n\nСообщения от {contact}: "
                    f"{'разрешены' if profile.allow_referrer_messages else 'запрещены'}. "
                    "Это разрешение можно отозвать здесь."
                )
                buttons.append([InlineKeyboardButton(
                    text="Запретить сообщения от воркера" if profile.allow_referrer_messages
                    else "Разрешить сообщения от воркера",
                    callback_data="referrals:deny_messages" if profile.allow_referrer_messages
                    else "referrals:allow_messages",
                )])
        else:
            pending = await session.get(ManualReferralInvitation, profile.telegram_id) if profile else None
            sender = await session.get(User, pending.inviter_id) if pending else None
            if sender is None:
                if not notice:
                    caption += "\n\nДля вашего профиля приглашение не зарегистрировано."
            else:
                contact = f"@{sender.username}" if sender.username else f"Telegram ID {sender.telegram_id}"
                caption += (
                    f"\n\nВас приглашает {contact}. Если примете приглашение, "
                    "магазин сохранит, кто вас пригласил."
                )
                buttons.extend([
                    [InlineKeyboardButton(
                        text="Принять приглашение",
                        callback_data=ManualInvitationResponse(choice="accept_id", token=pending.token).pack(),
                    )],
                    [InlineKeyboardButton(
                        text="Пропустить",
                        callback_data=ManualInvitationResponse(choice="decline_id", token=pending.token).pack(),
                    )],
                ])

    if callback.message.text is None:
        buttons.append([InlineKeyboardButton(text="↩️ В меню", callback_data="menu:open")])
        await edit_screen(callback, caption, InlineKeyboardMarkup(inline_keyboard=buttons))
        return

    await callback.answer()
    try:
        markup = InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None
        await callback.message.edit_text(caption, reply_markup=markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in exc.message.lower():
            raise
