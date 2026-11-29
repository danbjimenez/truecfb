"""TrueCFB playoff-bubble graphics (2400 x 1350 each), with short posts for X. Made 29 Nov 2026 for the
argument over the last playoff spots; drawn by hand for now (no bot step).

  face_off   The bubble side by side: TrueCFB #8 to #14, one column each, with the math (Win/Loss +
             Opp. strength + Margin + Venue = Team Rating), wins over the TrueCFB top 25, best win, worst
             loss and AP rank. The best value in a row is blue, the worst orange.
  scatter    Record or schedule? Every top-25 team placed by schedule (average opponent strength, across)
             and results (win/loss + margin, up). Since a Team Rating is the two added together (plus a
             small venue part), each diagonal line is one Team Rating: a team above a line and to its left
             earned the same rating with more wins and an easier schedule.
  slope      Three rankings at once: the bubble teams' spots in the committee's latest ranking, this week's
             AP poll and TrueCFB, joined by a line per team.

Every number comes from what the engine published (site/rank_<season>.json, sched_<season>.json,
rankings.json) and the saved polls (data/polls). Team colors and logos mark the teams, as on the bracket card
(docs/BRAND.md); they are never an input.

Usage: bubble_cards.py <site_dir> <data_dir> <out_dir>     (writes the three PNGs and prints the posts)
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card as C  # noqa: E402

S = 2
W, H = C.W, C.H
BUBBLE = range(8, 15)          # TrueCFB #8 to #14 (Dan, 29 Nov 2026)


# ---------- data ----------

def snapshot(site_dir, data_dir):
    D = json.load(open(os.path.join(site_dir, "data.json")))
    cur = D["current"]
    season = str(cur["season"])
    rows = json.load(open(os.path.join(site_dir, f"rank_{season}.json")))[cur["default"]]
    sched = json.load(open(os.path.join(site_dir, f"sched_{season}.json")))["games"]
    point = next(s["label"] for s in D["seasons"][season] if s["id"] == cur["default"])
    polls = json.load(open(os.path.join(data_dir, "polls", f"{season}.json"))).get("regular", {})
    colors = json.load(open(os.path.join(data_dir, "team_colors.json")))
    weeks = sorted(polls, key=int)
    last = lambda kind: next(((int(w), polls[w][kind]) for w in reversed(weeks) if polls[w].get(kind)), (None, []))
    cfp_week, cfp = last("cfp")
    ap_week, ap = last("ap")
    cfp, ap = {t: r for r, t in cfp}, {t: r for r, t in ap}
    rank = {r[1]: r[0] for r in rows}

    def team(r):
        t, gs = r[1], sched.get(r[1], [])
        wins = [g for g in gs if g[3] > g[4]]
        losses = [g for g in gs if g[3] < g[4]]
        best = max(wins, key=lambda g: g[6]) if wins else None
        worst = min(losses, key=lambda g: g[6]) if losses else None
        game = lambda g: None if g is None else {"opp": g[1], "pf": g[3], "pa": g[4], "gr": g[6], "fcs": bool(g[8]),
                                                 "opp_rank": rank.get(g[1])}
        return {"team": t, "rank": r[0], "rating": r[2], "wins": r[3], "losses": r[4],
                "parts": r[7:11] if len(r) > 10 else None, "color": colors.get(t),
                "top25_wins": sum(1 for g in wins if not g[8] and rank.get(g[1], 999) <= 25),
                "best": game(best), "worst": game(worst), "ap": ap.get(t), "cfp": cfp.get(t)}
    teams = [team(r) for r in rows if r[0] <= 25]
    bubble_names = {t["team"] for t in teams if t["rank"] in BUBBLE}
    # The slope chart also takes any team the AP or committee has 8 to 14 (the argument is about their spots too)
    extra = [team(r) for r in rows if r[1] not in bubble_names and (8 <= ap.get(r[1], 99) <= 14 or 8 <= cfp.get(r[1], 99) <= 14)]
    return {"season": int(season), "point": point, "teams": teams, "extra": extra,
            "cfp_week": cfp_week, "ap_week": ap_week}


def bubble(snap):
    return [t for t in snap["teams"] if t["rank"] in BUBBLE]


def when(snap):
    p = snap["point"]
    return f"games {p[0].lower()}{p[1:]}" if p.startswith("Through") else p.lower()


def num(x, signed=False):
    v = f"{x:+.1f}" if signed else f"{x:.1f}"
    v = v.replace("-", C.MINUS)
    return "0.0" if signed and v in ("+0.0", C.MINUS + "0.0") else v


# ---------- drawing helpers ----------

def font(kind, weight, size):
    return C.font(kind, weight, size)


def P(*v):
    return tuple(round(x * S) for x in v)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(c):
    v = [(x / 255) / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def on_white(hexcolor):
    """The team color darkened until it reads on the light card (3:1), as the CFP card's lines do."""
    c, bl = rgb(hexcolor or "#5d6b63"), lum(rgb(C.BG))
    for _ in range(20):
        if (max(lum(c), bl) + .05) / (min(lum(c), bl) + .05) >= 3:
            break
        c = tuple(round(v * .88) for v in c)
    return c


def under_white(hexcolor):
    """The team color darkened until white text on it reads (3:1), as on the bracket card."""
    c = rgb(hexcolor) if hexcolor else (60, 90, 74)
    for _ in range(20):
        if 1.05 / (lum(c) + .05) >= 3:
            break
        c = tuple(round(v * .9) for v in c)
    return c


def canvas(kicker, title):
    img = Image.new("RGB", (W * S, H * S), C.BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W * S, 112 * S], fill=C.ACCENT)
    d.text(P(48, 20), kicker, font=font("body", 600, 18), fill=C.ON_MUTED)
    d.text(P(46, 72), title, font=font("display", 700, 50), fill=C.ON_ACCENT, anchor="lm")
    return img, d


def footer(d, note=""):
    tl = lambda text, f: d.textlength(text, font=f) / S
    fy = H - 28
    d.line([P(48, fy - 22), P(W - 48, fy - 22)], fill=C.LINE, width=S)
    wf = font("display", 700, 30)
    d.text(P(48, fy), "True", font=wf, fill=C.INK, anchor="lm")
    tx = 48 + tl("True", wf)
    d.text(P(tx, fy), "CFB", font=wf, fill=C.ACCENT, anchor="lm")
    tx += tl("CFB", wf) + 18
    d.text(P(tx, fy + 1), note or C.TAGLINE, font=font("body", 400, 17 if note else 19), fill=C.MUTED, anchor="lm")
    d.text(P(W - 48, fy), "truecfb.com", font=font("body", 600, 20), fill=C.INK, anchor="rm")


def logo(img, d, team, cx, cy, r):
    d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], fill="#ffffff")
    p = os.path.join(C.LOGO_DIR, C.slug(team) + ".png")
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        im.thumbnail((int(r * 1.5 * S), int(r * 1.5 * S)), Image.LANCZOS)
        img.paste(im, (int(cx * S - im.width / 2), int(cy * S - im.height / 2)), im)


# ---------- 1. the bubble, side by side ----------

def face_off(snap):
    teams = bubble(snap)
    img, d = canvas(f"TrueCFB · {snap['season']}, {when(snap)}", "The bubble, side by side")
    d.text(P(W - 48, 72), "TrueCFB #8 to #14: who has the better case?", font=font("body", 500, 17),
           fill=C.ON_MUTED, anchor="rm")
    L, X0 = 48, 232
    cw = (W - 48 - X0) / len(teams)
    cx = lambda i: X0 + cw * i + cw / 2
    # Column heads: rank, then the team on a bar in its color with its logo
    for i, t in enumerate(teams):
        d.text(P(cx(i), 140), f"#{t['rank']}", font=font("display", 700, 30), fill=C.ACCENT, anchor="mm")
        c = under_white(t["color"])
        x0, x1 = X0 + cw * i + 4, X0 + cw * (i + 1) - 4
        d.rounded_rectangle([*P(x0, 160), *P(x1, 198)], radius=7 * S, fill=c)
        logo(img, d, t["team"], x0 + 18, 179, 13)
        name = t["team"].upper()
        f = font("display", 700, 17)
        while d.textlength(name, font=f) / S > x1 - x0 - 40 and f.size > 12 * S:
            f = font("display", 700, f.size / S - 1)
        d.text(P(x0 + 36, 179), name, font=f, fill="#ffffff", anchor="lm")

    def colored(vals, better_high=True):
        """Blue for the group's best value, orange for its worst (none when all are equal)."""
        good = [v for v in vals if v is not None]
        if not good or max(good) == min(good):
            return [C.INK] * len(vals)
        hi, lo = (max(good), min(good)) if better_high else (min(good), max(good))
        return [C.UP if v == hi else C.DOWN if v == lo else C.INK for v in vals]

    rows = [
        ("Team Rating", [t["rating"] for t in teams], lambda t: num(t["rating"]), True, ("display", 700, 26)),
        ("Record", [t["wins"] - t["losses"] for t in teams], lambda t: f"{t['wins']}-{t['losses']}", True, ("display", 600, 22)),
        ("Win/Loss", [t["parts"][0] for t in teams], lambda t: num(t["parts"][0]), True, ("display", 600, 22)),
        ("+ Opp. strength", [t["parts"][1] for t in teams], lambda t: num(t["parts"][1], True), True, ("display", 600, 22)),
        ("+ Margin", [t["parts"][2] for t in teams], lambda t: num(t["parts"][2], True), True, ("display", 600, 22)),
        ("+ Venue", [None] * len(teams), lambda t: num(t["parts"][3], True), True, ("display", 600, 22)),
        ("Wins over the TrueCFB top 25", [t["top25_wins"] for t in teams], lambda t: str(t["top25_wins"]), True, ("display", 600, 22)),
    ]
    y = 226
    for k, (label, vals, text, high, fspec) in enumerate(rows):
        if k:
            d.line([P(L, y - 18), P(W - 48, y - 18)], fill=C.LINE, width=S)
        d.text(P(L, y), label, font=font("body", 500, 14), fill=C.MUTED, anchor="lm")
        cols = colored(vals, high)
        for i, t in enumerate(teams):
            d.text(P(cx(i), y), text(t), font=font(*fspec), fill=C.ACCENT if k == 0 else cols[i], anchor="mm")
        y += 36

    def game_cell(i, g, y, won):
        if not g:
            d.text(P(cx(i), y), "none", font=font("body", 400, 13), fill=C.MUTED, anchor="mm")
            return
        opp = g["opp"] + ("" if g["fcs"] or g["opp_rank"] is None else f" (#{g['opp_rank']})")
        f = font("display", 600, 16)
        while d.textlength(opp, font=f) / S > cw - 8 and f.size > 11 * S:
            f = font("display", 600, f.size / S - 1)
        d.text(P(cx(i), y - 9), opp, font=f, fill=C.INK, anchor="mm")
        score = f"{max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])} · {num(g['gr'])}"
        d.text(P(cx(i), y + 10), ("W " if won else "L ") + score, font=font("body", 500, 12), fill=C.MUTED, anchor="mm")

    for label, key, won in (("Best win", "best", True), ("Worst loss", "worst", False)):
        d.line([P(L, y - 18), P(W - 48, y - 18)], fill=C.LINE, width=S)
        d.text(P(L, y - 8), label, font=font("body", 500, 14), fill=C.MUTED, anchor="lm")
        d.text(P(L, y + 10), "(Game Rating)", font=font("body", 400, 12), fill=C.MUTED, anchor="lm")
        for i, t in enumerate(teams):
            game_cell(i, t[key], y, won)
        y += 44
    d.line([P(L, y - 20), P(W - 48, y - 20)], fill=C.LINE, width=S)
    d.text(P(L, y), "AP poll", font=font("body", 500, 14), fill=C.MUTED, anchor="lm")
    vals = [t["ap"] for t in teams]
    cols = colored([-v if v else None for v in vals], True)
    for i, t in enumerate(teams):
        d.text(P(cx(i), y), f"#{t['ap']}" if t["ap"] else "NR", font=font("display", 600, 22), fill=cols[i], anchor="mm")
    footer(d, "Blue: best on the bubble · orange: worst · Team Rating = Win/Loss + Opp. strength + Margin + Venue")
    return img


# ---------- 2. record or schedule? ----------

def scatter(snap):
    teams = snap["teams"]
    hot = {t["team"] for t in bubble(snap)}
    img, d = canvas(f"TrueCFB top 25 · {snap['season']}, {when(snap)}", "Record or schedule?")
    tl = lambda text, f: d.textlength(text, font=f) / S
    pts = [(t, t["parts"][1], t["parts"][0] + t["parts"][2]) for t in teams if t["parts"]]
    xs, ys = [p[1] for p in pts], [p[2] for p in pts]
    xlo, xhi = int(min(xs)) - 1.5, int(max(xs)) + 1.5
    ylo, yhi = int(min(ys)) - 1.5, int(max(ys)) + 1.5
    x0, x1, y0, y1 = 96, 840, 140, 580
    X = lambda v: x0 + (v - xlo) / (xhi - xlo) * (x1 - x0)
    Y = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    d.rectangle([*P(x0, y0), *P(x1, y1)], fill="#ffffff", outline=C.LINE, width=S)
    # Team Rating lines: rating = opponent strength + (win/loss + margin) + venue; venue is about -0.5 here
    venue = sum(t["parts"][3] for t, _, _ in pts) / len(pts)
    lab_f = font("body", 500, 11)
    for rt in range(int(min(xs) + min(ys)) // 5 * 5, int(max(xs) + max(ys)) + 6, 5):
        seg = []
        for i in range(0, 401):
            xv = xlo + (xhi - xlo) * i / 400
            yv = rt - venue - xv
            if ylo <= yv <= yhi:
                seg.append((xv, yv))
        if len(seg) < 2:
            continue
        d.line([P(X(a), Y(b)) for a, b in seg], fill="#c9d3cb", width=S)
        a, b = seg[-1]          # label at the lower-right end of the line
        d.text(P(X(a) - 4, Y(b) - 8), f"{rt}", font=lab_f, fill=C.MUTED, anchor="rm")
    d.text(P(x1 - 4, y0 - 10), "Team Rating lines", font=font("body", 600, 11), fill=C.MUTED, anchor="rm")
    # Axes
    for v in range(int(xlo) + 1, int(xhi) + 1, 2):
        d.text(P(X(v), y1 + 14), (f"+{v}" if v > 0 else str(v).replace("-", C.MINUS)), font=font("body", 400, 12),
               fill=C.MUTED, anchor="mm")
    for v in range(int(ylo) + 1, int(yhi) + 1, 2):
        d.text(P(x0 - 8, Y(v)), str(v), font=font("body", 400, 12), fill=C.MUTED, anchor="rm")
    d.text(P((x0 + x1) / 2, y1 + 34), "Schedule: average opponent strength (tougher to the right)",
           font=font("body", 600, 13), fill=C.INK, anchor="mm")
    lab = Image.new("RGBA", (int(440 * S), int(24 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((0, 0), "Results: win/loss + margin (better going up)", font=font("body", 600, 13), fill=C.INK)
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (int(30 * S), int(((y0 + y1) / 2) * S - lab.height / 2)), lab)
    # Points: the rest first, then the bubble on top; labels placed where they do not overlap
    boxes = []

    def place(x, y, text, f, r):
        w, h = tl(text, f), 14
        for dx, dy, anchor in ((r + 4, 0, "lm"), (-r - 4, 0, "rm"), (0, -r - 9, "mm"), (0, r + 9, "mm"),
                               (r + 4, -12, "lm"), (r + 4, 12, "lm"), (-r - 4, -12, "rm"), (-r - 4, 12, "rm")):
            bx = x + dx if anchor == "lm" else x + dx - w if anchor == "rm" else x + dx - w / 2
            box = (bx - 2, y + dy - h / 2, bx + w + 2, y + dy + h / 2)
            if box[0] < x0 + 2 or box[2] > x1 - 2 or box[1] < y0 + 2 or box[3] > y1 - 2:
                continue
            if all(box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3] for b in boxes):
                boxes.append(box)
                return x + dx, y + dy, anchor
        return None

    order = sorted(pts, key=lambda p: p[0]["team"] in hot)
    for t, xv, yv in order:
        is_hot = t["team"] in hot
        r = 8 if is_hot else 4.5
        boxes.append((X(xv) - r, Y(yv) - r, X(xv) + r, Y(yv) + r))
    for t, xv, yv in sorted(pts, key=lambda p: (p[0]["team"] not in hot, p[0]["rank"])):
        is_hot = t["team"] in hot
        r = 8 if is_hot else 4.5
        fill = on_white(t["color"]) if is_hot else (182, 193, 186)
        d.ellipse([*P(X(xv) - r, Y(yv) - r), *P(X(xv) + r, Y(yv) + r)], fill=fill, outline="#ffffff", width=S)
        f = font("display", 600 if is_hot else 500, 15 if is_hot else 12)
        spot = place(X(xv), Y(yv), f"{t['rank']} {t['team']}", f, r)
        if spot:
            d.text(P(spot[0], spot[1]), f"{t['rank']} {t['team']}", font=f, fill=C.INK if is_hot else C.MUTED, anchor=spot[2])
    # Side panel: how to read it, and what the bubble shows
    px = 876
    d.text(P(px, 150), "HOW TO READ IT", font=font("body", 600, 13), fill=C.MUTED)
    lines = ["Up: better results (win/loss", "and margin). Right: tougher", "schedule. Each diagonal line is",
             "one Team Rating, so two teams on", "the same line are rated the same,", "however they got there."]
    for i, ln in enumerate(lines):
        d.text(P(px, 176 + i * 20), ln, font=font("body", 400, 14), fill=C.INK)
    b = bubble(snap)
    tough = max(b, key=lambda t: t["parts"][1])
    soft = min(b, key=lambda t: t["parts"][1])
    best = max(b, key=lambda t: t["parts"][0] + t["parts"][2])
    d.text(P(px, 320), "THE BUBBLE (TrueCFB #8 to #14)", font=font("body", 600, 13), fill=C.MUTED)
    facts = [(f"Toughest schedule: {tough['team']}", f"{num(tough['parts'][1], True)} opp. strength, {tough['wins']}-{tough['losses']}"),
             (f"Easiest schedule: {soft['team']}", f"{num(soft['parts'][1], True)} opp. strength, {soft['wins']}-{soft['losses']}"),
             (f"Best results: {best['team']}", f"{num(best['parts'][0] + best['parts'][2])} win/loss + margin")]
    for i, (a, c) in enumerate(facts):
        d.text(P(px, 348 + i * 46), a, font=font("display", 600, 18), fill=C.INK)
        d.text(P(px, 370 + i * 46), c, font=font("body", 400, 13), fill=C.MUTED)
    footer(d)
    return img


# ---------- 3. three rankings at once ----------

def slope(snap):
    teams = bubble(snap) + snap["extra"]
    img, d = canvas(f"The bubble in three rankings · {snap['season']}", "Committee, AP, TrueCFB")
    tl = lambda text, f: d.textlength(text, font=f) / S
    cols = [("CFP committee", "cfp", f"week {snap['cfp_week']} ranking, before rivalry week"),
            ("AP poll", "ap", f"week {snap['ap_week']} poll"),
            ("TrueCFB", "rank", when(snap))]
    xs = [360, 600, 840]
    ranks = [t[k] for t in teams for _, k, _ in cols if t.get(k)]
    lo, hi = max(1, min(ranks) - 1), min(25, max(ranks) + 1)
    y0, y1 = 190, 560
    has_nr = any(not t.get(k) for t in teams for _, k, _ in cols)
    NR = hi + 1 if has_nr else hi
    Y = lambda r: y0 + ((r or NR) - lo) / (NR - lo) * (y1 - y0)
    for (title, _, sub), x in zip(cols, xs):
        TF = font("display", 700, 24)
        if title == "TrueCFB":
            tx = x - tl("TrueCFB", TF) / 2
            d.text(P(tx, 140), "True", font=TF, fill=C.INK, anchor="lm")
            d.text(P(tx + tl("True", TF), 140), "CFB", font=TF, fill=C.ACCENT, anchor="lm")
        else:
            d.text(P(x, 140), title, font=TF, fill=C.INK, anchor="mm")
        d.text(P(x, 162), sub, font=font("body", 400, 12), fill=C.MUTED, anchor="mm")
    for r in range(lo, NR + 1):
        y = Y(r)
        d.line([P(xs[0] - 14, y), P(xs[-1] + 14, y)], fill="#e3e8e3", width=S)
        d.text(P(xs[0] - 22, y), "NR" if has_nr and r == NR else str(r), font=font("body", 500, 12), fill=C.MUTED, anchor="rm")
    order = sorted(teams, key=lambda t: t["rank"])
    for t in sorted(teams, key=lambda t: -t["rank"]):     # bubble on top
        c = on_white(t["color"])
        pts = [(x, Y(t.get(k))) for (_, k, _), x in zip(cols, xs)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            d.line([P(xa, ya), P(xb, yb)], fill=c, width=int(3 * S))
        for (x, y), (_, k, _) in zip(pts, cols):
            d.ellipse([*P(x - 11, y - 11), *P(x + 11, y + 11)], fill=c, outline="#ffffff", width=S)
            v = t.get(k)
            d.text(P(x, y), str(v) if v else "–", font=font("display", 700, 13), fill="#ffffff", anchor="mm")
    # Names at the TrueCFB end, nudged apart when two sit close
    used = []
    for t in order:
        y = Y(t["rank"])
        while any(abs(y - u) < 17 for u in used):
            y += 17
        used.append(y)
        d.text(P(xs[-1] + 22, y), t["team"], font=font("display", 600, 18), fill=C.INK, anchor="lm")
        d.text(P(xs[-1] + 22 + tl(t["team"], font("display", 600, 18)) + 6, y + 1), f"{t['wins']}-{t['losses']} · {num(t['rating'])}",
               font=font("body", 400, 12), fill=C.MUTED, anchor="lm")
    # Names at the committee end too
    used = []
    for t in sorted(teams, key=lambda t: t["cfp"] or 99):
        y = Y(t["cfp"])
        while any(abs(y - u) < 17 for u in used):
            y += 17
        used.append(y)
        d.text(P(xs[0] - 50, y), t["team"], font=font("display", 600, 16), fill=C.INK, anchor="rm")
    footer(d, "TrueCFB #8 to #14, plus teams the committee or AP has 8 to 14")
    return img


# ---------- posts ----------

def posts(snap):
    b = bubble(snap)
    tough = max(b, key=lambda t: t["parts"][1])
    soft = min(b, key=lambda t: t["parts"][1])
    face = (f"The playoff bubble, side by side: TrueCFB #8 to #14.\n\n"
            + "\n".join(f"#{t['rank']} {t['team']} {t['wins']}-{t['losses']}, {num(t['rating'])}" for t in b)
            + "\n\nWho has the better case?")
    scat = (f"Record or schedule? Every TrueCFB top-25 team by results (up) and schedule (right). "
            f"Same diagonal line, same Team Rating.\n\n"
            f"Toughest bubble schedule: {tough['team']} ({num(tough['parts'][1], True)}). "
            f"Easiest: {soft['team']} ({num(soft['parts'][1], True)}).")
    allt = b + snap["extra"]
    gaps = sorted(allt, key=lambda t: -abs((t["cfp"] or 26) - t["rank"]))[:3]
    slp = ("The bubble in three rankings: the committee (before rivalry week), this week's AP poll and TrueCFB.\n\n"
           "Biggest gaps between the committee and TrueCFB: "
           + ", ".join(f"{t['team']} {t['cfp'] or 'NR'}/{t['rank']}" for t in gaps) + " (CFP/TrueCFB).")
    return {"face_off": face, "scatter": scat, "slope": slp}


def alts(snap):
    """Every number on each card in words, within X's 1,000-character limit for alt text."""
    b = bubble(snap)
    face = ("The playoff bubble side by side, TrueCFB #8 to #14, " + when(snap) + ": " + "; ".join(
        f"#{t['rank']} {t['team']} {t['wins']}-{t['losses']}, Team Rating {num(t['rating'])} = {num(t['parts'][0])} win/loss "
        f"{num(t['parts'][1], True)} opp. strength {num(t['parts'][2], True)} margin {num(t['parts'][3], True)} venue, "
        f"{t['top25_wins']} win{'' if t['top25_wins'] == 1 else 's'} over the TrueCFB top 25, AP {('#' + str(t['ap'])) if t['ap'] else 'NR'}" for t in b) + ".")
    scat = ("Scatter of the TrueCFB top 25 by schedule (average opponent strength, across) and results (win/loss plus "
            "margin, up), with diagonal Team Rating lines. Bubble teams: " + "; ".join(
                f"{t['team']} schedule {num(t['parts'][1], True)}, results {num(t['parts'][0] + t['parts'][2])}" for t in b) + ".")
    allt = b + snap["extra"]
    slp = ("The bubble in three rankings (committee before rivalry week / AP this week / TrueCFB): " + "; ".join(
        f"{t['team']} {t['cfp'] or 'NR'}/{t['ap'] or 'NR'}/{t['rank']}" for t in sorted(allt, key=lambda t: t['rank'])) + ".")
    return {"face_off": face[:1000], "scatter": scat[:1000], "slope": slp[:1000]}


def main():
    site_dir, data_dir, out_dir = sys.argv[1:4]
    snap = snapshot(site_dir, data_dir)
    os.makedirs(out_dir, exist_ok=True)
    import game_impact as GI
    text = posts(snap)
    for name, fn in (("face_off", face_off), ("scatter", scatter), ("slope", slope)):
        path = os.path.join(out_dir, f"bubble-{name}.png")
        fn(snap).save(path, optimize=True)
        print(path, f"\n{text[name]}\n[{GI.weighted_length(text[name])} of {GI.MAX_POST}]\nALT: {alts(snap)[name]}\n")


if __name__ == "__main__":
    main()
