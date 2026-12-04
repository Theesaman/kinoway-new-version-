from environs import Env

env = Env()
env.read_env()

BOT_TOKEN = env.str("BOT_TOKEN")
ADMINS = list(map(int, env.list("ADMINS", default=["5439200363", "6117243329", "6749012892"])))
PAYMENT_ADMIN = env.int("PAYMENT_ADMIN", default=5439200363)
ADMIN_USERNAME = env.str("ADMIN_USERNAME", default="Samandar_Maxmudov")
BOT_USERNAME = env.str("BOT_USERNAME", default="kino_way_bot")

API_ID = env.str("API_ID", default="")
API_HASH = env.str("API_HASH", default="")

CARD_NUMBER = "5614 6887 1990 2586"
CARD_HOLDER = "Samandar Maxmudov"
DEFAULT_MOVIE_PRICE = 10000
