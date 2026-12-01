"""TrueCFB head-to-head card (1920 x 2400, 4:5): two teams side by side, for a post Dan shares in Telegram that
compares or argues about two teams (Dan, 1 Dec 2026). The reply bot's model names the two teams; its text, the
post's caption, sums up what the numbers say. Every number on the card comes from the engine's published files.

  snapshot(book, a, b) -> a dict of the published numbers (saved with the draft, so the card drawn at posting
                          time is the card Dan approved)
  render(snap)         -> the PNG
  alt(snap)            -> alt text

What it shows, higher-ranked team on the left:
  - each team's position, Team Rating, record, conference, and CFP and AP ranks;
  - the gap in Team Rating;
  - the Team Rating split into the four averages every Game Rating adds up (win/loss, opponent strength, margin,
    venue; site/rank_<season>.json), with a bar toward the team each part favors;
  - their game, if they played; each team's best win and lowest Game Rating;
  - each team's position after every week of the season.

Usage: h2h_card.py <site_dir> <bot_dir> <team a> <team b> <out.png>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look as L  # noqa: E402

PARTS = (("result", "WIN/LOSS", "the record: 70 a win, 30 a loss"),
         ("strength", "OPPONENT STRENGTH", "who they played"),
         ("margin", "MARGIN", "how much they won or lost by"),
         ("venue", "VENUE", "where they played"))


# ---------- data ----------

def _game(g):
    return {"opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": g[6], "date": g[0]}


def snapshot(book, a, b):
    """The published numbers for teams a and b in the current season (names as the engine writes them)."""
    y = book.current
    snaps = book.snaps(y)
    keys = [k for k in snaps if k not in ("w1", "final")]          # w1: everyone at 50 before a game is played
    if "final" in snaps:
        keys.append("final")
    last = snaps[keys[-1]]
    out = []
    for t in (a, b):
        row = next(r for r in last if r[1] == t)
        gs = book.games(t, y)
        wins = [g for g in gs if g[3] > g[4]]
        out.append({
            "team": t, "rank": row[0], "rating": row[2], "wins": row[3], "losses": row[4],
            "cfp": row[5], "ap": row[6], "conf": book.data["team_conf"].get(str(y), {}).get(t),
            "parts": dict(zip(("result", "strength", "margin", "venue"), row[7:11])),
            "best": _game(max(wins, key=lambda g: g[6])) if wins else None,
            "low": _game(min(gs, key=lambda g: g[6])) if gs else None,
            "path": [next((r[0] for r in snaps[k] if r[1] == t), None) for k in keys]})
    out.sort(key=lambda x: x["rank"])
    m = book.meeting(out[0]["team"], out[1]["team"], y)
    return {"season": y, "when": book.when(y), "teams": out,
            "meeting": [_game(g) for g in m] if m else None,
            "weeks": [("F" if k == "final" else str(int(k[1:]) - 1) if k.startswith("w") else
                       str(len([x for x in keys if x.startswith("w")]) + 1)) for k in keys]}


# ---------- words ----------

def num(x, signed=False):
    return L.num(x, signed)


def where(g):
    return {"A": "at", "H": "vs", "N": "vs"}[g["site"]]


def result(g):
    hi, lo = max(g["pf"], g["pa"]), min(g["pf"], g["pa"])
    return f"{'W' if g['pf'] > g['pa'] else 'L'} {hi}-{lo}" + (" OT" if g["ot"] else "")


def gap(snap):
    a, b = snap["teams"]
    return round(a["rating"] - b["rating"], 1)


def alt(snap):
    a, b = snap["teams"]
    def one(t):
        p = t["parts"]
        s = (f"{t['team']}: P{t['rank']}, Team Rating {num(t['rating'])}, {t['wins']}-{t['losses']}. "
             f"Win/loss {num(p['result'])}, opponent strength {num(p['strength'], True)}, margin "
             f"{num(p['margin'], True)}, venue {num(p['venue'], True)}.")
        if t["best"]:
            g = t["best"]
            s += f" Best win: {g['pf']}-{g['pa']} {where(g)} {g['opp']}, Game Rating {num(g['gr'])}."
        return s
    head = (f"Head to head, TrueCFB, {snap['when']}: {a['team']} {num(gap(snap))} ahead of {b['team']} "
            f"in Team Rating. ")
    meet = ""
    if snap["meeting"]:
        g = snap["meeting"][0]
        meet = f" They played: {a['team']} {g['pf']}-{g['pa']} {where(g)} {b['team']}."
    path = " Position after each week: " + "; ".join(
        f"{t['team']} " + ", ".join(str(p) if p else "-" for p in t["path"]) for t in (a, b)) + "."
    return (head + one(a) + " " + one(b) + meet + path)[:1000]


# ---------- the card ----------

def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lum(c):
    c = [v / 255 for v in c]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def line_color(team):
    """The team's color, lightened until it reads on carbon (3:1), as on the CFP comparison card."""
    c, bl = _rgb(L.team_color(team)), _lum(_rgb(L.CARBON))
    for _ in range(20):
        if (max(_lum(c), bl) + .05) / (min(_lum(c), bl) + .05) >= 3:
            break
        c = tuple(round(v + (255 - v) * .12) for v in c)
    return c


def alike(c1, c2):
    """Two line colors a reader could mix up: the same hue family (within 20 degrees) or nearly the same RGB."""
    import colorsys
    (h1, s1, _), (h2, s2, _) = (colorsys.rgb_to_hsv(*(v / 255 for v in c)) for c in (c1, c2))
    dh = abs(h1 - h2) * 360
    dh = min(dh, 360 - dh)
    return sum((p - q) ** 2 for p, q in zip(c1, c2)) < 60 ** 2 or (s1 > .25 and s2 > .25 and dh < 20)


def colors(A, B):
    """Each team's color for its bars and line; the second team turns white when the two look alike."""
    ca, cb = line_color(A["team"]), line_color(B["team"])
    return ca, (_rgb(L.WHITE) if alike(ca, cb) else cb)


def render(snap):
    c = L.Card(size=L.TALL)
    W = c.w
    A, B = snap["teams"]
    COL = dict(zip((A["team"], B["team"]), colors(A, B)))
    c.brand_tab(f"Head to head, {snap['when']}")
    head = f"{A['team']} vs {B['team']}".upper()
    c.text((40, 108), head, c.fit(head, W - 80, 900, 44, widths=(125, 112, 100, 90)), L.WHITE, "lm")

    # --- the two teams ---
    y0, y1 = 140, 318
    cols = ((40, W / 2 - 8), (W / 2 + 8, W - 40))
    for t, (x0, x1) in zip((A, B), cols):
        c.rect((x0, y0, x1, y1), L.ASPHALT)
        c.pos_box(x0, y0, x0 + 64, y0 + 40, f"P{t['rank']}", t["rank"] == 1, 20)
        c.sliver(x0 + 64, y0, x0 + 70, y0 + 40, t["team"])
        c.logo(t["team"], x0 + 62, y0 + 104, 76)
        nx = x0 + 116
        nm = t["team"].upper()
        c.text((nx, y0 + 82), nm, c.fit(nm, x1 - nx - 16, 800, 28, widths=(112, 100, 90, 80)), L.WHITE, "lm")
        sub = f"{t['wins']}-{t['losses']}" + (f" · {t['conf']}" if t["conf"] else "")
        c.text((nx, y0 + 114), sub, c.fit(sub, x1 - nx - 16, 600, 17), L.DIM, "lm")
        polls = " · ".join(f"{k} #{t[k.lower()]}" for k in ("CFP", "AP") if t[k.lower()])
        if polls:
            c.text((nx, y0 + 140), polls, L.font(600, 15), L.FAINT, "lm")
        c.text((x1 - 16, y0 + 22), "TEAM RATING", L.font(700, 12), L.DIM, "rm")
        c.text((x1 - 16, y1 - 26), num(t["rating"]), L.wide(900, 40), L.WHITE, "rm")

    # --- the gap ---
    gy = 352
    c.rect((40, gy - 22, W - 40, gy + 22), L.ROW)
    c.text((56, gy + 1), "GAP IN TEAM RATING", L.font(700, 14), L.DIM, "lm")
    g = gap(snap)
    lab = f"{A['team'].upper()} AHEAD BY" if g > 0 else "LEVEL"
    vf = L.wide(900, 24)
    vw = c.width(num(g), vf)
    c.text((W - 56, gy + 1), num(g), vf, L.WHITE, "rm")
    if g > 0:
        c.text((W - 56 - vw - 10, gy + 1), lab, L.font(700, 14), L.DIM, "rm")

    # --- where the Team Rating comes from ---
    py = 404
    c.text((40, py), "WHERE EACH TEAM RATING COMES FROM", L.font(700, 14), L.WHITE, "lm")
    c.text((W - 40, py), "AVERAGE PER GAME", L.font(700, 12), L.FAINT, "rm")
    mid, half = W / 2, 250
    diffs = [A["parts"][k] - B["parts"][k] for k, _, _ in PARTS]
    scale = max(max(abs(d) for d in diffs), 2.0)
    RH = 58
    for i, (k, label, what) in enumerate(PARTS):
        top = py + 20 + i * RH
        c.rect((40, top, W - 40, top + RH - 6), L.ROW)
        lf, wf = L.font(700, 13), L.font(500, 12)
        lw, ww = c.width(label, lf), c.width(what, wf)
        c.text((mid - (lw + 8 + ww) / 2, top + 15), label, lf, L.WHITE, "lm")
        c.text((mid - (lw + 8 + ww) / 2 + lw + 8, top + 15), what, wf, L.FAINT, "lm")
        va, vb = A["parts"][k], B["parts"][k]
        fmt = (lambda v: num(v)) if k == "result" else (lambda v: num(v, True))
        c.text((56, top + (RH - 6) / 2 + 1), fmt(va), L.wide(800, 22), L.WHITE, "lm")
        c.text((W - 56, top + (RH - 6) / 2 + 1), fmt(vb), L.wide(800, 22), L.WHITE, "rm")
        d = round(va - vb, 1)
        by = top + 34
        c.rect((mid - half, by, mid + half, by + 1), L.LINE)
        c.rect((mid - .5, by - 7, mid + .5, by + 8), L.FAINT)
        if d:
            ln = max(4, abs(d) / scale * (half - 60))
            team = A if d > 0 else B
            xa, xb = (mid - ln, mid) if d > 0 else (mid, mid + ln)
            c.rect((xa, by - 4, xb, by + 5), COL[team["team"]])
            tx = xa - 8 if d > 0 else xb + 8
            c.text((tx, by + 1), num(abs(d), True), L.font(700, 13), L.WHITE, "rm" if d > 0 else "lm")
        else:
            c.text((mid + 8, by + 1), "even", L.font(600, 12), L.FAINT, "lm")

    # --- results ---
    ry = py + 20 + 4 * RH + 18
    rows = []
    if snap["meeting"]:
        rows.append(("THEIR GAME", snap["meeting"][0], snap["meeting"][1]))
    rows.append(("BEST WIN", A["best"], B["best"]))
    rows.append(("LOWEST GAME RATING", A["low"], B["low"]))
    for label, ga, gb in rows:
        c.text((40, ry), label, L.font(700, 14), L.WHITE, "lm")
        top = ry + 14
        for gm, (x0, x1) in zip((ga, gb), cols):
            c.rect((x0, top, x1, top + 46), L.ROW)
            if not gm:
                c.text((x0 + 16, top + 23), "none", L.font(600, 16), L.FAINT, "lm")
                continue
            c.logo(gm["opp"], x0 + 30, top + 23, 30)
            line = f"{result(gm)} {where(gm)} {gm['opp']}"
            room = x1 - x0 - 56 - 70
            c.text((x0 + 54, top + 24), line, c.fit(line, room, 700, 17, widths=(100, 90, 80)), L.WHITE, "lm")
            c.text((x1 - 14, top + 24), num(gm["gr"]), L.wide(800, 20), L.WHITE, "rm")
        ry = top + 46 + 24
    c.text((W - 40, py + 20 + 4 * RH + 18), "GAME RATING", L.font(700, 12), L.FAINT, "rm")

    # --- position by week ---
    cy0 = ry + 4
    c.text((40, cy0), "POSITION AFTER EACH WEEK", L.font(700, 14), L.WHITE, "lm")
    top, bottom = cy0 + 26, c.h - 74
    left, right = 92, W - 96
    paths = [t["path"] for t in (A, B)]
    worst = max(p for ps in paths for p in ps if p)
    lo = 10 if worst <= 10 else 25 if worst <= 25 else 50        # below P50 sits on the bottom line, "P50+"
    n = len(snap["weeks"])
    X = lambda i: left + (right - left) * (i / max(n - 1, 1))
    Y = lambda r: top + (bottom - top) * ((min(r, lo) - 1) / (lo - 1))
    for r in sorted({1, lo // 2 if lo > 10 else 5, lo}):
        c.rect((left, Y(r), right, Y(r) + .5), L.LINE)
        c.text((left - 12, Y(r)), f"P{r}" + ("+" if r == lo and worst > lo else ""), L.font(600, 12), L.FAINT, "rm")
    for i, wk in enumerate(snap["weeks"]):
        c.text((X(i), bottom + 16), wk, L.font(600, 12), L.FAINT, "mm")
    c.text((left - 12, bottom + 16), "WK", L.font(700, 11), L.FAINT, "rm")
    cols_l = [COL[A["team"]], COL[B["team"]]]
    from PIL import ImageDraw
    d = ImageDraw.Draw(c.img)
    ends = []
    for t, col in reversed(list(zip((A, B), cols_l))):
        pts = [(X(i), Y(p)) for i, p in enumerate(t["path"]) if p]
        if len(pts) > 1:
            d.line([L.P(*p) for p in pts], fill=col, width=int(3.5 * L.S), joint="curve")
        for p in pts:
            r = 3.5
            d.ellipse([*L.P(p[0] - r, p[1] - r), *L.P(p[0] + r, p[1] + r)], fill=col)
        if pts:
            ends.append((t["team"], col, *pts[-1]))
    if len(ends) == 2 and abs(ends[0][3] - ends[1][3]) < 34:      # logos at the line ends, kept apart
        (ta, ca, xa, ya), (tb, cb, xb, yb) = ends
        m, up = (ya + yb) / 2, ya < yb or (ya == yb and ta == B["team"])
        ends = [(ta, ca, xa, ya, m - 17 if up else m + 17), (tb, cb, xb, yb, m + 17 if up else m - 17)]
    else:
        ends = [(*e, e[3]) for e in ends]
    for team, col, ex, ey, ly in ends:
        lx = ex + 28
        d.line([L.P(ex, ey), L.P(lx - 16, ly)], fill=col, width=int(2 * L.S))
        c.logo(team, lx, ly, 28)
        ring = 15
        d.ellipse([*L.P(lx - ring, ly - ring), *L.P(lx + ring, ly + ring)], outline=col, width=int(2 * L.S))
    c.footer("Team Rating = average of the Game Ratings: win/loss + opponent strength + margin + venue.", size=14)
    return c.img


def main():
    import reply_book as R
    site_dir, bot_dir, a, b, out = sys.argv[1:6]
    snap = snapshot(R.Book(site_dir, bot_dir), a, b)
    render(snap).save(out, optimize=True)
    print(out, "\nALT:", alt(snap))


if __name__ == "__main__":
    main()
