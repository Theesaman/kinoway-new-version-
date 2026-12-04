from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from data.config import (
    BOT_TOKEN, ADMINS, PAYMENT_ADMIN, ADMIN_USERNAME,
    BOT_USERNAME, CARD_NUMBER, CARD_HOLDER
)
from baza.sqlite import Database, MovieDatabase

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = Database(path_to_db="main.db")
movie_db = MovieDatabase(path_to_db="movies.db")
