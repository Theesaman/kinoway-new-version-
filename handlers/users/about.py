from aiogram.types import Message
from loader import dp, BOT_USERNAME
from aiogram.filters import Command

@dp.message(Command("about"))
async def about_commands(message: Message):
    await message.answer(f"🎬 <b>KINO WAY MOVIE (@{BOT_USERNAME})</b> — Eng zo'rlari faqat bizda!")
