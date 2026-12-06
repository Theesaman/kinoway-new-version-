import random
from datetime import datetime
from aiogram import F
from aiogram.types import Message, CallbackQuery, BufferedInputFile, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from loader import dp, bot, db, movie_db, ADMINS, PAYMENT_ADMIN, BOT_USERNAME, CARD_NUMBER, CARD_HOLDER
from states.movie import TopUpState, UserPromoRedeemState
from utils.card_generator import generate_payment_card
from keyboard_buttons.inline.menu import (
    movie_buy_keyboard, tariffs_keyboard, topup_amounts_keyboard,
    backup_receipt_keyboard, series_episodes_keyboard, admin_topup_verify_keyboard
)
from filters.check_sub_channel import get_unsub_channels, get_instagram_channels

# Har bir foydalanuvchi ko'rgan tasodifiy kinolar kodlari
USER_SEEN_RANDOM: dict[int, set[str]] = {}


def format_movie_caption(title, country, quality, lang, year, genre, duration, dls) -> str:
    bot_user = BOT_USERNAME.lstrip("@").strip()
    dur_line = f"⏳ <b>Davomiyligi:</b> {duration}\n" if duration else ""
    return (
        f"#🎬 <b>Nomi:</b> {title}\n"
        f" ➖➖➖➖➖➖➖\n"
        f"🌎 <b>Davlati:</b> {country}\n"
        f"💽 <b>Formati:</b> {quality}\n"
        f"🌐 <b>Tili:</b> {lang}\n"
        f"📆 <b>Chiqarilgan yili:</b> {year}\n"
        f"🎭 <b>Janri:</b> {genre}\n"
        f"{dur_line}"
        f"🗂 <b>Yuklash:</b> {dls}\n\n"
        f"🤖 <b>Bizning bot:</b> @{bot_user}"
    )


async def _build_sub_markup(unsub_tg: list, insta_list: list):
    kb = InlineKeyboardBuilder()

    # 1. Faqat obuna bo'lmagan Telegram kanallar
    for index, (_, ch_id, title, invite_link) in enumerate(unsub_tg):
        link = (invite_link or "").strip()
        if not link:
            if ch_id.startswith("@"):
                link = f"https://t.me/{ch_id.lstrip('@')}"
            else:
                try:
                    target = int(ch_id) if ch_id.lstrip("-").isdigit() else ch_id
                    invite = await bot.create_chat_invite_link(target)
                    link = invite.invite_link
                except Exception:
                    link = "https://t.me/telegram"
        kb.row(InlineKeyboardButton(text=f"📢 {title or f'{index + 1}-kanal'}", url=link))

    # 2. Faqat kamida 1 ta Telegram kanalga obuna bo'lmagan bo'lsa pastga Instagram qo'shiladi
    if unsub_tg and insta_list:
        for index, (_, ch_id, title, invite_link) in enumerate(insta_list):
            link = (invite_link or "").strip()
            if not link:
                username = ch_id.lstrip("@").replace("insta:", "").replace("insta_", "").strip()
                link = f"https://instagram.com/{username}" if username else "https://instagram.com"
            kb.row(InlineKeyboardButton(text=f"📸 {title or f'Instagram {index + 1}'}", url=link))

    kb.row(InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_subs"))
    return kb.as_markup()


async def _ensure_subscribed_msg(message: Message) -> bool:
    if not message.from_user:
        return True
    unsub_tg = await get_unsub_channels(message.from_user.id, bot)
    if not unsub_tg:
        return True
    insta_list = get_instagram_channels()
    await message.answer(
        "⚠️ <b>Botdan to'liq foydalanish uchun quyidagi kanallarga a'zo bo'ling:</b>",
        reply_markup=await _build_sub_markup(unsub_tg, insta_list)
    )
    return False


async def _ensure_subscribed_call(call: CallbackQuery) -> bool:
    if not call.from_user or not call.message:
        return True
    unsub_tg = await get_unsub_channels(call.from_user.id, bot)
    if not unsub_tg:
        return True
    insta_list = get_instagram_channels()
    await call.answer("⚠️ Avval majburiy kanallarga a'zo bo'ling!", show_alert=True)
    await call.message.answer(
        "⚠️ <b>Botdan to'liq foydalanish uchun quyidagi kanallarga a'zo bo'ling:</b>",
        reply_markup=await _build_sub_markup(unsub_tg, insta_list)
    )
    return False


# ================= 1. AVTO-TO'LOV (KREATIV OQ FONDAGI KARTA RASMI BILAN) =================
async def send_creative_card(target_msg, user_id: int, base_amount: int):
    unique_amt = db.create_pending_payment(user_id, base_amount)
    bot_user = BOT_USERNAME.lstrip("@").strip()
    img_bytes = generate_payment_card(unique_amt, CARD_NUMBER, CARD_HOLDER, bot_user)
    photo = BufferedInputFile(img_bytes, filename="payment_card.png")

    caption = (
        f"💳 <b>HISOBNI TO'LDIRISH (AVTO-TO'LOV)</b>\n\n"
        f"🔹 <b>Karta (Uzcard):</b> <code>{CARD_NUMBER}</code>\n"
        f"👤 <b>Karta egasi:</b> {CARD_HOLDER}\n"
        f"💵 <b>Aniq o'tkazish summasi:</b> <code>{unique_amt}</code> so'm\n\n"
        f"⚠️ <b>DIQQAT:</b> Aynan <b>{unique_amt:,} so'm</b> (1 so'm ham kam yoki ko'p emas!) o'tkazing.\n"
        f"⏳ Pul tushishi bilan <b>1–2 daqiqa ichida hisobingiz avtomatik to'ldiriladi!</b>\n\n"
        f"🤖 @{bot_user}"
    )
    await target_msg.answer_photo(
        photo=photo,
        caption=caption,
        reply_markup=backup_receipt_keyboard(unique_amt)
    )


@dp.callback_query(F.data == "topup_start")
async def topup_start_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    await call.message.answer(
        "💰 <b>Hisobni to'ldirish uchun summani tanlang:</b>",
        reply_markup=topup_amounts_keyboard()
    )
    await call.answer()


@dp.callback_query(F.data.startswith("topup_amt:"))
async def topup_amt_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    amt = int(call.data.split(":")[1])
    await call.message.delete()
    await send_creative_card(call.message, call.from_user.id, amt)
    await call.answer()


@dp.callback_query(F.data == "topup_custom")
async def topup_custom_cb(call: CallbackQuery, state: FSMContext):
    if not await _ensure_subscribed_call(call):
        return
    await call.message.answer("✏️ <b>Summani so'mda kiriting</b> (minimal 5000):")
    await state.set_state(TopUpState.custom_amount)
    await call.answer()


@dp.message(TopUpState.custom_amount)
async def topup_custom_input(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit() or int(message.text) < 5000:
        await message.answer("⚠️ Minimal 5000 so'mdan katta raqam kiriting:")
        return
    amt = int(message.text)
    await state.clear()
    await send_creative_card(message, message.from_user.id, amt)


# Zaxira (Qo'lda chek yuborish)
@dp.callback_query(F.data.startswith("send_receipt:"))
async def backup_receipt_cb(call: CallbackQuery, state: FSMContext):
    amt = int(call.data.split(":")[1])
    await state.update_data(amount=amt)
    await state.set_state(TopUpState.waiting_for_receipt)
    await call.message.answer("📸 <b>To'lov cheki (skrinshot/rasm)ni shu yerga yuboring:</b>")
    await call.answer()


@dp.message(TopUpState.waiting_for_receipt, F.photo | F.document)
async def receive_backup_receipt(message: Message, state: FSMContext):
    data = await state.get_data()
    amt = data.get("amount", 10000)
    user = message.from_user
    caption = (
        f"🔔 <b>ZAXIRA TO'LOV CHEKI!</b>\n\n"
        f"👤 {user.full_name} (@{user.username or 'yoq'})\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"💵 Summa: <b>{amt:,} so'm</b>"
    )
    kb = admin_topup_verify_keyboard(user.id, amt)
    if message.photo:
        await bot.send_photo(PAYMENT_ADMIN, message.photo[-1].file_id, caption=caption, reply_markup=kb)
    else:
        await bot.send_document(PAYMENT_ADMIN, message.document.file_id, caption=caption, reply_markup=kb)
    await state.clear()
    await message.answer("✅ <b>Chekingiz adminga yuborildi!</b> Tez orada tasdiqlanadi.")


# ================= 2. TOP KINOLAR, TASODIFIY KINO VA SERIALLAR MENYUSI =================
@dp.message(F.text == "🔥 Top kinolar")
async def top_movies_menu(message: Message):
    if not await _ensure_subscribed_msg(message):
        return
    movies = movie_db.get_top_movies(10)
    if not movies:
        await message.answer("Hozircha kinolar mavjud emas.")
        return
    text = "🔥 <b>Eng ko'p ko'rilgan TOP-10 kinolar:</b>\n\n"
    for i, (title, code, is_paid, price, dls) in enumerate(movies, 1):
        tag = f"💰 {price:,} so'm" if is_paid else "🆓 Bepul"
        text += f"{i}. <b>{title}</b> — Kodi: <code>{code}</code> ({tag} | 📥 {dls})\n"
    text += "\n👇 <i>Ko'rish uchun kino kodini yuboring!</i>"
    await message.answer(text)


@dp.message(F.text == "🎲 Tasodifiy kino")
async def random_movie_handler(message: Message):
    if not await _ensure_subscribed_msg(message):
        return
    all_movies = movie_db.get_all_movies()
    if not all_movies:
        await message.answer("📭 Hozircha bazada kinolar yo'q.")
        return

    uid = message.from_user.id
    all_codes = [str(m[1]) for m in all_movies]
    seen = USER_SEEN_RANDOM.setdefault(uid, set())

    unseen = [c for c in all_codes if c not in seen]
    if not unseen:
        seen.clear()
        unseen = all_codes

    chosen_code = random.choice(unseen)
    seen.add(chosen_code)

    await show_movie_or_series(message, chosen_code)


@dp.message(F.text == "📺 Seriallar")
async def series_list_menu(message: Message):
    if not await _ensure_subscribed_msg(message):
        return
    series_list = movie_db.get_all_series()
    if not series_list:
        await message.answer("Hozircha seriallar qo'shilmagan.")
        return
    kb = InlineKeyboardBuilder()
    text = "📺 <b>Mavjud seriallar ro'yxati:</b>\n\n"
    for title, code, tier, is_paid, price, dls in series_list[:20]:
        badge = "🆓 Bepul" if not is_paid else f"💎 {tier.upper()}"
        text += f"🔹 <b>{title}</b> (Kodi: <code>{code}</code>) — {badge}\n"
        kb.row(InlineKeyboardButton(text=f"📺 {title} ({badge})", callback_data=f"open_s:{code}"))
    await message.answer(text, reply_markup=kb.as_markup())


@dp.callback_query(F.data.startswith("open_s:"))
async def open_series_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    code = call.data.split(":")[1]
    await show_series(call.message, call.from_user.id, code)
    await call.answer()


# ================= 3. VIP OBUNA VA PROMOKOD =================
@dp.message(F.text == "💎 VIP Obuna")
async def show_vip_tariffs(message: Message):
    if not await _ensure_subscribed_msg(message):
        return
    tariffs = db.get_tariffs()
    balance = db.get_balance(message.from_user.id)
    discount = db.get_user_discount(message.from_user.id)
    disc_info = f"\n🎁 Faol chegirma: <b>{discount}%</b>" if discount > 0 else ""
    await message.answer(
        f"💎 <b>VIP Obuna tariflari (Standart / Pro / Premium)</b>\n\n"
        f"💰 Balansingiz: <b>{balance:,} so'm</b>{disc_info}\n"
        f"🥉 <b>Standart:</b> Barcha Standart kino va seriallar\n"
        f"🥈 <b>Pro:</b> Standart + Pro kino va seriallar\n"
        f"🥇 <b>Premium:</b> BARCHA kino va yangi seriallar cheklovsiz!\n\n"
        f"👇 <b>Tarifni tanlang:</b>",
        reply_markup=tariffs_keyboard(tariffs, discount)
    )


@dp.callback_query(F.data == "open_vip_tariffs")
async def open_vip_tariffs_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    tariffs = db.get_tariffs()
    discount = db.get_user_discount(call.from_user.id)
    await call.message.answer("👇 <b>VIP tarifni tanlang:</b>", reply_markup=tariffs_keyboard(tariffs, discount))
    await call.answer()


@dp.callback_query(F.data.startswith("buy_tariff:"))
async def buy_tariff_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    _, t_id, final_price_str = call.data.split(":")
    final_price = int(final_price_str)
    user_id = call.from_user.id

    if not db.deduct_balance(user_id, final_price):
        await call.answer(f"❌ Balans yetarli emas! Balansingiz: {db.get_balance(user_id):,} so'm.", show_alert=True)
        return

    db.set_user_discount(user_id, 0)
    tariff = db.get_tariff_by_id(int(t_id))
    _, t_name, tier, days, _ = tariff
    exp_str = db.set_vip(user_id, days, tier=tier)
    await call.message.edit_text(
        f"🎉 <b>Tabriklaymiz! {t_name} faollashtirildi!</b>\n"
        f"⏳ Amal qilish muddati: <b>{exp_str}</b> gacha\n"
        f"💰 Qolgan balans: <b>{db.get_balance(user_id):,} so'm</b>"
    )
    await call.answer("Faollashtirildi!")


@dp.message(F.text == "🎟 Promokod")
async def enter_promo_msg(message: Message, state: FSMContext):
    if not await _ensure_subscribed_msg(message):
        return
    await message.answer("🎟 <b>Promokodingizni yuboring:</b>")
    await state.set_state(UserPromoRedeemState.waiting_for_code)


@dp.message(UserPromoRedeemState.waiting_for_code)
async def process_promo_code(message: Message, state: FSMContext):
    ok, msg = db.redeem_promocode(message.from_user.id, message.text or "")
    await state.clear()
    await message.answer(msg)


# ================= 4. KINO VA SERIALNI KO'RISH / SOTIB OLISH =================
def _is_temp_free(free_until: str) -> bool:
    if not free_until:
        return False
    try:
        return datetime.strptime(free_until, "%Y-%m-%d %H:%M:%S") > datetime.now()
    except Exception:
        return False


async def show_series(message: Message, user_id: int, code: str):
    series = movie_db.get_series_by_code(code)
    if not series:
        return
    title, lang, code, tier, is_paid, price, allow_single, free_until, dls = series
    episodes = movie_db.get_episodes(code)

    is_admin = user_id in ADMINS
    is_gfree, _ = db.is_global_free_active()
    has_tier = db.user_has_tier_access(user_id, tier)
    has_bought = db.has_purchased_movie(user_id, f"S:{code}")

    if is_admin or (not is_paid) or is_gfree or _is_temp_free(free_until) or has_tier or has_bought:
        if not episodes:
            await message.answer(f"📺 <b>{title}</b> serialiga hali qismlar yuklanmagan.")
            return
        await message.answer(
            f"📺 <b>Serial:</b> {title}\n"
            f"🌐 <b>Tili:</b> {lang}\n"
            f"🔢 <b>Kodi:</b> <code>{code}</code>\n"
            f"🎞 <b>Qismlar soni:</b> {len(episodes)} ta\n\n"
            f"👇 <b>Kerakli qismni tanlang:</b>",
            reply_markup=series_episodes_keyboard(code, episodes, page=0)
        )
    else:
        discount = db.get_user_discount(user_id)
        final_price = int(price * (100 - discount) / 100) if (allow_single and discount > 0) else (price if allow_single else 0)
        buy_note = f"💵 Umrbod sotib olish: <b>{final_price:,} so'm</b>\n" if allow_single else "🔒 <i>Bu serial faqat obunachilar uchun!</i>\n"
        await message.answer(
            f"📺 <b>Serial:</b> {title}\n"
            f"🎞 Qismlar: <b>{len(episodes)} ta</b> | 💎 Tarif: <b>{tier.upper()}</b>\n\n"
            f"{buy_note}"
            f"💰 Balansingiz: <b>{db.get_balance(user_id):,} so'm</b>",
            reply_markup=movie_buy_keyboard(code, final_price, is_series=True)
        )


@dp.callback_query(F.data.startswith("ep_page:"))
async def ep_page_cb(call: CallbackQuery):
    _, code, page_str = call.data.split(":")
    episodes = movie_db.get_episodes(code)
    await call.message.edit_reply_markup(reply_markup=series_episodes_keyboard(code, episodes, page=int(page_str)))
    await call.answer()


@dp.callback_query(F.data.startswith("ep:"))
async def send_episode_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    _, code, ep_num_str = call.data.split(":")
    user_id = call.from_user.id
    series = movie_db.get_series_by_code(code)
    if not series:
        await call.answer("Serial topilmadi!", show_alert=True)
        return
    title, lang, code, tier, is_paid, price, allow_single, free_until, dls = series

    is_admin = user_id in ADMINS
    is_gfree, _ = db.is_global_free_active()
    has_tier = db.user_has_tier_access(user_id, tier)
    has_bought = db.has_purchased_movie(user_id, f"S:{code}")

    if not (is_admin or (not is_paid) or is_gfree or _is_temp_free(free_until) or has_tier or has_bought):
        await call.answer("🔒 Obuna muddatingiz tugagan! Davom etish uchun obunani yangilang.", show_alert=True)
        return

    ep = movie_db.get_episode(code, int(ep_num_str))
    if not ep:
        await call.answer("Qism topilmadi!", show_alert=True)
        return
    movie_db.increment_series_downloads(code)
    bot_user = BOT_USERNAME.lstrip("@").strip()
    await call.message.answer_video(
        video=ep[1],
        caption=f"📺 <b>{title}</b> — <b>{ep[0]}-qism</b>\n🤖 <b>Bizning bot:</b> @{bot_user}",
        protect_content=(not is_admin)
    )
    await call.answer()


@dp.callback_query(F.data.startswith("buy_series:"))
async def buy_series_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    _, code, price_str = call.data.split(":")
    price = int(price_str)
    user_id = call.from_user.id
    if not db.deduct_balance(user_id, price):
        await call.answer(f"❌ Mablag' yetarli emas! Balansingiz: {db.get_balance(user_id):,} so'm.", show_alert=True)
        return
    db.set_user_discount(user_id, 0)
    db.add_purchased_movie(user_id, f"S:{code}")
    await call.message.delete()
    await show_series(call.message, user_id, code)
    await call.answer("Serial sotib olindi!")


@dp.callback_query(F.data.startswith("buy_movie:"))
async def buy_movie_cb(call: CallbackQuery):
    if not await _ensure_subscribed_call(call):
        return
    _, code, price_str = call.data.split(":")
    price = int(price_str)
    user_id = call.from_user.id
    if not db.deduct_balance(user_id, price):
        await call.answer(f"❌ Mablag' yetarli emas! Balansingiz: {db.get_balance(user_id):,} so'm.", show_alert=True)
        return
    db.set_user_discount(user_id, 0)
    db.add_purchased_movie(user_id, code)
    movie_db.increment_downloads(code)
    movie = movie_db.get_movie_by_code(code)
    await call.message.delete()
    if movie:
        title, video_id, lang, code, _, _, dls, _, _, country, quality, year, genre, duration = movie
        caption = "✅ <b>Xarid muvaffaqiyatli!</b>\n\n" + format_movie_caption(
            title, country, quality, lang, year, genre, duration, dls
        )
        await call.message.answer_video(
            video=video_id,
            caption=caption,
            protect_content=True
        )
    await call.answer("Kino sotib olindi!")


async def show_movie_or_series(message: Message, code: str):
    user_id = message.from_user.id
    if movie_db.get_series_by_code(code):
        await show_series(message, user_id, code)
        return

    movie = movie_db.get_movie_by_code(code)
    if not movie:
        await message.answer("🔍 <b>Bunday kodli kino yoki serial topilmadi.</b>")
        return

    title, video_id, lang, code, is_paid, price, dls, tier, free_until, country, quality, year, genre, duration = movie
    is_admin = user_id in ADMINS
    is_gfree, _ = db.is_global_free_active()
    has_tier = db.user_has_tier_access(user_id, tier)
    has_bought = db.has_purchased_movie(user_id, code)

    if is_admin or (not is_paid) or is_gfree or _is_temp_free(free_until) or has_tier or has_bought:
        movie_db.increment_downloads(code)
        caption = format_movie_caption(title, country, quality, lang, year, genre, duration, dls + 1)
        await message.answer_video(
            video=video_id,
            caption=caption,
            protect_content=(not is_admin)
        )
    else:
        discount = db.get_user_discount(user_id)
        final_price = int(price * (100 - discount) / 100) if discount > 0 else price
        await message.answer(
            f"#🎬 <b>Nomi:</b> {title}\n"
            f" ➖➖➖➖➖➖➖\n"
            f"🌎 <b>Davlati:</b> {country}\n"
            f"💽 <b>Formati:</b> {quality}\n"
            f"🌐 <b>Tili:</b> {lang}\n"
            f"📆 <b>Chiqarilgan yili:</b> {year}\n"
            f"🎭 <b>Janri:</b> {genre}\n"
            f"🔢 <b>Kodi:</b> <code>{code}</code> | 🗂 <b>Yuklash:</b> {dls}\n\n"
            f"🔒 <b>Pullik kino</b> (Tarif: <b>{tier.upper()}</b>)\n"
            f"💵 Narxi (umrbod): <b>{final_price:,} so'm</b>\n"
            f"💰 Balansingiz: <b>{db.get_balance(user_id):,} so'm</b>",
            reply_markup=movie_buy_keyboard(code, final_price, is_series=False)
        )


@dp.message(F.text)
async def search_handler(message: Message):
    if not await _ensure_subscribed_msg(message):
        return
    await show_movie_or_series(message, (message.text or "").strip())