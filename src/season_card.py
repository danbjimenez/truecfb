"""TrueCFB season card (1920 x 2400, 4:5): one team's whole season, every game, highest Game Rating first,
with the games a post names marked. For a résumé claim about one team ("how is X in with a loss to Y and a
close win over Z"): it shows where the games the post names land among the rest. Made 5 Dec 2026 for a post
about BYU's loss to UCF and OT win at Kansas; part of the answer-card library (card_library.py).

  snapshot(book, team, marked=()) -> the published numbers (site/sched_<season>.json, data.json)
  render(snap)                    -> the PNG
  alt(snap)                       -> alt text

Usage: season_card.py <site_dir> <out.png> <team> [marked opponent ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2h_card as H  # noqa: E402
import look as L  # noqa: E402

MAX_GAMES = 16
LO, HI = 25.0, 95.0     # the bar's range in Game Rating


def snapshot(book, team, marked=()):
    y = book.current
    ranks = book.data["ratings"][str(y)]
    info = book.team(team, y)
    games = [{"opp": g[1], "site": g[2], "pf": g[3], "pa": g[4], "ot": bool(g[5]), "gr": g[6],
              "fcs": bool(g[8]), "opp_rank": ranks.get(g[1], [None, None])[1], "marked": g[1] in marked}
             for g in book.games(team, y)]
    return {"season": y, "when": book.when(y), "team": team, "rank": info["rank"], "rating": info["rating"],
            "wins": info["wins"], "losses": info["losses"], "games": sorted(games, key=lambda g: -g["gr"])}


def line(g):
    won = g["pf"] > g["pa"]
    return (f"{'W' if won else 'L'} {max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])}" + (" OT" if g["ot"] else "")
            + f" {H.where(g)} {g['opp']}")


def render(snap):
    c = L.Card(size=L.TALL)
    W = c.w
    t = snap["team"]
    c.brand_tab(f"Season, {snap['when']}")
    head = f"{t}'s season, every game".upper()
    c.text((40, 108), head, c.fit(head, W - 80, 900, 44, widths=(125, 112, 100, 90), smallest=26), L.WHITE, "lm")
    c.text((40, 146), "Each game's Game Rating, highest first. Opponent's rank is its TrueCFB rank now.",
           L.font(500, 16), L.DIM, "lm")
    x0, x1 = 40, W - 40
    c.rect((x0, 170, x1, 240), L.ASPHALT)
    c.pos_box(x0, 170, x0 + 66, 240, f"#{snap['rank']}", snap["rank"] == 1, 22)
    c.sliver(x0 + 66, 170, x0 + 72, 240, t)
    c.logo(t, x0 + 110, 205, 52)
    c.text((x0 + 148, 194), t.upper(), c.fit(t.upper(), 400, 800, 26, widths=(112, 100, 90)), L.WHITE, "lm")
    c.text((x0 + 148, 222), f"{snap['wins']}-{snap['losses']}", L.font(600, 15), L.DIM, "lm")
    c.text((x1 - 16, 196), L.num(snap["rating"]), L.wide(900, 34), L.WHITE, "rm")
    c.text((x1 - 16, 226), "TEAM RATING (THE AVERAGE)", L.font(700, 11), L.FAINT, "rm")
    games = snap["games"][:MAX_GAMES]
    top = 256
    RH = min(68, (c.h - 84 - top) / max(1, len(games)))
    col = H.line_color(t)
    for i, g in enumerate(games):
        r0, r1 = top + i * RH, top + i * RH + RH - 6
        ym = (r0 + r1) / 2
        won = g["pf"] > g["pa"]
        c.rect((x0, r0, x1, r1), "#262633" if g["marked"] else L.ROW)
        if g["marked"]:
            c.rect((x0, r0, x0 + 6, r1), L.WHITE)
        c.text((x0 + 22, ym - 9), "W" if won else "L", L.font(800, 16), L.WHITE if won else L.FAINT, "lm")
        score = f"{max(g['pf'], g['pa'])}-{min(g['pf'], g['pa'])}" + (" OT" if g["ot"] else "")
        c.text((x0 + 22, ym + 13), score, L.font(600, 13), L.DIM, "lm")
        lx = x0 + 128
        c.logo(g["opp"], lx, ym, min(36, RH - 14))
        nm = f"{H.where(g)} {g['opp']}"
        nf = c.fit(nm, 250, 700, 18, widths=(100, 90, 80))
        c.text((lx + 28, ym - 10), nm, nf, L.WHITE, "lm")
        sub = f"now #{g['opp_rank']}" if g["opp_rank"] else "FCS"
        c.text((lx + 28, ym + 13), sub, L.font(600, 13), L.FAINT, "lm")
        if g["marked"]:
            tx = lx + 28 + c.width(nm, nf) + 12
            c.text((tx, ym - 10), "IN THE POST", L.font(800, 11), L.DIM, "lm")
        bx0, bx1 = x0 + 470, x1 - 92
        share = max(0.0, min(1.0, (g["gr"] - LO) / (HI - LO)))
        c.rect((bx0, ym - 6, bx1, ym + 6), L.ASPHALT)
        c.rect((bx0, ym - 6, bx0 + (bx1 - bx0) * share, ym + 6), col if won else L.FAINT)
        c.text((x1 - 16, ym + 1), L.num(g["gr"]), L.wide(800, 20), L.WHITE if won else L.DIM, "rm")
    c.footer("Game Rating = 70 a win or 30 a loss + opponent strength + margin + venue. Team Rating is the average.", size=14)
    return c.img


def alt(snap):
    games = "; ".join(line(g) + (f" (now #{g['opp_rank']})" if g["opp_rank"] else " (FCS)") + f" {L.num(g['gr'])}"
                      for g in snap["games"])
    return (f"{snap['team']}'s season, TrueCFB, {snap['when']}: #{snap['rank']}, Team Rating {L.num(snap['rating'])}, "
            f"{snap['wins']}-{snap['losses']}. Every game's Game Rating, highest first: {games}.")[:1000]


def main():
    import reply_book as R
    site_dir, out, team = sys.argv[1:4]
    snap = snapshot(R.Book(site_dir), team, tuple(sys.argv[4:]))
    render(snap).save(out, optimize=True)
    print(out, "\nALT:", alt(snap))


if __name__ == "__main__":
    main()
