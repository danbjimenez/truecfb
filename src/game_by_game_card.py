"""TrueCFB game-by-game card (1920 x 2400, 4:5): two teams' seasons side by side, every game, highest Game Rating
first. For a résumé claim ("all they have is one win", "their schedule is soft", "that close win counts too
much"): it shows every win and loss, the opponent's rank now and the Game Rating each earned. Made 1 Dec 2026
for "All BYU has on Iowa is ND"; part of the answer-card library (card_library.py).

  snapshot(book, a, b) -> the published numbers (site/sched_<season>.json, data.json), saved with a draft
  render(snap)         -> the PNG
  alt(snap)            -> alt text

Usage: game_by_game_card.py <site_dir> <bot_dir> <out.png> <team a> <team b>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2h_card as H  # noqa: E402
import look as L  # noqa: E402

MAX_GAMES = 15          # rows that fit; a season with more (a long postseason) shows its best 15
LO, HI = 25.0, 95.0     # the bar's range in Game Rating


def snapshot(book, a, b):
    y = book.current
    ranks = book.data["ratings"][str(y)]
    out = []
    for t in (a, b):
        info = book.team(t, y)
        games = [{"opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": g[6],
                  "fcs": bool(g[8]), "opp_rank": ranks.get(g[1], [None, None])[1]} for g in book.games(t, y)]
        out.append({"team": t, "rank": info["rank"], "rating": info["rating"], "wins": info["wins"],
                    "losses": info["losses"], "games": sorted(games, key=lambda g: -g["gr"])})
    out.sort(key=lambda t: t["rank"])
    return {"season": y, "when": book.when(y), "teams": out}


def line(g):
    won = g["pf"] > g["pa"]
    return (f"{'W' if won else 'L'} {max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])}" + (" OT" if g["ot"] else "")
            + f" {H.where(g)} {g['opp']}")


def alt(snap):
    parts = []
    for t in snap["teams"]:
        games = "; ".join(f"{line(g)}" + (f" (now #{g['opp_rank']})" if g["opp_rank"] else " (FCS)")
                          + f" {L.num(g['gr'])}" for g in t["games"])
        parts.append(f"{t['team']}, P{t['rank']}, Team Rating {L.num(t['rating'])}, {t['wins']}-{t['losses']}: {games}.")
    return (f"Game by game, TrueCFB, {snap['when']}: every game's Game Rating, highest first. " + " ".join(parts))[:1000]


def render(snap):
    c = L.Card(size=L.TALL)
    W = c.w
    A, B = snap["teams"]
    c.brand_tab(f"Game by game, {snap['when']}")
    head = f"{A['team']} vs {B['team']}, every game".upper()
    c.text((40, 108), head, c.fit(head, W - 80, 900, 44, widths=(125, 112, 100, 90), smallest=26), L.WHITE, "lm")
    c.text((40, 146), "Each game's Game Rating, highest first. Opponent's rank is its TrueCFB rank now.",
           L.font(500, 16), L.DIM, "lm")
    cols = ((40, W / 2 - 8), (W / 2 + 8, W - 40))
    n = max(len(t["games"][:MAX_GAMES]) for t in (A, B)) or 1
    top = 252
    RH = min(66, (c.h - 80 - top) / n)
    for t, (x0, x1) in zip((A, B), cols):
        c.rect((x0, 170, x1, 236), L.ASPHALT)
        c.pos_box(x0, 170, x0 + 60, 236, f"P{t['rank']}", t["rank"] == 1, 20)
        c.sliver(x0 + 60, 170, x0 + 66, 236, t["team"])
        c.logo(t["team"], x0 + 100, 203, 48)
        nm = t["team"].upper()
        c.text((x0 + 134, 194), nm, c.fit(nm, x1 - x0 - 250, 800, 24, widths=(112, 100, 90, 80)), L.WHITE, "lm")
        c.text((x0 + 134, 220), f"{t['wins']}-{t['losses']}", L.font(600, 15), L.DIM, "lm")
        c.text((x1 - 14, 203), L.num(t["rating"]), L.wide(900, 30), L.WHITE, "rm")
        col = H.line_color(t["team"])
        for i, g in enumerate(t["games"][:MAX_GAMES]):
            r0, r1 = top + i * RH, top + i * RH + RH - 6
            ym = (r0 + r1) / 2
            won = g["pf"] > g["pa"]
            c.rect((x0, r0, x1, r1), L.ROW)
            c.text((x0 + 14, ym - 9), "W" if won else "L", L.font(800, 15), L.WHITE if won else L.FAINT, "lm")
            score = f"{max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])}" + (" OT" if g["ot"] else "")
            c.text((x0 + 14, ym + 12), score, L.font(600, 12), L.DIM, "lm")
            c.logo(g["opp"], x0 + 96, ym, min(30, RH - 16))
            nm = f"{H.where(g)} {g['opp']}"
            c.text((x0 + 118, ym - 9), nm, c.fit(nm, 170, 700, 15, widths=(100, 90, 80, 70)), L.WHITE, "lm")
            c.text((x0 + 118, ym + 12), f"now #{g['opp_rank']}" if g["opp_rank"] else "FCS", L.font(600, 12), L.FAINT, "lm")
            bx0, bx1 = x0 + 296, x1 - 64
            share = max(0.0, min(1.0, (g["gr"] - LO) / (HI - LO)))
            c.rect((bx0, ym - 5, bx1, ym + 5), L.ASPHALT)
            c.rect((bx0, ym - 5, bx0 + (bx1 - bx0) * share, ym + 5), col if won else L.FAINT)
            c.text((x1 - 12, ym + 1), L.num(g["gr"]), L.wide(800, 17), L.WHITE if won else L.DIM, "rm")
    c.footer("Game Rating = 70 a win or 30 a loss + opponent strength + margin + venue. Team Rating is the average.", size=14)
    return c.img


def main():
    import reply_book as R
    site_dir, bot_dir, out, a, b = sys.argv[1:6]
    snap = snapshot(R.Book(site_dir, bot_dir), a, b)
    render(snap).save(out, optimize=True)
    print(out, "\nALT:", alt(snap))


if __name__ == "__main__":
    main()
