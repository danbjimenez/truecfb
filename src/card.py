"""TrueCFB result card ("Final"): a 1920 x 2400 (4:5) image for X, drawn from one game_impact result in the racing look
(src/look.py; redesigned 29 Nov 2026). Rows: each team's position after the game, color sliver, logo, name,
score and Game Rating (blue higher, orange lower; purple with a BEST tag for the season's best Game Rating, a PB
tag for a team's own best); each Game Rating part by part; then Team Rating, position and gap to P1.

The older layout notes below describe the shared tokens other cards still import from this file.

Layout (designed 27 Nov 2026, docs/BRAND.md "Result card"):
  scoreboard band   visitor left, home right: logo, name, record, score; FINAL and the date between
  Matchup Rating    the two Team Ratings as a sum, "55.2 + 65.6 = 120.8", and its percentile
  Game Rating       the two Game Ratings (higher blue, lower orange), a split bar, and each team's sum
                    in rule order: win or loss + opponent + margin + venue (+ postseason or the limit on a result saved before 2026.3 / 2026.4)
  Team Rating       before, change chip, -> after
  TrueCFB rank      before -> after, with a change chip
Section labels sit in the center column; the visitor's numbers are flush left, the home team's flush
right. Colors and type are the design system's: up blue / down orange (never red or green), field
green band, Barlow Condensed for display, IBM Plex Sans for text, one decimal on ratings, a real minus.

Logos: assets/logos/<slug>.png when present (slug as the site's team pages); otherwise a plain
monogram circle. The card is drawn only from the result dict, so the same result always gives the
same image. A result saved before 27 Nov 2026 (no "parts") is drawn without the sums and percentiles.
Usage: card.py <impact.json> <out_dir>   (one PNG per game in the file)
"""
import json
import os
import re
import sys
import unicodedata
from datetime import date

from PIL import Image, ImageDraw, ImageFont

S = 2                                   # drawn at 2x, then scaled down, so shapes are smooth
W, H = 1200, 675
BG, PANEL, CHIP, LINE = "#f3f5f2", "#ffffff", "#e9eeea", "#d9dfd9"
INK, MUTED, ACCENT, ON_ACCENT, ON_MUTED = "#17201b", "#5d6b63", "#1f6b45", "#ffffff", "#cfe3d7"
UP, DOWN = "#1d5fa8", "#b0561a"
UP_TINT, DOWN_TINT = "#e3ecf7", "#f6e9df"
LOST = "#8fb5a0"                        # the loser's score: white at 55% on the band
MONO_FILL, MONO_RING = "#e6ebe7", "#aab6ad"
MINUS = "−"
TAGLINE = "Unbiased, Deterministic, Open Source Rankings"   # used by cfp_card.py
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "assets", "fonts")
LOGO_DIR = os.path.join(HERE, "..", "assets", "logos")
_fonts = {}


def font(kind, weight, size):
    name = {"display": "barlow-condensed", "body": "ibm-plex-sans"}[kind]
    key = (name, weight, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(FONT_DIR, f"{name}-latin-{weight}-normal.ttf"), int(size * S))
    return _fonts[key]


def slug(team):
    """Same as build_pages.slug: 'Texas A&M' -> 'texas-am'."""
    s = "".join(c for c in unicodedata.normalize("NFKD", team) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['&]", "", s)).strip("-")


def num(x, nd=1):
    """One decimal (or nd), with a real minus sign."""
    return f"{x:.{nd}f}".replace("-", MINUS)


def compact(x):
    """A rule's exact value: 6, 3, 5.25, 0.5."""
    s = f"{abs(x):.2f}".rstrip("0").rstrip(".")
    return s or "0"


def ordinal(n):
    n = min(max(int(n), 1), 99)           # a percentile reads 1st to 99th
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


class Card:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), BG)
        self.d = ImageDraw.Draw(self.img)

    # --- primitives, all in 1x coordinates ---
    def text(self, xy, s, f, fill, anchor="la"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=f, fill=fill, anchor=anchor)

    def width(self, s, f):
        return self.d.textlength(s, font=f) / S

    def rect(self, box, fill, radius=0):
        b = [v * S for v in box]
        if radius:
            self.d.rounded_rectangle(b, radius=radius * S, fill=fill)
        else:
            self.d.rectangle(b, fill=fill)

    def hline(self, y, x0=48, x1=W - 48, color=LINE, w=2):
        self.rect((x0, y - w / 2, x1, y + w / 2), color)

    def arrow(self, x, y, color=MUTED, w=34):
        """A right arrow drawn as shapes (the fonts' Latin subset has no arrow). y = center. Returns its right edge."""
        self.rect((x, y - 2, x + w - 8, y + 2), color)
        self.d.polygon([((x + w) * S, y * S), ((x + w - 12) * S, (y - 9) * S), ((x + w - 12) * S, (y + 9) * S)], fill=color)
        return x + w

    def triangle(self, x, y, up, color, size=13):
        """An up or down triangle centered at x, y."""
        h = size * 0.85
        pts = [(x, y - h / 2), (x - size / 2, y + h / 2), (x + size / 2, y + h / 2)] if up else \
              [(x, y + h / 2), (x - size / 2, y - h / 2), (x + size / 2, y - h / 2)]
        self.d.polygon([(a * S, b * S) for a, b in pts], fill=color)

    def chip(self, x, y, label, up, size=26, tri=False, align="l"):
        """A change chip: the signed change in a pill, centered on y. align 'l' starts at x, 'r' ends at x.
        up: True / False / None (no change). Returns (left, right)."""
        f = font("body", 600, size)
        color, fill = (UP, UP_TINT) if up else (DOWN, DOWN_TINT) if up is False else (MUTED, CHIP)
        tw = self.width(label, f) + (size * 0.75 if tri else 0)
        pad = size * 0.55
        w, h = tw + 2 * pad, size * 1.45
        x0 = x if align == "l" else x - w
        self.rect((x0, y - h / 2, x0 + w, y + h / 2), fill, radius=h / 2)
        tx = x0 + pad
        if tri:
            self.triangle(tx + size * 0.3, y, up, color, size * 0.55)
            tx += size * 0.75
        self.text((tx, y), label, f, color, "lm")
        return x0, x0 + w

    def label(self, x, y, lines, size=17):
        """A section label in the center column: uppercase by style, except the name TrueCFB."""
        f = font("body", 600, size)
        for i, ln in enumerate(lines):
            s = ln if ln == "TrueCFB" else ln.upper()
            self.text((x, y + (i - (len(lines) - 1) / 2) * size * 1.35), s, f, MUTED, "mm")

    def logo(self, team, cx, cy, d, on_band):
        p = os.path.join(LOGO_DIR, slug(team) + ".png")
        r = d / 2
        if os.path.exists(p):
            if on_band:   # a white disc keeps dark logos readable on the green band
                self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill="#ffffff")
                inner = d * 0.74
            else:
                inner = d
            im = Image.open(p).convert("RGBA")
            im.thumbnail((int(inner * S), int(inner * S)), Image.LANCZOS)
            self.img.paste(im, (int(cx * S - im.width / 2), int(cy * S - im.height / 2)), im)
            return
        fill, ring, ink = ("#3c7f5b", "#a5c8b5", "#e8f1ec") if on_band else (MONO_FILL, MONO_RING, MUTED)
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill, outline=ring, width=max(2, int(d / 28)) * S)
        words = [w for w in re.split(r"[\s\-]+", team) if w]
        mono = (words[0][:4] if len(words) == 1 else "".join(w[0] for w in words[:3])).upper()
        self.text((cx, cy), mono, font("display", 700, d * 0.3), ink, "mm")

    def save_png(self):
        return self.img.resize((W, H), Image.LANCZOS)


# --- the card (the racing look, 29 Nov 2026; docs/BRAND.md "Final card") ---

def sides(res):
    """(visitor, home); at a neutral site the listed away team stays on the left."""
    t = res["teams"]
    home = next((s for s in t if s.get("site") == "home"), t[0])
    away = next(s for s in t if s is not home)
    return away, home


def where(s, res):
    return "Neutral site" if res.get("neutral") else "Home" if s.get("site") == "home" else "Road"


def render(res):
    """The Final card in 4:5 (960 x 1200 layout, 1920 x 2400; Dan, 30 Nov 2026: made to be read expanded on a
    phone): the two teams, how each Game Rating adds up, and what moved for each team."""
    import look as L
    c = L.Card(size=L.TALL)
    Wd = c.w
    away, home = sides(res)
    dt = date.fromisoformat(res["day"])
    c.brand_tab(f"Final{' (OT)' if res['overtime'] else ''}, {dt.strftime('%a %b')} {dt.day}")
    gr = [s.get("game_rating") if s["fbs"] else None for s in (away, home)]
    both = all(g is not None for g in gr) and gr[0] != gr[1]
    hi = max(g for g in gr if g is not None) if any(g is not None for g in gr) else None

    # The two teams: position after, color sliver, logo, name, score, Game Rating
    for k, (s, g) in enumerate(((away, gr[0]), (home, gr[1]))):
        y0 = 88 + k * 152
        y1, ym = y0 + 142, y0 + 71
        c.rect((40, y0, Wd - 40, y1), L.ASPHALT)
        c.pos_box(40, y0, 130, y1, f"P{s['rank_after']}" if s["fbs"] else "FCS", p1=s["fbs"] and s["rank_after"] == 1, size=28)
        c.sliver(134, y0 + 10, 141, y1 - 10, s["team"])
        has_logo = c.logo(s["team"], 196, ym, 86)
        nx = 254 if has_logo else 156
        lost = not s["won"]
        name = s["team"].upper()
        nf = c.fit(name, 600 - 30 - nx, 800, 40, widths=(125, 112, 100, 88, 76))
        c.text((nx, ym - 14), name, nf, L.DIM if lost else L.WHITE, "lm")
        rec = f"{s['record'][0]}-{s['record'][1]}, " if s.get("record") else ""
        c.text((nx, ym + 26), rec + where(s, res), L.font(500, 19), L.DIM, "lm")
        c.text((672, ym + 2), str(s["points"]), L.wide(800, 66), L.DIM if lost else L.WHITE, "rm")
        if g is None:
            c.text((Wd - 60, ym), "Not rated", L.font(600, 22), L.DIM, "rm")
            continue
        color = (L.UP if g == hi else L.DOWN) if both else L.WHITE
        if s.get("season_best"):
            color = L.BEST_INK
        c.text((Wd - 60, ym - 10), num(g), L.wide(900, 56), color, "rm")
        cap, cf = "GAME RATING", L.font(700, 14)
        c.text((Wd - 60, ym + 38), cap, cf, L.DIM, "rm")
        tag = ("BEST", "best") if s.get("season_best") else ("PB", "pb") if s.get("team_best") else None
        if tag:
            c.tag(Wd - 60 - c.width(cap, cf) - 10, ym + 38, tag[0], tag[1], 12, "r")

    # The math: each rated team's Game Rating, part by part
    y = 418
    c.text((40, y), "HOW EACH GAME RATING ADDS UP", L.font(700, 14), L.DIM, "lm")
    y += 22
    for s in (away, home):
        if not (s["fbs"] and s.get("parts")):
            continue
        p = s["parts"]
        cells = [("WIN" if s["won"] else "LOSS", compact(p["result"])),
                 ("OPP. STRENGTH", num_signed(p["strength"])),
                 ("MARGIN", exact_signed(p["margin"])),
                 ("VENUE", exact_signed(p["venue"]))]
        for extra, lab in (("limit", "LIMIT"), ("post", "POSTSEASON")):    # results saved before 2026.3 / 2026.4
            if abs(p.get(extra, 0) or 0) >= 0.05:
                cells.append((lab, num_signed(p[extra])))
        c.text((40, y + 14), s["team"].upper(), c.fit(s["team"].upper(), 600, 800, 17, widths=(100, 88, 76)), L.WHITE, "lm")
        top = y + 32
        x0, x1 = 40, Wd - 40 - 186
        cw = (x1 - x0 - 6 * (len(cells) - 1)) / len(cells)
        for j, (lab, val) in enumerate(cells):
            cx = x0 + j * (cw + 6)
            c.rect((cx, top, cx + cw, top + 70), L.ROW)
            c.text((cx + 14, top + 19), lab, L.font(700, 12), L.DIM, "lm")
            c.text((cx + 14, top + 48), val, c.fit(val, cw - 24, 700, 26), L.WHITE, "lm")
        c.rect((Wd - 40 - 180, top, Wd - 40, top + 70), L.WHITE)
        c.text((Wd - 40 - 166, top + 19), "= GAME RATING", L.font(700, 12), "#5d5d68", "lm")
        c.text((Wd - 40 - 166, top + 48), num(s["game_rating"]), L.font(800, 28), L.CARBON, "lm")
        y = top + 84

    # What moved: Team Rating, position, gap to P1, one panel per team
    lead = res.get("leader")
    py0 = y + 24
    c.text((40, py0), "WHAT MOVED", L.font(700, 14), L.DIM, "lm")
    py0 += 20
    half = (Wd - 80 - 12) / 2
    for k, s in enumerate((away, home)):
        x0 = 40 + k * (half + 12)
        x1 = x0 + half
        c.rect((x0, py0, x1, py0 + 392), L.ROW)
        c.text((x0 + 20, py0 + 32), s["team"].upper(), c.fit(s["team"].upper(), half - 40, 800, 22, widths=(125, 110, 100, 88)), L.WHITE, "lm")
        if not s["fbs"]:
            c.text((x0 + 20, py0 + 90), "FCS team: not rated", L.font(500, 20), L.DIM, "lm")
            c.text((x0 + 20, py0 + 120), "(counts as a 25)", L.font(500, 20), L.DIM, "lm")
            continue
        b, a = round(s["rating_before"], 1), round(s["rating_after"], 1)
        ch = round(a - b, 1)
        mv = s["rank_before"] - s["rank_after"]
        rows = [("TEAM RATING", num(b), num(a), ch, f"{'+' if ch > 0 else ''}{num(ch)}" if ch else "="),
                ("POSITION", f"P{s['rank_before']}", f"P{s['rank_after']}", mv, str(abs(mv)) if mv else "=")]
        span = 104
        for j, (lab, was, now, delta, dtxt) in enumerate(rows):
            yl = py0 + 70 + j * span
            yv = yl + 38
            c.text((x0 + 20, yl), lab, L.font(700, 13), L.DIM, "lm")
            vx = x0 + 20
            c.text((vx, yv), was, L.font(500, 26), L.DIM, "lm")
            vx += c.width(was, L.font(500, 26)) + 12
            arrow(c, vx, yv, 26)
            vx += 38
            c.text((vx, yv), now, L.font(800, 30), L.WHITE, "lm")
            vx += c.width(now, L.font(800, 30)) + 18
            if lab == "POSITION":
                if mv:
                    c.move(vx + c.width(dtxt, L.font(700, 22)) + 26, yv, mv, 22)
                else:
                    c.text((vx, yv), "=", L.font(700, 22), L.FAINT, "lm")
            else:
                col = L.UP if delta > 0 else L.DOWN if delta < 0 else L.FAINT
                c.text((vx, yv), dtxt, L.font(700, 24), col, "lm")
        yl = py0 + 70 + 2 * span
        yv = yl + 38
        c.text((x0 + 20, yl), "GAP TO P1", L.font(700, 13), L.DIM, "lm")
        if lead:
            txt = "LEADER" if s["rank_after"] == 1 else L.gap(lead["rating"] - s["rating_after"])
            c.text((x0 + 20, yv), txt, L.font(800, 30), L.WHITE, "lm")
            if s["rank_after"] != 1:
                c.text((x0 + 20 + c.width(txt, L.font(800, 30)) + 12, yv + 2), f"behind {lead['team']}",
                       c.fit(f"behind {lead['team']}", half - 64 - c.width(txt, L.font(800, 30)), 500, 18), L.DIM, "lm")
    c.footer(size=15)
    return c.img


def num_signed(x):
    return ("+" if x >= 0 else MINUS) + f"{abs(x):.1f}"


def exact_signed(x):
    """A rule's exact value with its sign: +8.75, −3 (margin is points / 4, venue is ±3)."""
    return ("+" if x >= 0 else MINUS) + compact(x)


def arrow(c, x, y, w=20):
    """A right arrow drawn as shapes."""
    import look as L
    c.rect((x, y - 1.5, x + w - 7, y + 1.5), L.DIM)
    c.poly([(x + w, y), (x + w - 9, y - 6), (x + w - 9, y + 6)], L.DIM)


def main():
    results, out = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for res in results:
        p = os.path.join(out, f"{res['game_id']}.png")
        render(res).save(p, optimize=True)
        print(p)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
