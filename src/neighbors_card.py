"""TrueCFB neighbors card (1920 x 2400, 4:5): the team a post calls out, beside its neighbors in the latest CFP
ranking (or the AP poll), two above and two below, each with its TrueCFB rank and Team Rating, its best win
and its worst loss. For "how is X ranked there?" or "X doesn't belong above Y": it shows whether the results
back the spot. Asked for by Dan on 5 Dec 2026 ("assess the team being called out vs its neighbors in the CFP /
AP rankings"); part of the answer-card library (card_library.py).

  snapshot(book, team, poll=None) -> the published numbers (data/polls, site/sched_<season>.json, data.json).
                                     poll: "cfp" or "ap"; by default the CFP ranking, or the AP poll when the
                                     team is not in the CFP's 25.
  render(snap)                    -> the PNG
  alt(snap)                       -> alt text

Usage: neighbors_card.py <site_dir> <out.png> <team> [cfp|ap]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2h_card as H  # noqa: E402
import look as L  # noqa: E402

SPAN = 2                # neighbors on each side
POLL_NAMES = {"cfp": "CFP", "ap": "AP"}
POLLS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "polls")


def latest_poll(y, poll):
    path = os.path.join(POLLS_DIR, f"{y}.json")
    weeks = json.load(open(path)) if os.path.exists(path) else {}
    for part in ("postseason", "regular"):
        got = [(int(w), v[poll]) for w, v in weeks.get(part, {}).items() if v.get(poll)]
        if got:
            w, ranking = max(got)
            return part, w, ranking
    return None, None, []


def best_and_worst(book, t, y, ranks):
    games = book.games(t, y)
    wins = [g for g in games if g[3] > g[4]]
    losses = [g for g in games if g[3] < g[4]]
    pick = lambda g: g and {"opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": g[6],
                            "opp_rank": ranks.get(g[1], [None, None])[1]}
    return pick(max(wins, key=lambda g: g[6]) if wins else None), pick(min(losses, key=lambda g: g[6]) if losses else None)


def snapshot(book, team, poll=None):
    y = book.current
    ranks = book.data["ratings"][str(y)]
    order = [poll] if poll else ["cfp", "ap"]
    for p in order:
        part, week, ranking = latest_poll(y, p)
        names = [t for _, t in ranking]
        if team in names:
            break
    else:
        raise ValueError(f"{team} is not in the latest {' or '.join(POLL_NAMES[p] for p in order)} ranking")
    i = names.index(team)
    lo, hi = max(0, i - SPAN), min(len(ranking), i + SPAN + 1)
    rows = []
    for prank, t in ranking[lo:hi]:
        info = book.team(t, y)
        best, worst = best_and_worst(book, t, y, ranks)
        rows.append({"team": t, "poll_rank": prank, "rank": info["rank"], "rating": info["rating"],
                     "wins": info["wins"], "losses": info["losses"], "best": best, "worst": worst,
                     "called_out": t == team})
    return {"season": y, "when": book.when(y), "team": team, "poll": p, "poll_week": week,
            "poll_part": part, "rows": rows}


def game_text(g):
    if not g:
        return None
    score = f"{max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])}" + (" OT" if g["ot"] else "")
    return f"{H.where(g)} {g['opp']}", score


def render(snap):
    c = L.Card(size=L.TALL)
    W = c.w
    pn = POLL_NAMES[snap["poll"]]
    c.brand_tab(f"Neighbors, {snap['when']}")
    head = f"{snap['team']} and its {pn} neighbors".upper()
    c.text((40, 108), head, c.fit(head, W - 80, 900, 44, widths=(125, 112, 100, 90), smallest=26), L.WHITE, "lm")
    sub = f"The {pn} ranking's teams around {snap['team']}, and what their results say. Best win and worst loss by Game Rating."
    c.text((40, 146), sub, c.fit(sub, W - 80, 500, 16), L.DIM, "lm")
    rows = snap["rows"]
    top, gap = 172, 12
    RH = min(196, (c.h - 120 - top - gap * (len(rows) - 1)) / len(rows))
    x0, x1 = 40, W - 40
    for i, r in enumerate(rows):
        y0 = top + i * (RH + gap)
        y1 = y0 + RH
        c.rect((x0, y0, x1, y1), "#262633" if r["called_out"] else L.ROW)
        if r["called_out"]:
            c.rect((x0, y0, x0 + 6, y1), L.WHITE)
        # poll rank
        c.pos_box(x0 + 18, y0 + 18, x0 + 96, y0 + 82, f"{pn} {r['poll_rank']}", False, 18)
        # team
        c.logo(r["team"], x0 + 146, y0 + 50, 56)
        nm = r["team"]
        c.text((x0 + 186, y0 + 38), nm, c.fit(nm, 330, 800, 26), L.WHITE, "lm")
        c.text((x0 + 186, y0 + 66), f"{r['wins']}-{r['losses']}", L.font(600, 15), L.DIM, "lm")
        # TrueCFB rank and rating
        diff = r["poll_rank"] - r["rank"]          # positive: TrueCFB ranks them higher
        color = L.UP if diff > 0 else (L.DOWN if diff < 0 else L.WHITE)
        c.text((x1 - 20, y0 + 34), "TRUECFB", L.font(700, 11), L.FAINT, "rm")
        c.text((x1 - 20, y0 + 64), f"#{r['rank']}", L.wide(900, 32), color, "rm")
        c.text((x1 - 120, y0 + 64), L.num(r["rating"]), L.font(700, 20), L.WHITE, "rm")
        c.text((x1 - 120, y0 + 34), "TEAM RATING", L.font(700, 11), L.FAINT, "rm")
        # best win and worst loss
        by = y0 + 112
        half = (x1 - x0 - 36) / 2
        for k, (label, g) in enumerate((("BEST WIN", r["best"]), ("WORST LOSS", r["worst"]))):
            bx = x0 + 18 + k * half
            c.text((bx, by - 14), label, L.font(700, 11), L.FAINT, "lm")
            gt = game_text(g)
            if not gt:
                c.text((bx, by + 18), "None", L.font(600, 18), L.DIM, "lm")
                continue
            where, score = gt
            c.logo(g["opp"], bx + 18, by + 22, 32)
            tf = c.fit(where, half - 170, 700, 18)
            c.text((bx + 42, by + 12), where, tf, L.WHITE, "lm")
            rank = f"now #{g['opp_rank']}" if g["opp_rank"] else "FCS"
            c.text((bx + 42, by + 36), f"{'W' if k == 0 else 'L'} {score} · {rank}", L.font(600, 13), L.DIM, "lm")
            c.text((bx + half - 24, by + 22), L.num(g["gr"]), L.wide(800, 22), L.WHITE if k == 0 else L.DIM, "rm")
    c.text((40, top + len(rows) * (RH + gap) + 4),
           f"TrueCFB rank in blue: higher than the {pn} ranking. Orange: lower. Opponent ranks are TrueCFB's now.",
           L.font(500, 13), L.FAINT)
    c.footer("Game Rating = 70 a win or 30 a loss + opponent strength + margin + venue. Team Rating is the average.", size=14)
    return c.img


def alt(snap):
    pn = POLL_NAMES[snap["poll"]]
    parts = [f"{snap['team']} and its {pn} neighbors, TrueCFB, {snap['when']}."]
    for r in snap["rows"]:
        b = game_text(r["best"]); w = game_text(r["worst"])
        parts.append(f"{pn} #{r['poll_rank']} {r['team']} ({r['wins']}-{r['losses']}): TrueCFB #{r['rank']}, "
                     f"Team Rating {L.num(r['rating'])}; best win {b[0]} {L.num(r['best']['gr'])}" if b else "")
        if w:
            parts[-1] += f"; worst loss {w[0]} {L.num(r['worst']['gr'])}."
        else:
            parts[-1] += "; no losses."
    return " ".join(parts)[:1000]


def main():
    import reply_book as R
    site_dir, out, team = sys.argv[1:4]
    poll = sys.argv[4] if len(sys.argv) > 4 else None
    snap = snapshot(R.Book(site_dir), team, poll)
    render(snap).save(out, optimize=True)
    print(out, "\nALT:", alt(snap))


if __name__ == "__main__":
    main()
