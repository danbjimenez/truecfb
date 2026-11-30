"""The TrueCFB Projected CFP Bracket: the College Football Playoff's 2026-27 selection rules applied to the TrueCFB ranking,
drawn as a card (1920 x 2400, 4:5) with a short post for X.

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
import top25_card as T25  # noqa: E402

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
# Racing look (Dan, 30 Nov 2026; docs/BRAND.md "Look"), the same pieces as the Live Leaderboard (src/look.py):
# carbon rows with the seed in the position box, the team's color as a sliver and its logo, first round on the
# left, quarterfinals on the right. In each pair the higher seed, the home team, is on the bottom (Dan: visitor
# over home, as on a scoreboard and the result card). Across the top, the Gap at the cut line: how far the
# first team out trails the last at-large team in.

PAIRS = ((5, 12), (8, 9), (6, 11), (7, 10))        # top to bottom: the 1/4 half, then the 2/3 half
BYE = {(5, 12): 4, (8, 9): 1, (6, 11): 3, (7, 10): 2}
WIRE = "#4a4a55"


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(c):
    v = [(x / 255) / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def bar_color(hexcolor):
    """The team's main color, darkened until white text on it reads (3:1, large text). Used by the site's
    bracket page (src/build_bracket.py)."""
    c = rgb(hexcolor) if hexcolor else (60, 90, 74)
    for _ in range(20):
        if 1.05 / (lum(c) + .05) >= 3:
            break
        c = tuple(round(v * .9) for v in c)
    return c


def cut_line(snap):
    """(last at-large team in, first team out), or None: the two the cut line falls between."""
    at_large = [t for t in snap["teams"] if t["tag"] == "At-large"]
    if not at_large or not snap.get("first_out"):
        return None
    return max(at_large, key=lambda t: t["rank"]), snap["first_out"][0]


def render(snap):
    """The bracket in 4:5 (960 x 1200 layout, 1920 x 2400; Dan, 30 Nov 2026: made to be read expanded on a phone)."""
    import look as L
    c = L.Card(size=L.TALL)
    Wd = c.w
    s = by_seed(snap)
    colors = snap.get("colors", {})

    c.brand_tab(f"Projected CFP Bracket, {when(snap)}")
    text = "IF THE CFP USED THE LEADERBOARD"
    c.text((40, 108), text, c.fit(text, Wd - 80, 900, 40, widths=(125, 112, 100)), L.WHITE, "lm")
    note = ("Title games projected: the higher-rated team wins by the betting spread" if snap.get("projected")
            else "Unplayed title games go to the higher-ranked team" if snap["assumed"] else "")
    if note:
        c.text((40, 148), note, c.fit(note, Wd - 80, 500, 17), L.DIM, "lm")

    # The Gap at the cut line
    cut = cut_line(snap)
    if cut:
        last_in, first_out = cut
        x0, x1 = 40, Wd - 40
        c.rect((x0, 172, x1, 252), L.ASPHALT)
        c.text((x0 + 18, 194), "THE GAP, FIRST OUT TO LAST IN", L.font(700, 14), L.DIM, "lm")
        val = L.num(round(last_in["rating"] - first_out["rating"], 1))
        vf = L.wide(900, 40)
        c.text((x1 - 16, 220), val, vf, L.WHITE, "rm")
        line = f"{first_out['team']} to {last_in['team']}"
        c.text((x0 + 18, 230), line, c.fit(line, x1 - x0 - 60 - c.width(val, vf), 700, 19), L.WHITE, "lm")

    BAR_L, BAR_R = 40, 488                 # first round
    Q_L, Q_R = 528, Wd - 40                # quarterfinals
    BH, GAP, PAIR_GAP, TOP = 72, 6, 22, 300
    hf = L.font(700, 13)
    c.text((BAR_L + 110, TOP - 10), "FIRST ROUND, AT THE HIGHER SEED", hf, L.DIM, "ls")
    c.text((Q_L + 110, TOP - 10), "QUARTERFINALS", hf, L.DIM, "ls")
    for r in (BAR_R - 14, Q_R - 14):
        c.text((r, TOP - 10), "RATING", hf, L.WHITE, "rs")

    def team_row(x0, x1, y0, t, label, box=True):
        """One team: seed box, color sliver, logo, name over record and how it got in, Team Rating."""
        y1, ym = y0 + BH, y0 + BH / 2
        c.rect((x0, y0, x1, y1), L.ROW)
        if box:
            c.pos_box(x0, y0, x0 + 52, y1, label, size=26)
        else:
            c.rect((x0, y0, x0 + 52, y1), L.LINE)
            c.text((x0 + 26, ym + 1), label, L.font(800, 15), L.WHITE, "mm")
        c.rect((x0 + 56, y0 + 7, x0 + 62, y1 - 7), colors.get(t["team"]) or L.team_color(t["team"]))
        c.logo(t["team"], x0 + 84, ym, 40)
        name = t["team"].upper()
        rate = f"{t['rating']:.1f}"
        rf = L.font(800, 25)
        room = x1 - x0 - 110 - c.width(rate, rf) - 26
        nf = c.fit(name, room, 700, 23, widths=(100, 90, 80, 70))
        c.text((x0 + 110, ym - 11), name, nf, L.WHITE, "lm")
        if "seed" in t:
            sub = f"{t['wins']}-{t['losses']} · {t['tag']}" + (f" · P{t['rank']}" if t["rank"] != t["seed"] else "")
        else:
            sub = f"{t['wins']}-{t['losses']} · P{t['rank']}"
        c.text((x0 + 110, ym + 16), sub, c.fit(sub, room, 500, 15), L.DIM, "lm")
        c.text((x1 - 14, ym + 1), rate, rf, L.WHITE, "rm")

    def wire(points):
        c.d.line([L.P(*p) for p in points], fill=WIRE, width=2 * L.S, joint="curve")

    for i, (hi, lo) in enumerate(PAIRS):
        y0 = TOP + i * (2 * BH + GAP + PAIR_GAP)
        y1 = y0 + BH + GAP
        team_row(BAR_L, BAR_R, y0, s[lo], str(lo))          # the visitor (lower seed) on top
        team_row(BAR_L, BAR_R, y1, s[hi], str(hi))          # the home team (higher seed) below
        # Quarterfinal, level with the pair: the first-round winner's slot on top, the bye team below
        c.d.rectangle([*L.P(Q_L, y0), *L.P(Q_R, y0 + BH)], outline=L.LINE, width=L.S)
        c.text((Q_L + 18, y0 + BH / 2 + 1), f"Winner of {hi}-{lo}", L.font(600, 18), L.DIM, "lm")
        b = BYE[(hi, lo)]
        team_row(Q_L, Q_R, y1, s[b], str(b))
        ya, yb = y0 + BH / 2, y1 + BH / 2
        xm = (BAR_R + Q_L) / 2
        wire([(BAR_R, ya), (xm, ya)]); wire([(BAR_R, yb), (xm, yb)]); wire([(xm, ya), (xm, yb)])
        wire([(xm, (ya + yb) / 2), (Q_L, (ya + yb) / 2)])
        last = y1 + BH

    # The first two out, under the bracket
    if snap.get("first_out"):
        oy = last + 30
        c.text((40, oy), "FIRST TWO OUT", hf, L.DIM, "lm")
        ow = (Wd - 80 - 12) / 2
        for j, t in enumerate(snap["first_out"]):
            x0 = 40 + j * (ow + 12)
            team_row(x0, x0 + ow, oy + 14, t, "OUT", box=False)
    c.footer("CFP rules: ACC, Big 12, Big Ten and SEC champions, the best other champion, Notre Dame if top 12, "
             "then at-large. Top 4 seeds get byes.", size=15)
    return c.img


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
