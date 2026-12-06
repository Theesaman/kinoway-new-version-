from urllib.parse import quote
from aiogram import F
from aiogram.types import Message, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from loader import dp, db, ADMINS, BOT_USERNAME
from keyboard_buttons.inline.menu import account_keyboard


@dp.message(F.text == "💰 Hisobim")
async def user_cabinet(message: Message):
    user_id = message.from_user.id
    balance = db.get_balance(user_id)
    bought_count = db.count_user_movies(user_id)
    refs = db.get_user_ref_count(user_id)

    if user_id in ADMINS:
        status = "👑 <b>Admin (Barcha kontent umrbod bepul)</b>"
    else:
        is_vip, exp_date, tier = db.get_user_vip(user_id)
        if is_vip:
            status = f"💎 <b>{tier.upper()} Obuna</b> (Muddati: {exp_date} gacha)"
        else:
            status = "👤 Oddiy foydalanuvchi"

    discount = db.get_user_discount(user_id)
    disc_text = f"🎁 Faol chegirma: <b>{discount}%</b>\n" if discount > 0 else ""

    await message.answer(
        f"💰 <b>Sizning shaxsiy hisobingiz:</b>\n\n"
        f"🆔 ID: <code>{user_id}</code>\n"
        f"💵 Balans: <b>{balance:,} so'm</b>\n"
        f"🎬 Sotib olinganlar: <b>{bought_count} ta</b>\n"
        f"🤝 Taklif qilingan do'stlar: <b>{refs} ta</b>\n"
        f"📊 Status: {status}\n"
        f"{disc_text}\n"
        f"👇 <i>Hisobingizni to'ldirish uchun tugmani bosing:</i>",
        reply_markup=account_keyboard()
    )


@dp.message(F.text == "🤝 Do'stlarni taklif qilish")
async def referral_menu(message: Message):
    user_id = message.from_user.id
    reward = int(db.get_setting("ref_reward", "1000"))
    refs = db.get_user_ref_count(user_id)

    bot_user = BOT_USERNAME.lstrip("@").strip()
    ref_link = f"https://t.me/{bot_user}?start=ref_{user_id}"

    share_text = quote("🎬 Eng zo'r tarjima kinolar va seriallar shu botda! Kirib tomosha qiling:")
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(
            text="📤 Do'stlarga ulashish",
            url=f"https://t.me/share/url?url={quote(ref_link)}&text={share_text}"
        )
    )

    await message.answer(
        f"🤝 <b>Do'stlarni taklif qiling va pul ishlang!</b>\n\n"
        f"🎁 Har bir taklif qilgan do'stingiz uchun hisobingizga <b>{reward:,} so'm</b> qo'shiladi!\n"
        f"👥 Siz taklif qilganlar soni: <b>{refs} ta</b>\n\n"
        f"🔗 <b>Sizning shaxsiy havolangiz (ustiga bosib nusxalang):</b>\n"
        f"<code>{ref_link}</code>",
        reply_markup=kb.as_markup()
    )