"""TrueCFB's racing look (Dan, 29 Nov 2026; docs/BRAND.md "Look"): the shared pieces every new card draws with.

Carbon panels and white type, signal red as the brand frame (never on a number), blue for higher and orange
for lower, purple (BEST) for the best of everyone and green (PB) for a team's personal best, each with its tag.
One type family, Saira, in two widths: wide and heavy for headlines and the wordmark, normal for everything read.
Team colors and logos mark teams; they never judge them and never feed a number.

Cards are drawn at 2x a layout: 1200 x 675 (2400 x 1350), or TALL, 960 x 1200 (1920 x 2400, 4:5), the size of every card
posted to X since 30 Nov 2026. Every coordinate below is in layout pixels.
"""
import json
import os
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFont

S = 2
W, H = 1200, 675
TALL = (960, 1200)                  # 4:5, for long lists read on a phone (Dan, 30 Nov 2026)
CARBON, ASPHALT, ROW, LINE = "#15151e", "#24242e", "#1d1d26", "#383842"
WHITE, DIM, FAINT = "#ffffff", "#a3a3ad", "#6d6d78"
RED = "#e3120b"                     # the brand frame: wordmark tab, P1's box, LIVE; never a number
UP, DOWN = "#6fb1ff", "#ff9a52"     # higher / lower, lit for carbon
BEST, BEST_INK = "#a24bff", "#b07bff"   # purple: best of everyone (tag BEST)
PB = "#2fd36b"                      # green: a team's personal best (tag PB)
MINUS = "−"
LINE_TEXT = "Live leaderboard: every FBS team re-rated after every final"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "saira-variable.ttf")
LOGO_DIR = os.path.join(HERE, "..", "assets", "logos")
COLORS = os.path.join(HERE, "..", "data", "team_colors.json")
_fonts, _colors = {}, None


def font(weight, size, width=100):
    """Saira at a weight (100-900), a size in layout pixels and a width (50 condensed to 125 wide)."""
    key = (weight, size, width)
    if key not in _fonts:
        f = ImageFont.truetype(FONT, max(1, int(round(size * S))))
        f.set_variation_by_axes([weight, width])      # the file's axes: weight, then width
        _fonts[key] = f
    return _fonts[key]


def wide(weight, size):
    return font(weight, size, 125)


def P(*v):
    return tuple(round(x * S) for x in v)


def num(x, signed=False):
    s = f"{x:+.1f}" if signed else f"{x:.1f}"
    s = s.replace("-", MINUS)
    return "0.0" if signed and s in ("+0.0", MINUS + "0.0") else s


def gap(x):
    """A gap to a team ahead: 0.2 behind reads "−0.2"; none reads "0.0"."""
    return num(-abs(x)) if round(abs(x), 1) else "0.0"


def slug(team):
    s = "".join(c for c in unicodedata.normalize("NFKD", team) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['&]", "", s)).strip("-")


def team_color(team):
    global _colors
    if _colors is None:
        _colors = json.load(open(COLORS)) if os.path.exists(COLORS) else {}
    return _colors.get(team) or "#5d5d68"


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


class Card:
    def __init__(self, bg=CARBON, size=(W, H)):
        """A card of `size` layout pixels (1200 x 675 by default; TALL is the 4:5 phone format)."""
        self.w, self.h = size
        self.img = Image.new("RGB", (self.w * S, self.h * S), bg)
        self.d = ImageDraw.Draw(self.img)

    def text(self, xy, s, f, fill, anchor="la"):
        self.d.text(P(*xy), s, font=f, fill=fill, anchor=anchor)

    def width(self, s, f):
        return self.d.textlength(s, font=f) / S

    def rect(self, box, fill):
        self.d.rectangle([*P(box[0], box[1]), *P(box[2], box[3])], fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([P(*p) for p in pts], fill=fill)

    def fit(self, s, room, weight, size, widths=(100, 92, 84, 76), smallest=None):
        """The largest font (narrowing the width first, then the size) that fits `s` in `room`."""
        smallest = smallest or size * 0.7
        sz = size
        while True:
            for wd in widths:
                f = font(weight, sz, wd)
                if self.width(s, f) <= room or sz <= smallest and wd == widths[-1]:
                    return f
            sz -= 1

    # --- brand pieces ---
    def brand_tab(self, label, y=26, h=36):
        """The red angled tab with the wordmark, and a label after it."""
        f = wide(900, 20)
        tw = self.width("TrueCFB", f)
        x1 = 48 + tw + 22
        self.poly([(0, y), (x1, y), (x1 - 12, y + h), (0, y + h)], RED)
        self.text((48, y + h / 2 + 1), "TrueCFB", f, WHITE, "lm")
        if label:
            self.text((x1 + 12, y + h / 2 + 1), label.upper(), wide(700, 15), WHITE, "lm")
        return x1

    def footer(self, note=LINE_TEXT, y=None, size=14):
        y = self.h - 29 if y is None else y
        self.rect((40, y - 24, self.w - 40, y - 23), LINE)
        room = self.w - 80 - self.width("truecfb.com", font(700, size + 1)) - 24
        self.text((40, y), note, self.fit(note, room, 500, size, widths=(100, 92, 84)), DIM, "lm")
        self.text((self.w - 40, y), "truecfb.com", font(700, size + 1), WHITE, "rm")

    def pos_box(self, x0, y0, x1, y1, label, p1=False, size=16):
        self.rect((x0, y0, x1, y1), RED if p1 else WHITE)
        self.text(((x0 + x1) / 2, (y0 + y1) / 2 + 1), label, font(800, size), WHITE if p1 else CARBON, "mm")

    def sliver(self, x0, y0, x1, y1, team):
        c = team_color(team)
        self.rect((x0, y0, x1, y1), c)
        if _lum(c) < 0.03:      # a near-black color gets a hairline so it shows on carbon
            self.d.rectangle([*P(x0, y0), *P(x1, y1)], outline="#4a4a55", width=1)

    def tag(self, x, y, label, kind, size=10, align="l"):
        """A BEST (purple) or PB (green) tag, vertically centered on y. Returns its right (or left) edge."""
        f = font(800, size)
        w = self.width(label, f) + size * 0.9
        h = size * 1.5
        x0 = x if align == "l" else x - w
        self.rect((x0, y - h / 2, x0 + w, y + h / 2), BEST if kind == "best" else PB)
        self.text((x0 + w / 2, y + 0.5), label, f, WHITE if kind == "best" else CARBON, "mm")
        return x0 + w if align == "l" else x0

    def move(self, right, y, m, size=14):
        """The move since the point before, right-aligned: ▲3 blue, ▼2 orange, = dim, NEW blue."""
        f = font(700, size)
        if m == 0:
            self.text((right, y), "=", f, FAINT, "rm")
            return
        if m is None:
            self.text((right, y), "NEW", f, UP, "rm")
            return
        color, label = (UP, str(m)) if m > 0 else (DOWN, str(-m))
        lw = self.width(label, f)
        self.text((right, y), label, f, color, "rm")
        cx, h, hw = right - lw - 7, size * 0.36, size * 0.36
        pts = [(cx - hw, y + h), (cx + hw, y + h), (cx, y - h)] if m > 0 else [(cx - hw, y - h), (cx + hw, y - h), (cx, y + h)]
        self.poly(pts, color)

    def logo(self, team, cx, cy, d):
        """The team's logo on a white disc, or nothing when there is no logo file."""
        p = os.path.join(LOGO_DIR, slug(team) + ".png")
        if not os.path.exists(p):
            return False
        r = d / 2
        self.d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], fill=WHITE)
        im = Image.open(p).convert("RGBA")
        im.thumbnail((int(d * 0.74 * S), int(d * 0.74 * S)), Image.LANCZOS)
        self.img.paste(im, (int(cx * S - im.width / 2), int(cy * S - im.height / 2)), im)
        return True
