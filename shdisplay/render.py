"""Draws layout A (three columns + door status bar) as a 1-bit 800x480 image.

Works with Pillow 5.4 (Raspbian Buster) as well as current Pillow.
"""
import math
import os
from datetime import timedelta

from PIL import Image, ImageDraw, ImageFont

from .sources.weather import describe

W, H = 800, 480
BLACK, WHITE = 0, 255
PAD = 28
LINE = 3
HEADER_H = 62
FOOTER_H = 54
COL_W = (W - 2 * LINE) // 3

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WEEKDAYS_SHORT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
_fonts = {}


def font(weight, size):
    key = (weight, size)
    if key not in _fonts:
        name = {"regular": "Inter-Regular.ttf", "semi": "Inter-SemiBold.ttf",
                "bold": "Inter-ExtraBold.ttf"}[weight]
        _fonts[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _fonts[key]


# ---------------------------------------------------------------- text helpers

def text_width(draw, text, f):
    if hasattr(draw, "textbbox"):
        b = draw.textbbox((0, 0), text, font=f)
        return b[2] - b[0]
    return draw.textsize(text, font=f)[0]


def text(draw, xy, s, f, fill=BLACK, align="left", width=None):
    x, y = xy
    if align == "right":
        x = x - text_width(draw, s, f)
    elif align == "center" and width:
        x = x + (width - text_width(draw, s, f)) // 2
    draw.text((x, y), s, font=f, fill=fill)


def label(draw, xy, s, fill=BLACK):
    """Small uppercase section label with letter spacing."""
    f = font("semi", 16)
    x, y = xy
    for ch in s.upper():
        draw.text((x, y), ch, font=f, fill=fill)
        x += text_width(draw, ch, f) + 1.5


def fit(draw, s, weight, size, max_width, min_size=12):
    """Largest font size <= size at which s fits into max_width."""
    while size > min_size and text_width(draw, s, font(weight, size)) > max_width:
        size -= 1
    return font(weight, size)


def ellipsize(draw, s, f, max_width):
    if text_width(draw, s, f) <= max_width:
        return s
    while s and text_width(draw, s + "…", f) > max_width:
        s = s[:-1]
    return s.rstrip(", ") + "…"


def temp(t):
    if t is None:
        return "–"
    v = int(round(t))
    return ("−%d°" % -v) if v < 0 else ("%d°" % v)


# ---------------------------------------------------------------- icons
# All icons are drawn in a box of size s at (x, y), stroke width w.

def _cloud_shapes(x, y, s, grow):
    """Circles/rect whose union forms a cloud, in a box of size s; grown by `grow` px."""
    g = grow
    u = s / 48.0
    circles = [(x + 15 * u, y + 28 * u, 9 * u), (x + 25 * u, y + 21 * u, 11 * u),
               (x + 35 * u, y + 28 * u, 8 * u)]
    rect = (x + 15 * u, y + 28 * u, x + 35 * u, y + 36 * u)
    return ([(cx - r - g, cy - r - g, cx + r + g, cy + r + g) for cx, cy, r in circles],
            (rect[0], rect[1] - g, rect[2], rect[3] + g))


def _cloud(draw, x, y, s, w, fg, bg):
    outer, rect_o = _cloud_shapes(x, y, s, w / 2.0)
    inner, rect_i = _cloud_shapes(x, y, s, -w / 2.0)
    for e in outer:
        draw.ellipse(e, fill=fg)
    draw.rectangle(rect_o, fill=fg)
    for e in inner:
        draw.ellipse(e, fill=bg)
    draw.rectangle(rect_i, fill=bg)


def _sun(draw, cx, cy, r, ray_in, ray_out, w, fg, bg):
    draw.ellipse((cx - r - w / 2.0, cy - r - w / 2.0, cx + r + w / 2.0, cy + r + w / 2.0), fill=fg)
    draw.ellipse((cx - r + w / 2.0, cy - r + w / 2.0, cx + r - w / 2.0, cy + r - w / 2.0), fill=bg)
    for i in range(8):
        a = i * math.pi / 4
        draw.line((cx + ray_in * math.cos(a), cy + ray_in * math.sin(a),
                   cx + ray_out * math.cos(a), cy + ray_out * math.sin(a)), fill=fg, width=int(w))


def weather_icon(draw, kind, x, y, s, fg=BLACK, bg=WHITE):
    u = s / 48.0
    w = max(2, round(3 * u))
    if kind == "sun":
        _sun(draw, x + 24 * u, y + 24 * u, 8 * u, 13 * u, 19 * u, w, fg, bg)
    elif kind == "partly":
        _sun(draw, x + 32 * u, y + 16 * u, 6 * u, 10 * u, 14 * u, w, fg, bg)
        _cloud(draw, x - 4 * u, y + 4 * u, s, w, fg, bg)
    elif kind == "fog":
        for i, yy in enumerate((16, 24, 32)):
            x0 = 8 if i != 1 else 12
            draw.line((x + x0 * u, y + yy * u, x + (40 - (x0 - 8)) * u, y + yy * u), fill=fg, width=w)
    elif kind in ("rain", "snow", "thunder"):
        _cloud(draw, x, y - 6 * u, s, w, fg, bg)
        if kind == "rain":
            for xx in (18, 26, 34):
                draw.line((x + xx * u, y + 36 * u, x + (xx - 3) * u, y + 44 * u), fill=fg, width=w)
        elif kind == "snow":
            for xx in (17, 25, 33):
                r = 2.2 * u
                cy = y + (40 if xx != 25 else 44) * u
                draw.ellipse((x + xx * u - r, cy - r, x + xx * u + r, cy + r), fill=fg)
        else:
            draw.polygon([(x + 27 * u, y + 30 * u), (x + 19 * u, y + 40 * u), (x + 25 * u, y + 40 * u),
                          (x + 21 * u, y + 48 * u), (x + 31 * u, y + 37 * u), (x + 25 * u, y + 37 * u)],
                         fill=fg)
    elif kind == "cloud":
        _cloud(draw, x, y, s, w, fg, bg)
    else:
        text(draw, (x, y), "?", font("bold", int(s * 0.8)), fill=fg)


def bin_icon(draw, x, y, s, fg=BLACK):
    u = s / 48.0
    w = max(2, round(3 * u))
    draw.line((x + 10 * u, y + 14 * u, x + 38 * u, y + 14 * u), fill=fg, width=w)
    draw.line([(x + 18 * u, y + 14 * u), (x + 18 * u, y + 9 * u), (x + 30 * u, y + 9 * u),
               (x + 30 * u, y + 14 * u)], fill=fg, width=w)
    draw.line([(x + 13 * u, y + 14 * u), (x + 15 * u, y + 40 * u), (x + 33 * u, y + 40 * u),
               (x + 35 * u, y + 14 * u)], fill=fg, width=w)
    for xx in (20, 28):
        draw.line((x + xx * u, y + 20 * u, x + xx * u, y + 34 * u), fill=fg, width=w)


def warn_icon(draw, x, y, s, fg=WHITE, bg=BLACK):
    u = s / 48.0
    draw.polygon([(x + 24 * u, y + 4 * u), (x + 46 * u, y + 44 * u), (x + 2 * u, y + 44 * u)], fill=fg)
    draw.rectangle((x + 22 * u, y + 17 * u, x + 26 * u, y + 32 * u), fill=bg)
    draw.rectangle((x + 22 * u, y + 36 * u, x + 26 * u, y + 40 * u), fill=bg)


# ---------------------------------------------------------------- sections

def _header(draw, data):
    now = data.now
    title = "%s, %d. %s" % (WEEKDAYS[now.weekday()], now.day, MONTHS[now.month - 1])
    text(draw, (PAD, 14), title, font("bold", 26))
    status = "Stand %s" % now.strftime("%H:%M")
    if data.errors:
        status = "ohne " + ", ".join(data.errors) + " · " + status
    text(draw, (W - PAD, 22), status, font("regular", 16), align="right")
    draw.rectangle((0, HEADER_H - LINE, W, HEADER_H - 1), fill=BLACK)


def _outside(draw, data, x0, y0, x1, y1):
    x = x0 + PAD
    label(draw, (x, y0 + 18), "Draußen")
    t = data.outside_temp
    text(draw, (x - 6, y0 + 36), temp(t), fit(draw, temp(t), "bold", 132, x1 - x - PAD + 6))
    if data.current_code is not None:
        kind, desc = describe(data.current_code)
        weather_icon(draw, kind, x, y0 + 196, 44)
        text(draw, (x + 54, y0 + 203), desc, font("semi", 22))
    today = next((fc for fc in data.forecast if fc.day == data.now.date()), None)
    if today:
        text(draw, (x, y0 + 256), "Tief %s · Hoch %s" % (temp(today.t_min), temp(today.t_max)),
             font("regular", 18))


def _forecast(draw, data, x0, y0, x1, y1):
    x = x0 + PAD
    label(draw, (x, y0 + 18), "Vorhersage")
    y = y0 + 54
    today = data.now.date()
    upcoming = [fc for fc in data.forecast if fc.day > today][:3]
    for fc in upcoming:
        name = "Morgen" if fc.day == today + timedelta(days=1) else WEEKDAYS[fc.day.weekday()]
        weather_icon(draw, describe(fc.code)[0], x - 2, y, 52)
        text(draw, (x + 64, y + 2), name, font("semi", 21))
        text(draw, (x + 64, y + 30), "%s / %s" % (temp(fc.t_min), temp(fc.t_max)), font("regular", 20))
        y += 92
    if not upcoming:
        text(draw, (x, y + 8), "nicht verfügbar", font("regular", 20))


def _pickup_date(day):
    return "%s, %d. %s" % (WEEKDAYS_SHORT[day.weekday()], day.day, MONTHS[day.month - 1])


def _pickup_short(day):
    return "%s %d.%d." % (WEEKDAYS_SHORT[day.weekday()], day.day, day.month)


def _waste(draw, data, x0, y0, x1, y1):
    x = x0 + PAD
    inner = x1 - x0 - 2 * PAD
    today = data.now.date()
    if not data.pickups:
        label(draw, (x, y0 + 18), "Müll")
        text(draw, (x, y0 + 60), "keine Termine", font("regular", 20))
        return

    nxt = data.pickups[0]
    rest = data.pickups[1:3]
    days = (nxt.day - today).days
    alert = days == 1 or (days == 0 and data.now.hour < 12)

    if alert:
        fg, bg = WHITE, BLACK
        caption = "Morgen rausstellen" if days == 1 else "Heute Abholung"
    else:
        fg, bg = BLACK, WHITE
        caption = "Müll"

    names = nxt.kinds
    name_size = 34 if alert else 30
    f_name = min((fit(draw, n, "bold", name_size, inner - 52 if i == 0 else inner) for i, n in enumerate(names)),
                 key=lambda f: f.size)
    line_h = int(f_name.size * 1.15)
    block_h = 18 + 30 + max(44, line_h * len(names)) + 8 + 28 + (26 if not alert else 0) + 16
    draw.rectangle((x0, y0, x1, y0 + block_h), fill=bg)

    label(draw, (x, y0 + 18), caption, fill=fg)
    y = y0 + 50
    bin_icon(draw, x - 2, y - 2, 44, fg=fg)
    for i, n in enumerate(names):
        text(draw, (x + 50 if i == 0 else x, y + i * line_h + 2), n, f_name, fill=fg)
    y += max(44, line_h * len(names)) + 8
    text(draw, (x, y), _pickup_date(nxt.day), font("regular", 20), fill=fg)
    y += 28
    if not alert:
        when = "heute" if days == 0 else ("in %d Tagen" % days)
        text(draw, (x, y), when, font("regular", 18), fill=fg)
        y += 26

    y = y0 + block_h + (10 if alert else 0)
    if rest:
        if not alert:
            draw.rectangle((x, y, x1 - PAD, y + 1), fill=BLACK)
            y += 10
        for p in rest:
            line = "%s · %s" % (" + ".join(p.kinds), _pickup_short(p.day))
            f = font("regular", 17)
            text(draw, (x, y), ellipsize(draw, line, f, inner), f)
            y += 24


def _footer(draw, data):
    """Black warning bar, only drawn when something is open. Not every door
    has a sensor, so "nothing open" is not claimed on the display."""
    y0 = H - FOOTER_H
    draw.rectangle((0, y0, W, H), fill=BLACK)
    warn_icon(draw, PAD, y0 + 13, 28)
    f = font("bold", 22)
    msg = ellipsize(draw, "Offen: " + ", ".join(data.open_doors), f, W - 2 * PAD - 42)
    text(draw, (PAD + 42, y0 + 13), msg, f, fill=WHITE)


def render(data):
    img = Image.new("L", (W, H), WHITE)
    draw = ImageDraw.Draw(img)

    _header(draw, data)
    top, bottom = HEADER_H, (H - FOOTER_H if data.open_doors else H)
    cols = [(0, COL_W), (COL_W + LINE, 2 * COL_W + LINE), (2 * COL_W + 2 * LINE, W)]
    _outside(draw, data, cols[0][0], top, cols[0][1], bottom)
    _forecast(draw, data, cols[1][0], top, cols[1][1], bottom)
    _waste(draw, data, cols[2][0], top, cols[2][1], bottom)
    for c in cols[:2]:
        draw.rectangle((c[1], top, c[1] + LINE - 1, bottom), fill=BLACK)
    if data.open_doors:
        _footer(draw, data)

    # Hard threshold to pure black/white (no dithering) for the e-paper.
    return img.point(lambda p: 255 if p >= 128 else 0).convert("1")
