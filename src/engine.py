"""TrueCFB rating engine, version 2026.4, 29 Nov 2026  (results only; team-blind; reproducible)
Versions are numbered year.release: 2026.1 was the first public version (released as "v1.0" on
21 Nov 2026); 2026.2 changed the margin rule (1 point per 4 points of margin instead of a curve,
overtime games count by their final score) and fixed venue at 3. 2026.3 made every game count the
same: bowl and playoff games earn no extra points, and every team starts each season fresh, with no
carryover from last season. 2026.4 dropped the 0-100 limit on a Game Rating, so a Game Rating is
exactly the sum of its parts. Every other rule is as in 2026.2.
Any change to a rule or number below is a new version, with every season re-run.

GAME RATING, computed for each FBS team in each game:
  1. Start: a win is 70, a loss is 30.
  2. Opponent: + (opponent's rating - 50), the opponent's "strength" (called the bonus before 2026.2).  Any FCS opponent counts as a 25.
  3. Margin: 1 point for every 4 points of final margin, up to a 40-point margin.
        win  = 70 + min(m, 40) / 4        loss = 30 - min(m, 40) / 4
     m is the final score margin, overtime included.
  4. Venue: road team +3, home team -3, neutral site 0 (the measured edge of home teams in
     conference games on this scale, 2.75, rounded).
  The sum is the Game Rating, with no limit: most fall between 0 and 100, and a big road win over the
  very best team can pass 100 (before 2026.4 the result was kept between 0 and 100).
  Conference title games, bowls and playoff games are rated exactly like any other game.
TEAM RATING = average of its Game Ratings this season. Every game counts, and only this season's
  games count: a team that has not played yet is at 50.
Opponent ratings come from this same calculation: start everyone at 50 and repeat until no
  rating moves (each round moves halfway to the new average, which settles the same answer and
  also settles early weeks, when pairs of teams have played only each other). Starting at 50 is
  part of the rule. Late in a season, when the schedule links every team, any starting point gives
  the same answer. Early in a season, groups of teams whose games do not yet connect to the rest
  keep an average of 50 between them (weighted by games played), so early ratings swing a lot
  until the schedule links up, usually by about week 4. In late 2020, with conference-only
  schedules, nothing ties one conference's level to another's, so that season's ratings depend on
  the start and are treated as unreliable.
"""
import numpy as np
import pandas as pd

NAME = "TrueCFB"              # named 22 Nov 2026; the name is not part of the formula
VERSION = "2026.4"          # year.release; 2026.1 was released as "v1.0"
WIN_RANGE = (70.0, 80.0)      # a win before margin .. a win by MARGIN_CAP or more; losses mirror it (30 .. 20)
VENUE = 3.0                   # road +3, home -3, neutral 0 (the measured edge, 2.75, rounded; 2.86 measured before 2026.2)
MARGIN_CAP = 40               # margin stops counting here: 1 point per 4 points, at most 10 (2026.1 used a curve)
OPP_WEIGHT = 1.0              # the opponent's strength at full value (0.9 in a draft before the public release)
FCS_RATING = 25.0
H2H_WINDOW = 1.0
REF_SEASONS = range(2014, 2026)
FIRST_PLAYOFF_SEASON = 2014


def load_games(path):
    """Every game with its final score margin (overtime included since 2026.2). Ties are dropped."""
    g = pd.read_csv(path, low_memory=False)
    g["margin_home"] = (g.home_pts - g.away_pts).astype(int)
    return g[g.margin_home != 0].copy()


def playoff_round(note, season):
    """Which playoff round a postseason game is, from its name; None for a regular bowl."""
    if season < FIRST_PLAYOFF_SEASON:
        return None
    n = str(note).lower()
    if "national championship" in n:
        return "final"
    if "semifinal" in n:
        return "semifinal"
    if "quarterfinal" in n:
        return "quarterfinal"
    if "playoff" in n and "round" in n:
        return "earlier"
    return None


def postseason_round(season_type, note, season):
    """The playoff round, 'bowl', or '' for a regular-season game. A label only: it changes no number."""
    if season_type != "postseason":
        return ""
    return playoff_round(note, season) or "bowl"


def margin_curve(games, cap=MARGIN_CAP):
    """F[m]: how much of the margin range a win by m points uses, min(m, cap) / cap, for every margin up to
    the largest in `games`. raw_rating turns it into 70 + m / 4 for a win (2026.2). 2026.1 used the share of
    2014-2025 games decided by fewer than m points instead."""
    mx = max(int(games.margin_home.abs().max()), cap)
    return np.minimum(np.arange(mx + 1), cap) / cap


def raw_rating(margin, F, win=WIN_RANGE):
    w = win[0] + (win[1] - win[0]) * F[np.abs(margin)]
    return np.where(margin > 0, w, 100.0 - w)


def measured_home_edge(games, F, win=WIN_RANGE, seasons=REF_SEASONS):
    """The average edge of home teams in FBS conference games on this scale (2.75 under the 2026.2 rules)."""
    ref = games[games.season.isin(seasons) & games.home_fbs & games.away_fbs & games.conf_game & ~games.neutral]
    return float(raw_rating(ref.margin_home.to_numpy(), F, win).mean() - 50.0)


def home_edge(games=None, F=None):
    """The venue points: a fixed VENUE (3.0), the measured home edge rounded to a whole number. The rules
    before 2026.2 used the measured edge itself (2.86). Arguments are accepted and ignored, so callers that
    measured it still work."""
    return VENUE


def rate(games, F, v, win=WIN_RANGE, b=OPP_WEIGHT, fcs=FCS_RATING, tol=1e-10, start=None, teams=None):
    """games: one season's rows up to the cutoff. v: venue points. teams: full list of this season's FBS
    teams, so teams that have not played yet still appear (at 50). Returns (team table, per-game detail)."""
    g = games
    fbs = sorted(set(g.home[g.home_fbs]) | set(g.away[g.away_fbs]) | set(teams or []))
    idx = {t: i for i, t in enumerate(fbs)}
    n = len(fbs)
    recs = []
    for r in g.itertuples():
        hv, av = (0.0, 0.0) if r.neutral else (-v, v)
        rd = postseason_round(r.season_type, r.note, r.season)
        if r.home_fbs:
            recs.append((idx[r.home], idx[r.away] if r.away_fbs else -1, r.margin_home, hv, r.game_id, rd))
        if r.away_fbs:
            recs.append((idx[r.away], idx[r.home] if r.home_fbs else -1, -r.margin_home, av, r.game_id, rd))
    team = np.array([x[0] for x in recs], dtype=int); opp = np.array([x[1] for x in recs], dtype=int)
    mar = np.array([x[2] for x in recs], dtype=int); ven = np.array([x[3] for x in recs])
    raw = raw_rating(mar, F, win)
    gp = np.bincount(team, minlength=n).astype(float)
    rating = np.full(n, 50.0) if start is None else np.asarray(start, dtype=float).copy()

    def game_ratings(rt):
        oq = np.where(opp >= 0, rt[np.clip(opp, 0, None)], fcs)
        return raw + ven + b * (oq - 50.0), oq

    for it in range(100000):
        adj, _ = game_ratings(rating)
        new = np.where(gp > 0, np.bincount(team, weights=adj, minlength=n) / np.maximum(gp, 1), 50.0)
        delta = np.max(np.abs(new - rating))
        if delta < tol:
            rating = new
            break
        rating = (rating + new) / 2   # halfway: a pair that played only each other would flip back and forth

    adj, oq = game_ratings(rating)
    wins = np.bincount(team, weights=(mar > 0), minlength=n).astype(int)
    names = np.array(fbs + ["FCS"])
    table = pd.DataFrame({"team": fbs, "rating": rating, "games": gp.astype(int), "wins": wins,
                          "losses": gp.astype(int) - wins,
                          "avg_raw": np.bincount(team, weights=raw, minlength=n) / np.maximum(gp, 1),
                          "avg_opp": np.bincount(team, weights=oq, minlength=n) / np.maximum(gp, 1)}).set_index("team")
    table.attrs["iters"] = it + 1
    detail = pd.DataFrame({"game_id": [x[4] for x in recs], "team": names[team], "opp": names[opp],
                           "margin": mar, "venue": ven, "raw": raw, "opp_rating": oq, "game_rating": adj,
                           "round": [x[5] for x in recs]})
    return (table if teams is not None else table[table.games > 0]), detail


def by_rating(table):
    """Teams by Team Rating, highest first; exact ties (teams yet to play, all at 50) in name order. A
    stable sort, so every computer gives the same order (numpy's default sort did not, before 2026.3)."""
    return list(table.sort_index().sort_values("rating", ascending=False, kind="stable").index)


def rank_with_h2h(table, games, x=H2H_WINDOW):
    """Order by rating. Then, top-down: if the team directly below is within x points and won the
    head-to-head (and never lost to the team above), the two swap."""
    order = by_rating(table)
    won = {}
    for r in games.itertuples():
        w, l = (r.home, r.away) if r.margin_home > 0 else (r.away, r.home)
        won[(w, l)] = won.get((w, l), 0) + 1
    swaps = []
    i = 0
    while i < len(order) - 1:
        a, c = order[i], order[i + 1]
        if table.rating[a] - table.rating[c] < x and won.get((c, a), 0) > 0 and won.get((a, c), 0) == 0:
            order[i], order[i + 1] = c, a
            swaps.append((c, a)); i += 2
        else:
            i += 1
    return order, swaps
