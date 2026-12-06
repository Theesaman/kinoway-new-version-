import os
import re
import asyncio
from datetime import datetime, timedelta
from loader import bot, db, movie_db, dp, ADMINS
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, KeyboardButton, ReplyKeyboardRemove
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.filters import Command
from filters.admin import IsBotAdminFilter
from states.reklama import Adverts
from states.movie import (
    AddMovieState, EditMovieState, AddSeriesState, AddEpisodeState,
    DeleteMovieState, TariffState, PromoState, ChannelAddState,
    AdminManualBalanceState, GlobalFreeState, RefRewardState
)
from aiogram.fsm.context import FSMContext
from keyboard_buttons.default.admin_keyboard import admin_button, user_main_menu
from aiogram import F


def _quick_kb(items: list[str], row_width: int = 3):
    kb = ReplyKeyboardBuilder()
    for item in items:
        kb.add(KeyboardButton(text=item))
    kb.adjust(row_width)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)


@dp.message(Command("admin"), IsBotAdminFilter(ADMINS))
async def is_admin(message: Message):
    await message.answer("👑 <b>Admin panelga xush kelibsiz!</b>", reply_markup=admin_button)

@dp.message(F.text == "🏠 Oddiy menyu", IsBotAdminFilter(ADMINS))
async def back_to_user_menu(message: Message):
    await message.answer("Oddiy menyuga o'tildi (/admin orqali qaytishingiz mumkin):", reply_markup=user_main_menu)


# ================= 1. GLOBAL BEPUL REJIM (AKSIYA) =================
@dp.message(F.text == "🎁 Bepul rejim (Aksiya)", IsBotAdminFilter(ADMINS))
async def global_free_menu(message: Message):
    is_free, until = db.is_global_free_active()
    kb = InlineKeyboardBuilder()
    if is_free:
        text = f"🎁 <b>Global Bepul rejim HOZIR FAOL!</b>\n⏳ Tugash vaqti: <b>{until}</b>\n\nMuddat tugagach barcha kinolar avtomatik o'z narxiga qaytadi."
        kb.row(InlineKeyboardButton(text="🔴 Hoziroq to'xtatish (Pullikka qaytarish)", callback_data="gfree:stop"))
    else:
        text = "🎁 <b>Global Bepul rejim hozir o'chiq.</b>\nOdam yig'ish uchun barcha kinolarni ma'lum muddatga (masalan, 30 kunga) bepul qilib qo'yishingiz mumkin."
    kb.row(InlineKeyboardButton(text="🟢 Bepul rejimni yoqish (Muddat belgilash)", callback_data="gfree:start"))
    await message.answer(text, reply_markup=kb.as_markup())

@dp.callback_query(F.data == "gfree:stop", IsBotAdminFilter(ADMINS))
async def global_free_stop(call: CallbackQuery):
    db.set_setting("global_free_until", "")
    await call.message.edit_text("🔴 <b>Global Bepul rejim to'xtatildi!</b> Barcha kinolar yana o'z narxiga qaytdi.")
    await call.answer()

@dp.callback_query(F.data == "gfree:start", IsBotAdminFilter(ADMINS))
async def global_free_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 <b>Bepul rejim necha kun davom etsin?</b> (Raqam kiriting, masalan: 30):")
    await state.set_state(GlobalFreeState.days)
    await call.answer()

@dp.message(GlobalFreeState.days, IsBotAdminFilter(ADMINS))
async def global_free_set(message: Message, state: FSMContext):
    if not message.text.isdigit() or int(message.text) <= 0:
        await message.answer("⚠️ Faqat musbat raqam kiriting (masalan: 30):")
        return
    days = int(message.text)
    exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    db.set_setting("global_free_until", exp)
    db.set_setting("global_rem_7d", "")
    db.set_setting("global_rem_1d", "")
    await state.clear()
    await message.answer(
        f"✅ <b>Global Bepul rejim {days} kunga yoqildi!</b>\n"
        f"⏳ Tugash vaqti: <b>{exp}</b>\n"
        f"<i>Tugashidan 7 kun va 1 kun oldin barcha foydalanuvchilarga avtomatik eslatma boradi!</i>",
        reply_markup=admin_button
    )


# ================= 2. REFERAL NARXINI BELGILASH =================
@dp.message(F.text == "🤝 Referal narxi", IsBotAdminFilter(ADMINS))
async def ref_reward_menu(message: Message, state: FSMContext):
    curr = int(db.get_setting("ref_reward", "1000"))
    await message.answer(
        f"🤝 Hozirgi 1 ta do'st taklifi uchun mukofot: <b>{curr:,} so'm</b>\n\n"
        f"✏️ Yangi summani raqamda kiriting (o'chirish uchun 0 yozing):"
    )
    await state.set_state(RefRewardState.amount)

@dp.message(RefRewardState.amount, IsBotAdminFilter(ADMINS))
async def ref_reward_save(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Faqat raqam kiriting:")
        return
    db.set_setting("ref_reward", message.text)
    await state.clear()
    await message.answer(f"✅ Referal mukofoti <b>{int(message.text):,} so'm</b> qilib belgilandi!", reply_markup=admin_button)


# ================= 3. KINO QO'SHISH, TAHRIRLASH VA O'CHIRISH =================
@dp.message(F.text == "🎬 Kino qo'shish", IsBotAdminFilter(ADMINS))
async def add_movie_start(message: Message, state: FSMContext):
    await message.answer("🎬 <b>Kino nomini kiriting:</b>", reply_markup=ReplyKeyboardRemove())
    await state.set_state(AddMovieState.title)

@dp.message(AddMovieState.title, IsBotAdminFilter(ADMINS))
async def add_movie_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    kb = _quick_kb(
        ["#AQSH", "#Rossiya", "#Hindiston", "#Koreya", "#Turkiya", "#Xitoy", "#O'zbekiston", "#Yevropa"],
        3
    )
    await message.answer("🌎 <b>Davlatini tanlang</b> (yoki qo'lda yozing):", reply_markup=kb)
    await state.set_state(AddMovieState.country)

@dp.message(AddMovieState.country, IsBotAdminFilter(ADMINS))
async def add_movie_country(message: Message, state: FSMContext):
    await state.update_data(country=message.text.strip())
    kb = _quick_kb(["Full HD (1080p)", "Full HD (720p)", "4K Ultra HD", "HD (480p)"], 2)
    await message.answer("💽 <b>Formatini tanlang</b> (yoki qo'lda yozing):", reply_markup=kb)
    await state.set_state(AddMovieState.quality)

@dp.message(AddMovieState.quality, IsBotAdminFilter(ADMINS))
async def add_movie_quality(message: Message, state: FSMContext):
    await state.update_data(quality=message.text.strip())
    kb = _quick_kb(["O'zbek tilida", "Rus tilida", "Ingliz tilida", "O'zbek (Subtitr)"], 2)
    await message.answer("🇺🇿 <b>Kino tilini tanlang</b> (yoki qo'lda yozing):", reply_markup=kb)
    await state.set_state(AddMovieState.language)

@dp.message(AddMovieState.language, IsBotAdminFilter(ADMINS))
async def add_movie_lang(message: Message, state: FSMContext):
    await state.update_data(language=message.text.strip())
    kb = _quick_kb(["2026 yil", "2025 yil", "2024 yil", "2023 yil", "2022 yil", "2021 yil", "2020 yil", "2019 yil"], 4)
    await message.answer("📆 <b>Chiqarilgan yilini tanlang</b> (yoki qo'lda yozing):", reply_markup=kb)
    await state.set_state(AddMovieState.year)

@dp.message(AddMovieState.year, IsBotAdminFilter(ADMINS))
async def add_movie_year(message: Message, state: FSMContext):
    await state.update_data(year=message.text.strip())
    kb = _quick_kb(
        ["#jangari", "#fantastika", "#komediya", "#drama", "#qo'rqinchli", "#sarguzasht", "#triller", "#multfilm"],
        2
    )
    await message.answer("🎭 <b>Janrini tanlang</b> (yoki qo'lda yozing):", reply_markup=kb)
    await state.set_state(AddMovieState.genre)

@dp.message(AddMovieState.genre, IsBotAdminFilter(ADMINS))
async def add_movie_genre(message: Message, state: FSMContext):
    await state.update_data(genre=message.text.strip())
    next_code = movie_db.get_next_movie_code()
    kb = _quick_kb([next_code], 1)
    await message.answer(
        f"🔢 <b>Kino uchun maxsus kod kiriting</b> (tavsiya etilgan kod: <code>{next_code}</code>):",
        reply_markup=kb
    )
    await state.set_state(AddMovieState.code)

@dp.message(AddMovieState.code, IsBotAdminFilter(ADMINS))
async def add_movie_code(message: Message, state: FSMContext):
    code = message.text.strip()
    if movie_db.get_movie_by_code(code) or movie_db.get_series_by_code(code):
        await message.answer("⚠️ <b>Bu kod band!</b> Boshqa kod kiriting:")
        return
    await state.update_data(code=code)
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="🥉 Standart", callback_data="mtier:standart"),
        InlineKeyboardButton(text="🥈 Pro", callback_data="mtier:pro"),
        InlineKeyboardButton(text="🥇 Premium", callback_data="mtier:premium")
    )
    await message.answer("💎 <b>Bu kino qaysi obuna tarifiga tegishli bo'lsin?</b>", reply_markup=kb.as_markup())
    await state.set_state(AddMovieState.tier)

@dp.callback_query(AddMovieState.tier, F.data.startswith("mtier:"))
async def add_movie_tier(call: CallbackQuery, state: FSMContext):
    tier = call.data.split(":")[1]
    await state.update_data(tier=tier)
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="💰 Pullik (10 000 so'm)", callback_data="mtype:paid:10000"),
        InlineKeyboardButton(text="🆓 Umrbod Bepul", callback_data="mtype:free:0")
    )
    kb.row(InlineKeyboardButton(text="✏️ Boshqa narx belgilash", callback_data="mtype:custom:0"))
    await call.message.edit_text("💵 <b>Bittalik narxini belgilang:</b>", reply_markup=kb.as_markup())
    await state.set_state(AddMovieState.is_paid)

@dp.callback_query(AddMovieState.is_paid, F.data.startswith("mtype:"))
async def add_movie_type(call: CallbackQuery, state: FSMContext):
    _, mtype, price = call.data.split(":")
    if mtype == "free":
        await state.update_data(is_paid=0, price=0)
        await call.message.edit_text("📹 Endi <b>kino videosini</b> yuboring:")
        await state.set_state(AddMovieState.video)
    elif mtype == "paid":
        await state.update_data(is_paid=1, price=int(price))
        await call.message.edit_text(f"📹 Narx: <b>{int(price):,} so'm</b>. Endi <b>kino videosini</b> yuboring:")
        await state.set_state(AddMovieState.video)
    else:
        await call.message.edit_text("💵 <b>Kino narxini so'mda kiriting</b> (masalan: 15000):")
        await state.set_state(AddMovieState.price)

@dp.message(AddMovieState.price, IsBotAdminFilter(ADMINS))
async def add_movie_custom_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Faqat raqam kiriting:")
        return
    await state.update_data(is_paid=1, price=int(message.text))
    await message.answer("📹 Endi <b>kino videosini</b> yuboring:")
    await state.set_state(AddMovieState.video)

@dp.message(AddMovieState.video, F.video, IsBotAdminFilter(ADMINS))
async def add_movie_video(message: Message, state: FSMContext):
    data = await state.get_data()
    sec = message.video.duration or 0
    hours, rem = divmod(sec, 3600)
    mins = rem // 60
    duration_str = f"{hours}s | {mins} minut" if hours > 0 else f"{mins} minut"

    movie_db.add_movie(
        title=data["title"],
        video_id=message.video.file_id,
        code=data["code"],
        language=data["language"],
        is_paid=data["is_paid"],
        price=data["price"],
        tier=data["tier"],
        country=data["country"],
        quality=data["quality"],
        year=data["year"],
        genre=data["genre"],
        duration=duration_str
    )
    holat = f"💰 Pullik ({data['price']:,} so'm)" if data["is_paid"] else "🆓 Bepul"
    await message.answer(
        f"✅ <b>Kino saqlandi!</b>\n"
        f"🎬 {data['title']} | 🔢 <code>{data['code']}</code>\n"
        f"⏳ {duration_str} | 💎 Tarif: <b>{data['tier'].upper()}</b> | {holat}",
        reply_markup=admin_button
    )
    await state.clear()


# --- BITTA KINONI NARXINI O'ZGARTIRISH / UMRBOD YOKI MUDDATLI BEPUL QILISH ---
@dp.message(F.text == "✏️ Kino narxi/Bepul", IsBotAdminFilter(ADMINS))
async def edit_movie_start(message: Message, state: FSMContext):
    await message.answer("✏️ O'zgartirmoqchi bo'lgan <b>kino kodini</b> yuboring:")
    await state.set_state(EditMovieState.code)

@dp.message(EditMovieState.code, IsBotAdminFilter(ADMINS))
async def edit_movie_code(message: Message, state: FSMContext):
    code = message.text.strip()
    movie = movie_db.get_movie_by_code(code)
    if not movie:
        await message.answer("❌ Bunday kodli kino topilmadi!", reply_markup=admin_button)
        await state.clear()
        return
    await state.update_data(code=code, title=movie[0])
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🆓 Umrbod bepul qilish", callback_data="emov:free_forever"))
    kb.row(InlineKeyboardButton(text="⏳ Muddatli bepul qilish (X kun)", callback_data="emov:free_temp"))
    kb.row(InlineKeyboardButton(text="💰 Narxini o'zgartirish (Pullik)", callback_data="emov:set_price"))
    await message.answer(
        f"🎬 Kino: <b>{movie[0]}</b> (Kodi: <code>{code}</code>)\n"
        f"💵 Hozirgi narxi: <b>{movie[5]:,} so'm</b>\n\n👇 Nima qilmoqchisiz?",
        reply_markup=kb.as_markup()
    )
    await state.set_state(EditMovieState.action)

@dp.callback_query(EditMovieState.action, F.data.startswith("emov:"))
async def edit_movie_action(call: CallbackQuery, state: FSMContext):
    act = call.data.split(":")[1]
    data = await state.get_data()
    if act == "free_forever":
        movie_db.update_movie_price(data["code"], 0, is_paid=0)
        await call.message.edit_text(f"✅ <b>{data['title']}</b> umrbod BEPUL qilindi!")
        await state.clear()
    elif act == "free_temp":
        await call.message.edit_text("📅 <b>Necha kunga bepul bo'lsin?</b> (Raqam kiriting):")
        await state.set_state(EditMovieState.free_days)
    else:
        await call.message.edit_text("💵 <b>Yangi narxni so'mda kiriting</b> (masalan: 10000):")
        await state.set_state(EditMovieState.new_price)
    await call.answer()

@dp.message(EditMovieState.free_days, IsBotAdminFilter(ADMINS))
async def edit_movie_temp_free(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Faqat raqam kiriting:")
        return
    data = await state.get_data()
    exp = movie_db.set_movie_temp_free(data["code"], int(message.text))
    await state.clear()
    await message.answer(f"✅ <b>{data['title']}</b> kinoni <b>{exp}</b> gacha bepul qildingiz!", reply_markup=admin_button)

@dp.message(EditMovieState.new_price, IsBotAdminFilter(ADMINS))
async def edit_movie_new_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Faqat raqam kiriting:")
        return
    data = await state.get_data()
    price = int(message.text)
    movie_db.update_movie_price(data["code"], price, is_paid=1 if price > 0 else 0)
    await state.clear()
    await message.answer(f"✅ <b>{data['title']}</b> narxi <b>{price:,} so'm</b> qilib o'zgartirildi!", reply_markup=admin_button)

@dp.message(F.text == "🗑 Kino o'chirish", IsBotAdminFilter(ADMINS))
async def delete_movie_start(message: Message, state: FSMContext):
    await message.answer("🗑 O'chirmoqchi bo'lgan <b>kino yoki serial kodini</b> yuboring:")
    await state.set_state(DeleteMovieState.code)

@dp.message(DeleteMovieState.code, IsBotAdminFilter(ADMINS))
async def delete_movie_confirm(message: Message, state: FSMContext):
    code = message.text.strip()
    if movie_db.get_movie_by_code(code):
        movie_db.delete_movie_by_code(code)
        await message.answer(f"✅ Kino (<code>{code}</code>) o'chirildi!", reply_markup=admin_button)
    elif movie_db.get_series_by_code(code):
        movie_db.delete_series(code)
        await message.answer(f"✅ Serial va uning barcha qismlari (<code>{code}</code>) o'chirildi!", reply_markup=admin_button)
    else:
        await message.answer("❌ Bunday kod topilmadi!", reply_markup=admin_button)
    await state.clear()


# ================= 4. SERIALLAR YARATISH VA QISM QO'SHISH =================
@dp.message(F.text == "📺 Serial yaratish", IsBotAdminFilter(ADMINS))
async def add_series_start(message: Message, state: FSMContext):
    await message.answer("📺 <b>Yangi serial nomini kiriting:</b>")
    await state.set_state(AddSeriesState.title)

@dp.message(AddSeriesState.title, IsBotAdminFilter(ADMINS))
async def add_series_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("🌐 <b>Serial tilini kiriting:</b>")
    await state.set_state(AddSeriesState.language)

@dp.message(AddSeriesState.language, IsBotAdminFilter(ADMINS))
async def add_series_lang(message: Message, state: FSMContext):
    await state.update_data(language=message.text)
    await message.answer("🔢 <b>Serial uchun maxsus kod kiriting</b> (masalan: S1 yoki 500):")
    await state.set_state(AddSeriesState.code)

@dp.message(AddSeriesState.code, IsBotAdminFilter(ADMINS))
async def add_series_code(message: Message, state: FSMContext):
    code = message.text.strip()
    if movie_db.get_movie_by_code(code) or movie_db.get_series_by_code(code):
        await message.answer("⚠️ <b>Bu kod band!</b> Boshqa kod kiriting:")
        return
    await state.update_data(code=code)
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="🥉 Standart", callback_data="stier:standart"),
        InlineKeyboardButton(text="🥈 Pro", callback_data="stier:pro"),
        InlineKeyboardButton(text="🥇 Premium", callback_data="stier:premium")
    )
    kb.row(InlineKeyboardButton(text="🆓 Hammaga Bepul", callback_data="stier:free"))
    await message.answer("💎 <b>Bu serial qaysi tarifga joylansin?</b>", reply_markup=kb.as_markup())
    await state.set_state(AddSeriesState.tier)

@dp.callback_query(AddSeriesState.tier, F.data.startswith("stier:"))
async def add_series_tier(call: CallbackQuery, state: FSMContext):
    tier = call.data.split(":")[1]
    await state.update_data(tier=tier)
    if tier == "free":
        data = await state.get_data()
        movie_db.add_series(data["title"], data["language"], data["code"], "free", 0, 0, 0)
        await state.clear()
        await call.message.edit_text(f"✅ <b>{data['title']}</b> (Kodi: <code>{data['code']}</code>) BEPUL serial sifatida yaratildi! Endi «➕ Serialga qism qo'shish» orqali qismlarni yuklang.")
        return
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🔒 Faqat VIP obunachilar uchun", callback_data="sbuy:sub_only"))
    kb.row(InlineKeyboardButton(text="💰 Alohida sotib olish ham mumkin", callback_data="sbuy:allow"))
    await call.message.edit_text("👇 <b>Serialni alohida sotib olish mumkinmi yoki faqat obunachilar uchunmi?</b>", reply_markup=kb.as_markup())
    await state.set_state(AddSeriesState.single_buy)

@dp.callback_query(AddSeriesState.single_buy, F.data.startswith("sbuy:"))
async def add_series_sbuy(call: CallbackQuery, state: FSMContext):
    choice = call.data.split(":")[1]
    data = await state.get_data()
    if choice == "sub_only":
        movie_db.add_series(data["title"], data["language"], data["code"], data["tier"], 1, 0, 0)
        await state.clear()
        await call.message.edit_text(
            f"✅ Serial yaratildi: <b>{data['title']}</b> (Kodi: <code>{data['code']}</code>)\n"
            f"💎 Tarif: <b>{data['tier'].upper()}</b> (Faqat obunachilar uchun)\n"
            f"Endi «➕ Serialga qism qo'shish» tugmasi bilan qismlarni yuklang!"
        )
    else:
        await call.message.edit_text("💵 <b>Serialni umrbod sotib olish narxini so'mda kiriting</b> (masalan: 15000):")
        await state.set_state(AddSeriesState.price)
    await call.answer()

@dp.message(AddSeriesState.price, IsBotAdminFilter(ADMINS))
async def add_series_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Faqat raqam kiriting:")
        return
    data = await state.get_data()
    movie_db.add_series(data["title"], data["language"], data["code"], data["tier"], 1, int(message.text), 1)
    await state.clear()
    await message.answer(
        f"✅ Serial yaratildi: <b>{data['title']}</b> (Kodi: <code>{data['code']}</code>)\n"
        f"Endi «➕ Serialga qism qo'shish» tugmasi bilan qismlarni yuklang!",
        reply_markup=admin_button
    )

@dp.message(F.text == "➕ Serialga qism qo'shish", IsBotAdminFilter(ADMINS))
async def add_ep_start(message: Message, state: FSMContext):
    await message.answer("🔢 <b>Qism qo'shmoqchi bo'lgan serial kodini kiriting:</b>")
    await state.set_state(AddEpisodeState.series_code)

@dp.message(AddEpisodeState.series_code, IsBotAdminFilter(ADMINS))
async def add_ep_code(message: Message, state: FSMContext):
    code = message.text.strip()
    s = movie_db.get_series_by_code(code)
    if not s:
        await message.answer("❌ Bunday kodli serial topilmadi!", reply_markup=admin_button)
        await state.clear()
        return
    await state.update_data(series_code=code, series_title=s[0])
    await message.answer(
        f"📺 Serial: <b>{s[0]}</b>\n"
        f"📹 Endi <b>qism videolarini ketma-ket yuboring</b> (tugatgach «🏠 Oddiy menyu» yoki /admin ni bosing):"
    )
    await state.set_state(AddEpisodeState.video)

@dp.message(AddEpisodeState.video, F.video, IsBotAdminFilter(ADMINS))
async def add_ep_video(message: Message, state: FSMContext):
    data = await state.get_data()
    ep_num = movie_db.add_episode(data["series_code"], message.video.file_id)
    await message.answer(f"✅ <b>{data['series_title']}</b> — <b>{ep_num}-qism</b> qo'shildi! Keyingi qismni yuborishingiz mumkin.")


# ================= 5. STATISTIKA VA DAROMAD =================
@dp.message(F.text == "📊 Statistika va Daromad", IsBotAdminFilter(ADMINS))
async def stats_and_revenue(message: Message):
    users_cnt = db.count_users()[0]
    movies = movie_db.get_all_movies()
    series_list = movie_db.get_all_series()
    total_downloads = sum(m[4] for m in movies) + sum(s[5] for s in series_list)
    daily, monthly, total_rev, by_method = db.get_revenue_stats()

    methods_text = "".join(f"   ▫️ {m}: <b>{s:,} so'm</b>\n" for m, s in by_method) or "   <i>Bu oyda tushum yo'q</i>\n"
    top_movies_text = "".join(f"   {i}. <b>{t}</b> (<code>{c}</code>) — 📥 {d}\n" for i, (t, c, _, _, d) in enumerate(movies[:5], 1)) or "   <i>Kinolar yo'q</i>\n"

    await message.answer(
        f"📊 <b>STATISTIKA VA DAROMAD HISOBOTI</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{users_cnt} ta</b>\n"
        f"🎬 Kinolar: <b>{len(movies)} ta</b> | 📺 Seriallar: <b>{len(series_list)} ta</b>\n"
        f"📥 Jami yuklanishlar: <b>{total_downloads} marta</b>\n\n"
        f"💰 <b>DAROMAD:</b>\n"
        f"📅 Bugun: <b>{daily:,} so'm</b>\n"
        f"🗓 Shu oy: <b>{monthly:,} so'm</b>\n"
        f"🏦 Jami: <b>{total_rev:,} so'm</b>\n\n"
        f"💳 <b>Shu oylik tushumlar:</b>\n{methods_text}\n"
        f"🔥 <b>TOP-5 Kinolar:</b>\n{top_movies_text}"
    )


# ================= 6. TARIFLAR (STANDART / PRO / PREMIUM) =================
@dp.message(F.text == "💎 Tariflarni boshqarish", IsBotAdminFilter(ADMINS))
async def manage_tariffs(message: Message):
    tariffs = db.get_tariffs()
    text = "💎 <b>Mavjud VIP obuna tariflari:</b>\n\n"
    kb = InlineKeyboardBuilder()
    for t_id, name, tier, days, price in tariffs:
        text += f"🔹 <b>{name}</b> [{tier.upper()}] ({days} kun) — <b>{price:,} so'm</b>\n"
        kb.row(InlineKeyboardButton(text=f"❌ O'chirish: {name}", callback_data=f"del_tariff:{t_id}"))
    kb.row(InlineKeyboardButton(text="➕ Yangi tarif qo'shish", callback_data="add_new_tariff"))
    await message.answer(text, reply_markup=kb.as_markup())

@dp.callback_query(F.data.startswith("del_tariff:"), IsBotAdminFilter(ADMINS))
async def del_tariff_cb(call: CallbackQuery):
    db.delete_tariff(int(call.data.split(":")[1]))
    await call.answer("O'chirildi!", show_alert=True)
    await manage_tariffs(call.message)
    await call.message.delete()

@dp.callback_query(F.data == "add_new_tariff", IsBotAdminFilter(ADMINS))
async def add_tariff_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📝 <b>Tarif nomini kiriting</b> (masalan: 🥇 Premium 3 oy):")
    await state.set_state(TariffState.name)

@dp.message(TariffState.name, IsBotAdminFilter(ADMINS))
async def add_tariff_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="🥉 Standart", callback_data="ttier:standart"),
        InlineKeyboardButton(text="🥈 Pro", callback_data="ttier:pro"),
        InlineKeyboardButton(text="🥇 Premium", callback_data="ttier:premium")
    )
    await message.answer("💎 <b>Tarif darajasini tanlang:</b>", reply_markup=kb.as_markup())
    await state.set_state(TariffState.tier)

@dp.callback_query(TariffState.tier, F.data.startswith("ttier:"))
async def add_tariff_tier(call: CallbackQuery, state: FSMContext):
    await state.update_data(tier=call.data.split(":")[1])
    await call.message.edit_text("📅 <b>Necha kun amal qiladi?</b> (Masalan: 30, 90, 180):")
    await state.set_state(TariffState.days)

@dp.message(TariffState.days, IsBotAdminFilter(ADMINS))
async def add_tariff_days(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(days=int(message.text))
    await message.answer("💵 <b>Tarif narxini so'mda kiriting:</b>")
    await state.set_state(TariffState.price)

@dp.message(TariffState.price, IsBotAdminFilter(ADMINS))
async def add_tariff_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Raqam kiriting:")
        return
    data = await state.get_data()
    db.add_tariff(data["name"], data["tier"], data["days"], int(message.text))
    await state.clear()
    await message.answer(f"✅ Yangi tarif qo'shildi: <b>{data['name']}</b>", reply_markup=admin_button)


# ================= 7. PROMOKODLAR, KANALLAR, TO'LOV TASDIQLASH, REKLAMA =================
@dp.message(F.text == "🎟 Promokodlar", IsBotAdminFilter(ADMINS))
async def manage_promos(message: Message):
    promos = db.get_all_promocodes()
    text = "🎟 <b>Faol promokodlar:</b>\n\n"
    kb = InlineKeyboardBuilder()
    for code, ptype, val, max_u, used_u in promos:
        t_str = f"{val} kunlik VIP" if ptype == "vip" else f"{val}% chegirma"
        text += f"🔸 <code>{code}</code> — {t_str} ({used_u}/{max_u})\n"
        kb.row(InlineKeyboardButton(text=f"❌ O'chirish: {code}", callback_data=f"del_promo:{code}"))
    kb.row(InlineKeyboardButton(text="➕ Yangi promokod", callback_data="add_new_promo"))
    await message.answer(text, reply_markup=kb.as_markup())

@dp.callback_query(F.data.startswith("del_promo:"), IsBotAdminFilter(ADMINS))
async def del_promo_cb(call: CallbackQuery):
    db.delete_promocode(call.data.split(":")[1])
    await call.answer("O'chirildi!", show_alert=True)
    await manage_promos(call.message)
    await call.message.delete()

@dp.callback_query(F.data == "add_new_promo", IsBotAdminFilter(ADMINS))
async def add_promo_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer("🎟 <b>Promokod matnini kiriting:</b>")
    await state.set_state(PromoState.code)

@dp.message(PromoState.code, IsBotAdminFilter(ADMINS))
async def add_promo_code(message: Message, state: FSMContext):
    await state.update_data(code=message.text.strip().upper())
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="🎁 Bepul VIP kunlar", callback_data="ptype:vip"),
        InlineKeyboardButton(text="🏷 Chegirma %", callback_data="ptype:discount")
    )
    await message.answer("👇 <b>Promokod turini tanlang:</b>", reply_markup=kb.as_markup())
    await state.set_state(PromoState.promo_type)

@dp.callback_query(PromoState.promo_type, F.data.startswith("ptype:"))
async def add_promo_type(call: CallbackQuery, state: FSMContext):
    ptype = call.data.split(":")[1]
    await state.update_data(promo_type=ptype)
    await call.message.edit_text("📅 Necha kunlik VIP?" if ptype == "vip" else "🏷 Necha foiz (%) chegirma?")
    await state.set_state(PromoState.value)

@dp.message(PromoState.value, IsBotAdminFilter(ADMINS))
async def add_promo_val(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return
    await state.update_data(value=int(message.text))
    await message.answer("👥 <b>Nechta odam ishlata olsin?</b>")
    await state.set_state(PromoState.max_uses)

@dp.message(PromoState.max_uses, IsBotAdminFilter(ADMINS))
async def add_promo_max(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return
    data = await state.get_data()
    db.add_promocode(data["code"], data["promo_type"], data["value"], int(message.text))
    await state.clear()
    await message.answer(f"✅ Promokod yaratildi: <code>{data['code']}</code>", reply_markup=admin_button)

@dp.message(F.text == "📢 Majburiy obuna kanallari", IsBotAdminFilter(ADMINS))
async def manage_channels(message: Message):
    channels = db.get_channels()
    text = "📢 <b>Majburiy obuna kanallari:</b>\n\n"
    kb = InlineKeyboardBuilder()
    for row_id, ch_id, title, link in channels:
        text += f"🔹 <b>{title}</b> (<code>{ch_id}</code>)\n"
        kb.row(InlineKeyboardButton(text=f"❌ O'chirish: {title}", callback_data=f"del_ch:{row_id}"))
    kb.row(InlineKeyboardButton(text="➕ Kanal / Instagram qo'shish", callback_data="add_new_channel"))
    await message.answer(text, reply_markup=kb.as_markup())

@dp.callback_query(F.data.startswith("del_ch:"), IsBotAdminFilter(ADMINS))
async def del_ch_cb(call: CallbackQuery):
    db.delete_channel(int(call.data.split(":")[1]))
    await call.answer("O'chirildi!", show_alert=True)
    await manage_channels(call.message)
    await call.message.delete()

@dp.callback_query(F.data == "add_new_channel", IsBotAdminFilter(ADMINS))
async def add_ch_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📢 Kanal ID (-100...) yoki @username kiriting (Instagram uchun <b>insta</b> yozing):")
    await state.set_state(ChannelAddState.channel_id)

@dp.message(ChannelAddState.channel_id, IsBotAdminFilter(ADMINS))
async def add_ch_id(message: Message, state: FSMContext):
    await state.update_data(channel_id=message.text.strip())
    await message.answer("📝 Tugma nomini kiriting:")
    await state.set_state(ChannelAddState.title)

@dp.message(ChannelAddState.title, IsBotAdminFilter(ADMINS))
async def add_ch_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("🔗 Havolani (link) yuboring:")
    await state.set_state(ChannelAddState.invite_link)

@dp.message(ChannelAddState.invite_link, IsBotAdminFilter(ADMINS))
async def add_ch_link(message: Message, state: FSMContext):
    data = await state.get_data()
    db.add_channel(data["channel_id"], data["title"], message.text.strip())
    await state.clear()
    await message.answer(f"✅ <b>{data['title']}</b> qo'shildi!", reply_markup=admin_button)

@dp.message(F.text == "💳 Hisobga pul qo'shish", IsBotAdminFilter(ADMINS))
async def manual_balance_start(message: Message, state: FSMContext):
    await message.answer("🆔 Foydalanuvchi ID raqamini kiriting:")
    await state.set_state(AdminManualBalanceState.user_id)

@dp.message(AdminManualBalanceState.user_id, IsBotAdminFilter(ADMINS))
async def manual_balance_uid(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return
    await state.update_data(target_uid=int(message.text))
    await message.answer("💵 Summani so'mda kiriting:")
    await state.set_state(AdminManualBalanceState.amount)

@dp.message(AdminManualBalanceState.amount, IsBotAdminFilter(ADMINS))
async def manual_balance_amt(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return
    data = await state.get_data()
    uid, amt = data["target_uid"], int(message.text)
    db.add_balance(uid, amt, method="Admin", description="Admin qo'shdi")
    await state.clear()
    await message.answer(f"✅ <code>{uid}</code> hisobiga <b>{amt:,} so'm</b> qo'shildi!", reply_markup=admin_button)
    try:
        await bot.send_message(uid, f"🎉 <b>Hisobingizga {amt:,} so'm qo'shildi!</b>")
    except Exception:
        pass

@dp.callback_query(F.data.startswith("ok_topup:"))
async def approve_topup(call: CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    _, uid_str, amt_str = call.data.split(":")
    uid, amt = int(uid_str), int(amt_str)
    db.add_balance(uid, amt, method="Karta (Chek)", description="Chek tasdiqlandi")
    new_bal = db.get_balance(uid)
    await call.message.edit_caption(caption=call.message.caption + f"\n\n✅ <b>TASDIQLANDI (+{amt:,} so'm)</b>")
    await bot.send_message(uid, f"🎉 <b>To'lovingiz tasdiqlandi!</b>\n➕ Qo'shildi: <b>{amt:,} so'm</b>\n💰 Balans: <b>{new_bal:,} so'm</b>")
    await call.answer("Tasdiqlandi!")

@dp.callback_query(F.data.startswith("no_topup:"))
async def reject_topup(call: CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    uid = int(call.data.split(":")[1])
    await call.message.edit_caption(caption=call.message.caption + "\n\n❌ <b>BEKOR QILINDI</b>")
    await bot.send_message(uid, "❌ <b>To'lov chekingiz tasdiqlanmadi.</b> Qayta tekshiring yoki adminga murojaat qiling.")
    await call.answer("Bekor qilindi!")

@dp.message(F.text == "📤 Reklama yuborish", IsBotAdminFilter(ADMINS))
async def advert_dp(message: Message, state: FSMContext):
    await state.set_state(Adverts.adverts)
    await message.answer("📢 Reklama xabarini yuboring:")

@dp.message(Adverts.adverts, IsBotAdminFilter(ADMINS))
async def send_advert(message: Message, state: FSMContext):
    users = db.all_users_id()
    count = 0
    for (uid,) in users:
        try:
            await message.copy_to(chat_id=uid)
            count += 1
            await asyncio.sleep(0.05)
        except Exception:
            pass
    await message.answer(f"✅ Reklama <b>{count}</b> ta foydalanuvchiga yuborildi!", reply_markup=admin_button)
    await state.clear()


# ================= 8. BAZA KANALDAN AVTO-YUKLASH =================
BASE_CHANNEL_ID = int(os.getenv("BASE_CHANNEL_ID", "0"))

def _parse_caption(caption: str):
    text = caption or ""
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    title_match = re.search(r"(?:Nomi|🎬)\s*:?\s*(.+)", text, re.IGNORECASE)
    title = title_match.group(1).strip() if title_match else (lines[0][:60] if lines else "Nomsiz kino")

    year_match = re.search(r"\b(19\d{2}|20\d{2})\b", text)
    year = f"{year_match.group(1)} yil" if year_match else "2026 yil"

    country_match = re.search(r"Davlati\s*:?\s*(.+)", text, re.IGNORECASE)
    country = country_match.group(1).strip() if country_match else "#AQSH"

    qual_match = re.search(r"(4K|1080p|720p|Full HD|HD)", text, re.IGNORECASE)
    quality = qual_match.group(1) if qual_match else "Full HD (720p)"

    genre_match = re.search(r"Janri\s*:?\s*(.+)", text, re.IGNORECASE)
    genre = genre_match.group(1).strip() if genre_match else "#jangari"

    return title, country, quality, year, genre


@dp.channel_post(F.video)
async def auto_upload_from_base_channel(message: Message):
    if not BASE_CHANNEL_ID or message.chat.id != BASE_CHANNEL_ID:
        return

    title, country, quality, year, genre = _parse_caption(message.caption)
    code = movie_db.get_next_movie_code()

    sec = message.video.duration or 0
    hours, rem = divmod(sec, 3600)
    mins = rem // 60
    duration_str = f"{hours}s | {mins} minut" if hours > 0 else f"{mins} minut"

    movie_db.add_movie(
        title=title,
        video_id=message.video.file_id,
        code=code,
        language="O'zbek tilida",
        is_paid=1,
        price=10000,
        tier="standart",
        country=country,
        quality=quality,
        year=year,
        genre=genre,
        duration=duration_str
    )

    if ADMINS:
        try:
            await bot.send_message(
                ADMINS[0],
                f"⚡ <b>Avto-yuklandi!</b>\n"
                f"🎬 {title}\n"
                f"🔢 Kodi: <code>{code}</code> | ⏳ {duration_str}\n"
                f"📆 {year} | 🎭 {genre}"
            )
        except Exception:
            pass