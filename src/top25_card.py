"""TrueCFB Live Leaderboard: the weekly Top 25 card (1920 x 2400, 4:5) and a short post for X, made each time a
week's games are all final.

The card is drawn in the racing look (src/look.py, docs/BRAND.md): two towers, P1 to P13 and P14 to P25. Each
row: the position (P1's box in red), a sliver in the team's color, the team's logo, the team and record, the math that makes the
Team Rating as season averages of its Game Ratings (Win/Loss 70 or 30, opponent strength, margin, venue), the
Team Rating, the gap to P1, and the move since the week before (▲ blue, ▼ orange, = unchanged, NEW). A green PB
tag marks a team at its best position of the season. Across the top: the gap from P2 to P1, and the week's best
Game Rating in purple (BEST). Teams that fell out of the top 25 are named under the right tower.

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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from card import MINUS  # noqa: E402

S = 2      # drawn at 2x the layout (look.TALL, 960 x 1200), saved as is (1920 x 2400)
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
    margin, venue. Since 2026.4 (no 0-100 limit, nothing carried over) they add up to the Team Rating exactly,
    up to rounding. The games and opponent ratings are the published ones (site/sched_<season>.json)."""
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
    # A team's best position before this point (the preseason order, everyone level at 50, does not count)
    best = {}
    for pid in ids[1:i]:
        for r in R.get(pid, []):
            best[r[1]] = min(best.get(r[1], 999), r[0])
    top = [{"rank": r[0], "team": r[1], "rating": r[2], "wins": r[3], "losses": r[4], "was": was.get(r[1]),
            "best": best.get(r[1]), "parts": parts(D, sched.get(r[1], []))} for r in now if r[0] <= TOP_N]
    # The week's best Game Rating (BEST): the highest of this point's new games over FBS teams
    week = [(g[6], t, g) for t, gs in sched.items() for g in gs if len(g) > 13 and g[13] == sid and not g[8]]
    week.sort(key=lambda x: (-x[0], x[1]))
    best_game = None
    if week:
        gr, t, g = week[0]
        best_game = {"team": t, "opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": gr}
    names = {t["team"] for t in top}
    rank_now = {r[1]: r[0] for r in now}
    out = [{"team": r[1], "was": r[0], "rank": rank_now.get(r[1])} for r in before
           if r[0] <= TOP_N and r[1] not in names]
    return {"season": int(season), "point": label, "before": snaps[i - 1]["label"], "week": point_week(label),
            "teams": top, "out": out, "best_game": best_game}


def key(snap):
    """The draft id: season * 1000 + week (2026013). Never a game id (9 digits) or a CFP draft id (6)."""
    return snap["season"] * 1000 + snap["week"]


def moved(t):
    """Spots up (+) or down (−) since the week before; None for a team that was not ranked before."""
    return None if t["was"] is None else t["was"] - t["rank"]


def headline(snap):
    one = snap["teams"][0]
    if one["was"] == 1:
        return f"{one['team']} stays P1"
    return f"{one['team']} takes P1"


def personal_best(t):
    """At its best position of the season (better than every earlier week)."""
    return t.get("best") is not None and t["rank"] < t["best"]


def when(snap):
    p = snap["point"]
    return f"games {p[0].lower()}{p[1:]}" if p.startswith("Through") else p.lower()


# ---------- text ----------

ARROW = "\u27a1\ufe0f"       # ➡️
CROWN = "\U0001f451"         # 👑
HASHTAGS = "#CFP #CFB #CFBPlayoff"
LONG_POST = 1000             # @truecfb has X Premium, which allows long posts; post_short is the 280 fallback


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def names(ts, most=3):
    """"A", "A & B", "A, B & C"; past `most`, "A, B, C & 4 more"."""
    ts = [t["team"] for t in ts]
    if len(ts) > most:
        return ", ".join(ts[:most]) + f" & {len(ts) - most} more"
    return ts[0] if len(ts) == 1 else ", ".join(ts[:-1]) + " & " + ts[-1]


def movers(teams, up, n=3):
    """The n biggest moves up (or down) in the top 25, one line per size of move: a single team as
    "USC 22nd ➡️ 15th", teams tied on the same move together as "Arizona & Iowa both +3 spots"."""
    ts = [t for t in teams if moved(t) is not None and (moved(t) > 0 if up else moved(t) < 0)]
    sizes = sorted({abs(moved(t)) for t in ts}, reverse=True)[:n]
    lines = []
    for m in sizes:
        group = sorted([t for t in ts if abs(moved(t)) == m], key=lambda t: t["rank"])
        if len(group) == 1:
            t = group[0]
            lines.append(f"- {t['team']} P{t['was']} {ARROW} P{t['rank']}")
        else:
            word = "both" if len(group) == 2 else "all"
            lines.append(f"- {names(group)} {word} {'+' if up else MINUS}{m} spot{'s' if m > 1 else ''}")
    return lines


def kings(teams):
    """The top-25 leader in each part of the math, as the card shows it (ties named together)."""
    out = []
    for key, label in (("result", "Record"), ("strength", "Opponent Strength"), ("margin", "Margin of Victory")):
        have = [t for t in teams if t.get("parts")]
        if not have:
            return []
        best = max(round(t["parts"][key], 1) for t in have)
        out.append(f"{label}: {names([t for t in have if round(t['parts'][key], 1) == best])}")
    return out


def opener(snap):
    w = snap["week"]
    return ("Final leaderboard is live!" if w == 999 else "Regular-season final leaderboard is live!" if w == 900
            else f"Week {w} Leaderboard is live!")


def post_text(snap, limit=LONG_POST):
    """The weekly post, in Dan's format (29 Nov 2026): the week, the biggest losers and winners in the top 25,
    the "Category Kings" (top-25 leaders in Win/Loss, opponent strength and margin), then the hashtags.
    Blocks drop from the end, the hashtags kept, if the post would run over `limit`."""
    import game_impact as GI
    teams = snap["teams"]
    blocks = [[opener(snap)]]
    down, up = movers(teams, up=False), movers(teams, up=True)
    if down:
        blocks.append(["Losers:"] + down)
    if up:
        blocks.append(["Winners:"] + up)
    k = kings(teams)
    if k:
        blocks.append([f"Category Kings {CROWN}"] + k)
    # No link, not even a bare "truecfb.com": X turns it into a link and charges $0.20 a post.
    # The address is on the card.
    while True:
        text = "\n\n".join("\n".join(b) for b in blocks + [[HASHTAGS]])
        if GI.weighted_length(text) <= limit or len(blocks) == 1:
            return text
        blocks.pop()


def post_short(snap):
    """The same post cut to 280, for an account or day when X refuses a long post."""
    return post_text(snap, limit=280)


def num(x, signed=False):
    s = f"{x:+.1f}" if signed else f"{x:.1f}"
    s = s.replace("-", MINUS)
    return "0.0" if signed and s in ("+0.0", MINUS + "0.0") else s


def alt_text(snap):
    """The card in words, within X's 1,000-character limit for alt text: each team's rank, Team Rating and
    move, then how the parts work and the top 5's parts."""
    def one(t):
        m = moved(t)
        change = "new" if m is None else "=" if m == 0 else f"up {m}" if m > 0 else f"down {-m}"
        return f"P{t['rank']} {t['team']} {t['rating']:.1f} ({change})"
    text = (f"TrueCFB Live Leaderboard, top 25, {snap['season']}, {when(snap)}, Team Rating and move since last week: "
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

def render(snap):
    """The Live Leaderboard in 4:5 (960 x 1200 layout, 1920 x 2400; Dan, 30 Nov 2026: made to be read
    expanded on a phone). One tower of 25 rows under the headline and two blocks: the Gap and the week's BEST."""
    import look as L
    c = L.Card(size=L.TALL)
    Wd = c.w
    teams = snap["teams"]
    lead = teams[0]["rating"]
    c.brand_tab(f"Live Leaderboard, {when(snap)}")
    c.text((40, 108), headline(snap).upper(), c.fit(headline(snap).upper(), Wd - 80, 900, 44, widths=(125, 112, 100)),
           L.WHITE, "lm")

    # Under the headline: the Gap (P2 to P1) and the week's best Game Rating (BEST, purple)
    half = (Wd - 80 - 12) / 2

    def block(x0, kicker, line, value, color, bar=None, tag=None):
        x1 = x0 + half
        c.rect((x0, 146, x1, 230), L.ASPHALT)
        if bar:
            c.rect((x0, 146, x0 + 5, 230), bar)
        kf = L.font(700, 14)
        c.text((x0 + 18, 168), kicker.upper(), kf, L.DIM, "lm")
        if tag:
            c.tag(x0 + 18 + c.width(kicker.upper(), kf) + 8, 168, tag[0], tag[1], 11)
        vf = L.wide(900, 40)
        c.text((x1 - 16, 196), value, vf, color, "rm")
        c.text((x0 + 18, 206), line, c.fit(line, half - 50 - c.width(value, vf), 700, 18), L.WHITE, "lm")
    if len(teams) > 1:
        g2 = round(lead - teams[1]["rating"], 1)
        block(40, "The gap, P2 to P1", f"{teams[1]['team']} to {teams[0]['team']}", L.num(g2), L.WHITE)
    bg = snap.get("best_game")
    if bg:
        at = "at" if bg["site"] == "A" else "vs"
        block(40 + half + 12, f"Week {snap['week']}" if snap["week"] < 900 else "The week",
              f"{bg['team']}, {bg['pf']}-{bg['pa']} {at} {bg['opp']}", L.num(bg["gr"]), L.BEST_INK, L.BEST, ("BEST", "best"))

    # One tower of 25
    TOP, RH, GAPY = 272, 33.2, 2.4
    x, WIDTH = 40, Wd - 80
    R_MOVE, R_GAP, R_TR = WIDTH - 8, WIDTH - 66, WIDTH - 140
    R_PART = [R_TR - 86 - 58 * (3 - j) for j in range(4)]        # W/L, Opp., Margin, Venue
    NX = 100
    head = L.font(700, 12)
    for r, lab in zip(R_PART, ("WIN/LOSS", "OPP.", "MARGIN", "VENUE")):
        c.text((x + r, TOP - 9), lab, head, L.DIM, "rs")
    c.text((x + R_TR, TOP - 9), "RATING", head, L.WHITE, "rs")
    c.text((x + R_GAP, TOP - 9), "GAP", head, L.WHITE, "rs")
    c.text((x + R_MOVE, TOP - 9), "MOVE", head, L.DIM, "rs")
    c.text((x + NX, TOP - 9), "TEAM", head, L.DIM, "ls")
    name_room = R_PART[0] - 58 - NX
    REC = L.font(500, 14)
    for t in teams:
        y0 = TOP + (t["rank"] - 1) * RH
        y1, ym = y0 + RH - GAPY, y0 + (RH - GAPY) / 2
        c.rect((x, y0, x + WIDTH, y1), L.ROW)
        c.pos_box(x, y0, x + 52, y1, f"P{t['rank']}", p1=t["rank"] == 1, size=16)
        c.sliver(x + 56, y0 + 4, x + 61, y1 - 4, t["team"])
        c.logo(t["team"], x + 80, ym, 25)      # the team's logo, read like a car number
        name = t["team"].upper()
        rec = f"{t['wins']}-{t['losses']}"
        pb = personal_best(t)
        room = name_room - c.width(rec, REC) - 8 - (36 if pb else 0)
        nf = c.fit(name, room, 700, 19, widths=(100, 90, 80, 70))
        c.text((x + NX, ym + 1), name, nf, L.WHITE, "lm")
        xr = x + NX + c.width(name, nf) + 8
        c.text((xr, ym + 1.5), rec, REC, L.DIM, "lm")
        if pb:
            c.tag(xr + c.width(rec, REC) + 8, ym, "PB", "pb", 11)
        p = t.get("parts")
        if p:
            for j, k in enumerate(("result", "strength", "margin", "venue")):
                c.text((x + R_PART[j], ym + 1), num(p[k], signed=j > 0), L.font(500, 15), L.DIM, "rm")
            c.text((x + R_TR - 64, ym + 1), "=", L.font(500, 15), L.FAINT, "rm")
        c.text((x + R_TR, ym + 1), f"{t['rating']:.1f}", L.font(800, 19), L.WHITE, "rm")
        c.text((x + R_GAP, ym + 1), "LEADER" if t["rank"] == 1 else L.gap(lead - t["rating"]),
               L.font(800 if t["rank"] == 1 else 600, 13 if t["rank"] == 1 else 17), L.WHITE, "rm")
        c.move(x + R_MOVE, ym + 1, moved(t), 16)
    if snap["out"]:
        y0 = TOP + 25 * RH
        text = "OUT: " + ", ".join(f"{t['team']} (was P{t['was']})" for t in snap["out"])
        f = L.font(600, 15)
        while c.width(text, f) > WIDTH and len(text) > 10:     # long lists are shortened; the post names them all
            text = text.rsplit(", ", 1)[0] + " …"
        c.text((x + 4, y0 + (RH - GAPY) / 2 + 1), text, f, L.DIM, "lm")
    c.footer("Team Rating = season average of Win/Loss (70 or 30) + Opp. strength + Margin + Venue. Gap = behind P1.", size=15)
    return c.img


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
