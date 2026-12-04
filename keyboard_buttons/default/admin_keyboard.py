from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

user_main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📺 Seriallar"),
            KeyboardButton(text="🔥 Top kinolar"),
            KeyboardButton(text="🎲 Tasodifiy kino"),
        ],
        [
            KeyboardButton(text="💰 Hisobim"),
            KeyboardButton(text="💎 VIP Obuna"),
        ],
        [
            KeyboardButton(text="🤝 Do'stlarni taklif qilish"),
            KeyboardButton(text="🎟 Promokod"),
        ],
        [
            KeyboardButton(text="ℹ️ Yordam"),
        ]
    ],
    resize_keyboard=True
)

admin_button = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🎬 Kino qo'shish"),
            KeyboardButton(text="✏️ Kino narxi/Bepul"),
            KeyboardButton(text="🗑 Kino o'chirish"),
        ],
        [
            KeyboardButton(text="📺 Serial yaratish"),
            KeyboardButton(text="➕ Serialga qism qo'shish"),
        ],
        [
            KeyboardButton(text="🎁 Bepul rejim (Aksiya)"),
            KeyboardButton(text="🤝 Referal narxi"),
        ],
        [
            KeyboardButton(text="💎 Tariflarni boshqarish"),
            KeyboardButton(text="🎟 Promokodlar"),
        ],
        [
            KeyboardButton(text="📊 Statistika va Daromad"),
            KeyboardButton(text="💳 Hisobga pul qo'shish"),
        ],
        [
            KeyboardButton(text="📢 Majburiy obuna kanallari"),
            KeyboardButton(text="📤 Reklama yuborish"),
        ],
        [
            KeyboardButton(text="🏠 Oddiy menyu"),
        ]
    ],
    resize_keyboard=True,
    input_field_placeholder="Admin panelni tanlang..."
)
