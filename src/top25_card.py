"""TrueCFB Top 25: a card (2400 x 1350) and a short post for X, made each time a week's games are all final.

The card lists the top 25 in two columns (1 to 13, 14 to 25): rank, team, record, then the math that makes
the Team Rating, as season averages of the team's Game Ratings (Dan, 29 Nov 2026): Win/Loss (70 a win, 30
a loss), + opponent strength, + margin, + venue, = Team Rating; then a chip with the move since the week
before (▲ blue up, ▼ orange down, = unchanged). Teams that fell out of the top 25 are named under the right
column. Plain text only: no logos or team colors (docs/BRAND.md).

Everything is drawn from snapshot(), which reads only what the engine published (site/data.json for the
current point, site/rank_<season>.json for it and the point before), so the same snapshot always gives the
same image and text. The bot saves the snapshot in the draft and draws the card again from it when posting.

Usage: top25_card.py <site_dir> <out.png>     (prints the post and its length)
"""
import json
import os
import re
import sys
import types

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from card import (W, H, BG, LINE, INK, MUTED, ACCENT, ON_ACCENT, ON_MUTED, UP, DOWN, UP_TINT, DOWN_TINT,  # noqa: E402
                  MINUS, TAGLINE, font as _font)

S = 2      # drawn at 2x the 1200 x 675 layout and saved as is (2400 x 1350), like the CFP card
TOP_N = 25
PARTS = (("result", "Win/Loss"), ("strength", "Opp. strength"), ("margin", "Margin"), ("venue", "Venue"))


# ---------- data ----------

def point_week(label):
    """The draft key's last three digits: the week for "Through week 13", 900 for the regular-season final,
    999 for the season final. None for a point that is not a finished week (the postseason so far)."""
    m = re.fullmatch(r"Through week (\d+)", label or "")
    if m:
        return int(m.group(1))
    if label == "Regular season final":
        return 900
    if (label or "").startswith("Season final"):
        return 999
    return None


def parts(D, games):
    """A Team Rating's parts, each the average over the team's games: win/loss (70 or 30), opponent strength,
    margin, venue, and "other" (the 0-100 limit, and before 2026.3 last season's carryover). The games and
    opponent ratings are the published ones (site/sched_<season>.json), so the parts add up to the rating."""
    import reply_facts as RF
    book = types.SimpleNamespace(data=D)
    tot = dict.fromkeys(("result", "strength", "margin", "venue"), 0.0)
    for g in games:
        p = RF.parts(book, g)
        base = 70.0 if p["won"] else 30.0
        tot["result"] += base
        tot["strength"] += p["bonus"]
        tot["margin"] += p["result"] - base
        tot["venue"] += p["venue"]
    return {k: round(v / len(games), 2) for k, v in tot.items()} if games else None


def snapshot(site_dir):
    """The numbers the card and post need, or None when the current point is not a finished week (or not
    the newest point, whose games and opponent ratings the schedule file holds)."""
    D = json.load(open(os.path.join(site_dir, "data.json")))
    cur = D["current"]
    season = str(cur["season"])
    snaps = D["seasons"][season]
    ids = [s["id"] for s in snaps]
    sid = cur["default"]
    if sid not in ids:
        return None
    i = ids.index(sid)
    label = snaps[i]["label"]
    if point_week(label) is None or i == 0 or i != len(ids) - 1:
        return None
    R = json.load(open(os.path.join(site_dir, f"rank_{season}.json")))
    now, before = R[sid], R[ids[i - 1]]            # rows: [rank, team, rating, wins, losses, cfp, ap]
    was = {r[1]: r[0] for r in before}
    sched = json.load(open(os.path.join(site_dir, f"sched_{season}.json")))["games"]
    top = [{"rank": r[0], "team": r[1], "rating": r[2], "wins": r[3], "losses": r[4], "was": was.get(r[1]),
            "parts": parts(D, sched.get(r[1], []))} for r in now if r[0] <= TOP_N]
    for t in top:   # what the four parts leave (the limit, a carryover): shown as its own column when it matters
        if t["parts"]:
            t["parts"]["other"] = round(t["rating"] - sum(t["parts"].values()), 2)
    names = {t["team"] for t in top}
    rank_now = {r[1]: r[0] for r in now}
    out = [{"team": r[1], "was": r[0], "rank": rank_now.get(r[1])} for r in before
           if r[0] <= TOP_N and r[1] not in names]
    return {"season": int(season), "point": label, "before": snaps[i - 1]["label"], "week": point_week(label),
            "teams": top, "out": out}


def key(snap):
    """The draft id: season * 1000 + week (2026013). Never a game id (9 digits) or a CFP draft id (6)."""
    return snap["season"] * 1000 + snap["week"]


def moved(t):
    """Spots up (+) or down (−) since the week before; None for a team that was not ranked before."""
    return None if t["was"] is None else t["was"] - t["rank"]


def headline(snap):
    one = snap["teams"][0]
    if one["was"] == 1:
        return f"{one['team']} stays #1"
    return f"{one['team']} moves up to #1"


def when(snap):
    p = snap["point"]
    return f"games {p[0].lower()}{p[1:]}" if p.startswith("Through") else p.lower()


# ---------- text ----------

def post_text(snap, limit=280):
    import game_impact as GI
    teams = snap["teams"]
    lines = [f"TrueCFB Top 25, {when(snap)}. {headline(snap)}.", ""]
    lines += [f"{t['rank']} {t['team']} {t['rating']:.1f}" for t in teams[:5]]
    ups = sorted([t for t in teams if (moved(t) or 0) > 0], key=lambda t: (-moved(t), t["rank"]))
    downs = sorted([t for t in teams if (moved(t) or 0) < 0], key=lambda t: (moved(t), t["rank"]))
    tail = []
    if ups:
        t = ups[0]
        tail.append(f"Biggest climb: {t['team']}, up {moved(t)} to #{t['rank']}.")
    if downs:
        t = downs[0]
        tail.append(f"Biggest drop: {t['team']}, down {-moved(t)} to #{t['rank']}.")
    new = [t["team"] for t in teams if t["was"] is not None and t["was"] > TOP_N]
    if new:
        tail.append("In: " + ", ".join(new) + ".")
    if snap["out"]:
        tail.append("Out: " + ", ".join(t["team"] for t in snap["out"]) + ".")
    # No link, not even a bare "truecfb.com": X turns it into a link and charges $0.20 a post.
    # The address is on the card. Lines drop from the end if the post would run over.
    while tail:
        text = "\n".join(lines + [""] + tail)
        if GI.weighted_length(text) <= limit:
            return text
        tail.pop()
    return "\n".join(lines)


def num(x, signed=False):
    s = f"{x:+.1f}" if signed else f"{x:.1f}"
    s = s.replace("-", MINUS)
    return "0.0" if signed and s in ("+0.0", MINUS + "0.0") else s


def show_other(snap):
    # A published rating is rounded to 0.1, so up to about 0.05 left over is rounding, not a part.
    return any(abs(t["parts"]["other"]) >= 0.1 for t in snap["teams"] if t.get("parts"))


def alt_text(snap):
    """The card in words, within X's 1,000-character limit for alt text: each team's rank, Team Rating and
    move, then how the parts work and the top 5's parts."""
    def one(t):
        m = moved(t)
        change = "new" if m is None else "=" if m == 0 else f"up {m}" if m > 0 else f"down {-m}"
        return f"{t['rank']} {t['team']} {t['rating']:.1f} ({change})"
    text = (f"TrueCFB Top 25, {snap['season']}, {when(snap)}, Team Rating and move since last week: "
            + "; ".join(one(t) for t in snap["teams"]) + ".")
    if snap["teams"][0].get("parts"):
        text += (" Each Team Rating is the season average of Win/Loss (70 a win, 30 a loss) + opponent strength"
                 " + margin + venue: " + "; ".join(
                     f"{t['team']} {num(t['parts']['result'])} {num(t['parts']['strength'], True)} "
                     f"{num(t['parts']['margin'], True)} {num(t['parts']['venue'], True)}" for t in snap["teams"][:5]) + ".")
    if snap["out"]:
        text += " Out: " + ", ".join(f"{t['team']} (was {t['was']})" for t in snap["out"]) + "."
    return text[:1000]


# ---------- card ----------

def font(kind, weight, size):
    return _font(kind, weight, size)


def P(*v):
    return tuple(round(x * S) for x in v)


def render(snap):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    tl = lambda text, f: d.textlength(text, font=f) / S

    # Header band
    d.rectangle([0, 0, W * S, 112 * S], fill=ACCENT)
    d.text(P(48, 20), f"TrueCFB Top 25 · {snap['season']}, {when(snap)}", font=font("body", 600, 18), fill=ON_MUTED)
    # The math, in plain words, at the right of the band; a long headline gets smaller to stay clear of it
    note = font("body", 500, 15)
    lines = ("Team Rating = the season average of every Game Rating (parts rounded):",
             "win 70 or loss 30 + opponent's strength + margin + venue")
    d.text(P(W - 48, 66), lines[0], font=note, fill=ON_MUTED, anchor="rm")
    d.text(P(W - 48, 88), lines[1], font=note, fill=ON_MUTED, anchor="rm")
    room = W - 48 - max(tl(x, note) for x in lines) - 24 - 46
    for size in range(56, 30, -2):
        HL = font("display", 700, size)
        if tl(headline(snap), HL) <= room:
            break
    d.text(P(46, 72), headline(snap), font=HL, fill=ON_ACCENT, anchor="lm")

    # Two columns: 1 to 13 on the left, 14 to 25 on the right
    TOP, ROW = 172, 33.2
    COLS, WIDTH = (40, 612), 548
    cols = [k for k, _ in PARTS] + (["other"] if show_other(snap) else [])
    heads = dict(PARTS, other="Other")
    # Right edges of each number column, from the chip back: chip, Team Rating, then the parts
    CHIP_R, TR_R, STEP = WIDTH, WIDTH - 66, 54
    part_r = {k: TR_R - 72 - STEP * (len(cols) - 1 - j) for j, k in enumerate(cols)}
    RANK, REC = font("display", 700, 24), font("body", 400, 14)
    VAL, TR, HEAD, CHIP = font("display", 600, 22), font("display", 700, 24), font("body", 600, 12), font("body", 600, 15)
    OP = font("body", 500, 15)
    name_room = min(part_r.values()) - 44 - 40     # the name starts at 40; a part's number is about 40 wide
    for x in COLS:
        for k in cols:
            words = heads[k].split(" ", 1) if k == "strength" else heads[k].split("/", 1) if k == "result" else [heads[k]]
            if k == "result" and len(words) == 2:
                words = [words[0] + "/", words[1]]
            for j, wd in enumerate(words):
                d.text(P(x + part_r[k], TOP - 24 - 14 * (len(words) - 1 - j)), wd, font=HEAD, fill=MUTED, anchor="rm")
        d.text(P(x + TR_R, TOP - 38), "Team", font=HEAD, fill=MUTED, anchor="rm")
        d.text(P(x + TR_R, TOP - 24), "Rating", font=HEAD, fill=MUTED, anchor="rm")
        d.text(P(x + CHIP_R, TOP - 38), "vs last", font=HEAD, fill=MUTED, anchor="rm")
        d.text(P(x + CHIP_R, TOP - 24), "week", font=HEAD, fill=MUTED, anchor="rm")
    for t in snap["teams"]:
        col = 0 if t["rank"] <= 13 else 1
        x, yy = COLS[col], TOP + ((t["rank"] - 1) % 13) * ROW
        if t["rank"] not in (1, 14):
            d.line([P(x, yy - ROW / 2), P(x + WIDTH, yy - ROW / 2)], fill=LINE, width=S)
        d.text(P(x + 30, yy), str(t["rank"]), font=RANK, fill=ACCENT, anchor="rm")
        rec = f"{t['wins']}-{t['losses']}"
        for size in (24, 23, 22, 21, 20):      # long names get a little smaller, then lose the record
            NAME = font("display", 600, size)
            if tl(t["team"], NAME) + 8 + tl(rec, REC) <= name_room:
                break
        else:
            rec = ""
        d.text(P(x + 40, yy), t["team"], font=NAME, fill=INK, anchor="lm")
        if rec:
            d.text(P(x + 40 + tl(t["team"], NAME) + 8, yy + 2), rec, font=REC, fill=MUTED, anchor="lm")
        p = t.get("parts")
        if p:
            for j, k in enumerate(cols):
                d.text(P(x + part_r[k], yy), num(p[k], signed=j > 0), font=VAL, fill=INK, anchor="rm")
            d.text(P(x + TR_R - 58, yy), "=", font=OP, fill=MUTED, anchor="rm")
        d.text(P(x + TR_R, yy), f"{t['rating']:.1f}", font=TR, fill=ACCENT, anchor="rm")
        chip(d, x + CHIP_R, yy, moved(t), CHIP)
    if snap["out"]:
        x, yy = COLS[1], TOP + 12 * ROW
        d.line([P(x, yy - ROW / 2), P(x + WIDTH, yy - ROW / 2)], fill=LINE, width=S)
        text = "Out: " + ", ".join(f"{t['team']} (was {t['was']})" for t in snap["out"])
        f = font("display", 600, 20)
        while tl(text, f) > WIDTH and len(text) > 10:     # long lists are shortened; the post names them all
            text = text.rsplit(", ", 1)[0] + " …"
        d.text(P(x, yy), text, font=f, fill=MUTED, anchor="lm")

    # Footer: wordmark, tagline, address (as on the CFP card)
    fy = H - 28
    d.line([P(48, fy - 22), P(W - 48, fy - 22)], fill=LINE, width=S)
    wf = font("display", 700, 30)
    d.text(P(48, fy), "True", font=wf, fill=INK, anchor="lm")
    tx = 48 + tl("True", wf)
    d.text(P(tx, fy), "CFB", font=wf, fill=ACCENT, anchor="lm")
    tx += tl("CFB", wf) + 18
    d.text(P(tx, fy + 1), TAGLINE, font=font("body", 400, 19), fill=MUTED, anchor="lm")
    d.text(P(W - 48, fy), "truecfb.com", font=font("body", 600, 20), fill=INK, anchor="rm")
    return img


def chip(d, right, y, m, f):
    """The move since last week, right-aligned at `right`: ▲3 blue, ▼2 orange, = muted, NEW blue."""
    if m == 0:
        d.text(P(right - 14, y), "=", font=f, fill=MUTED, anchor="rm")
        return
    label, fg, bg = ("NEW", UP, UP_TINT) if m is None else (str(m), UP, UP_TINT) if m > 0 \
        else (str(-m), DOWN, DOWN_TINT)
    tri = 0 if m is None else 11          # the arrow is drawn (the card fonts have no ▲ ▼), as on the result card
    w = d.textlength(label, font=f) / S + 18 + tri
    d.rounded_rectangle([*P(right - w, y - 12), *P(right, y + 12)], radius=12 * S, fill=bg)
    if tri:
        x0, h = right - w + 9, 4.5
        pts = [(x0, y + h), (x0 + 8, y + h), (x0 + 4, y - h)] if m > 0 else [(x0, y - h), (x0 + 8, y - h), (x0 + 4, y + h)]
        d.polygon([P(*p) for p in pts], fill=fg)
    d.text(P(right - 9, y), label, font=f, fill=fg, anchor="rm")


def main():
    site_dir, out = sys.argv[1:3]
    snap = snapshot(site_dir)
    if snap is None:
        sys.exit("the current point is not a finished week")
    render(snap).save(out, optimize=True)
    import game_impact as GI
    text = post_text(snap)
    print(out, f"(draft {key(snap)})", "\n" + text, f"\n[{GI.weighted_length(text)} of {GI.MAX_POST}]")


if __name__ == "__main__":
    main()
