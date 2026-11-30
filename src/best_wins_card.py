"""TrueCFB "best wins of the season" card (1920 x 2400, 4:5), with a short post for X. Made 29 Nov 2026 (Dan's idea,
after a bar chart of winners by resume value); drawn by hand for now (no bot step).

One bar per win: the season's highest Game Ratings in a win over an FBS team, best first. A Game Rating is
70 for a win + Opp. strength (the opponent's Team Rating - 50) + Margin (points, up to 40, / 4) + Venue
(+3 away, -3 at home, 0 neutral), so every bar starts at 70, the floor a plain win is measured from. The
opponent's strength is its Team Rating now, as everywhere on the site, so a win's Game Rating moves as the
opponent's season goes on.

Every number comes from what the engine published (site/sched_<season>.json, data.json). Team colors and
logos mark the teams, as on the bracket and bubble cards (docs/BRAND.md); they are never an input.

Usage: best_wins_card.py <site_dir> <data_dir> <out.png>     (writes the PNG and prints the post and alt text)
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bubble_cards as B  # noqa: E402
import card as C  # noqa: E402

S, W, H, P, num = B.S, B.W, B.H, B.P, B.num
TOP = 25                 # bars on the card
BASE = 70.0              # a win's Game Rating before strength, margin and venue
HASHTAGS = "#CFB"


# ---------- data ----------

def snapshot(site_dir, data_dir, top=TOP):
    D = json.load(open(os.path.join(site_dir, "data.json")))
    cur = D["current"]
    season = str(cur["season"])
    sched = json.load(open(os.path.join(site_dir, f"sched_{season}.json")))["games"]
    point = next(s["label"] for s in D["seasons"][season] if s["id"] == cur["default"])
    colors = json.load(open(os.path.join(data_dir, "team_colors.json")))
    venue = D["settings"]["venue"]
    wins = []
    for t, games in sched.items():
        for g in games:
            if g[3] > g[4] and not g[8]:          # a win over an FBS team
                site = g[2]
                wins.append({"team": t, "opp": g[1], "site": site, "pf": g[3], "pa": g[4], "ot": bool(g[5]),
                             "date": g[0], "gr": g[6], "opp_rating": g[7], "color": colors.get(t),
                             "strength": round(g[7] - 50, 1), "margin": round(min(g[3] - g[4], 40) / 4, 2),
                             "venue": {"A": venue, "H": -venue}.get(site, 0.0)})
    # Best first; equal Game Ratings in date order, then by team name, so the order never depends on the machine
    wins.sort(key=lambda w: (-w["gr"], w["date"], w["team"]))
    best = wins[:top]
    for i, w in enumerate(best):      # shared rank for an equal published Game Rating
        w["rank"] = best[i - 1]["rank"] if i and best[i - 1]["gr"] == w["gr"] else i + 1
    return {"season": int(season), "point": point, "wins": best, "count": len(wins)}


def where(w):
    return {"A": "at", "H": "vs", "N": "vs"}[w["site"]]


def score(w):
    return f"{w['pf']}-{w['pa']}" + (" (OT)" if w["ot"] else "")


# ---------- the card ----------
# Racing look and 4:5 (Dan, 30 Nov 2026; docs/BRAND.md "Look", src/look.py): one row per win, read like the
# Leaderboard, with a bar from 70 (a plain win) to the Game Rating, the season's best in purple with BEST.

def render(snap):
    import look as L
    wins = snap["wins"]
    c = L.Card(size=L.TALL)
    Wd = c.w
    c.brand_tab(f"Best wins, {B.when(snap)}")
    text = f"THE BEST WINS OF {snap['season']}"
    c.text((40, 108), text, c.fit(text, Wd - 80, 900, 44, widths=(125, 112, 100)), L.WHITE, "lm")
    c.text((40, 148), "Game Rating = 70 for a win + Opp. strength + Margin + Venue", L.font(500, 17), L.DIM, "lm")

    # The season's BEST
    top = wins[0]
    x0b, x1b = 40, Wd - 40
    c.rect((x0b, 172, x1b, 252), L.ASPHALT)
    c.rect((x0b, 172, x0b + 5, 252), L.BEST)
    kf = L.font(700, 14)
    c.text((x0b + 18, 194), "SEASON", kf, L.DIM, "lm")
    c.tag(x0b + 18 + c.width("SEASON", kf) + 8, 194, "BEST", "best", 11)
    val, vf = num(top["gr"]), L.wide(900, 40)
    c.text((x1b - 16, 220), val, vf, L.BEST_INK, "rm")
    line = f"{top['team']}, {score(top)} {where(top)} {top['opp']}"
    c.text((x0b + 18, 230), line, c.fit(line, x1b - x0b - 60 - c.width(val, vf), 700, 19), L.WHITE, "lm")

    TOP, RH, GAPY = 300, 32.8, 2.4
    X_NAME, X_SCORE, X_OPP, BX0, BX1 = 128, 318, 410, 566, Wd - 96
    hi = math.ceil(max(w["gr"] for w in wins) / 5) * 5
    X = lambda v: BX0 + (v - BASE) / (hi - BASE) * (BX1 - BX0)
    hf = L.font(700, 12)
    c.text((40 + X_NAME - 40, TOP - 10), "WIN", hf, L.DIM, "ls")
    c.text((40 + X_SCORE - 40, TOP - 10), "SCORE", hf, L.DIM, "ls")
    c.text((40 + X_OPP - 40, TOP - 10), "BEATEN", hf, L.DIM, "ls")
    c.text((BX0, TOP - 10), "GAME RATING, FROM 70", hf, L.WHITE, "ls")
    bottom = TOP + len(wins) * RH - GAPY
    for v in range(int(BASE) + 5, int(hi) + 1, 5):        # quiet guides every 5 points
        c.rect((X(v), TOP - 4, X(v) + .5, bottom), L.LINE)
        c.text((X(v), bottom + 12), str(v), L.font(500, 12), L.FAINT, "mm")
    c.text((BX0, bottom + 12), "70", L.font(500, 12), L.FAINT, "mm")
    NAME = 16
    for i, w in enumerate(wins):
        y0 = TOP + i * RH
        y1, ym = y0 + RH - GAPY, y0 + (RH - GAPY) / 2
        best = w["rank"] == 1
        c.rect((40, y0, BX0 - 8, y1), L.ROW)
        c.rect((40, y0, 84, y1), L.BEST if best else L.LINE)
        c.text((62, ym + .5), str(w["rank"]), L.font(800, 16), L.WHITE, "mm")
        c.sliver(88, y0 + 4, 92, y1 - 4, w["team"])
        c.logo(w["team"], 108, ym, 24)
        nm = w["team"].upper()
        c.text((X_NAME, ym + 1), nm, c.fit(nm, X_SCORE - X_NAME - 14, 700, NAME, widths=(100, 90, 80, 70)), L.WHITE, "lm")
        c.text((X_SCORE, ym + 1), f"{w['pf']}-{w['pa']}" + (" OT" if w["ot"] else ""), L.font(700, 15), L.WHITE, "lm")
        c.text((X_OPP - 30, ym + 1.5), where(w).upper(), L.font(600, 11), L.DIM, "lm")
        c.logo(w["opp"], X_OPP + 2, ym, 22)
        on = w["opp"].upper()
        c.text((X_OPP + 18, ym + 1), on, c.fit(on, BX0 - 8 - X_OPP - 26, 600, 15, widths=(100, 90, 80, 70)), L.DIM, "lm")
        xe = X(w["gr"])
        c.rect((BX0, y0 + 4, xe, y1 - 4), L.ASPHALT)
        c.rect((xe - 5, y0 + 4, xe, y1 - 4), L.BEST if best else (w["color"] or L.team_color(w["team"])))
        c.text((xe + 8, ym + 1), num(w["gr"]), L.font(800, 17), L.BEST_INK if best else L.WHITE, "lm")
    c.footer("Opp. strength is the team beaten's Team Rating now, so a win's Game Rating moves with its season.", size=15)
    return c.img


# ---------- post and alt text ----------

def post(snap, n=5):
    lines = [f"{w['rank']}. {w['team']} {score(w)} {where(w)} {w['opp']}: {num(w['gr'])}" for w in snap["wins"][:n]]
    return (f"The best wins of {snap['season']}, by TrueCFB Game Rating "
            f"(70 for a win + opponent strength + margin + venue):\n\n" + "\n".join(lines) + f"\n\n{HASHTAGS}")


def alt(snap):
    """Every bar in words, within X's 1,000-character limit for alt text."""
    head = (f"Bar chart: the {len(snap['wins'])} best wins of the {snap['season']} season by TrueCFB Game Rating "
            f"(70 for a win + opponent strength + margin + venue), {B.when(snap)}. ")
    body = "; ".join(f"{w['rank']} {w['team']} {w['pf']}-{w['pa']} {where(w)} {w['opp']} {num(w['gr'])}"
                     for w in snap["wins"])
    return (head + body + ".")[:1000]


def main():
    site_dir, data_dir, out = sys.argv[1:4]
    snap = snapshot(site_dir, data_dir)
    render(snap).save(out, optimize=True)
    import game_impact as GI
    text = post(snap)
    print(out, f"\n{text}\n[{GI.weighted_length(text)} of {GI.MAX_POST}]\nALT ({len(alt(snap))}): {alt(snap)}")


if __name__ == "__main__":
    main()
