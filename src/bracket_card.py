"""The TrueCFB Projected CFP Bracket: the College Football Playoff's 2026-27 selection rules applied to the TrueCFB ranking,
drawn as a card (2400 x 1350) with a short post for X.

The rules (CFP Management Committee, 23 Jan 2026; still 12 teams):
  - Automatic bids: the ACC, Big 12, Big Ten and SEC champions, wherever they are ranked; the highest-ranked
    champion of the other six conferences (American, Conference USA, MAC, Mountain West, Pac-12, Sun Belt);
    Notre Dame if it is ranked in the top 12.
  - The rest of the 12 spots go to the highest-ranked remaining teams.
  - Seeds follow the ranking: the top four in the field get byes, champions or not; an automatic qualifier
    ranked outside the top 12 takes one of the bottom seeds.
  - First round at the higher seed: 5-12, 6-11, 7-10, 8-9. Quarterfinals: 1 plays the 8/9 winner, 4 the
    5/12 winner, 2 the 7/10 winner, 3 the 6/11 winner. Never reseeded.
"The ranking" here is TrueCFB's, at the site's current point, projected past the conference title games. A
title game that has been played counts its real result (the engine has already rated it). One not yet played
is projected as a win for the higher-ranked team going in, by the betting spread (Dan, 29 Nov 2026; spreads
from CollegeFootballData, src/fetch_lines.py; a 1-point win where no line is posted). The engine is re-run
with those results added (reply_whatif.py, the same calculation as every published number), and the field,
seeds and first two out come from that projected ranking. The card labels those champions "Projected" and
says the title games are projected. A title game with an opponent not yet set leaves that conference
without a champion. No team wins anything past the first round on the card: it shows the field and the
matchups, not picks.

Everything is drawn from snapshot(), so the same snapshot always gives the same image and text. The bot
saves the snapshot in the draft and draws the card again from it when posting.

Usage: bracket_card.py <site_dir> <espn_schedule.parquet> <games.csv> <lines.json> <out.png>
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from card import W, H, font as _font  # noqa: E402
import top25_card as T25  # noqa: E402

S = 2
POWER = ("ACC", "Big 12", "Big Ten", "SEC")
OTHER = ("American Athletic", "Conference USA", "Mid-American", "Mountain West", "Pac-12", "Sun Belt")
SHORT = {"American Athletic": "American", "Conference USA": "CUSA", "Mid-American": "MAC", "Mountain West": "Mountain West",
         "Pac-12": "Pac-12", "Sun Belt": "Sun Belt", "ACC": "ACC", "Big 12": "Big 12", "Big Ten": "Big Ten", "SEC": "SEC"}
FIELD = 12


# ---------- data ----------

def title_games(espn_path, games_csv, season, conf_of):
    """This season's conference title games: [{conf, teams: [a, b] (None for a team not set yet), winner}].
    ESPN's schedule names them ("SEC Championship"); team ids map to TrueCFB names through the games table.
    A played game's winner comes from the games table (the published results)."""
    import pandas as pd
    e = pd.read_parquet(espn_path)
    g = pd.read_csv(games_csv, low_memory=False)
    g = g[g.season == season]
    name = dict(zip(g.home_id, g.home)) | dict(zip(g.away_id, g.away))
    out = []
    for r in e.itertuples():
        note = str(r.notes_headline or "")
        if "Championship" not in note or "Playoff" in note or "National" in note:
            continue
        ids = []
        for col in ("home_id", "away_id"):
            try:
                ids.append(int(getattr(r, col)))
            except (TypeError, ValueError):
                ids.append(None)
        teams = [name.get(i) for i in ids]
        conf = next((conf_of.get(t) for t in teams if t and conf_of.get(t) in POWER + OTHER), None)
        if conf is None:
            continue
        played = g[g.game_id == int(r.game_id)]
        winner = None
        if len(played):
            p = played.iloc[0]
            winner = p.home if p.home_pts > p.away_pts else p.away
        out.append({"conf": conf, "teams": teams, "winner": winner, "game_id": str(int(r.game_id)),
                    "neutral": bool(getattr(r, "neutral_site", True)), "home": teams[0]})
    return out


def margin_for(game, winner, lines):
    """(margin, spread text): the betting spread as the higher-ranked team's win margin, whole points, at
    least 1 (a 3.5-point spread is a 4-point win); 1 where no line is posted."""
    ln = (lines or {}).get(game["game_id"])
    if not ln:
        return 1, None
    return max(1, int(abs(float(ln["spread"])) + 0.5)), abs(float(ln["spread"]))


def project(site_dir, rows, results):
    """The ranking with the projected title games added: the engine re-run on the season's published games
    plus [(winner, loser, site, margin)]. Returns rows like rank_<season>.json's ([rank, team, rating, W, L]),
    or None when the what-if data does not match the published ratings (it updates with the next run)."""
    import reply_whatif as RW
    try:
        wi = RW.WhatIf(site_dir, published={r[1]: (r[2], r[0]) for r in rows})
    except RW.OutOfDate as err:
        print(f"::warning::bracket not projected: {err}")
        return None
    table, rank = wi.with_games(results)
    rec = {r[1]: [r[3], r[4]] for r in rows}
    for w, l, _, _ in results:
        rec[w] = [rec[w][0] + 1, rec[w][1]]
        rec[l] = [rec[l][0], rec[l][1] + 1]
    return sorted([[rank[t], t, round(float(table.rating[t]), 1), *rec.get(t, [0, 0])] for t in rank],
                  key=lambda r: r[0])


def champion(game, rank):
    """(champion or None, how): the real winner, or the higher TrueCFB rank going in for a game not played."""
    if game["winner"]:
        return game["winner"], "won"
    a, b = game["teams"]
    if a is None or b is None:
        return None, "opponent not set"
    return (a if rank[a] < rank[b] else b), "assumed"


def snapshot(site_dir, espn_path, games_csv, lines_path=None):
    """The field and bracket, or None when the current point is not a finished week or no title game is set."""
    D = json.load(open(os.path.join(site_dir, "data.json")))
    cur = D["current"]
    season = str(cur["season"])
    snaps = D["seasons"][season]
    label = next(s["label"] for s in snaps if s["id"] == cur["default"])
    week = T25.point_week(label)
    if week is None or week >= 900:
        return None
    rows = json.load(open(os.path.join(site_dir, f"rank_{season}.json")))[cur["default"]]
    conf_of = D["team_conf"][season]
    rank = {r[1]: r[0] for r in rows}
    info = {r[1]: {"team": r[1], "rank": r[0], "rating": r[2], "wins": r[3], "losses": r[4],
                   "conf": conf_of.get(r[1])} for r in rows}
    games = title_games(espn_path, games_csv, int(season), conf_of)
    if not games:
        return None
    champs, unset = {}, []
    for gm in games:
        t, how = champion(gm, rank)
        if t:
            champs[gm["conf"]] = (t, how, [x for x in gm["teams"] if x != t][0])
        else:
            unset.append(gm["conf"])
    # Project the title games not yet played (the higher-ranked team wins by the spread) and re-rank.
    lines = json.load(open(lines_path)).get("games", {}) if lines_path and os.path.exists(lines_path) else {}
    projected, results = [], []
    for gm in games:
        if gm["conf"] in champs and champs[gm["conf"]][1] == "assumed":
            w, l = champs[gm["conf"]][0], champs[gm["conf"]][2]
            m, spread = margin_for(gm, w, lines)
            site = "neutral" if gm["neutral"] else ("home" if gm["home"] == w else "away")
            results.append((w, l, site, m))
            projected.append({"conf": SHORT[gm["conf"]], "winner": w, "loser": l, "margin": m, "spread": spread})
    new_rows = project(site_dir, rows, results) if results else None
    if new_rows:
        rows = new_rows
        rank = {r[1]: r[0] for r in rows}
        info = {r[1]: {"team": r[1], "rank": r[0], "rating": r[2], "wins": r[3], "losses": r[4],
                       "conf": conf_of.get(r[1])} for r in rows}
    why = {}
    for c in POWER:
        if c in champs:
            why[champs[c][0]] = c
    other = sorted((champs[c][0] for c in OTHER if c in champs), key=lambda t: rank[t])
    if other:
        why[other[0]] = SHORT[info[other[0]]["conf"]]
    notes = []
    for c in unset:   # a title game whose opponent is not set yet: can it change the field?
        best = min((r[0] for r in rows if conf_of.get(r[1]) == c), default=999)
        if c in POWER:
            notes.append(f"{SHORT[c]}: title game opponent not set, so its champion is left out for now")
        elif other and best > rank[other[0]]:
            notes.append(f"{SHORT[c]} title game not set yet; no {SHORT[c]} team ranks above {other[0]}")
        else:
            notes.append(f"{SHORT[c]} title game not set yet; its champion could take the bid from {other[0] if other else 'no one'}")
    if rank.get("Notre Dame", 99) <= FIELD:
        why.setdefault("Notre Dame", "Notre Dame")
    field = list(why)
    for r in rows:
        if len(field) >= FIELD:
            break
        if r[1] not in field:
            field.append(r[1])
    field.sort(key=lambda t: rank[t])
    teams = []
    for seed, t in enumerate(field, 1):
        tag = why.get(t)
        how = None
        if tag in POWER or (tag and tag != "Notre Dame"):
            conf = info[t]["conf"]
            how = next((champs[c][1] for c in champs if champs[c][0] == t), None)
            tag = ("Projected " if how == "assumed" else "") + f"{SHORT[conf]} champion"
        elif tag is None:
            tag = "At-large"
        else:
            tag = "Notre Dame, top 12"
        teams.append(dict(info[t], seed=seed, tag=tag, how=how))
    assumed = [{"conf": SHORT[c], "champion": champs[c][0], "over": champs[c][2]} for c in POWER + OTHER
               if c in champs and champs[c][1] == "assumed"]
    out_of_top = [r[1] for r in rows if r[0] <= FIELD and r[1] not in field]
    # The first two out: the two highest-ranked teams not in the field (the next at-large picks).
    first_out = [dict(info[r[1]]) for r in rows if r[1] not in field][:2]
    colors = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "team_colors.json")))
    return {"season": int(season), "point": label, "week": week, "teams": teams, "assumed": assumed,
            "notes": notes, "left_out": out_of_top, "first_out": first_out,
            "projected": projected if new_rows else [],
            "colors": {t["team"]: colors.get(t["team"]) for t in teams + first_out}}


def key(snap):
    """The draft id: season * 10000 + week (20260013). Never a game id (9 digits), a CFP id (6) or a Top 25 id (7)."""
    return snap["season"] * 10000 + snap["week"]


def by_seed(snap):
    return {t["seed"]: t for t in snap["teams"]}


def when(snap):
    return T25.when(snap)


# ---------- text ----------

def post_text(snap, limit=280):
    import game_impact as GI
    s = by_seed(snap)
    lines = [f"TrueCFB Projected CFP Bracket, {when(snap)}.", "",
             "Byes: " + ", ".join(f"{k} {s[k]['team']}" for k in (1, 2, 3, 4)),
             "First round: " + "; ".join(f"{s[a]['team']}-{s[b]['team']}" for a, b in ((5, 12), (6, 11), (7, 10), (8, 9)))]
    if snap.get("first_out"):
        lines.append("First two out: " + ", ".join(t["team"] for t in snap["first_out"]))
    tail = []
    if snap.get("projected"):
        tail.append("Title games: the higher-rated team wins by the spread.")
    elif snap["assumed"]:
        tail.append("Unplayed title games go to the higher-ranked team; ratings unchanged.")
    while tail:
        text = "\n".join(lines + [""] + tail)
        if GI.weighted_length(text) <= limit:
            return text
        tail.pop()
    return "\n".join(lines)


def alt_text(snap):
    one = lambda t: f"{t['seed']} {t['team']} ({t['tag']}{', TrueCFB #' + str(t['rank']) if t['rank'] != t['seed'] else ''}, {t['rating']:.1f})"
    s = by_seed(snap)
    text = (f"TrueCFB Projected CFP Bracket, {snap['season']}, {when(snap)}: the CFP's selection rules on the TrueCFB "
            f"ranking. Seeds, with Team Rating: " + "; ".join(one(t) for t in snap["teams"]) + ". "
            "Seeds 1 to 4 have byes. First round: " + "; ".join(
                f"{s[a]['team']} vs {s[b]['team']}" for a, b in ((5, 12), (6, 11), (7, 10), (8, 9))) + ".")
    if snap.get("first_out"):
        text += " First two out: " + ", ".join(f"{t['team']} (TrueCFB #{t['rank']}, {t['rating']:.1f})"
                                               for t in snap["first_out"]) + "."
    if snap.get("projected"):
        text += " Title games projected, the higher-rated team winning by the betting spread: " + \
            ", ".join(f"{p['winner']} by {p['margin']}" for p in snap["projected"]) + "."
    elif snap["assumed"]:
        text += " Title games not yet played are given to the higher-ranked team, with no rating changed: " + \
            ", ".join(f"{a['champion']} over {a['over']} ({a['conf']})" for a in snap["assumed"]) + "."
    return text[:1000]


# ---------- card ----------
# Designed 29 Nov 2026 after a bracket graphic Dan liked: a dark field-green card, each team on a bar in its
# main color with its logo (the bracket is the third place team colors and logos appear; docs/BRAND.md),
# first round on the left, quarterfinals on the right. In each pair the higher seed, the home team, is on the
# bottom (Dan: visitor over home, as on a scoreboard and the result card).

BG_TOP, BG_BOTTOM = (21, 58, 39), (10, 31, 21)     # field green, darkened
WIRE = (86, 128, 104)                              # bracket lines
SOFT = (196, 222, 207)                             # secondary text on the dark card
SLOT = (255, 255, 255, 26)                         # an empty quarterfinal slot
PAIRS = ((5, 12), (8, 9), (6, 11), (7, 10))        # top to bottom: the 1/4 half, then the 2/3 half
BYE = {(5, 12): 4, (8, 9): 1, (6, 11): 3, (7, 10): 2}


def font(kind, weight, size):
    return _font(kind, weight, size)


def P(*v):
    return tuple(round(x * S) for x in v)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(c):
    v = [(x / 255) / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def bar_color(hexcolor):
    """The team's main color, darkened until white text on it reads (3:1, large text)."""
    c = rgb(hexcolor) if hexcolor else (60, 90, 74)
    for _ in range(20):
        if 1.05 / (lum(c) + .05) >= 3:
            break
        c = tuple(round(v * .9) for v in c)
    return c


def tint(c, k):
    """White blended into c, for quieter text on the bar."""
    return tuple(round(x + (255 - x) * k) for x in c)


def logo_path(team):
    import card as CARD
    return os.path.join(CARD.LOGO_DIR, CARD.slug(team) + ".png")


def render(snap):
    W2, H2 = W * S, H * S
    img = Image.new("RGB", (W2, H2), BG_BOTTOM)
    grad = ImageDraw.Draw(img)
    for yy in range(H2):                                   # a soft top-to-bottom shade
        k = yy / H2
        grad.line([(0, yy), (W2, yy)], fill=tuple(round(a + (b - a) * k) for a, b in zip(BG_TOP, BG_BOTTOM)))
    over = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    o = ImageDraw.Draw(over)
    d = ImageDraw.Draw(img)
    tl = lambda text, f: d.textlength(text, font=f) / S
    s = by_seed(snap)
    colors = snap.get("colors", {})

    # Title
    d.text(P(W / 2, 40), "TrueCFB Projected CFP Bracket", font=font("display", 700, 58), fill=(255, 255, 255), anchor="mm")
    sub = f"If the CFP used the TrueCFB ranking · {snap['season']}, {when(snap)}"
    if snap.get("projected"):
        sub += " · title games projected: the higher-rated team wins by the betting spread"
    sf = font("body", 600, 17)
    while tl(sub, sf) > W - 96 and sf.size > 12 * S:
        sf = font("body", 600, sf.size / S - 1)
    d.text(P(W / 2, 92), sub, font=sf, fill=SOFT, anchor="mm")
    d.line([P(48, 112), P(W - 48, 112)], fill=WIRE, width=S)

    # Columns
    SEED_L, BAR_L, BAR_W = 92, 100, 404                    # first round
    SEED_R, QBAR_L = 688, 698                              # quarterfinals
    QBAR_W = W - 48 - QBAR_L
    BH, GAP, PAIR_GAP, TOP = 42, 6, 10, 140
    head = font("body", 600, 13)
    for x, text in ((BAR_L, "FIRST ROUND · at the higher seed"), (QBAR_L, "QUARTERFINALS")):
        d.text(P(x, 128), text, font=head, fill=SOFT, anchor="lm")
    for x, w in ((BAR_L, BAR_W), (QBAR_L, QBAR_W)):
        d.text(P(x + w - 12, 128), "Team Rating", font=head, fill=SOFT, anchor="rm")

    NAME, SUB, RATE = font("display", 700, 24), font("body", 500, 11), font("display", 600, 24)
    SEED = font("display", 700, 34)

    def bar(x, y, w, t, bh=BH):
        """One team on a bar in its color: logo on a white disc, name, how it got in, record, Team Rating."""
        c = bar_color(colors.get(t["team"]))
        d.rounded_rectangle([*P(x, y), *P(x + w, y + bh)], radius=8 * S, fill=c)
        cx, cy, r = x + 24, y + bh / 2, 16
        d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], fill=(255, 255, 255))
        lp = logo_path(t["team"])
        if os.path.exists(lp):
            im = Image.open(lp).convert("RGBA")
            im.thumbnail((int(r * 1.5 * S), int(r * 1.5 * S)), Image.LANCZOS)
            img.paste(im, (int(cx * S - im.width / 2), int(cy * S - im.height / 2)), im)
        d.text(P(x + 50, y + 15), t["team"].upper(), font=NAME, fill=(255, 255, 255), anchor="lm")
        if "seed" in t:
            sub = f"{t['wins']}-{t['losses']} · {t['tag']}" + (f" · TrueCFB #{t['rank']}" if t["rank"] != t["seed"] else "")
        else:
            sub = f"{t['wins']}-{t['losses']} · TrueCFB #{t['rank']}"
        d.text(P(x + 50, y + 32), sub, font=SUB, fill=tint(c, .72), anchor="lm")
        d.text(P(x + w - 12, y + bh / 2), f"{t['rating']:.1f}", font=RATE, fill=(255, 255, 255), anchor="rm")

    def seed(x, y, n):
        d.text(P(x, y + BH / 2), str(n), font=SEED, fill=(255, 255, 255), anchor="rm")

    def wire(points):
        d.line([P(*p) for p in points], fill=WIRE, width=2 * S, joint="curve")

    for i, (hi, lo) in enumerate(PAIRS):
        y0 = TOP + i * (2 * BH + GAP + PAIR_GAP)
        y1 = y0 + BH + GAP
        # First round: the visitor (lower seed) on top, the home team (higher seed) below
        seed(SEED_L, y0, lo); bar(BAR_L, y0, BAR_W, s[lo])
        seed(SEED_L, y1, hi); bar(BAR_L, y1, BAR_W, s[hi])
        # Quarterfinal, level with the pair (Dan: the two columns stay in step): the first-round winner's slot
        # on top, the bye team below. The bracket line runs straight across into the gap between the two.
        ya, yb = y0 + BH / 2, y1 + BH / 2
        mid = (ya + yb) / 2
        o.rounded_rectangle([*P(QBAR_L, y0), *P(QBAR_L + QBAR_W, y0 + BH)], radius=8 * S, fill=SLOT,
                            outline=(255, 255, 255, 60), width=S)
        d.text(P(QBAR_L + 16, ya), f"Winner of {hi}-{lo}", font=font("body", 500, 15), fill=SOFT, anchor="lm")
        seed(SEED_R, y1, BYE[(hi, lo)]); bar(QBAR_L, y1, QBAR_W, s[BYE[(hi, lo)]])
        last_bottom = y1 + BH
        # Bracket lines: each team to a shared upright, then one straight line across at the pair's middle
        xa, xm = BAR_L + BAR_W, BAR_L + BAR_W + 30
        wire([(xa, ya), (xm, ya)]); wire([(xa, yb), (xm, yb)]); wire([(xm, ya), (xm, yb)])
        wire([(xm, mid), (QBAR_L, mid)])

    img.paste(over, (0, 0), over)
    d = ImageDraw.Draw(img)

    # The first two out, on bars of their own under the bracket
    out_y = last_bottom + 42                # well clear of the bracket, so it does not read as part of it
    if snap.get("first_out"):
        d.text(P(SEED_L, out_y + BH / 2 - 7), "FIRST", font=font("body", 600, 12), fill=SOFT, anchor="rm")
        d.text(P(SEED_L, out_y + BH / 2 + 7), "TWO OUT", font=font("body", 600, 12), fill=SOFT, anchor="rm")
        OW = (W - 48 - BAR_L - 12) / 2
        for j, t in enumerate(snap["first_out"]):
            bar(BAR_L + j * (OW + 12), out_y, OW, t)

    # Footer: the CFP's rules in one line, the wordmark and the address
    d.line([P(48, 641), P(W - 48, 641)], fill=WIRE, width=S)
    fy = 659
    wf = font("display", 700, 24)
    d.text(P(48, fy), "True", font=wf, fill=(255, 255, 255), anchor="lm")
    tx = 48 + tl("True", wf)
    d.text(P(tx, fy), "CFB", font=wf, fill=SOFT, anchor="lm")
    rules = ("The CFP's rules: ACC, Big 12, Big Ten and SEC champions, the best other champion, "
             "Notre Dame if top 12, then at-large. Top 4 seeds get byes.")
    d.text(P(tx + tl("CFB", wf) + 14, fy + 1), rules, font=font("body", 400, 12), fill=SOFT, anchor="lm")
    d.text(P(W - 48, fy), "truecfb.com", font=font("body", 600, 17), fill=(255, 255, 255), anchor="rm")
    return img


def main():
    site_dir, espn_path, games_csv, lines_path, out = sys.argv[1:6]
    snap = snapshot(site_dir, espn_path, games_csv, lines_path)
    if snap is None:
        sys.exit("no bracket at the current point")
    render(snap).save(out, optimize=True)
    import game_impact as GI
    text = post_text(snap)
    print(out, f"(draft {key(snap)})", "\n" + text, f"\n[{GI.weighted_length(text)} of {GI.MAX_POST}]")
    print(json.dumps({k: snap[k] for k in ("projected", "notes", "left_out")}, indent=1))


if __name__ == "__main__":
    main()
