from filters.check_sub_channel import IsCheckSubChannels
from loader import bot, dp, db
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram import F

@dp.message(IsCheckSubChannels())
async def kanalga_obuna(message: Message):
    channels = db.get_channels()
    inline_channel = InlineKeyboardBuilder()
    for index, (row_id, ch_id, title, invite_link) in enumerate(channels):
        link = invite_link
        if not link:
            try:
                target = int(ch_id) if ch_id.lstrip('-').isdigit() else ch_id
                chat_link = await bot.create_chat_invite_link(target)
                link = chat_link.invite_link
            except Exception:
                link = "https://t.me/telegram"
        inline_channel.row(InlineKeyboardButton(text=f"📢 {title or f'{index+1}-kanal'}", url=link))
    inline_channel.row(InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_subs"))
    await message.answer(
        "⚠️ <b>Botdan to'liq foydalanish uchun quyidagi sahifa va kanallarga a'zo bo'ling:</b>",
        reply_markup=inline_channel.as_markup()
    )

@dp.callback_query(F.data == "check_subs")
async def check_subs_callback(call: CallbackQuery):
    channels = db.get_channels()
    not_subbed = []
    for row_id, ch_id, title, invite_link in channels:
        if not (ch_id.startswith("-100") or ch_id.startswith("@")):
            continue
        try:
            target = int(ch_id) if ch_id.lstrip('-').isdigit() else ch_id
            res = await bot.get_chat_member(target, call.from_user.id)
            if res.status not in ["member", "administrator", "creator"]:
                not_subbed.append(ch_id)
        except Exception:
            continue
    if not_subbed:
        await call.answer("❌ Siz hali barcha kanallarga a'zo bo'lmadingiz!", show_alert=True)
    else:
        await call.message.delete()
        await call.message.answer("✅ <b>Obuna tasdiqlandi!</b> Endi kino yoki serial kodini yuborishingiz mumkin.")
