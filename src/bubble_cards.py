"""TrueCFB playoff-bubble graphics (2400 x 1350 each), with short posts for X. Made 29 Nov 2026 for the
argument over the last playoff spots; drawn by hand for now (no bot step).

  face_off   The bubble side by side, one row per team: AP and committee rank, TrueCFB rank and Team Rating
             with its math (Win/Loss + Opp. strength + Margin + Venue), wins over the TrueCFB top 25, best
             win and worst loss. The best value in a column is blue, the worst orange.
  scatter    Record vs Strength: the AP top 25 placed by the TrueCFB numbers, strength of schedule (average
             opponent strength, across) and record (win/loss + margin, up). Since a Team Rating is the two added together (plus a
             small venue part), each diagonal line is one Team Rating: a team above a line and to its left
             earned the same rating with more wins and an easier schedule.

"The bubble" is every team the AP or the committee ranks 7 to 14 in its latest list (Dan, 29 Nov 2026:
that is the bubble everyone argues about; TrueCFB is the measuring stick, not the definition). The committee's
ranking counts only when it is as current as the AP poll (the same week or later); a CFP ranking from before
the latest games is stale, so the cards leave it out until the next one (Dan, 29 Nov 2026).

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
BUBBLE = range(7, 15)          # ranked 7 to 14 by the AP or the committee (Dan, 29 Nov 2026; 7 added for Wake Forest)
SPAN = f"{BUBBLE.start} to {BUBBLE.stop - 1}"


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
    use_cfp = cfp_week is not None and ap_week is not None and cfp_week >= ap_week
    if not use_cfp:
        cfp = {}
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
    ap25 = sorted((team(r) for r in rows if ap.get(r[1])), key=lambda t: t["ap"])   # the AP top 25, for the scatter
    # The bubble: ranked 7 to 14 by the AP or the committee, in AP order, then the committee's
    pick = [team(r) for r in rows if ap.get(r[1], 99) in BUBBLE or cfp.get(r[1], 99) in BUBBLE]
    pick.sort(key=lambda t: (t["ap"] or 99, t["cfp"] or 99))
    return {"season": int(season), "point": point, "teams": teams, "ap25": ap25, "bubble": pick, "use_cfp": use_cfp,
            "cfp_week": cfp_week if use_cfp else None, "ap_week": ap_week}


def who(snap):
    return "the AP or the committee" if snap["use_cfp"] else "the AP"


def bubble(snap):
    return snap["bubble"]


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
    img, d = canvas(f"TrueCFB · {snap['season']}, {when(snap)}", "The bubble, measured")
    d.text(P(W - 48, 64), f"Every team {who(snap)} ranks {SPAN},", font=font("body", 500, 16),
           fill=C.ON_MUTED, anchor="rm")
    d.text(P(W - 48, 86), "by the TrueCFB numbers", font=font("body", 500, 16), fill=C.ON_MUTED, anchor="rm")
    tl = lambda text, f: d.textlength(text, font=f) / S

    def colored(vals, better_high=True):
        """Blue for the group's best value, orange for its worst (ink when all are equal)."""
        good = [v for v in vals if v is not None]
        if not good or max(good) == min(good):
            return [C.INK] * len(vals)
        hi, lo = (max(good), min(good)) if better_high else (min(good), max(good))
        return [C.UP if v == hi else C.DOWN if v == lo else C.INK for v in vals]

    # Columns: (heading, right edge or left edge, align, value text, value for color, higher is better)
    pr = lambda r: f"#{r}" if r else "NR"
    cols = [
        ("AP", 268 if snap["use_cfp"] else 318, "rm", lambda t: pr(t["ap"]), None, None),
        ("CFP", 318, "rm", lambda t: pr(t["cfp"]), None, None),
        ("TrueCFB", 388, "rm", lambda t: f"#{t['rank']}", lambda t: -t["rank"], True),
        ("Team Rating", 470, "rm", lambda t: num(t["rating"]), lambda t: t["rating"], True),
        ("Record", 530, "rm", lambda t: f"{t['wins']}-{t['losses']}", lambda t: t["wins"] - t["losses"], True),
        ("Win/ Loss", 588, "rm", lambda t: num(t["parts"][0]), lambda t: t["parts"][0], True),
        ("Opp. strength", 652, "rm", lambda t: num(t["parts"][1], True), lambda t: t["parts"][1], True),
        ("Margin", 712, "rm", lambda t: num(t["parts"][2], True), lambda t: t["parts"][2], True),
        ("Top-25 wins", 772, "rm", lambda t: str(t["top25_wins"]), lambda t: t["top25_wins"], True),
    ]
    if not snap["use_cfp"]:
        cols = [c for c in cols if c[0] != "CFP"]
    TOP = 176
    ROW = min(58, 420 / len(teams))      # 10 teams fill the card at 41px; fewer get taller rows
    HEAD = font("body", 600, 12)
    for head, x, anchor, *_ in cols:
        words = head.split(" ", 1) if len(head) > 7 else [head]
        for j, wd in enumerate(words):
            d.text(P(x, TOP - 30 + 13 * j - 6 * (len(words) - 1)), wd, font=HEAD, fill=C.MUTED, anchor="rm")
    d.text(P(800, TOP - 30), "Best win · Game Rating", font=HEAD, fill=C.MUTED, anchor="lm")
    d.text(P(985, TOP - 30), "Worst loss · Game Rating", font=HEAD, fill=C.MUTED, anchor="lm")
    colors = [colored([fn(t) for t in teams], hi) if fn else [C.INK] * len(teams) for _, _, _, _, fn, hi in cols]
    for i, t in enumerate(teams):
        y = TOP + i * ROW + ROW / 2 - 6
        if i:
            d.line([P(48, y - ROW / 2), P(W - 48, y - ROW / 2)], fill=C.LINE, width=S)
        # The team on a bar in its color with its logo
        c = under_white(t["color"])
        d.rounded_rectangle([*P(48, y - 15), *P(222, y + 15)], radius=6 * S, fill=c)
        logo(img, d, t["team"], 64, y, 11)
        name, f = t["team"].upper(), font("display", 700, 17)
        while tl(name, f) > 138 and f.size > 12 * S:
            f = font("display", 700, f.size / S - 1)
        d.text(P(82, y), name, font=f, fill="#ffffff", anchor="lm")
        for k, (head, x, anchor, text, fn, hi) in enumerate(cols):
            big = head in ("TrueCFB", "Team Rating")
            fill = C.ACCENT if head == "Team Rating" else colors[k][i]
            d.text(P(x, y), text(t), font=font("display", 700 if big else 600, 21 if big else 19), fill=fill, anchor="rm")
        for x, key, won in ((800, "best", True), (985, "worst", False)):
            g = t[key]
            if not g:
                d.text(P(x, y), "none", font=font("body", 400, 13), fill=C.MUTED, anchor="lm")
                continue
            opp = g["opp"] + ("" if g["fcs"] or g["opp_rank"] is None else f" (#{g['opp_rank']})")
            fo = font("display", 600, 16)
            while tl(opp, fo) > 175 and fo.size > 11 * S:
                fo = font("display", 600, fo.size / S - 1)
            d.text(P(x, y - 8), opp, font=fo, fill=C.INK, anchor="lm")
            d.text(P(x, y + 10), f"{'W' if won else 'L'} {max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])} · {num(g['gr'])}",
                   font=font("body", 500, 12), fill=C.MUTED, anchor="lm")
    footer(d, "Blue: best of the group · orange: worst · Team Rating = Win/Loss + Opp. strength + Margin + Venue")
    return img


# ---------- 2. record or schedule? ----------

def scatter(snap):
    teams = snap["ap25"]
    hot = {t["team"] for t in bubble(snap)}
    img, d = canvas(f"The AP top 25, by the TrueCFB numbers · {snap['season']}, {when(snap)}", "Record vs Strength")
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
    d.text(P((x0 + x1) / 2, y1 + 34), "Strength of schedule: average opponent strength (tougher to the right)",
           font=font("body", 600, 13), fill=C.INK, anchor="mm")
    lab = Image.new("RGBA", (int(440 * S), int(24 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((0, 0), "Record: win/loss + margin (better going up)", font=font("body", 600, 13), fill=C.INK)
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
    for t, xv, yv in sorted(pts, key=lambda p: (p[0]["team"] not in hot, p[0]["ap"])):
        is_hot = t["team"] in hot
        r = 8 if is_hot else 4.5
        fill = on_white(t["color"]) if is_hot else (182, 193, 186)
        d.ellipse([*P(X(xv) - r, Y(yv) - r), *P(X(xv) + r, Y(yv) + r)], fill=fill, outline="#ffffff", width=S)
        f = font("display", 600 if is_hot else 500, 15 if is_hot else 12)
        spot = place(X(xv), Y(yv), f"{t['ap']} {t['team']}", f, r)
        if spot:
            d.text(P(spot[0], spot[1]), f"{t['ap']} {t['team']}", font=f, fill=C.INK if is_hot else C.MUTED, anchor=spot[2])
    # Side panel: how to read it, and what the bubble shows
    px = 876
    d.text(P(px, 150), "HOW TO READ IT", font=font("body", 600, 13), fill=C.MUTED)
    lines = ["Up: better record (win/loss and", "margin). Right: tougher schedule.", "Each diagonal line is one",
             "TrueCFB Team Rating, so two teams", "on the same line are rated the", "same, however they got there.",
             "Number by each team: AP rank."]
    for i, ln in enumerate(lines):
        d.text(P(px, 176 + i * 20), ln, font=font("body", 400, 14), fill=C.INK)
    b = bubble(snap)
    tough = max(b, key=lambda t: t["parts"][1])
    soft = min(b, key=lambda t: t["parts"][1])
    best = max(b, key=lambda t: t["parts"][0] + t["parts"][2])
    d.text(P(px, 350), "THE BUBBLE (" + ("AP or CFP" if snap["use_cfp"] else "AP") + f" #{BUBBLE.start} to #{BUBBLE.stop - 1})",
           font=font("body", 600, 13), fill=C.MUTED)
    facts = [(f"Toughest schedule: {tough['team']}", f"{num(tough['parts'][1], True)} opp. strength, {tough['wins']}-{tough['losses']}"),
             (f"Easiest schedule: {soft['team']}", f"{num(soft['parts'][1], True)} opp. strength, {soft['wins']}-{soft['losses']}"),
             (f"Best record: {best['team']}", f"{num(best['parts'][0] + best['parts'][2])} win/loss + margin")]
    for i, (a, c) in enumerate(facts):
        d.text(P(px, 378 + i * 46), a, font=font("display", 600, 18), fill=C.INK)
        d.text(P(px, 400 + i * 46), c, font=font("body", 400, 13), fill=C.MUTED)
    footer(d)
    return img


# ---------- posts ----------

def posts(snap):
    b = bubble(snap)
    tough = max(b, key=lambda t: t["parts"][1])
    soft = min(b, key=lambda t: t["parts"][1])
    pr = lambda r: str(r) if r else "NR"
    rk = (lambda t: f"{pr(t['ap'])}/{pr(t['cfp'])}") if snap["use_cfp"] else (lambda t: pr(t["ap"]))
    face = (f"The playoff bubble, measured. {'AP/CFP' if snap['use_cfp'] else 'AP'} rank \u2192 TrueCFB:\n\n"
            + "\n".join(f"{t['team']} {rk(t)} \u2192 {t['rank']}" for t in b))
    scat = (f"Record vs Strength: the AP top 25 by the TrueCFB numbers. Up: better record (win/loss + margin). "
            f"Right: tougher schedule. Same diagonal line, same Team Rating.\n\n"
            f"Toughest schedule on the bubble: {tough['team']} ({num(tough['parts'][1], True)}). "
            f"Easiest: {soft['team']} ({num(soft['parts'][1], True)}).")
    return {"face_off": face, "scatter": scat}


def alts(snap):
    """Every number on each card in words, within X's 1,000-character limit for alt text."""
    b = bubble(snap)
    pr = lambda r: f"#{r}" if r else "NR"
    rk = (lambda t: f"{pr(t['ap'])}/{pr(t['cfp'])}/#{t['rank']}") if snap["use_cfp"] else (lambda t: f"{pr(t['ap'])}/#{t['rank']}")
    face = (f"The playoff bubble (every team {who(snap)} ranks {SPAN}), by the TrueCFB numbers, " + when(snap)
            + f". Each team: {'AP/CFP/TrueCFB' if snap['use_cfp'] else 'AP/TrueCFB'} rank, record, Team Rating = "
            "win/loss + opp. strength + margin + venue, wins over the TrueCFB top 25. " + "; ".join(
                f"{t['team']} {rk(t)}, {t['wins']}-{t['losses']}, {num(t['rating'])} = "
                f"{num(t['parts'][0])} {num(t['parts'][1], True)} {num(t['parts'][2], True)} {num(t['parts'][3], True)}, "
                f"{t['top25_wins']}" for t in b) + ".")
    scat = ("Record vs Strength: the AP top 25 placed by strength of schedule (average opponent strength, across) and "
            "record (win/loss plus margin, up), from the TrueCFB numbers, with diagonal TrueCFB Team Rating lines. "
            "AP rank, team, strength/record: " + "; ".join(
                f"{t['ap']} {t['team']} {num(t['parts'][1], True)}/{num(t['parts'][0] + t['parts'][2])}"
                for t in snap["ap25"] if t["parts"]) + ".")
    return {"face_off": face[:1000], "scatter": scat[:1000]}


def main():
    site_dir, data_dir, out_dir = sys.argv[1:4]
    snap = snapshot(site_dir, data_dir)
    os.makedirs(out_dir, exist_ok=True)
    import game_impact as GI
    text = posts(snap)
    for name, fn in (("face_off", face_off), ("scatter", scatter)):
        path = os.path.join(out_dir, f"bubble-{name}.png")
        fn(snap).save(path, optimize=True)
        print(path, f"\n{text[name]}\n[{GI.weighted_length(text[name])} of {GI.MAX_POST}]\nALT: {alts(snap)[name]}\n")


if __name__ == "__main__":
    main()
