import os
import random
from datetime import datetime, timedelta
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

TIER_LEVELS = {
    "free": 0,
    "standart": 1,
    "pro": 2,
    "premium": 3
}


class BasePostgresDB:
    def __init__(self):
        self.dsn = os.getenv("DATABASE_URL") or DATABASE_URL
        if not self.dsn:
            raise ValueError("❌ DATABASE_URL topilmadi! .env va Render Environment'ga DATABASE_URL ni qo'shing.")

    def execute(self, sql: str, parameters: tuple = (), fetchone=False, fetchall=False, commit=False):
        if parameters is None:
            parameters = ()
        conn = psycopg2.connect(self.dsn)
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, parameters)
                data = None
                if fetchall:
                    data = cursor.fetchall()
                elif fetchone:
                    data = cursor.fetchone()
                if commit:
                    conn.commit()
                return data
        finally:
            conn.close()


class MovieDatabase(BasePostgresDB):
    def __init__(self, path_to_db="movies.db"):
        super().__init__()
        self.create_tables()

    def create_tables(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id SERIAL PRIMARY KEY,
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

        self.execute("""
        CREATE TABLE IF NOT EXISTS series (
            id SERIAL PRIMARY KEY,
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

        self.execute("""
        CREATE TABLE IF NOT EXISTS episodes (
            id SERIAL PRIMARY KEY,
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
        INSERT INTO movies (
            title, video_id, language, code, is_paid, price, downloads,
            tier, free_until, country, quality, year, genre, duration
        )
        VALUES (%s, %s, %s, %s, %s, %s, 0, %s, NULL, %s, %s, %s, %s, %s)
        ON CONFLICT (code) DO UPDATE SET
            title = EXCLUDED.title,
            video_id = EXCLUDED.video_id,
            language = EXCLUDED.language,
            is_paid = EXCLUDED.is_paid,
            price = EXCLUDED.price,
            tier = EXCLUDED.tier,
            free_until = NULL,
            country = EXCLUDED.country,
            quality = EXCLUDED.quality,
            year = EXCLUDED.year,
            genre = EXCLUDED.genre,
            duration = EXCLUDED.duration;
        """
        self.execute(
            sql,
            (title, video_id, language, code, is_paid, price, tier, country, quality, year, genre, duration),
            commit=True
        )

    def get_next_movie_code(self) -> str:
        res = self.execute(
            "SELECT MAX(CAST(code AS INTEGER)) FROM movies WHERE code ~ '^[0-9]+$';",
            fetchone=True
        )
        last_code = res[0] if res and res[0] else 100
        return str(last_code + 1)

    def get_movie_by_code(self, code: str):
        sql = """
        SELECT
            title, video_id, language, code, is_paid, price,
            COALESCE(downloads, 0), COALESCE(tier, 'standart'), free_until,
            COALESCE(country, '#AQSH'), COALESCE(quality, 'Full HD (720p)'),
            COALESCE(year, '2026 yil'), COALESCE(genre, '#jangari'), COALESCE(duration, '')
        FROM movies WHERE code = %s;
        """
        return self.execute(sql, (code,), fetchone=True)

    def increment_downloads(self, code: str):
        self.execute("UPDATE movies SET downloads = COALESCE(downloads, 0) + 1 WHERE code = %s;", (code,), commit=True)

    def get_top_movies(self, limit: int = 10):
        return self.execute(
            "SELECT title, code, is_paid, price, COALESCE(downloads, 0) FROM movies ORDER BY downloads DESC, id DESC LIMIT %s;",
            (limit,),
            fetchall=True
        )

    def get_random_movie(self):
        return self.execute("SELECT code FROM movies ORDER BY RANDOM() LIMIT 1;", fetchone=True)

    def get_all_movies(self):
        return self.execute(
            "SELECT title, code, is_paid, price, COALESCE(downloads, 0) FROM movies ORDER BY downloads DESC, id DESC;",
            fetchall=True
        )

    def search_movies_by_title(self, query: str, limit: int = 10):
        sql = """
        SELECT title, code, is_paid, price, COALESCE(downloads, 0)
        FROM movies
        WHERE title ILIKE %s
        ORDER BY downloads DESC, id DESC
        LIMIT %s;
        """
        return self.execute(sql, (f"%{query}%", limit), fetchall=True)

    def get_movies_by_genre(self, genre: str, limit: int = 15):
        sql = """
        SELECT title, code, is_paid, price, COALESCE(downloads, 0)
        FROM movies
        WHERE genre ILIKE %s
        ORDER BY downloads DESC, id DESC
        LIMIT %s;
        """
        return self.execute(sql, (f"%{genre}%", limit), fetchall=True)

    def delete_movie_by_code(self, code: str):
        self.execute("DELETE FROM movies WHERE code = %s;", (code,), commit=True)

    def update_movie_price(self, code: str, price: int, is_paid: int = 1):
        self.execute("UPDATE movies SET price = %s, is_paid = %s, free_until = NULL WHERE code = %s;", (price, is_paid, code), commit=True)

    def set_movie_temp_free(self, code: str, days: int):
        exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        self.execute("UPDATE movies SET free_until = %s WHERE code = %s;", (exp, code), commit=True)
        return exp

    # --- SERIES ---
    def add_series(self, title: str, language: str, code: str, tier: str, is_paid: int, price: int, allow_single_buy: int):
        sql = """
        INSERT INTO series (title, language, code, tier, is_paid, price, allow_single_buy, downloads)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 0)
        ON CONFLICT (code) DO UPDATE SET
            title = EXCLUDED.title,
            language = EXCLUDED.language,
            tier = EXCLUDED.tier,
            is_paid = EXCLUDED.is_paid,
            price = EXCLUDED.price,
            allow_single_buy = EXCLUDED.allow_single_buy;
        """
        self.execute(sql, (title, language, code, tier, is_paid, price, allow_single_buy), commit=True)

    def get_series_by_code(self, code: str):
        sql = "SELECT title, language, code, tier, is_paid, price, allow_single_buy, free_until, COALESCE(downloads, 0) FROM series WHERE code = %s;"
        return self.execute(sql, (code,), fetchone=True)

    def get_all_series(self):
        return self.execute("SELECT title, code, tier, is_paid, price, COALESCE(downloads, 0) FROM series ORDER BY id DESC;", fetchall=True)

    def delete_series(self, code: str):
        self.execute("DELETE FROM episodes WHERE series_code = %s;", (code,), commit=True)
        self.execute("DELETE FROM series WHERE code = %s;", (code,), commit=True)

    def add_episode(self, series_code: str, video_id: str) -> int:
        res = self.execute("SELECT MAX(episode_num) FROM episodes WHERE series_code = %s;", (series_code,), fetchone=True)
        next_num = (res[0] or 0) + 1
        self.execute("INSERT INTO episodes (series_code, episode_num, video_id) VALUES (%s, %s, %s);", (series_code, next_num, video_id), commit=True)
        return next_num

    def get_episodes(self, series_code: str):
        return self.execute("SELECT episode_num, video_id FROM episodes WHERE series_code = %s ORDER BY episode_num ASC;", (series_code,), fetchall=True)

    def get_episode(self, series_code: str, episode_num: int):
        return self.execute("SELECT episode_num, video_id FROM episodes WHERE series_code = %s AND episode_num = %s;", (series_code, episode_num), fetchone=True)

    def increment_series_downloads(self, code: str):
        self.execute("UPDATE series SET downloads = COALESCE(downloads, 0) + 1 WHERE code = %s;", (code,), commit=True)


class Database(BasePostgresDB):
    def __init__(self, path_to_db="main.db"):
        super().__init__()
        self.init_all_tables()

    def init_all_tables(self):
        self.create_table_users()
        self.create_table_purchased()
        self.create_table_tariffs()
        self.create_table_promocodes()
        self.create_table_channels()
        self.create_table_transactions()
        self.create_table_settings()
        self.create_table_pending_payments()

    def create_table_settings(self):
        self.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);", commit=True)
        if not self.get_setting("ref_reward"):
            self.set_setting("ref_reward", "1000")

    def set_setting(self, key: str, value: str):
        self.execute(
            "INSERT INTO settings (key, value) VALUES (%s, %s) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;",
            (key, str(value)),
            commit=True
        )

    def get_setting(self, key: str, default: str = "") -> str:
        res = self.execute("SELECT value FROM settings WHERE key = %s;", (key,), fetchone=True)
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
            telegram_id BIGINT UNIQUE,
            balance INTEGER DEFAULT 0,
            vip_until TEXT DEFAULT NULL,
            vip_tier TEXT DEFAULT 'none',
            active_discount INTEGER DEFAULT 0,
            invited_by BIGINT DEFAULT NULL,
            referrals_count INTEGER DEFAULT 0,
            rem_7d INTEGER DEFAULT 0,
            rem_1d INTEGER DEFAULT 0
        );
        """, commit=True)

    def create_table_purchased(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS purchased_movies (
            id SERIAL PRIMARY KEY,
            user_id BIGINT,
            movie_code TEXT,
            UNIQUE(user_id, movie_code)
        );
        """, commit=True)

    def create_table_tariffs(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS tariffs (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            tier TEXT DEFAULT 'standart',
            days INTEGER NOT NULL,
            price INTEGER NOT NULL
        );
        """, commit=True)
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
            user_id BIGINT,
            code TEXT,
            UNIQUE(user_id, code)
        );
        """, commit=True)

    def create_table_channels(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS channels (
            id SERIAL PRIMARY KEY,
            channel_id TEXT,
            title TEXT,
            invite_link TEXT
        );
        """, commit=True)

    def create_table_transactions(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id SERIAL PRIMARY KEY,
            user_id BIGINT,
            amount INTEGER,
            method TEXT,
            description TEXT,
            created_at TEXT
        );
        """, commit=True)

    def create_table_pending_payments(self):
        self.execute("""
        CREATE TABLE IF NOT EXISTS pending_payments (
            id SERIAL PRIMARY KEY,
            user_id BIGINT,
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
        self.execute("UPDATE pending_payments SET status = 'expired' WHERE status = 'pending' AND expires_at < %s;", (now_str,), commit=True)
        active = {r[0] for r in (self.execute("SELECT unique_amount FROM pending_payments WHERE status = 'pending';", fetchall=True) or [])}
        unique_amt = base_amount + random.randint(1, 99)
        while unique_amt in active:
            unique_amt = base_amount + random.randint(1, 199)
        exp_str = (now + timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
        self.execute(
            "INSERT INTO pending_payments (user_id, base_amount, unique_amount, expires_at, status) VALUES (%s, %s, %s, %s, 'pending');",
            (user_id, base_amount, unique_amt, exp_str),
            commit=True
        )
        return unique_amt

    def find_pending_payment(self, unique_amount: int):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.execute(
            "SELECT id, user_id, base_amount FROM pending_payments WHERE unique_amount = %s AND status = 'pending' AND expires_at >= %s ORDER BY id DESC LIMIT 1;",
            (unique_amount, now_str),
            fetchone=True
        )

    def complete_pending_payment(self, pay_id: int):
        self.execute("UPDATE pending_payments SET status = 'completed' WHERE id = %s;", (pay_id,), commit=True)

    # --- USERS & REFERRALS ---
    def add_user(self, telegram_id: int, full_name: str, invited_by: int = None) -> bool:
        exists = self.execute("SELECT 1 FROM Users WHERE telegram_id = %s;", (telegram_id,), fetchone=True)
        if exists:
            return False
        self.execute(
            "INSERT INTO Users(telegram_id, full_name, balance, invited_by) VALUES(%s, %s, 0, %s);",
            (telegram_id, full_name, invited_by),
            commit=True
        )
        if invited_by and invited_by != telegram_id:
            reward = int(self.get_setting("ref_reward", "1000"))
            self.execute("UPDATE Users SET referrals_count = COALESCE(referrals_count, 0) + 1 WHERE telegram_id = %s;", (invited_by,), commit=True)
            if reward > 0:
                self.add_balance(invited_by, reward, method="Referal", description=f"Do'st taklifi ({telegram_id})")
        return True

    def get_user_ref_count(self, user_id: int) -> int:
        res = self.execute("SELECT COALESCE(referrals_count, 0) FROM Users WHERE telegram_id = %s;", (user_id,), fetchone=True)
        return res[0] if res else 0

    def get_balance(self, user_id: int) -> int:
        res = self.execute("SELECT COALESCE(balance, 0) FROM Users WHERE telegram_id = %s;", (user_id,), fetchone=True)
        return res[0] if res else 0

    def add_balance(self, user_id: int, amount: int, method: str = "To'lov", description: str = "Hisob to'ldirildi"):
        self.execute("UPDATE Users SET balance = COALESCE(balance, 0) + %s WHERE telegram_id = %s;", (amount, user_id), commit=True)
        if amount > 0 and method != "Referal":
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.execute(
                "INSERT INTO transactions (user_id, amount, method, description, created_at) VALUES (%s, %s, %s, %s, %s);",
                (user_id, amount, method, description, now_str),
                commit=True
            )

    def deduct_balance(self, user_id: int, amount: int) -> bool:
        if self.get_balance(user_id) < amount:
            return False
        self.execute("UPDATE Users SET balance = balance - %s WHERE telegram_id = %s;", (amount, user_id), commit=True)
        return True

    def count_users(self):
        return self.execute("SELECT COUNT(*) FROM Users;", fetchone=True)

    def all_users_id(self):
        return self.execute("SELECT telegram_id FROM Users;", fetchall=True)

    def get_revenue_stats(self):
        today_prefix = datetime.now().strftime("%Y-%m-%d") + "%"
        month_prefix = datetime.now().strftime("%Y-%m") + "%"
        daily = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE %s;", (today_prefix,), fetchone=True)[0]
        monthly = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE %s;", (month_prefix,), fetchone=True)[0]
        total = self.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions;", fetchone=True)[0]
        by_method = self.execute("SELECT method, COALESCE(SUM(amount), 0) FROM transactions WHERE created_at LIKE %s GROUP BY method;", (month_prefix,), fetchall=True)
        return daily, monthly, total, by_method

    # --- VIP (STANDART / PRO / PREMIUM) ---
    def set_vip(self, user_id: int, days: int, tier: str = "premium"):
        user = self.execute("SELECT vip_until FROM Users WHERE telegram_id = %s;", (user_id,), fetchone=True)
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
            "UPDATE Users SET vip_until = %s, vip_tier = %s, rem_7d = 0, rem_1d = 0 WHERE telegram_id = %s;",
            (exp_str, tier, user_id),
            commit=True
        )
        return exp_str

    def get_user_vip(self, user_id: int) -> tuple[bool, str, str]:
        user = self.execute("SELECT vip_until, COALESCE(vip_tier, 'none') FROM Users WHERE telegram_id = %s;", (user_id,), fetchone=True)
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
            self.execute(f"UPDATE Users SET {col} = 1 WHERE telegram_id = %s;", (user_id,), commit=True)

    def set_user_discount(self, user_id: int, discount_percent: int):
        self.execute("UPDATE Users SET active_discount = %s WHERE telegram_id = %s;", (discount_percent, user_id), commit=True)

    def get_user_discount(self, user_id: int) -> int:
        res = self.execute("SELECT active_discount FROM Users WHERE telegram_id = %s;", (user_id,), fetchone=True)
        return res[0] if res and res[0] else 0

    # --- PURCHASED MOVIES/SERIES ---
    def add_purchased_movie(self, user_id: int, movie_code: str):
        self.execute(
            "INSERT INTO purchased_movies (user_id, movie_code) VALUES (%s, %s) ON CONFLICT (user_id, movie_code) DO NOTHING;",
            (user_id, str(movie_code)),
            commit=True
        )

    def has_purchased_movie(self, user_id: int, movie_code: str) -> bool:
        res = self.execute("SELECT 1 FROM purchased_movies WHERE user_id = %s AND movie_code = %s;", (user_id, str(movie_code)), fetchone=True)
        return bool(res)

    def count_user_movies(self, user_id: int) -> int:
        res = self.execute("SELECT COUNT(*) FROM purchased_movies WHERE user_id = %s;", (user_id,), fetchone=True)
        return res[0] if res else 0

    # --- TARIFFS ---
    def add_tariff(self, name: str, tier: str, days: int, price: int):
        self.execute("INSERT INTO tariffs (name, tier, days, price) VALUES (%s, %s, %s, %s);", (name, tier, days, price), commit=True)

    def get_tariffs(self):
        return self.execute("SELECT id, name, COALESCE(tier, 'standart'), days, price FROM tariffs ORDER BY price ASC;", fetchall=True)

    def get_tariff_by_id(self, tariff_id: int):
        return self.execute("SELECT id, name, COALESCE(tier, 'standart'), days, price FROM tariffs WHERE id = %s;", (tariff_id,), fetchone=True)

    def delete_tariff(self, tariff_id: int):
        self.execute("DELETE FROM tariffs WHERE id = %s;", (tariff_id,), commit=True)

    # --- PROMOCODES ---
    def add_promocode(self, code: str, promo_type: str, value: int, max_uses: int):
        sql = """
        INSERT INTO promocodes (code, promo_type, value, max_uses, used_count)
        VALUES (%s, %s, %s, %s, 0)
        ON CONFLICT (code) DO UPDATE SET
            promo_type = EXCLUDED.promo_type,
            value = EXCLUDED.value,
            max_uses = EXCLUDED.max_uses,
            used_count = 0;
        """
        self.execute(sql, (code.upper(), promo_type, value, max_uses), commit=True)

    def get_all_promocodes(self):
        return self.execute("SELECT code, promo_type, value, max_uses, used_count FROM promocodes;", fetchall=True)

    def delete_promocode(self, code: str):
        self.execute("DELETE FROM promocodes WHERE code = %s;", (code.upper(),), commit=True)

    def redeem_promocode(self, user_id: int, code: str):
        code = code.upper().strip()
        promo = self.execute("SELECT code, promo_type, value, max_uses, used_count FROM promocodes WHERE code = %s;", (code,), fetchone=True)
        if not promo:
            return False, "❌ Bunday promokod mavjud emas!"
        _, promo_type, value, max_uses, used_count = promo
        if used_count >= max_uses:
            return False, "❌ Bu promokodning foydalanish limiti tugagan!"
        already = self.execute("SELECT 1 FROM promo_uses WHERE user_id = %s AND code = %s;", (user_id, code), fetchone=True)
        if already:
            return False, "⚠️ Siz bu promokoddan avval foydalangansiz!"

        self.execute("INSERT INTO promo_uses (user_id, code) VALUES (%s, %s);", (user_id, code), commit=True)
        self.execute("UPDATE promocodes SET used_count = used_count + 1 WHERE code = %s;", (code,), commit=True)

        if promo_type == "vip":
            exp_str = self.set_vip(user_id, value, tier="premium")
            return True, f"🎉 Tabriklaymiz! Promokod orqali sizga <b>{value} kunlik PREMIUM</b> obuna berildi!\n⏳ Muddati: <b>{exp_str}</b> gacha."
        else:
            self.set_user_discount(user_id, value)
            return True, f"🎉 Tabriklaymiz! Promokod orqali keyingi xaridingiz uchun <b>{value}% chegirma</b> faollashtirildi!"

    # --- CHANNELS ---
    def add_channel(self, channel_id: str, title: str, invite_link: str):
        self.execute("INSERT INTO channels (channel_id, title, invite_link) VALUES (%s, %s, %s);", (str(channel_id), title, invite_link), commit=True)

    def get_channels(self):
        return self.execute("SELECT id, channel_id, title, invite_link FROM channels;", fetchall=True)

    def delete_channel(self, row_id: int):
        self.execute("DELETE FROM channels WHERE id = %s;", (int(row_id),), commit=True)