from loader import db, ADMINS
from aiogram import filters, Bot
from aiogram.types import Message

class IsCheckSubChannels(filters.Filter):
    async def __call__(self, message: Message, bot: Bot):
        if message.from_user.id in ADMINS:
            return False
        channels = db.get_channels()
        if not channels:
            return False
        for row_id, ch_id, title, link in channels:
            if not (ch_id.startswith("-100") or ch_id.startswith("@")):
                continue
            try:
                target = int(ch_id) if ch_id.lstrip('-').isdigit() else ch_id
                result = await bot.get_chat_member(chat_id=target, user_id=message.from_user.id)
                if result.status not in ["member", "administrator", "creator"]:
                    return True
            except Exception:
                continue
        return False
