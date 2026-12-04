from loader import dp, bot, db, movie_db, ADMINS
from aiogram import Bot, Dispatcher
import asyncio
import logging
import sys
import handlers
from menucommands.set_bot_commands import set_default_commands
from keep_alive import keep_alive
from utils.auto_pay import start_cardxabar_listener
from utils.reminders import reminder_loop

@dp.startup()
async def on_startup_notify(bot: Bot):
    for admin in ADMINS:
        try:
            await bot.send_message(chat_id=int(admin), text="🚀 <b>@kino_way_bot (Pro v2) ishga tushdi!</b>")
        except Exception as err:
            logging.exception(err)

def setup_middlewares(dispatcher: Dispatcher, bot: Bot) -> None:
    from middlewares.throttling import ThrottlingMiddleware
    dispatcher.message.middleware(ThrottlingMiddleware(slow_mode_delay=0.4))

async def main() -> None:
    keep_alive()
    await set_default_commands(bot)
    db.init_all_tables()
    movie_db.create_tables()
    setup_middlewares(dispatcher=dp, bot=bot)

    # Fon vazifalari: Avto-eslatmalar va @CardXabarBot avto-to'lov
    asyncio.create_task(reminder_loop(bot, db))
    asyncio.create_task(start_cardxabar_listener(bot, db))

    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
