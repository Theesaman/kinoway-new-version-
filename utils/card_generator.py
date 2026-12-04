import io
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def _get_font(size: int, bold: bool = False):
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in font_candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()

def _draw_dotted_line(draw, x1, x2, y, color=(150, 155, 165), dot_r=2, gap=10):
    x = x1
    while x <= x2:
        draw.ellipse([x - dot_r, y - dot_r, x + dot_r, y + dot_r], fill=color)
        x += gap

def _draw_barcode(draw, cx, y_top, height, seed_val):
    rng = random.Random(seed_val)
    bars = []
    total_w = 0
    for _ in range(36):
        w = rng.choice([2, 3, 5, 7])
        gap = rng.choice([2, 3, 4])
        bars.append((w, gap))
        total_w += w + gap
    x = cx - total_w // 2
    for w, gap in bars:
        draw.rectangle([x, y_top, x + w, y_top + height], fill=(35, 38, 42))
        x += w + gap

def generate_payment_card(
    amount: int,
    card_number: str,
    card_holder: str,
    bot_username: str = "kino_way_bot",
    service_name: str = "Hisobni to'ldirish",
    order_id: int = None
) -> bytes:
    """
    16:9 formatdagi (1280x720) chiroyli oq chek (Receipt) dizaynida to'lov rasmini yaratadi.
    """
    W, H = 1280, 720
    bg_color = (162, 194, 242)  # Yumshoq moviy fon
    img = Image.new("RGBA", (W, H), bg_color + (255,))

    # Chek o'lchamlari (markazda)
    rw, rh = 440, 620
    rx = (W - rw) // 2
    ry = (H - rh) // 2

    # Arra tishli (zigzag) chek poligonini qurish
    tooth_w = 20
    tooth_h = 10
    points = []
    # Yuqori tishlar (chapdan o'ngga)
    x = rx
    while x < rx + rw:
        points.append((x, ry))
        points.append((min(x + tooth_w // 2, rx + rw), ry + tooth_h))
        x += tooth_w
    points.append((rx + rw, ry))

    # O'ng tomon pastga
    points.append((rx + rw, ry + rh))

    # Pastki tishlar (o'ngdan chapga)
    x = rx + rw
    while x > rx:
        points.append((x, ry + rh))
        points.append((max(x - tooth_w // 2, rx), ry + rh - tooth_h))
        x -= tooth_w
    points.append((rx, ry + rh))

    # Yumshoq soya (drop shadow)
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer)
    shadow_pts = [(px, py + 10) for px, py in points]
    sdraw.polygon(shadow_pts, fill=(40, 65, 110, 85))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, shadow_layer)

    # Oq chek qog'ozi
    paper_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(paper_layer)
    pdraw.polygon(points, fill=(252, 253, 255, 255))
    img = Image.alpha_composite(img, paper_layer)

    draw = ImageDraw.Draw(img)
    cx = W // 2
    left_x = rx + 34
    right_x = rx + rw - 34

    # Shriftlar
    f_receipt = _get_font(34, bold=False)
    f_brand = _get_font(32, bold=True)
    f_stars = _get_font(22, bold=True)
    f_section = _get_font(19, bold=True)
    f_text = _get_font(18, bold=False)
    f_total_lbl = _get_font(26, bold=False)
    f_total_val = _get_font(28, bold=True)
    f_bot = _get_font(15, bold=False)

    dark = (42, 46, 54)
    muted = (85, 92, 104)
    accent = (20, 24, 30)

    # 1. Sarlavha
    draw.text((cx, ry + 48), "RECEIPT", fill=dark, font=f_receipt, anchor="mm")
    draw.text((cx, ry + 92), "KINO WAY MOVIE", fill=dark, font=f_brand, anchor="mm")
    draw.text((cx, ry + 124), "* * *", fill=muted, font=f_stars, anchor="mm")

    _draw_dotted_line(draw, left_x, right_x, ry + 148)

    # 2. Karta ma'lumotlari
    draw.text((left_x, ry + 170), "KARTAGA TO'LOV (UZCARD)", fill=dark, font=f_section)
    draw.text((left_x, ry + 202), f"Karta: {card_number}", fill=dark, font=f_text)
    draw.text((left_x, ry + 230), f"Egasi: {card_holder}", fill=dark, font=f_text)

    _draw_dotted_line(draw, left_x, right_x, ry + 272)

    # 3. Xizmat va Buyurtma ID
    oid = order_id if order_id is not None else random.randint(10000, 99999)
    draw.text((left_x, ry + 292), f"Xizmat: {service_name}", fill=dark, font=f_text)
    draw.text((left_x, ry + 320), f"Bot: @{bot_username}", fill=dark, font=f_text)
    draw.text((left_x, ry + 348), f"Buyurtma ID: #{oid}", fill=dark, font=f_text)

    _draw_dotted_line(draw, left_x, right_x, ry + 390)

    # 4. Total (Aniq summa)
    amt_str = f"{amount:,} so'm".replace(",", " ")
    draw.text((left_x, ry + 425), "Total:", fill=dark, font=f_total_lbl, anchor="lm")
    draw.text((right_x, ry + 425), amt_str, fill=accent, font=f_total_val, anchor="rm")

    _draw_dotted_line(draw, left_x, right_x, ry + 462)

    # 5. Shtrix-kod (Barcode) va yulduzchalar
    _draw_barcode(draw, cx, ry + 485, height=64, seed_val=oid + amount)
    draw.text((cx, ry + 572), "* * *", fill=muted, font=f_stars, anchor="mm")

    out = img.convert("RGB")
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()
