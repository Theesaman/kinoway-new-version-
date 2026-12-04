import re
import logging
from data.config import API_ID, API_HASH

async def start_cardxabar_listener(bot, db):
    """
    @CardXabarBot (Uzcard) dan kelgan kirim xabarlarini o'qib,
    noyob summa bo'yicha foydalanuvchi hisobini avtomatik to'ldiradi.
    """
    if not API_ID or not API_HASH:
        logging.info("API_ID/API_HASH kiritilmagan — Avto-to'lov (Telethon) o'chiq, qo'lda chek tasdiqlash faol.")
        return

    try:
        from telethon import TelegramClient, events
    except ImportError:
        logging.warning("Telethon o'rnatilmagan.")
        return

    client = TelegramClient("cardxabar_session", int(API_ID), API_HASH)

    @client.on(events.NewMessage(chats=["CardXabarBot"]))
    async def handler(event):
        text = event.raw_text or ""

        # 1. Chiqim xabarlarini o'tkazib yuboramiz
        if "➖" in text or "🔴" in text:
            return

        # 2. Faqat ***2586 kartaga kelgan kirimni tekshiramiz
        if "2586" not in text:
            return

        # 3. Aynan ➕ belgisidan keyingi summani ajratib olamiz (masalan: ➕ 5 010.00 UZS)
        match = re.search(r"➕\s*([\d\s]+)(?:[.,]\d{2})?\s*UZS", text, re.IGNORECASE)
        if not match:
            return

        amount_str = re.sub(r"\s+", "", match.group(1))
        if not amount_str.isdigit():
            return

        amount = int(amount_str)
        logging.info(f"[CardXabarBot] Kirim aniqlandi: {amount:,} so'm")

        pending = db.find_pending_payment(amount)
        if pending:
            pay_id, user_id, base_amount = pending
            db.complete_pending_payment(pay_id)
            db.add_balance(user_id, amount, method="Uzcard Avto", description="Avtomatik tasdiqlandi")
            new_bal = db.get_balance(user_id)
            logging.info(f"[Avto-to'lov] Tasdiqlandi! User: {user_id}, Summa: {amount:,} so'm")
            try:
                await bot.send_message(
                    chat_id=user_id,
                    text=(
                        f"✅ <b>To'lovingiz avtomatik tasdiqlandi!</b>\n\n"
                        f"➕ Hisobingizga qo'shildi: <b>{amount:,} so'm</b>\n"
                        f"💰 Joriy balansingiz: <b>{new_bal:,} so'm</b>"
                    )
                )
            except Exception as e:
                logging.error(f"Auto-pay notify error: {e}")
        else:
            logging.info(f"[CardXabarBot] {amount:,} so'm uchun faol to'lov arizasi topilmadi.")

    await client.start()
    logging.info("CardXabarBot avto-to'lov kuzatuvchisi ishga tushdi!")
    await client.run_until_disconnected()