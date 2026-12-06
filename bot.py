import os
from threading import Thread
from flask import Flask, jsonify, render_template_string
from loader import movie_db, BOT_USERNAME

app = Flask(__name__)

MINI_APP_HTML = """
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Kino Way</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { background: #0d0d12; color: #fff; padding-bottom: 30px; }
    header { position: sticky; top: 0; z-index: 10; background: rgba(13,13,18,0.95); backdrop-filter: blur(10px); padding: 14px 16px; border-bottom: 1px solid #1f1f2b; }
    .logo { font-size: 20px; font-weight: 800; color: #e50914; letter-spacing: 0.5px; margin-bottom: 10px; }
    .logo span { color: #fff; }
    .search { width: 100%; padding: 10px 14px; border-radius: 10px; border: 1px solid #2b2b3b; background: #181822; color: #fff; font-size: 14px; outline: none; }
    .search:focus { border-color: #e50914; }
    .genres { display: flex; gap: 8px; overflow-x: auto; padding: 12px 16px 4px; scrollbar-width: none; }
    .genres::-webkit-scrollbar { display: none; }
    .chip { padding: 6px 14px; border-radius: 20px; background: #1c1c28; color: #bbb; font-size: 13px; white-space: nowrap; cursor: pointer; border: 1px solid #2a2a3a; }
    .chip.active { background: #e50914; color: #fff; border-color: #e50914; font-weight: 600; }
    .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; padding: 14px 16px; }
    .card { background: #161620; border-radius: 12px; overflow: hidden; border: 1px solid #232333; display: flex; flex-direction: column; justify-content: space-between; }
    .poster { height: 110px; background: linear-gradient(135deg, #2a1215, #141428); display: flex; flex-direction: column; justify-content: space-between; padding: 10px; position: relative; }
    .badge { align-self: flex-start; font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px; background: rgba(0,0,0,0.65); }
    .badge.free { color: #2ecc71; border: 1px solid #2ecc71; }
    .badge.paid { color: #f1c40f; border: 1px solid #f1c40f; }
    .quality { align-self: flex-end; font-size: 10px; background: rgba(255,255,255,0.12); padding: 2px 6px; border-radius: 4px; }
    .info { padding: 10px; flex-grow: 1; display: flex; flex-direction: column; justify-content: space-between; }
    .title { font-size: 14px; font-weight: 700; margin-bottom: 6px; line-height: 1.3; }
    .meta { font-size: 11px; color: #9a9ab0; margin-bottom: 10px; line-height: 1.4; }
    .btn { width: 100%; padding: 9px; border: none; border-radius: 8px; background: #e50914; color: #fff; font-weight: 700; font-size: 13px; cursor: pointer; }
    .btn:active { opacity: 0.85; }
    .empty { text-align: center; color: #888; padding: 40px 20px; grid-column: 1 / -1; }
  </style>
</head>
<body>
  <header>
    <div class="logo">KINO<span>WAY</span> 🎬</div>
    <input id="searchInput" class="search" type="text" placeholder="🔎 Kino nomi yoki kodi..." />
  </header>

  <div class="genres" id="genres">
    <div class="chip active" data-g="">Hammasi</div>
    <div class="chip" data-g="jangari">Jangari</div>
    <div class="chip" data-g="fantastika">Fantastika</div>
    <div class="chip" data-g="komediya">Komediya</div>
    <div class="chip" data-g="drama">Drama</div>
    <div class="chip" data-g="qo'rqinchli">Qo'rqinchli</div>
  </div>

  <div class="grid" id="grid">
    <div class="empty">Yuklanmoqda...</div>
  </div>

  <script>
    const tg = window.Telegram.WebApp;
    tg.expand();
    const BOT_USER = "{{ bot_username }}";
    let allMovies = [];
    let activeGenre = "";

    async function loadMovies() {
      const res = await fetch("/api/movies");
      allMovies = await res.json();
      render();
    }

    function render() {
      const q = document.getElementById("searchInput").value.toLowerCase().trim();
      const grid = document.getElementById("grid");
      const filtered = allMovies.filter(m => {
        const matchQ = !q || m.title.toLowerCase().includes(q) || m.code.toLowerCase().includes(q);
        const matchG = !activeGenre || m.genre.toLowerCase().includes(activeGenre);
        return matchQ && matchG;
      });

      if (!filtered.length) {
        grid.innerHTML = '<div class="empty">🔍 Kino topilmadi</div>';
        return;
      }

      grid.innerHTML = filtered.map(m => `
        <div class="card">
          <div class="poster">
            <span class="badge ${m.is_paid ? 'paid' : 'free'}">
              ${m.is_paid ? m.price.toLocaleString() + " so'm" : "BEPUL"}
            </span>
            <span class="quality">${m.quality}</span>
          </div>
          <div class="info">
            <div>
              <div class="title">${m.title}</div>
              <div class="meta">📆 ${m.year} • 🔢 ${m.code}<br>🎭 ${m.genre} • 📥 ${m.downloads}</div>
            </div>
            <button class="btn" onclick="watchMovie('${m.code}')">▶️ Tomosha qilish</button>
          </div>
        </div>
      `).join("");
    }

    function watchMovie(code) {
      const url = `https://t.me/${BOT_USER}?start=movie_${code}`;
      tg.openTelegramLink(url);
      tg.close();
    }

    document.getElementById("searchInput").addEventListener("input", render);
    document.querySelectorAll(".chip").forEach(el => {
      el.addEventListener("click", () => {
        document.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
        el.classList.add("active");
        activeGenre = el.dataset.g;
        render();
      });
    });

    loadMovies();
  </script>
</body>
</html>
"""


@app.route("/")
def home():
    return "Kino Way Bot is running 24/7!"


@app.route("/app")
def mini_app():
    return render_template_string(MINI_APP_HTML, bot_username=BOT_USERNAME.lstrip("@").strip())


@app.route("/api/movies")
def api_movies():
    rows = movie_db.execute(
        """
        SELECT title, code, is_paid, price, COALESCE(downloads, 0),
               COALESCE(quality, 'HD'), COALESCE(year, '2026'), COALESCE(genre, '#jangari')
        FROM movies
        ORDER BY downloads DESC, id DESC
        LIMIT 100;
        """,
        fetchall=True
    ) or []
    data = [
        {
            "title": r[0],
            "code": r[1],
            "is_paid": r[2],
            "price": r[3],
            "downloads": r[4],
            "quality": r[5],
            "year": r[6],
            "genre": r[7],
        }
        for r in rows
    ]
    return jsonify(data)


def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()