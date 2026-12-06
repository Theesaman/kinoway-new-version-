import logging
from aiogram import F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, ChatJoinRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder
from filters.check_sub_channel import (
    IsCheckSubChannels,
    get_unsub_channels,
    get_instagram_channels,
)
from loader import bot, dp, db
from keyboard_buttons.default.admin_keyboard import user_main_menu

async def _build_channels_keyboard(unsub_tg: list, insta_channels: list):
    kb = InlineKeyboardBuilder()

    # 1. Obuna bo'lmagan Telegram kanallar
    for index, (row_id, ch_id, title, invite_link) in enumerate(unsub_tg):
        ch_clean = (ch_id or "").strip()
        link = (invite_link or "").strip()

        if not link:
            if ch_clean.startswith("@"):
                link = f"https://t.me/{ch_clean.lstrip('@')}"
            else:
                try:
                    target = int(ch_clean) if ch_clean.lstrip("-").isdigit() else ch_clean
                    invite = await bot.create_chat_invite_link(target)
                    link = invite.invite_link
                except Exception as err:
                    logging.warning(f"Invite link olinmadi ({ch_clean}): {err}")
                    link = "https://t.me/telegram"

        kb.row(
            InlineKeyboardButton(text=f"📢 {title or f'{index + 1}-kanal'}", url=link)
        )

    # 2. Faqat kamida 1 ta Telegram kanalga obuna bo'lmagan bo'lsa, pastiga Instagram qo'shiladi
    if unsub_tg and insta_channels:
        for index, (row_id, ch_id, title, invite_link) in enumerate(insta_channels):
            link = (invite_link or "").strip()
            if not link:
                username = ch_id.lstrip("@").replace("insta:", "").replace("insta_", "").strip()
                link = f"https://instagram.com/{username}" if username else "https://instagram.com"

            kb.row(
                InlineKeyboardButton(text=f"📸 {title or f'Instagram {index + 1}'}", url=link)
            )

    kb.row(
        InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_subs")
    )
    return kb.as_markup()


@dp.chat_join_request()
async def save_join_request(update: ChatJoinRequest):
    db.add_join_request(update.from_user.id, str(update.chat.id))


@dp.message(IsCheckSubChannels())
async def kanalga_obuna(message: Message, unsub_channels: list, insta_channels: list):
    if not unsub_channels:
        return

    await message.answer(
        "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:</b>",
        reply_markup=await _build_channels_keyboard(unsub_channels, insta_channels)
    )


@dp.callback_query(F.data == "check_subs")
async def check_subs_callback(call: CallbackQuery):
    # Faqat Telegram kanallarni tekshiramiz; Instagram obunasi talab qilinmaydi
    unsub_tg = await get_unsub_channels(call.from_user.id, bot)

    if unsub_tg:
        insta_list = get_instagram_channels()
        await call.answer(
            "❌ Siz hali barcha Telegram kanallarga a'zo bo'lmadingiz!",
            show_alert=True
        )
        try:
            await call.message.edit_reply_markup(
                reply_markup=await _build_channels_keyboard(unsub_tg, insta_list)
            )
        except Exception:
            pass
        return

    # Barcha Telegram kanallarga obuna bo'lingan — Instagram kanallari chiqmaydi
    try:
        await call.message.delete()
    except Exception:
        pass

    await call.message.answer(
        "✅ <b>Obuna tasdiqlandi!</b> Endi botdan foydalanishingiz mumkin.",
        reply_markup=user_main_menu,
    )
    await call.answer()