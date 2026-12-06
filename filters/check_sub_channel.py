import logging
from aiogram import filters, Bot
from aiogram.types import Message, CallbackQuery
from loader import db, ADMINS


def _parse_target(ch_id: str):
    clean = (ch_id or "").strip()
    if clean.startswith("@"):
        return clean
    try:
        return int(clean)
    except ValueError:
        return clean


def is_instagram_channel(ch_id: str, invite_link: str = "") -> bool:
    clean = (ch_id or "").strip().lower()
    link = (invite_link or "").strip().lower()
    return "instagram.com" in link or clean.startswith("insta")


def is_telegram_channel(ch_id: str, invite_link: str = "") -> bool:
    if is_instagram_channel(ch_id, invite_link):
        return False
    clean = (ch_id or "").strip()
    return clean.startswith("-100") or clean.startswith("@")


def get_instagram_channels() -> list[tuple]:
    channels = db.get_channels() or []
    return [
        (row_id, (ch_id or "").strip(), title, (invite_link or "").strip())
        for row_id, ch_id, title, invite_link in channels
        if is_instagram_channel(ch_id, invite_link)
    ]


async def get_unsub_channels(user_id: int, bot: Bot) -> list[tuple]:
    if not user_id or user_id in ADMINS:
        return []

    channels = db.get_channels() or []
    unsub_tg = []

    for row_id, ch_id, title, invite_link in channels:
        ch_clean = (ch_id or "").strip()
        if not ch_clean:
            continue

        # Instagram kanallarni tekshirmaymiz
        if not is_telegram_channel(ch_clean, invite_link):
            continue

        # Yopiq kanalga zayavka yuborilgan bo'lsa — o'tgan hisoblanadi
        if db.has_join_request(user_id, ch_clean):
            continue

        is_member = False
        try:
            target = _parse_target(ch_clean)
            member = await bot.get_chat_member(chat_id=target, user_id=user_id)
            if getattr(member, "status", "") in ("member", "administrator", "creator"):
                is_member = True
        except Exception as err:
            logging.warning(f"Telegram kanal tekshiruvida xato ({ch_clean}): {err}")
            is_member = False

        if not is_member:
            unsub_tg.append((row_id, ch_clean, title, invite_link))

    return unsub_tg


class IsCheckSubChannels(filters.Filter):
    async def __call__(self, event: Message | CallbackQuery, bot: Bot):
        if not event.from_user:
            return False

        unsub_tg = await get_unsub_channels(event.from_user.id, bot)
        if not unsub_tg:
            return False

        return {
            "unsub_channels": unsub_tg,
            "insta_channels": get_instagram_channels(),
        }