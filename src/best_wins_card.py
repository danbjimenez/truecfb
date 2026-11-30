"""TrueCFB "best wins of the season" card (2400 x 1350), with a short post for X. Made 29 Nov 2026 (Dan's idea,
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
# Racing look (Dan, 30 Nov 2026; docs/BRAND.md "Look", src/look.py): carbon, bars in asphalt capped with the
# winner's color and topped with its logo, the season's best Game Rating in purple with its BEST tag.

def render(snap):
    import look as L
    wins = snap["wins"]
    c = L.Card()
    c.brand_tab(f"Best wins, {B.when(snap)}")
    text = f"THE BEST WINS OF {snap['season']}"
    c.text((40, 96), text, c.fit(text, 560, 900, 34, widths=(125, 112, 100)), L.WHITE, "lm")

    # Across the top, right: the season's BEST
    top = wins[0]
    x0b, x1b = 744, 1160
    c.rect((x0b, 22, x1b, 116), L.ASPHALT)
    c.rect((x0b, 22, x0b + 5, 116), L.BEST)
    kf = L.font(700, 12)
    c.text((x0b + 16, 42), "SEASON", kf, L.DIM, "lm")
    c.tag(x0b + 16 + c.width("SEASON", kf) + 8, 42, "BEST", "best", 9)
    val, vf = num(top["gr"]), L.wide(900, 36)
    c.text((x1b - 14, 88), val, vf, L.BEST_INK, "rm")
    line = f"{top['team']}, {score(top)} {where(top)} {top['opp']}"
    c.text((x0b + 16, 92), line, c.fit(line, x1b - x0b - 46 - c.width(val, vf), 700, 15), L.WHITE, "lm")

    x0, x1, y0, y1 = 78, 1160, 196, 518          # plot box; y1 is the 70 line
    hi = math.ceil(max(w["gr"] for w in wins) / 5) * 5
    Y = lambda v: y1 - (v - BASE) / (hi - BASE) * (y1 - y0)
    for v in range(int(BASE), int(hi) + 1, 5):
        c.rect((x0, Y(v), x1, Y(v) + .5), L.LINE)
        c.text((x0 - 8, Y(v)), str(v), L.font(500, 11), L.FAINT, "rm")
    c.text((x0 - 36, 140), "GAME RATING, A WIN STARTS AT 70", L.font(700, 10), L.DIM, "ls")

    slot = (x1 - x0) / len(wins)
    bw = min(32, slot * .74)
    for w in wins:
        cx = x0 + slot * (wins.index(w) + .5)
        t = Y(w["gr"])
        best = w["rank"] == 1
        c.rect((cx - bw / 2, t, cx + bw / 2, y1), L.ASPHALT)
        c.rect((cx - bw / 2, t, cx + bw / 2, t + 4), L.BEST if best else (w["color"] or L.team_color(w["team"])))
        c.logo(w["team"], cx, t - 16, 25)                     # the winner, on its bar
        c.text((cx, t - 38), num(w["gr"]), L.font(800, 13), L.BEST_INK if best else L.WHITE, "mm")
        # Under the line: the score, at or vs, and the team beaten
        c.text((cx, y1 + 13), f"{w['pf']}-{w['pa']}", L.font(700, 11), L.WHITE, "mm")
        c.text((cx, y1 + 27), where(w).upper() + (" OT" if w["ot"] else ""), L.font(600, 9), L.DIM, "mm")
        c.logo(w["opp"], cx, y1 + 50, 24)
    c.rect((x0, y1, x1, y1 + 1), L.DIM)
    c.footer("Game Rating = 70 for a win + Opp. strength (its Team Rating now) + Margin + Venue. "
             "Winner on the bar, team beaten below.")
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
