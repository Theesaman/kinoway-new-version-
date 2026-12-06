import sqlite3
import random
from datetime import datetime, timedelta

TIER_LEVELS = {
    "free": 0,
    "standart": 1,
    "pro": 2,
    "premium": 3
}

class MovieDatabase:
    def __init__(self, path_to_db="movies.db"):
        self.path_to_db = path_to_db
        self.create_tables()

    @property
    def connection(self):
        return sqlite3.connect(self.path_to_db, timeout=15)

    def execute(self, sql: str, parameters: tuple = (), fetchone=False, fetchall=False, commit=False):
        if parameters is None:
            parameters = ()
        connection = self.connection
        cursor = connection.cursor()
        data = None
        try:
            cursor.execute(sql, parameters)
            if commit:
                connection.commit()
            if fetchall:
                data = cursor.fetchall()
            if fetchone:
                data = cursor.fetchone()
        finally:
            connection.close()
        return data

    def create_tables(self):
        # Kinolar jadvali
        self.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            video_id TEXT NOT NULL,
            language TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            is_paid INTEGER DEFAULT 1,
            price INTEGER DEFAULT 10000,
            downloads INTEGER DEFAULT 0,
            tier TEXT DEFAULT 'standart',
            free_until TEXT DEFAULT NULL,
            country TEXT DEFAULT '#AQSH',
            quality TEXT DEFAULT 'Full HD (720p)',
            year TEXT DEFAULT '2026 yil',
            genre TEXT DEFAULT '#jangari',
            duration TEXT DEFAULT ''
        );
        """, commit=True)

        for col, definition in [
            ("is_paid", "INTEGER DEFAULT 1"),
            ("price", "INTEGER DEFAULT 10000"),
            ("downloads", "INTEGER DEFAULT 0"),
            ("tier", "TEXT DEFAULT 'standart'"),
            ("free_until", "TEXT DEFAULT NULL"),
            ("country", "TEXT DEFAULT '#AQSH'"),
            ("quality", "TEXT DEFAULT 'Full HD (720p)'"),
            ("year", "TEXT DEFAULT '2026 yil'"),
            ("genre", "TEXT DEFAULT '#jangari'"),
            ("duration", "TEXT DEFAULT ''")
        ]:
            try:
                self.execute(f"ALTER TABLE movies ADD COLUMN {col} {definition};", commit=True)
            except Exception:
                pass

        # Seriallar jadvali
        self.execute("""
        CREATE TABLE IF NOT EXISTS series (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            language TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            tier TEXT DEFAULT 'standart',
            is_paid INTEGER DEFAULT 1,
            price INTEGER DEFAULT 10000,
            allow_single_buy INTEGER DEFAULT 0,
            free_until TEXT DEFAULT NULL,
            downloads INTEGER DEFAULT 0
        );
        """, commit=True)

        # Serial qismlari jadvali
        self.execute("""
        CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_code TEXT NOT NULL,
            episode_num INTEGER NOT NULL,
            video_id TEXT NOT NULL,
            UNIQUE(series_code, episode_num)
        );
        """, commit=True)

    # --- MOVIES ---
    def add_movie(
        self,
        title: str,
        video_id: str,
        code: str,
        language: str,
        is_paid: int = 1,
        price: int = 10000,
        tier: str = "standart",
        country: str = "#AQSH",
        quality: str = "Full HD (720p)",
        year: str = "2026 yil",
        genre: str = "#jangari",
        duration: str = ""
    ):
        sql = """
        INSERT OR REPLACE INTO movies (
            title, video_id, language, code, is_paid, price, downloads,
            tier, free_until, country, quality, year, genre, duration
        )
        VALUES (
            ?, ?, ?, ?, ?, ?,
            COALESCE((SELECT downloads FROM movies WHERE code = ?), 0),
            ?, NULL, ?, ?, ?, ?, ?
        );
        """
        self.execute(
            sql,
            (title, video_id, language, code, is_paid, price, code, tier, country, quality, year, genre, duration),
            commit=True
        )

    def get_next_movie_code(self) -> str:
        rows = self.execute("SELECT code FROM movies;", fetchall=True) or []
        max_code = 100
        for (c,) in rows:
            if c is not None and str(c).strip().isdigit():
                val = int(str(c).strip())
                if val > max_code:
                    max_code = val
        return str(max_code + 1)

    def get_movie_by_code(self, code: str):
        sql = """
        SELECT
            title, video_id, language, code, is_paid, price,
            COALESCE(downloads, 0), COALESCE(tier, 'standart'), free_until,
            COALESCE(country, '#AQSH'), COALESCE(quality, 'Full HD (720p)'),
            COALESCE(year, '2026 yil'), COALESCE(genre, '#jangari'), COALESCE(duration, '')
        FROM movies WHERE code = ?;
        """
        return self.execute(sql, (str(code).strip(),), fetchone=True)

    def increment_downloads(self, code: str):
        self.execute("UPDATE movies SET downloads = COALESCE(downloads, 0) + 1 WHERE code = ?;", (str(code).strip(),), commit=True)

    def get_top_movies(self, limit: int = 10):
        return self.execute("SELECT title, code, is_paid, price, COALESCE(downloads, 0) FROM movies ORDER BY downloads DESC, id DESC LIMIT ?;", (limit,), fetchall=True)

    def get_random_movie(self):
        return self.execute("SELECT code FROM movies ORDER BY RANDOM() LIMIT 1;", fetchone=True)

    def get_all_movies(self):
        return self.execute("SELECT title, code, is_paid, price, COALESCE(downloads, 0) FROM movies ORDER BY downloads DESC, id DESC;", fetchall=True)

    def search_movies_by_title(self, query: str, limit: int = 10):
        sql = """
        SELECT title, code, is_paid, price, COALESCE(downloads, 0)
        FROM movies
        WHERE LOWER(title) LIKE LOWER(?)
        ORDER BY downloads DESC, id DESC
        LIMIT ?;
        """
        return self.execute(sql, (f"%{query.strip()}%", limit), fetchall=True)

    def get_movies_by_genre(self, genre: str, limit: int = 15):
        sql = """
        SELECT title, code, is_paid, price, COALESCE(downloads, 0)
        FROM movies
        WHERE LOWER(genre) LIKE LOWER(?)
        ORDER BY downloads DESC, id DESC
        LIMIT ?;
        """
        return self.execute(sql, (f"%{genre.strip()}%", limit), fetchall=True)

    def delete_movie_by_code(self, code: str):
        self.execute("DELETE FROM movies WHERE code = ?;", (str(code).strip(),), commit=True)

    def update_movie_price(self, code: str, price: int, is_paid: int = 1):
        self.execute("UPDATE movies SET price = ?, is_paid = ?, free_until = NULL WHERE code = ?;", (price, is_paid, str(code).strip()), commit=True)

    def set_movie_temp_free(self, code: str, days: int):
        exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        self.execute("UPDATE movies SET free_until = ? WHERE code = ?;", (exp, str(code).strip()), commit=True)
        return exp

    # --- SERIES ---
    def add_series(self, title: str, language: str, code: str, tier: str, is_paid: int, price: int, allow_single_buy: int):
        sql = """
        INSERT OR REPLACE INTO series (title, language, code, tier, is_paid, price, allow_single_buy, downloads)
        VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT downloads FROM series WHERE code = ?), 0));
        """
        self.execute(sql, (title, language, str(code).strip(), tier, is_paid, price, allow_single_buy, str(code).strip()), commit=True)

    def get_series_by_code(self, code: str):
        sql = "SELECT title, language, code, tier, is_paid, price, allow_single_buy, free_until, COALESCE(downloads, 0) FROM series WHERE code = ?;"
        return self.execute(sql, (str(code).strip(),), fetchone=True)

    def get_all_series(self):
        return self.execute("SELECT title, code, tier, is_paid, price, COALESCE(downloads, 0) FROM series ORDER BY id DESC;", fetchall=True)

    def delete_series(self, code: str):
        clean_code = str(code).strip()
        self.execute("DELETE FROM episodes WHERE series_code = ?;", (clean_code,), commit=True)
        self.execute("DELETE FROM series WHERE code = ?;", (clean_code,), commit=True)

    def add_episode(self, series_code: str, video_id: str) -> int:
        clean_code = str(series_code).strip()
        res = self.execute("SELECT MAX(episode_num) FROM episodes WHERE series_code = ?;", (clean_code,), fetchone=True)
        next_num = (res[0] or 0) + 1
        self.execute("INSERT INTO episodes (series_code, episode_num, video_id) VALUES (?, ?, ?);", (clean_code, next_num, video_id), commit=True)
        return next_num

    def get_episodes(self, series_code: str):
        return self.execute("SELECT episode_num, video_id FROM episodes WHERE series_code = ? ORDER BY episode_num ASC;", (str(series_code).strip(),), fetchall=True)

    def get_episode(self, series_code: str, episode_num: int):
        return self.execute("SELECT episode_num, video_id FROM episodes WHERE series_code = ? AND episode_num = ?;", (str(series_code).strip(), episode_num), fetchone=True)

    def increment_series_downloads(self, code: str):
        self.execute("UPDATE series SET downloads = COALESCE(downloads, 0) + 1 WHERE code = ?;", (str(code).strip(),), commit=True)


class Database:
    def __init__(self, path_to_db="main.db"):
        self.path_to_db = path_to_db
        self.init_all_tables()

    @property
    def connection(self):
        return sqlite3.connect(self.path_to_db, timeout=15)

    def execute(self, sql: str, parameters: tuple = (), fetchone=False, fetchall=False, commit=False):
        if parameters is None:
            parameters = ()
        connection = self.connection
        cursor = connection.cursor()
        data = None
        try:
            cursor.execute(sql, parameters)
            if commit:
                connection.commit()
            if fetchall:
                data = cursor.fetchall()
            if fetchone:
                data = cursor.fetchone()
        finally:
            connection.close()
        return data

    def init_all_tables(self):
        self.create_table_users()
        self.create_table_purchased()
        self.create_table_tariffs()
        self.create_table_promocodes()
        self.create_table_channels()
        self.create_table_join_requests()
        self.create_table_transactions()
        self.create_table_settings()
        self.create_table_pending_payments()

    def create_table_settings(self):
        self.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);", commit=True)
        if not self.get_setting("ref_reward"):
            self.set_setting("ref_reward", "1000")

    def set_setting(self, key: str, value: str):
        self.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?);", (key, str(value)), commit=True)

    def get_setting(self, key: str, default: str = "") -> str:
        res = self.execute("SELECT value FROM settings WHERE key = ?;", (key,), fetchone=True)
        return res[0] if res and res[0] is not None else default

    def is_global_free_active(self) -> tuple[bool, str]:
        until = self.get_setting("global_free_until", "")
        if not until:
            return False, ""
        try:
            exp = datetime.strptime(until, "%Y-%m-%d %H:%M:%S")
            if exp > datetime.now():
                return True, until
        except Exception:
            pass
        return False, ""

    def create_table_users(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS Users(
            full_name TEXT,
            telegram_id INTEGER UNIQUE,
            balance INTEGER DEFAULT 0,
            vip_until TEXT DEFAULT NULL,
            vip_tier TEXT DEFAULT 'none',
            active_discount INTEGER DEFAULT 0,
            invited_by INTEGER DEFAULT NULL,
            referrals_count INTEGER DEFAULT 0,
            rem_7d INTEGER DEFAULT 0,
            rem_1d INTEGER DEFAULT 0
        );
        """, commit=True)
        for col, definition in [
            ("balance", "INTEGER DEFAULT 0"),
            ("vip_until", "TEXT DEFAULT NULL"),
            ("vip_tier", "TEXT DEFAULT 'none'"),
            ("active_discount", "INTEGER DEFAULT 0"),
            ("invited_by", "INTEGER DEFAULT NULL"),
            ("referrals_count", "INTEGER DEFAULT 0"),
            ("rem_7d", "INTEGER DEFAULT 0"),
            ("rem_1d", "INTEGER DEFAULT 0"),
        ]:
            try:
                self.execute(f"ALTER TABLE Users ADD COLUMN {col} {definition};", commit=True)
            except Exception:
                pass

    def create_table_purchased(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS purchased_movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            movie_code TEXT,
            UNIQUE(user_id, movie_code)
        );
        """, commit=True)

    def create_table_tariffs(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS tariffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            tier TEXT DEFAULT 'standart',
            days INTEGER NOT NULL,
            price INTEGER NOT NULL
        );
        """, commit=True)
        try:
            self.execute("ALTER TABLE tariffs ADD COLUMN tier TEXT DEFAULT 'standart';", commit=True)
        except Exception:
            pass
        existing = self.execute("SELECT COUNT(*) FROM tariffs;", fetchone=True)
        if existing and existing[0] == 0:
            self.add_tariff("🥉 Standart (1 oy)", "standart", 30, 29990)
            self.add_tariff("🥈 Pro (1 oy)", "pro", 30, 39990)
            self.add_tariff("🥇 Premium (1 oy)", "premium", 30, 59990)

    def create_table_promocodes(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS promocodes (
            code TEXT PRIMARY KEY,
            promo_type TEXT NOT NULL,
            value INTEGER NOT NULL,
            max_uses INTEGER NOT NULL,
            used_count INTEGER DEFAULT 0
        );
        """, commit=True)
        self.execute("""
        CREATE TABLE IF NOT EXISTS promo_uses (
            user_id INTEGER,
            code TEXT,
            UNIQUE(user_id, code)
        );
        """, commit=True)

    def create_table_channels(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_id TEXT,
            title TEXT,
            invite_link TEXT
        );
        """, commit=True)

    def create_table_join_requests(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS join_requests (
            user_id INTEGER,
            channel_id TEXT,
            UNIQUE(user_id, channel_id)
        );
        """, commit=True)

    def add_join_request(self, user_id: int, channel_id: str):
        self.execute(
            "INSERT OR IGNORE INTO join_requests (user_id, channel_id) VALUES (?, ?);",
            (user_id, str(channel_id).strip()),
            commit=True
        )

    def has_join_request(self, user_id: int, channel_id: str) -> bool:
        res = self.execute(
            "SELECT 1 FROM join_requests WHERE user_id = ? AND channel_id = ?;",
            (user_id, str(channel_id).strip()),
            fetchone=True
        )
        return bool(res)

    def create_table_transactions(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            method TEXT,
            description TEXT,
            created_at TEXT
        );
        """, commit=True)

    def create_table_pending_payments(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS pending_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            base_amount INTEGER,
            unique_amount INTEGER,
            expires_at TEXT,
            status TEXT DEFAULT 'pending'
        );
        """, commit=True)

    # --- PENDING AUTO-PAYMENTS (NOYOB SUMMA) ---
    def create_pending_payment(self, user_id: int, base_amount: int) -> int:
        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")
        self.execute("UPDATE pending_payments SET status = 'expired' WHERE status = 'pending' AND expires_at < ?;", (now_str,), commit=True)
        active = {r[0] for r in (self.execute("SELECT unique_amount FROM pending_payments WHERE status = 'pending';", fetchall=True) or [])}
        unique_amt = base_amount + random.randint(1, 99)
        while unique_amt in active:
            unique_amt = base_amount + random.randint(1, 199)
        exp_str = (now + timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            "INSERT INTO pending_payments (user_id, base_amount, unique_amount, expires_at, status) VALUES (?, ?, ?, ?, 'pending');",
            (user_id, base_amount, unique_amt, exp_str),
            commit=True
        )
        return unique_amt

    def find_pending_payment(self, unique_amount: int):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.execute(
            "SELECT id, user_id, base_amount FROM pending_payments WHERE unique_amount = ? AND status = 'pending' AND expires_at >= ? ORDER BY id DESC LIMIT 1;",
            (unique_amount, now_str),
            fetchone=True
        )

    def complete_pending_payment(self, pay_id: int):
        self.execute("UPDATE pending_payments SET status = 'completed' WHERE id = ?;", (pay_id,), commit=True)

    # --- USERS & REFERRALS ---
    def add_user(self, telegram_id: int, full_name: str, invited_by: int = None) -> bool:
        exists = self.execute("SELECT 1 FROM Users WHERE telegram_id = ?;", (telegram_id,), fetchone=True)
        if exists:
            return False
        self.execute(
            "INSERT INTO Users(telegram_id, full_name, balance, invited_by) VALUES(?, ?, 0, ?);",
            (telegram_id, full_name, invited_by),
            commit=True
        )
        if invited_by and invited_by != telegram_id:
            reward = int(self.get_setting("ref_reward", "1000"))
            self.execute("UPDATE Users SET referrals_count = COALESCE(referrals_count, 0) + 1 WHERE telegram_id = ?;", (invited_by,), commit=True)
            if reward > 0:
                self.add_balance(invited_by, reward, method="Referal", description=f"Do'st taklifi ({telegram_id})")
        return True

    def get_user_ref_count(self, user_id: int) -> int:
        res = self.execute("SELECT COALESCE(referrals_count, 0) FROM Users WHERE telegram_id = ?;", (user_id,), fetchone=True)
        return res[0] if res else 0

    def get_balance(self, user_id: int) -> int:
        res = self.execute("SELECT COALESCE(balance, 0) FROM Users WHERE telegram_id = ?;", (user_id,), fetchone=True)
        return res[0] if res else 0

    def add_balance(self, user_id: int, amount: int, method: str = "To'lov", description: str = "Hisob to'ldirildi"):
        self.execute("UPDATE Users SET balance = COALESCE(balance, 0) + ? WHERE telegram_id = ?;", (amount, user_id), commit=True)
        if amount > 0 and method != "Referal":
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.execute(
                "INSERT INTO transactions (user_id, amount, method, description, created_at) VALUES (?, ?, ?, ?, ?);",
                (user_id, amount, method, description, now_str),
                commit=True
            )

    def deduct_balance(self, user_id: int, amount: int) -> bool:
        if self.get_balance(user_id) < amount:
            return False
        self.execute("UPDATE Users SET balance = balance - ? WHERE telegram_id = ?;", (amount, user_id), commit=True)
        return True

    def count_users(self):
        return self.execute("SELECT COUNT(*) FROM Users;", fetchone=True)

    def all_users_id(self):
        return self.execute("SELECT telegram_id FROM Users;", fetchall=True)

    def get_revenue_stats(self):
        today_prefix = datetime.now().strftime("%Y-%m-%d") + "%"
        month_prefix = datetime.now().strftime("%Y-%m") + "%"
        daily = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE ?;", (today_prefix,), fetchone=True)[0]
        monthly = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE ?;", (month_prefix,), fetchone=True)[0]
        total = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions;", fetchone=True)[0]
        by_method = self.execute("SELECT method, COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE ? GROUP BY method;", (month_prefix,), fetchall=True)
        return daily, monthly, total, by_method

    # --- VIP (STANDART / PRO / PREMIUM) ---
    def set_vip(self, user_id: int, days: int, tier: str = "premium"):
        user = self.execute("SELECT vip_until FROM Users WHERE telegram_id = ?;", (user_id,), fetchone=True)
        now = datetime.now()
        if user and user[0]:
            try:
                current_exp = datetime.strptime(user[0], "%Y-%m-%d %H:%M:%S")
                new_exp = (current_exp if current_exp > now else now) + timedelta(days=days)
            except Exception:
                new_exp = now + timedelta(days=days)
        else:
            new_exp = now + timedelta(days=days)
        exp_str = new_exp.strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            "UPDATE Users SET vip_until = ?, vip_tier = ?, rem_7d = 0, rem_1d = 0 WHERE telegram_id = ?;",
            (exp_str, tier, user_id),
            commit=True
        )
        return exp_str

    def get_user_vip(self, user_id: int) -> tuple[bool, str, str]:
        user = self.execute("SELECT vip_until, COALESCE(vip_tier, 'none') FROM Users WHERE telegram_id = ?;", (user_id,), fetchone=True)
        if not user or not user[0]:
            return False, "", "none"
        try:
            exp = datetime.strptime(user[0], "%Y-%m-%d %H:%M:%S")
            if exp > datetime.now():
                return True, user[0], user[1]
        except Exception:
            pass
        return False, "", "none"

    def user_has_tier_access(self, user_id: int, required_tier: str) -> bool:
        is_vip, _, user_tier = self.get_user_vip(user_id)
        if not is_vip:
            return False
        return TIER_LEVELS.get(user_tier, 0) >= TIER_LEVELS.get(required_tier, 1)

    def get_active_vips_for_reminders(self):
        return self.execute(
            "SELECT telegram_id, vip_until, COALESCE(vip_tier, 'standart'), COALESCE(rem_7d, 0), COALESCE(rem_1d, 0) FROM Users WHERE vip_until IS NOT NULL;",
            fetchall=True
        ) or []

    def mark_vip_reminded(self, user_id: int, col: str):
        if col in ("rem_7d", "rem_1d"):
            self.execute(f"UPDATE Users SET {col} = 1 WHERE telegram_id = ?;", (user_id,), commit=True)

    def set_user_discount(self, user_id: int, discount_percent: int):
        self.execute("UPDATE Users SET active_discount = ? WHERE telegram_id = ?;", (discount_percent, user_id), commit=True)

    def get_user_discount(self, user_id: int) -> int:
        res = self.execute("SELECT active_discount FROM Users WHERE telegram_id = ?;", (user_id,), fetchone=True)
        return res[0] if res and res[0] else 0

    # --- PURCHASED MOVIES/SERIES ---
    def add_purchased_movie(self, user_id: int, movie_code: str):
        self.execute("INSERT OR IGNORE INTO purchased_movies (user_id, movie_code) VALUES (?, ?);", (user_id, str(movie_code)), commit=True)

    def has_purchased_movie(self, user_id: int, movie_code: str) -> bool:
        res = self.execute("SELECT 1 FROM purchased_movies WHERE user_id = ? AND movie_code = ?;", (user_id, str(movie_code)), fetchone=True)
        return bool(res)

    def count_user_movies(self, user_id: int) -> int:
        res = self.execute("SELECT COUNT(*) FROM purchased_movies WHERE user_id = ?;", (user_id,), fetchone=True)
        return res[0] if res else 0

    # --- TARIFFS ---
    def add_tariff(self, name: str, tier: str, days: int, price: int):
        self.execute("INSERT INTO tariffs (name, tier, days, price) VALUES (?, ?, ?, ?);", (name, tier, days, price), commit=True)

    def get_tariffs(self):
        return self.execute("SELECT id, name, COALESCE(tier, 'standart'), days, price FROM tariffs ORDER BY price ASC;", fetchall=True)

    def get_tariff_by_id(self, tariff_id: int):
        return self.execute("SELECT id, name, COALESCE(tier, 'standart'), days, price FROM tariffs WHERE id = ?;", (tariff_id,), fetchone=True)

    def delete_tariff(self, tariff_id: int):
        self.execute("DELETE FROM tariffs WHERE id = ?;", (tariff_id,), commit=True)

    # --- PROMOCODES ---
    def add_promocode(self, code: str, promo_type: str, value: int, max_uses: int):
        sql = "INSERT OR REPLACE INTO promocodes (code, promo_type, value, max_uses, used_count) VALUES (?, ?, ?, ?, 0);"
        self.execute(sql, (code.upper(), promo_type, value, max_uses), commit=True)

    def get_all_promocodes(self):
        return self.execute("SELECT code, promo_type, value, max_uses, used_count FROM promocodes;", fetchall=True)

    def delete_promocode(self, code: str):
        self.execute("DELETE FROM promocodes WHERE code = ?;", (code.upper(),), commit=True)

    def redeem_promocode(self, user_id: int, code: str):
        code = code.upper().strip()
        promo = self.execute("SELECT code, promo_type, value, max_uses, used_count FROM promocodes WHERE code = ?;", (code,), fetchone=True)
        if not promo:
            return False, "❌ Bunday promokod mavjud emas!"
        _, promo_type, value, max_uses, used_count = promo
        if used_count >= max_uses:
            return False, "❌ Bu promokodning foydalanish limiti tugagan!"
        already = self.execute("SELECT 1 FROM promo_uses WHERE user_id = ? AND code = ?;", (user_id, code), fetchone=True)
        if already:
            return False, "⚠️ Siz bu promokoddan avval foydalangansiz!"

        self.execute("INSERT INTO promo_uses (user_id, code) VALUES (?, ?);", (user_id, code), commit=True)
        self.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = ?;", (code,), commit=True)

        if promo_type == "vip":
            exp_str = self.set_vip(user_id, value, tier="premium")
            return True, f"🎉 Tabriklaymiz! Promokod orqali sizga <b>{value} kunlik PREMIUM</b> obuna berildi!\n⏳ Muddati: <b>{exp_str}</b> gacha."
        else:
            self.set_user_discount(user_id, value)
            return True, f"🎉 Tabriklaymiz! Promokod orqali keyingi xaridingiz uchun <b>{value}% chegirma</b> faollashtirildi!"

    # --- CHANNELS ---
    def add_channel(self, channel_id: str, title: str, invite_link: str):
        self.execute("INSERT INTO channels (channel_id, title, invite_link) VALUES (?, ?, ?);", (str(channel_id).strip(), title, invite_link.strip()), commit=True)

    def get_channels(self):
        return self.execute("SELECT id, channel_id, title, invite_link FROM channels;", fetchall=True)

    def delete_channel(self, row_id: int):
        self.execute("DELETE FROM channels WHERE id = ?;", (int(row_id),), commit=True)