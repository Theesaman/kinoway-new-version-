import asyncio
import logging
from datetime import datetime

async def reminder_loop(bot, db):
    """
    Har 1 soatda VIP obunalar va Global Bepul Aksiya muddatini tekshiradi.
    7 kun qolganda va 1 sutka (24 soat) qolganda avtomatik eslatma yuboradi.
    """
    while True:
        try:
            now = datetime.now()

            # 1. Global Bepul Rejim eslatmasi (7 kun va 1 kun qolganda)
            free_until_str = db.get_setting("global_free_until", "")
            if free_until_str:
                try:
                    free_exp = datetime.strptime(free_until_str, "%Y-%m-%d %H:%M:%S")
                    hours_left = (free_exp - now).total_seconds() / 3600
                    if hours_left <= 0:
                        db.set_setting("global_free_until", "")
                        db.set_setting("global_rem_7d", "")
                        db.set_setting("global_rem_1d", "")
                    elif 144 <= hours_left <= 168 and db.get_setting("global_rem_7d") != free_until_str:
                        db.set_setting("global_rem_7d", free_until_str)
                        for (uid,) in db.all_users_id():
                            try:
                                await bot.send_message(
                                    uid,
                                    "⏰ <b>Eslatma!</b>\n\n"
                                    "Botdagi <b>Bepul rejim (Aksiya)</b> tugashiga <b>7 kun</b> qoldi!\n"
                                    "Barcha kinolarni bepul ko'rib ulguring!"
                                )
                                await asyncio.sleep(0.05)
                            except Exception:
                                pass
                    elif 0 < hours_left <= 24 and db.get_setting("global_rem_1d") != free_until_str:
                        db.set_setting("global_rem_1d", free_until_str)
                        for (uid,) in db.all_users_id():
                            try:
                                await bot.send_message(
                                    uid,
                                    "🔥 <b>So'nggi 24 soat!</b>\n\n"
                                    "Ertaga botdagi <b>Bepul rejim</b> tugaydi va kinolar yana o'z narxiga qaytadi!\n"
                                    "💎 Cheklovsiz ko'rish uchun VIP Obuna olishingiz mumkin."
                                )
                                await asyncio.sleep(0.05)
                            except Exception:
                                pass
                except Exception:
                    pass

            # 2. Foydalanuvchilarning VIP obuna eslatmasi (7 kun va 1 kun qolganda)
            vips = db.get_active_vips_for_reminders()
            for uid, vip_until, vip_tier, rem_7d, rem_1d in vips:
                try:
                    exp = datetime.strptime(vip_until, "%Y-%m-%d %H:%M:%S")
                    hours_left = (exp - now).total_seconds() / 3600
                    if 144 <= hours_left <= 168 and not rem_7d:
                        db.mark_vip_reminded(uid, "rem_7d")
                        await bot.send_message(
                            uid,
                            f"⏰ <b>VIP Obuna eslatmasi!</b>\n\n"
                            f"Sizning <b>{vip_tier.upper()}</b> obunangiz tugashiga <b>7 kun</b> qoldi.\n"
                            f"⏳ Tugash sanasi: <b>{vip_until}</b>"
                        )
                    elif 0 < hours_left <= 24 and not rem_1d:
                        db.mark_vip_reminded(uid, "rem_1d")
                        await bot.send_message(
                            uid,
                            f"⚠️ <b>Diqqat! VIP Obunangiz ertaga tugaydi!</b>\n\n"
                            f"Sizning <b>{vip_tier.upper()}</b> obunangiz tugashiga <b>24 soatdan kam</b> vaqt qoldi.\n"
                            f"Seriallarni uzluksiz davom ettirish uchun obunani yangilang!"
                        )
                except Exception:
                    pass

        except Exception as e:
            logging.error(f"Reminder loop error: {e}")

        await asyncio.sleep(3600)
