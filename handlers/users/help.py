from aiogram.types import Message
from loader import dp, BOT_USERNAME
from aiogram.filters import Command
from aiogram import F

@dp.message(Command("help"))
@dp.message(F.text == "ℹ️ Yordam")
async def help_commands(message: Message):
    await message.answer(
        f"ℹ️ <b>@{BOT_USERNAME} dan foydalanish yo'riqnomasi:</b>\n\n"
        f"1️⃣ <b>Kino / Serial qidirish:</b> Maxsus kodni yuboring yoki «📺 Seriallar», «🔥 Top kinolar» tugmalaridan foydalaning.\n"
        f"2️⃣ <b>Avto-to'lov:</b> «💰 Hisobim» bo'limida summani tanlang — sizga noyob summa yozilgan karta rasmi chiqadi. O'sha aniq summani o'tkazsangiz, pul hisobingizga avtomatik tushadi!\n"
        f"3️⃣ <b>VIP Obuna:</b> Standart, Pro yoki Premium tariflardan birini olib cheklovsiz tomosha qiling!"
    )
