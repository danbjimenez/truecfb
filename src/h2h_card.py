"""TrueCFB comparison cards (1920 x 2400, 4:5) for a post Dan shares in Telegram that compares or argues about teams
(Dan, 1 Dec 2026). The reply bot's model names the teams; its text, the post's caption, sums up what the numbers
say. Every number on a card comes from the engine's published files.

  snapshot(book, *teams) -> a dict of the published numbers (saved with the draft, so the card drawn at posting
                            time is the card Dan approved)
  render(snap)           -> the PNG; the layout follows the number of teams
  alt(snap)              -> alt text

Two teams, head to head (higher-ranked on the left): position, Team Rating, record, conference, CFP and AP
ranks; the gap; the Team Rating split into the four averages every Game Rating adds up (win/loss, opponent
strength, margin, venue; site/rank_<season>.json), with a bar toward the team each part favors; their game,
best wins, lowest Game Ratings; each team's position after every week.

Three or four teams, side by side: a standings strip (gap to the top team), a grid with a column per team (the
four parts, best win, lowest Game Rating; the best in each row in white), their games against each other, and the
position chart.

Five to MAX_TEAMS, a rankings table: a row per team, columns for Team Rating and its four parts.

The position chart marks conference championship weekend "CG" (a shaded column; the point whose games are all
played in December, before the postseason), and the two-team card lists the title games its teams played. A
playoff or bowl preview (preview_card.py) adds "seed", "host" and "label" to the snapshot: seeds in the headline,
"<label>, at <host>" in the brand tab.

Usage: h2h_card.py <site_dir> <bot_dir> <out.png> <team> <team> [<team> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look as L  # noqa: E402

PARTS = (("result", "WIN/LOSS", "the record: 70 a win, 30 a loss"),
         ("strength", "OPPONENT STRENGTH", "who they played"),
         ("margin", "MARGIN", "how much they won or lost by"),
         ("venue", "VENUE", "where they played"))
MAX_TEAMS = 16         # a whole conference; more than that gets no card (the Live Leaderboard card covers the top 25)


# ---------- data ----------

def _game(g):
    return {"opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": g[6], "date": g[0]}


def snapshot(book, *teams):
    """The published numbers for the teams (names as the engine writes them) in the current season, best first."""
    y = book.current
    snaps = book.snaps(y)
    keys = [k for k in snaps if k not in ("w1", "final")]          # w1: everyone at 50 before a game is played
    if "final" in snaps:
        keys.append("final")
    last = snaps[keys[-1]]
    out = []
    for t in teams:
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
    cg = title_week(book, y, keys)
    snap = {"season": y, "when": book.when(y), "teams": out, "meeting": None, "games": [],
            "weeks": [("CG" if k == cg else "F" if k == "final" else str(int(k[1:]) - 1) if k.startswith("w") else
                       str(len([x for x in keys if x.startswith("w")]) + 1)) for k in keys],
            "title_games": [{"team": t["team"], **_game(g)} for t in out for g in book.games(t["team"], y)
                            if cg and g[-1] == cg]}
    if len(out) == 2:
        m = book.meeting(out[0]["team"], out[1]["team"], y)
        snap["meeting"] = [_game(g) for g in m] if m else None
    elif len(out) <= 4:                          # their games against each other, from the better team's side
        for i, ta in enumerate(out):
            for tb in out[i + 1:]:
                m = book.meeting(ta["team"], tb["team"], y)
                if m:
                    snap["games"].append({"team": ta["team"], **_game(m[0]), "opp_gr": m[1][6]})
        snap["games"].sort(key=lambda g: (int(g["date"][:2]) < 7, g["date"]))
    return snap


def title_week(book, y, keys):
    """The snapshot id of conference championship weekend: the last regular-season point whose games are all
    played in December (bowls and the playoff go to "final"), or None when the season has not reached it."""
    dates = {}
    for t in book.teams(y):
        for g in book.games(t, y):
            dates.setdefault(g[-1], set()).add(g[0])
    weeks = [k for k in keys if k != "final" and dates.get(k) and all(d.startswith("12-") for d in dates[k])]
    return weeks[-1] if weeks else None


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
    ts = snap["teams"]
    def one(t, best=True):
        p = t["parts"]
        s = (f"{t['team']}: P{t['rank']}, Team Rating {num(t['rating'])}, {t['wins']}-{t['losses']}. "
             f"Win/loss {num(p['result'])}, opponent strength {num(p['strength'], True)}, margin "
             f"{num(p['margin'], True)}, venue {num(p['venue'], True)}.")
        if best and t["best"]:
            g = t["best"]
            s += f" Best win: {g['pf']}-{g['pa']} {where(g)} {g['opp']}, Game Rating {num(g['gr'])}."
        return s
    if len(ts) == 2:
        a, b = ts
        g = gap(snap)
        hi, lo = (a, b) if g >= 0 else (b, a)
        head = (f"Head to head, TrueCFB, {snap['when']}: " + (f"{a['team']} and {b['team']} level" if not g else
                f"{hi['team']} {num(abs(g))} ahead of {lo['team']}") + " in Team Rating. ")
        meet = ""
        if snap["meeting"]:
            g = snap["meeting"][0]
            meet = f" They played: {a['team']} {g['pf']}-{g['pa']} {where(g)} {b['team']}."
        body = one(a) + " " + one(b) + meet
        if snap.get("title_games"):
            body += " Conference title games: " + "; ".join(
                f"{g['team']} {result(g)} {where(g)} {g['opp']}" for g in snap["title_games"]) + "."
    else:
        head = f"{len(ts)} teams side by side by TrueCFB Team Rating, {snap['when']}. "
        body = " ".join(one(t, len(ts) <= 4) for t in ts)
        if snap["games"]:
            body += " Their games: " + "; ".join(f"{g['team']} {g['pf']}-{g['pa']} {where(g)} {g['opp']}"
                                                  for g in snap["games"]) + "."
    path = "" if len(ts) > 4 else " Position after each week: " + "; ".join(
        f"{t['team']} " + ", ".join(str(p) if p else "-" for p in t["path"]) for t in ts) + "."
    return (head + body + path)[:1000]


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


FALLBACK = ("#ffffff", "#b4b4c0", "#7c7c88")      # for a team whose color looks like one already used


def colors(*teams):
    """Each team's color for its bars and line, in order; a team whose color looks like one before it gets white,
    then light gray, then gray."""
    out = []
    for t in teams:
        c = line_color(t["team"])
        if any(alike(c, o) for o in out):
            c = next((_rgb(f) for f in FALLBACK if _rgb(f) not in out), _rgb(FALLBACK[-1]))
        out.append(c)
    return out


def chart(c, snap, teams, col, top, bottom):
    """Each team's position after every week, one line each, logos at the line ends kept apart."""
    from PIL import ImageDraw
    W = c.w
    c.text((40, top - 26), "POSITION AFTER EACH WEEK", L.font(700, 14), L.WHITE, "lm")
    left, right = 92, W - 96
    worst = max(p for t in teams for p in t["path"] if p)
    lo = 10 if worst <= 10 else 25 if worst <= 25 else 50        # below P50 sits on the bottom line, "P50+"
    n = len(snap["weeks"])
    X = lambda i: left + (right - left) * (i / max(n - 1, 1))
    Y = lambda r: top + (bottom - top) * ((min(r, lo) - 1) / (lo - 1))
    if "CG" in snap["weeks"]:                       # conference championship weekend, shaded
        i = snap["weeks"].index("CG")
        x0 = (X(i - 1) + X(i)) / 2 if i else X(i) - 20
        x1 = (X(i) + X(i + 1)) / 2 if i < n - 1 else right + 20
        c.rect((x0, top - 12, x1, bottom + 4), "#22222c")
        tg = snap.get("title_games")
        if tg is not None and len(teams) == 2:
            note = "CG = TITLE GAMES: " + ("; ".join(f"{g['team']} {result(g)} {where(g)} {g['opp']}" for g in tg)
                                           if tg else "neither team played")
        else:
            note = "CG = conference title games"
        c.text((W - 40, top - 26), note, c.fit(note, W - 80 - 300, 600, 13), L.DIM, "rm")
    for r in sorted({1, lo // 2 if lo > 10 else 5, lo}):
        c.rect((left, Y(r), right, Y(r) + .5), L.LINE)
        c.text((left - 12, Y(r)), f"P{r}" + ("+" if r == lo and worst > lo else ""), L.font(600, 12), L.FAINT, "rm")
    for i, wk in enumerate(snap["weeks"]):
        c.text((X(i), bottom + 16), wk, L.font(700 if wk == "CG" else 600, 12), L.WHITE if wk == "CG" else L.FAINT, "mm")
    c.text((left - 12, bottom + 16), "WK", L.font(700, 11), L.FAINT, "rm")
    d = ImageDraw.Draw(c.img)
    ends = []
    for t in reversed(teams):                      # the best team's line on top
        pts = [(X(i), Y(p)) for i, p in enumerate(t["path"]) if p]
        if len(pts) > 1:
            d.line([L.P(*p) for p in pts], fill=col[t["team"]], width=int(3.5 * L.S), joint="curve")
        for p in pts:
            r = 3.5
            d.ellipse([*L.P(p[0] - r, p[1] - r), *L.P(p[0] + r, p[1] + r)], fill=col[t["team"]])
        if pts:
            ends.append([t["team"], *pts[-1], pts[-1][1]])
    ends.sort(key=lambda e: (e[2], [t["team"] for t in teams].index(e[0])))
    gapy = 32                                      # logos at least this far apart, in the chart's height
    for _ in range(20):
        moved = False
        for i in range(1, len(ends)):
            if ends[i][3] - ends[i - 1][3] < gapy:
                push = (gapy - (ends[i][3] - ends[i - 1][3])) / 2
                ends[i - 1][3] -= push
                ends[i][3] += push
                moved = True
        lo_y, hi_y = top - 10, bottom + 4
        shift = max(0, lo_y - ends[0][3]) - max(0, ends[-1][3] - hi_y) if ends else 0
        for e in ends:
            e[3] += shift
        if not moved:
            break
    for team, ex, ey, ly in ends:
        lx = ex + 28
        d.line([L.P(ex, ey), L.P(lx - 16, ly)], fill=col[team], width=int(2 * L.S))
        c.logo(team, lx, ly, 28)
        ring = 15
        d.ellipse([*L.P(lx - ring, ly - ring), *L.P(lx + ring, ly + ring)], outline=col[team], width=int(2 * L.S))


FOOT = "Team Rating = average of the Game Ratings: win/loss + opponent strength + margin + venue."


def render(snap):
    n = len(snap["teams"])
    return render_two(snap) if n == 2 else render_group(snap) if n <= 4 else render_table(snap)


def render_two(snap):
    c = L.Card(size=L.TALL)
    W = c.w
    A, B = snap["teams"]
    COL = dict(zip((A["team"], B["team"]), colors(A, B)))
    seed = snap.get("seed") or {}
    if snap.get("label"):
        c.brand_tab(snap["label"] + (f", at {snap['host']}" if snap.get("host") else ""))
    else:
        c.brand_tab(f"Head to head, {snap['when']}")
    head = " vs ".join(f"{seed[t['team']]} {t['team']}" if t["team"] in seed else t["team"] for t in (A, B)).upper()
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
    lab = f"{(A if g > 0 else B)['team'].upper()} AHEAD BY"     # a preview can put the lower-rated host on the left
    vf = L.wide(900, 24)
    vw = c.width(num(abs(g)), vf)
    c.text((W - 56, gy + 1), num(abs(g)) if g else "EVEN", vf, L.WHITE, "rm")
    if g:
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

    chart(c, snap, [A, B], COL, ry + 30, c.h - 74)
    c.footer(FOOT, size=14)
    return c.img


def best_of(values):
    """The best value in a row, for its white highlight (None for an empty row)."""
    vals = [v for v in values if v is not None]
    return max(vals) if vals else None


def render_group(snap):
    """Three or four teams side by side."""
    c = L.Card(size=L.TALL)
    W = c.w
    ts = snap["teams"]
    N = len(ts)
    COL = dict(zip([t["team"] for t in ts], colors(*ts)))
    c.brand_tab(f"Side by side, {snap['when']}")
    head = " · ".join(t["team"] for t in ts).upper()
    c.text((40, 108), head, c.fit(head, W - 80, 900, 44, widths=(125, 112, 100, 90, 80), smallest=24), L.WHITE, "lm")

    # --- standings strip ---
    hf = L.font(700, 12)
    c.text((W - 56, 146), "TEAM RATING", hf, L.DIM, "rm")
    c.text((W - 180, 146), "GAP", hf, L.DIM, "rm")
    y, RH = 158, 50
    for i, t in enumerate(ts):
        top, bot = y + i * RH, y + i * RH + RH - 6
        ym = (top + bot) / 2
        c.rect((40, top, W - 40, bot), L.ROW)
        c.pos_box(40, top, 96, bot, f"P{t['rank']}", t["rank"] == 1, 18)
        c.sliver(96, top, 101, bot, t["team"])
        c.logo(t["team"], 126, ym, 32)
        nm = t["team"].upper()
        c.text((154, ym - 8), nm, c.fit(nm, W - 380, 800, 20, widths=(112, 100, 90, 80)), L.WHITE, "lm")
        sub = " · ".join([f"{t['wins']}-{t['losses']}"] + ([t["conf"]] if t["conf"] else [])
                         + [f"{k} #{t[k.lower()]}" for k in ("CFP", "AP") if t[k.lower()]])
        c.text((154, ym + 12), sub, c.fit(sub, W - 380, 500, 13), L.DIM, "lm")
        if i:
            c.text((W - 180, ym + 1), L.gap(ts[0]["rating"] - t["rating"]), L.wide(800, 18), L.DIM, "rm")
        c.text((W - 56, ym + 1), num(t["rating"]), L.wide(900, 26), L.WHITE, "rm")
    y = y + N * RH + 22

    # --- the grid: a column per team ---
    c.text((40, y), "WHERE EACH TEAM RATING COMES FROM", L.font(700, 14), L.WHITE, "lm")
    c.text((W - 40, y), "AVERAGE PER GAME", L.font(700, 12), L.FAINT, "rm")
    gx0, gx1 = 300, W - 40
    cw = (gx1 - gx0) / N
    cx = [gx0 + cw * (i + .5) for i in range(N)]
    for i, t in enumerate(ts):
        c.logo(t["team"], cx[i], y + 34, 34)
        c.rect((cx[i] - 17, y + 54, cx[i] + 17, y + 57), COL[t["team"]])
    y += 64
    for k, label, what in PARTS:
        c.rect((40, y, W - 40, y + 40), L.ROW)
        c.text((56, y + 14), label, L.font(700, 13), L.WHITE, "lm")
        c.text((56, y + 29), what, c.fit(what, gx0 - 70, 500, 11), L.FAINT, "lm")
        vals = [t["parts"][k] for t in ts]
        top = best_of([round(v, 1) for v in vals])
        for i, v in enumerate(vals):
            win = round(v, 1) == top
            c.text((cx[i], y + 21), num(v) if k == "result" else num(v, True), L.wide(800 if win else 600, 19),
                   L.WHITE if win else L.DIM, "mm")
        y += 44
    for key, label in (("best", "BEST WIN"), ("low", "LOWEST GAME RATING")):
        c.rect((40, y, W - 40, y + 52), L.ROW)
        c.text((56, y + 18), label, L.font(700, 13), L.WHITE, "lm")
        c.text((56, y + 34), "Game Rating", L.font(500, 11), L.FAINT, "lm")
        top = best_of([t[key]["gr"] if t[key] else None for t in ts])
        for i, t in enumerate(ts):
            g = t[key]
            if not g:
                c.text((cx[i], y + 26), "none", L.font(600, 14), L.FAINT, "mm")
                continue
            win = g["gr"] == top
            c.text((cx[i], y + 18), num(g["gr"]), L.wide(800 if win else 600, 19), L.WHITE if win else L.DIM, "mm")
            line = f"{result(g)} {where(g)} {g['opp']}"
            c.text((cx[i], y + 38), line, c.fit(line, cw - 10, 600, 12, widths=(100, 90, 80, 70), smallest=8), L.FAINT, "mm")
        y += 56

    # --- their games against each other ---
    shown = snap["games"][:4]
    if shown:
        y += 18
        c.text((40, y), "THEIR GAMES", L.font(700, 14), L.WHITE, "lm")
        c.text((W - 40, y), "GAME RATINGS", L.font(700, 12), L.FAINT, "rm")
        y += 14
        for g in shown:
            c.rect((40, y, W - 40, y + 36), L.ROW)
            c.logo(g["team"], 62, y + 18, 24)
            line = f"{g['team']} {result(g)} {where(g)} {g['opp']}"
            c.text((84, y + 19), line, c.fit(line, W - 300, 700, 16, widths=(100, 90, 80)), L.WHITE, "lm")
            c.text((W - 56, y + 19), f"{num(g['gr'])} · {num(g['opp_gr'])}", L.wide(700, 16), L.WHITE, "rm")
            y += 40
        if len(snap["games"]) > len(shown):
            c.text((40, y + 6), f"and {len(snap['games']) - len(shown)} more", L.font(500, 12), L.FAINT, "lm")
            y += 14
    chart(c, snap, ts, COL, y + 44, c.h - 74)
    c.footer(FOOT, size=14)
    return c.img


def render_table(snap):
    """Five to MAX_TEAMS teams: a row per team, columns for Team Rating and its four parts."""
    c = L.Card(size=L.TALL)
    W = c.w
    ts = snap["teams"][:MAX_TEAMS]
    N = len(ts)
    c.brand_tab(f"Side by side, {snap['when']}")
    c.text((40, 108), "HOW THEY STACK UP", L.wide(900, 44), L.WHITE, "lm")
    c.text((40, 146), f"{N} teams by TrueCFB Team Rating, and the four parts that add up to it (average per game)",
           L.font(500, 16), L.DIM, "lm")
    NX, RX, TX = 150, 452, 548                   # name, record, Team Rating (centres for the last two)
    PX0, PX1 = 610, W - 40
    pw = (PX1 - PX0) / 4
    pcx = [PX0 + pw * (i + .5) for i in range(4)]
    hf = L.font(700, 11)
    hy = 186
    c.text((RX, hy), "REC", hf, L.DIM, "mm")
    c.text((TX, hy - 7), "TEAM", hf, L.WHITE, "mm")
    c.text((TX, hy + 7), "RATING", hf, L.WHITE, "mm")
    for x, (a, b) in zip(pcx, (("WIN/", "LOSS"), ("OPP.", "STRENGTH"), ("", "MARGIN"), ("", "VENUE"))):
        c.text((x, hy - 7), a, hf, L.DIM, "mm")
        c.text((x, hy + 7), b, hf, L.DIM, "mm")
    top0, avail = 206, c.h - 74 - 206
    RH = min(124, avail / N)
    f = max(1.0, min(1.45, RH / 62))             # fewer teams: taller rows, bigger type
    two = RH >= 76                               # room for the best win under the name
    keys = [k for k, _, _ in PARTS]
    lo = {k: min(t["parts"][k] for t in ts) for k in keys}
    hi = {k: max(t["parts"][k] for t in ts) for k in keys}
    best = {k: round(hi[k], 1) for k in keys}
    for i, t in enumerate(ts):
        top, bot = top0 + i * RH, top0 + i * RH + RH - 4
        ym = (top + bot) / 2
        c.rect((40, top, W - 40, bot), L.ROW)
        c.pos_box(40, top, 92, bot, f"P{t['rank']}", t["rank"] == 1, round(16 * f))
        c.sliver(92, top, 97, bot, t["team"])
        c.logo(t["team"], 122, ym, min(32 * f, RH - 14))
        nx = NX + (8 * (f - 1) / .45)
        nm = t["team"].upper()
        ny = ym - 10 * f if two else ym + 1
        c.text((nx, ny), nm, c.fit(nm, RX - nx - 36, 800, round(18 * f), widths=(100, 90, 80, 70)), L.WHITE, "lm")
        if two and t["best"]:
            g = t["best"]
            line = f"Best win: {result(g)} {where(g)} {g['opp']}, {num(g['gr'])}"
            c.text((nx, ym + 14 * f), line, c.fit(line, RX - nx - 30, 500, round(12 * f), widths=(100, 90, 80)), L.DIM, "lm")
        c.text((RX, ym + 1), f"{t['wins']}-{t['losses']}", L.font(600, round(15 * f)), L.DIM, "mm")
        c.text((TX, ym + 1), num(t["rating"]), L.wide(900, round(21 * f)), L.WHITE, "mm")
        for x, k in zip(pcx, keys):
            v = t["parts"][k]
            span = hi[k] - lo[k]
            share = (v - lo[k]) / span if span else 1.0
            bx0, bh = x - pw / 2 + 10, 2 * f
            by = bot - 6 * f
            c.rect((bx0, by - bh, bx0 + (pw - 20), by), L.ASPHALT)
            c.rect((bx0, by - bh, bx0 + max(2, (pw - 20) * share), by), L.FAINT)
            win = round(v, 1) == best[k]
            c.text((x, ym - 1 * f), num(v) if k == "result" else num(v, True), L.wide(800 if win else 600, round(16 * min(f, 1.25))),
                   L.WHITE if win else L.DIM, "mm")
    c.footer("White: the best in each column. The four parts add up to the Team Rating.", size=14)
    return c.img


def main():
    import reply_book as R
    site_dir, bot_dir, out, *teams = sys.argv[1:]
    snap = snapshot(R.Book(site_dir, bot_dir), *teams)
    render(snap).save(out, optimize=True)
    print(out, "\nALT:", alt(snap))


if __name__ == "__main__":
    main()
