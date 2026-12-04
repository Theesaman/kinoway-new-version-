from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

def account_keyboard():
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="➕ Hisobni to'ldirish", callback_data="topup_start"))
    kb.row(InlineKeyboardButton(text="💎 VIP Obuna sotib olish", callback_data="open_vip_tariffs"))
    return kb.as_markup()

def topup_amounts_keyboard():
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="10 000 so'm", callback_data="topup_amt:10000"),
        InlineKeyboardButton(text="30 000 so'm", callback_data="topup_amt:30000")
    )
    kb.row(
        InlineKeyboardButton(text="40 000 so'm", callback_data="topup_amt:40000"),
        InlineKeyboardButton(text="60 000 so'm", callback_data="topup_amt:60000")
    )
    kb.row(InlineKeyboardButton(text="✏️ Boshqa summa kiritish", callback_data="topup_custom"))
    return kb.as_markup()

def backup_receipt_keyboard(unique_amount: int):
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="📸 Pul o'tkazdim, lekin tushmadi (Chek yuborish)", callback_data=f"send_receipt:{unique_amount}"))
    return kb.as_markup()

def movie_buy_keyboard(movie_code: str, final_price: int, is_series: bool = False):
    kb = InlineKeyboardBuilder()
    prefix = "buy_series" if is_series else "buy_movie"
    if final_price > 0:
        kb.row(InlineKeyboardButton(text=f"💰 Hisobdan sotib olish ({final_price:,} so'm)", callback_data=f"{prefix}:{movie_code}:{final_price}"))
    kb.row(InlineKeyboardButton(text="💎 VIP Obuna olish (Standart / Pro / Premium)", callback_data="open_vip_tariffs"))
    kb.row(InlineKeyboardButton(text="➕ Hisobni to'ldirish", callback_data="topup_start"))
    return kb.as_markup()

def tariffs_keyboard(tariffs: list, discount: int = 0):
    kb = InlineKeyboardBuilder()
    for t_id, name, tier, days, price in tariffs:
        final_price = int(price * (100 - discount) / 100) if discount > 0 else price
        label = f"{name} ({days} kun) — {final_price:,} so'm"
        if discount > 0:
            label += f" (-{discount}%)"
        kb.row(InlineKeyboardButton(text=label, callback_data=f"buy_tariff:{t_id}:{final_price}"))
    kb.row(InlineKeyboardButton(text="➕ Hisobni to'ldirish", callback_data="topup_start"))
    return kb.as_markup()

def series_episodes_keyboard(series_code: str, episodes: list, page: int = 0, per_page: int = 15):
    kb = InlineKeyboardBuilder()
    start = page * per_page
    chunk = episodes[start:start + per_page]
    row_btns = []
    for ep_num, _ in chunk:
        row_btns.append(InlineKeyboardButton(text=f"{ep_num}-qism", callback_data=f"ep:{series_code}:{ep_num}"))
        if len(row_btns) == 5:
            kb.row(*row_btns)
            row_btns = []
    if row_btns:
        kb.row(*row_btns)

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"ep_page:{series_code}:{page-1}"))
    if start + per_page < len(episodes):
        nav.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"ep_page:{series_code}:{page+1}"))
    if nav:
        kb.row(*nav)
    return kb.as_markup()

def admin_topup_verify_keyboard(user_id: int, amount: int):
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=f"✅ Tasdiqlash ({amount:,} so'm)", callback_data=f"ok_topup:{user_id}:{amount}"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"no_topup:{user_id}")
    )
    return kb.as_markup()
