import logging
from aiogram import F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, ChatJoinRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import CommandStart, CommandObject
from loader import dp, db, bot, ADMINS
from keyboard_buttons.default.admin_keyboard import user_main_menu, admin_button
from filters.check_sub_channel import get_unsub_channels, get_instagram_channels


async def _build_start_sub_keyboard(unsub_tg: list, insta_list: list):
    kb = InlineKeyboardBuilder()

    # 1. Faqat obuna bo'lmagan Telegram kanallar
    for index, (_, ch_id, title, invite_link) in enumerate(unsub_tg):
        ch_clean = (ch_id or "").strip()
        link = (invite_link or "").strip()

        if not link:
            if ch_clean.startswith("@"):
                link = f"https://t.me/{ch_clean.lstrip('@')}"
            else:
                try:
                    target = int(ch_clean) if ch_clean.lstrip("-").isdigit() else ch_clean
                    chat_link = await bot.create_chat_invite_link(target)
                    link = chat_link.invite_link
                except Exception as err:
                    logging.warning(f"Invite link olinmadi ({ch_clean}): {err}")
                    link = "https://t.me/telegram"

        kb.row(
            InlineKeyboardButton(text=f"📢 {title or f'{index + 1}-kanal'}", url=link)
        )

    # 2. Faqat kamida 1 ta Telegram kanalga obuna bo'lmagan bo'lsa pastga Instagram qo'shiladi
    if unsub_tg and insta_list:
        for index, (_, ch_id, title, invite_link) in enumerate(insta_list):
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


async def _send_welcome_message(target_msg: Message, full_name: str, telegram_id: int):
    is_gfree, until = db.is_global_free_active()
    promo_banner = f"\n🎁 <b>AKSIYA:</b> {until} gacha barcha kinolar BEPUL!" if is_gfree else ""

    if telegram_id in ADMINS:
        await target_msg.answer(
            f"👑 Assalomu alaykum, Admin <b>{full_name}</b>!\n"
            f"Siz uchun barcha kino va seriallar <b>100% BEPUL</b>.{promo_banner}",
            reply_markup=admin_button
        )
    else:
        await target_msg.answer(
            f"🎬 Assalomu alaykum, <b>{full_name}</b>!\n\n"
            f"<b>@kino_way_bot</b> ga xush kelibsiz!{promo_banner}\n\n"
            f"📢 <b>Kinolar katalogi (kodlarni shu yerdan izlashingiz mumkin):</b>\n"
            f"👉 https://t.me/kinoway_uz\n\n"
            f"🔎 Kino yoki serial ko'rish uchun <b>kodni yuboring</b> yoki pastdagi menyudan foydalaning:",
            reply_markup=user_main_menu,
            disable_web_page_preview=True
        )


@dp.chat_join_request()
async def save_join_request(update: ChatJoinRequest):
    db.add_join_request(update.from_user.id, str(update.chat.id))


@dp.callback_query(F.data == "check_subs")
async def check_subs_callback(call: CallbackQuery):
    unsub_tg = await get_unsub_channels(call.from_user.id, bot)

    if unsub_tg:
        insta_list = get_instagram_channels()
        await call.answer(
            "❌ Siz hali barcha Telegram kanallarga a'zo bo'lmadingiz! Avval qolgan kanallarga kirib, keyin tekshiring.",
            show_alert=True
        )
        try:
            await call.message.edit_reply_markup(
                reply_markup=await _build_start_sub_keyboard(unsub_tg, insta_list)
            )
        except Exception:
            pass
        return

    try:
        await call.message.delete()
    except Exception:
        pass

    await call.message.answer("✅ <b>Obuna tasdiqlandi!</b>")
    await _send_welcome_message(call.message, call.from_user.full_name, call.from_user.id)
    await call.answer()


@dp.message(CommandStart())
async def start_command(message: Message, command: CommandObject):
    full_name = message.from_user.full_name
    telegram_id = message.from_user.id

    invited_by = None
    if command.args and command.args.startswith("ref_"):
        ref_str = command.args.replace("ref_", "")
        if ref_str.isdigit() and int(ref_str) != telegram_id:
            invited_by = int(ref_str)

    is_new = db.add_user(full_name=full_name, telegram_id=telegram_id, invited_by=invited_by)
    if is_new and invited_by:
        reward = int(db.get_setting("ref_reward", "1000"))
        if reward > 0:
            try:
                await bot.send_message(
                    invited_by,
                    f"🎉 <b>Yangi do'stingiz botga qo'shildi!</b>\n"
                    f"💰 Hisobingizga <b>{reward:,} so'm</b> mukofot qo'shildi!"
                )
            except Exception:
                pass

    unsub_tg = await get_unsub_channels(telegram_id, bot)
    if unsub_tg:
        insta_list = get_instagram_channels()
        await message.answer(
            "⚠️ <b>Botdan to'liq foydalanish uchun quyidagi kanallarga a'zo bo'ling:</b>",
            reply_markup=await _build_start_sub_keyboard(unsub_tg, insta_list)
        )
        return

    await _send_welcome_message(message, full_name, telegram_id)