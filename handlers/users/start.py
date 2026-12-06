from aiogram.types import Message
from loader import dp, db, bot, ADMINS
from aiogram.filters import CommandStart, CommandObject
from keyboard_buttons.default.admin_keyboard import user_main_menu, admin_button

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

    # Mini App'dan kelgan kinoni darhol ochish
    if command.args and command.args.startswith("movie_"):
        from handlers.users.main import show_movie_or_series
        movie_code = command.args.replace("movie_", "", 1).strip()
        await show_movie_or_series(message, movie_code)
        return

    is_gfree, until = db.is_global_free_active()
    promo_banner = f"\n🎁 <b>AKSIYA:</b> {until} gacha barcha kinolar BEPUL!" if is_gfree else ""

    if telegram_id in ADMINS:
        await message.answer(
            f"👑 Assalomu alaykum, Admin <b>{full_name}</b>!\n"
            f"Siz uchun barcha kino va seriallar <b>100% BEPUL</b>.{promo_banner}",
            reply_markup=admin_button
        )
    else:
        await message.answer(
            f"🎬 Assalomu alaykum, <b>{full_name}</b>!\n\n"
            f"<b>@kino_way_bot</b> ga xush kelibsiz!{promo_banner}\n\n"
            f"🔎 Kino yoki serial ko'rish uchun <b>kodni yuboring</b> yoki pastdagi menyudan foydalaning:",
            reply_markup=user_main_menu
        )