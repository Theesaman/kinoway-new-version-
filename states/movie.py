from aiogram.fsm.state import State, StatesGroup

class AddMovieState(StatesGroup):
    title = State()
    country = State()
    quality = State()
    language = State()
    year = State()
    genre = State()
    code = State()
    tier = State()
    is_paid = State()
    price = State()
    video = State()

class EditMovieState(StatesGroup):
    code = State()
    action = State()
    new_price = State()
    free_days = State()

class AddSeriesState(StatesGroup):
    title = State()
    language = State()
    code = State()
    tier = State()
    single_buy = State()
    price = State()

class AddEpisodeState(StatesGroup):
    series_code = State()
    video = State()

class DeleteMovieState(StatesGroup):
    code = State()

class TariffState(StatesGroup):
    name = State()
    tier = State()
    days = State()
    price = State()

class PromoState(StatesGroup):
    code = State()
    promo_type = State()
    value = State()
    max_uses = State()

class ChannelAddState(StatesGroup):
    channel_id = State()
    title = State()
    invite_link = State()

class TopUpState(StatesGroup):
    custom_amount = State()
    waiting_for_receipt = State()

class AdminManualBalanceState(StatesGroup):
    user_id = State()
    amount = State()

class GlobalFreeState(StatesGroup):
    days = State()

class RefRewardState(StatesGroup):
    amount = State()

class UserPromoRedeemState(StatesGroup):
    waiting_for_code = State()