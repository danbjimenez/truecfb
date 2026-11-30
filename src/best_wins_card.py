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

def render(snap):
    wins = snap["wins"]
    img, d = B.canvas(f"TrueCFB · {snap['season']}, {B.when(snap)}", f"The best wins of {snap['season']}")
    d.text(P(W - 48, 50), f"The top {len(wins)} Game Ratings in a win", font=B.font("body", 600, 17),
           fill=C.ON_ACCENT, anchor="rm")
    d.text(P(W - 48, 76), "Game Rating = 70 for a win + Opp. strength + Margin + Venue", font=B.font("body", 500, 14),
           fill=C.ON_MUTED, anchor="rm")

    x0, x1, y0, y1 = 84, W - 40, 168, 530          # plot box; y1 is the 70 line
    hi = math.ceil(max(w["gr"] for w in wins) / 5) * 5
    Y = lambda v: y1 - (v - BASE) / (hi - BASE) * (y1 - y0)
    for v in range(int(BASE), int(hi) + 1, 5):
        d.line([P(x0, Y(v)), P(x1, Y(v))], fill=C.LINE, width=S)
        d.text(P(x0 - 8, Y(v)), str(v), font=B.font("body", 400, 12), fill=C.MUTED, anchor="rm")
    lab = Image.new("RGBA", (int(300 * S), int(22 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((0, 0), "Game Rating (a win starts at 70)", font=B.font("body", 600, 13), fill=C.INK)
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (int(22 * S), int(((y0 + y1) / 2) * S - lab.height / 2)), lab)

    slot = (x1 - x0) / len(wins)
    bw = min(30, slot * .7)
    for i, w in enumerate(wins):
        cx = x0 + slot * (i + .5)
        top = Y(w["gr"])
        d.rectangle([*P(cx - bw / 2, top), *P(cx + bw / 2, y1)], fill=B.on_white(w["color"]))
        B.logo(img, d, w["team"], cx, top - 17, 14)                           # the winner, on its bar
        d.text(P(cx, top - 40), num(w["gr"]), font=B.font("display", 700, 15), fill=C.INK, anchor="mm")
        # Under the line: the score, home or away, and the team beaten
        d.text(P(cx, y1 + 14), f"{w['pf']}-{w['pa']}", font=B.font("body", 600, 11), fill=C.INK, anchor="mm")
        d.text(P(cx, y1 + 29), where(w) + ("  OT" if w["ot"] else ""), font=B.font("body", 400, 10), fill=C.MUTED, anchor="mm")
        B.logo(img, d, w["opp"], cx, y1 + 51, 13)
    d.line([P(x0, y1), P(x1, y1)], fill=C.INK, width=S)
    B.footer(d, "Winner's logo on the bar · score, at/vs and the team beaten below · Opp. strength = its Team Rating now")
    return img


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
