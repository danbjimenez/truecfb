"""The TrueCFB bracket: the CFP's 2026-27 rules applied to the ranking, unplayed title games given to the
higher-ranked team with no rating changed. Run: python tests/test_bracket.py"""
import json
import os
import sys
import tempfile

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import bot_drafts as BD  # noqa: E402
import bracket_card as BR  # noqa: E402
import game_impact as GI  # noqa: E402

# 20 teams, ranked in this order. Conferences: S (SEC), B (Big Ten), A (ACC), X (Big 12), M (Mountain West),
# P (Pac-12), plus Notre Dame.
TEAMS = [("S1", "SEC"), ("S2", "SEC"), ("B1", "Big Ten"), ("Notre Dame", "FBS Independents"), ("B2", "Big Ten"),
         ("X1", "Big 12"), ("S3", "SEC"), ("B3", "Big Ten"), ("X2", "Big 12"), ("S4", "SEC"), ("B4", "Big Ten"),
         ("S5", "SEC"), ("A1", "ACC"), ("P1", "Pac-12"), ("A2", "ACC"), ("M1", "Mountain West"), ("P2", "Pac-12"),
         ("A3", "ACC"), ("M2", "Mountain West"), ("X3", "Big 12")]
ID = {t: 100 + i for i, (t, _) in enumerate(TEAMS)}


def setup():
    d = tempfile.mkdtemp()
    site = os.path.join(d, "site"); os.makedirs(site)
    rows = [[i + 1, t, 80 - i, 10, 2, None, None] for i, (t, _) in enumerate(TEAMS)]
    json.dump({"now": rows}, open(os.path.join(site, "rank_2026.json"), "w"))
    json.dump({"current": {"season": "2026", "default": "now"}, "team_conf": {"2026": dict(TEAMS)},
               "seasons": {"2026": [{"id": "w13", "label": "Through week 12"}, {"id": "now", "label": "Through week 13"}]}},
              open(os.path.join(site, "data.json"), "w"))
    # Title games: SEC S2 v S1 (not played), Big Ten B4 v B2 (played: B4 won), ACC A2 v A1, Big 12 X3 v X2,
    # Pac-12 P2 v P1, Mountain West M1 v TBD.
    games = [(1, "S2", "S1", "SEC Championship"), (2, "B4", "B2", "Big Ten Championship"),
             (3, "A2", "A1", "ACC Championship"), (4, "X3", "X2", "Big 12 Championship"),
             (5, "P2", "P1", "Pac-12 Championship"), (6, "M1", None, "Mountain West Championship"),
             (7, None, None, "College Football Playoff National Championship")]
    e = pd.DataFrame([{"game_id": gid, "home_id": ID.get(h), "away_id": ID.get(a), "notes_headline": n}
                      for gid, h, a, n in games])
    e.to_parquet(os.path.join(d, "espn.parquet"))
    played = [{"game_id": 900 + i, "season": 2026, "home_id": ID[t], "home": t, "away_id": ID["S1"], "away": "S1",
               "home_pts": 1, "away_pts": 0} for i, (t, _) in enumerate(TEAMS)]
    played.append({"game_id": 2, "season": 2026, "home_id": ID["B4"], "home": "B4", "away_id": ID["B2"], "away": "B2",
                   "home_pts": 24, "away_pts": 21})
    pd.DataFrame(played).to_csv(os.path.join(d, "games.csv"), index=False)
    return site, os.path.join(d, "espn.parquet"), os.path.join(d, "games.csv")


def test_field_and_seeds():
    snap = BR.snapshot(*setup())
    seeds = {t["seed"]: t["team"] for t in snap["teams"]}
    tags = {t["team"]: t["tag"] for t in snap["teams"]}
    assert len(seeds) == 12 and BR.key(snap) == 20260013
    # Champions: S1 (higher rank, assumed), B4 (won, though ranked below B2), A1, X2 (assumed), P1 best other champ
    assert tags["S1"] == "Projected SEC champion" and tags["B4"] == "Big Ten champion" and tags["A1"] == "Projected ACC champion"
    assert tags["X2"] == "Projected Big 12 champion" and tags["P1"] == "Projected Pac-12 champion" and tags["Notre Dame"] == "Notre Dame, top 12"
    # Seeds follow the ranking: Notre Dame #4 gets a bye; A1 (#13) and P1 (#14) take the bottom seeds
    assert [seeds[k] for k in (1, 2, 3, 4)] == ["S1", "S2", "B1", "Notre Dame"]
    assert seeds[11] == "A1" and seeds[12] == "P1"
    assert snap["left_out"] == ["S4", "S5"]                            # bumped by A1 and P1, from outside the top 12
    assert [t["team"] for t in snap["first_out"]] == ["S4", "S5"]      # the two highest-ranked teams not in
    # The open Mountain West game cannot matter: no MW team ranks above P1
    assert snap["notes"] == ["Mountain West title game not set yet; no Mountain West team ranks above P1"]
    # Ratings are the published ones, untouched
    assert {t["team"]: t["rating"] for t in snap["teams"]}["S1"] == 80


def test_projection_reranks():
    """With lines, each unplayed title game is projected as a win for the higher-ranked team by the spread
    and the engine's projected ranking sets the field (the engine re-run is stubbed here)."""
    site, espn, games = setup()
    lines = os.path.join(os.path.dirname(espn), "lines.json")
    json.dump({"games": {"3": {"spread": 6.5}}}, open(lines, "w"))      # ACC: A2 (home) +6.5, so A1 by 7
    seen = {}

    def fake_project(site_dir, rows, results):
        seen["results"] = results
        # A1 climbs to #3 after its title win; everyone else keeps their order
        order = [r[1] for r in rows if r[1] != "A1"]
        order.insert(2, "A1")
        rating = {r[1]: r[2] for r in rows}
        return [[i + 1, t, rating[t], 10, 2] for i, t in enumerate(order)]
    real, BR.project = BR.project, fake_project
    try:
        snap = BR.snapshot(site, espn, games, lines)
    finally:
        BR.project = real
    assert ("A1", "A2", "neutral", 7) in seen["results"] and ("S1", "S2", "neutral", 1) in seen["results"]
    assert {p["conf"]: p["margin"] for p in snap["projected"]}["ACC"] == 7
    assert {t["team"]: t["seed"] for t in snap["teams"]}["A1"] == 3          # a bye, from the projection
    assert "Projected: the higher-rated team wins each title game by the betting spread." in BR.post_text(snap)
    assert BR.margin_for({"game_id": "9"}, "X", {"9": {"spread": -3.5}}) == (4, 3.5)
    assert BR.margin_for({"game_id": "9"}, "X", {}) == (1, None)


def test_line_pick():
    import fetch_lines as FL
    assert FL.pick([{"provider": "DraftKings", "spread": -3}, {"provider": "consensus", "spread": -2.5}]) == (-2.5, "consensus")
    assert FL.pick([{"provider": "A", "spread": -3}, {"provider": "B", "spread": -4}, {"provider": "C", "spread": -7}])[0] == -4
    assert FL.pick([{"provider": "A", "spread": None}]) is None


def test_text_and_card():
    snap = BR.snapshot(*setup())
    text = BR.post_text(snap)
    assert GI.weighted_length(text) <= 280 and "truecfb.com" not in text
    assert "Byes: 1 S1, 2 S2, 3 B1, 4 Notre Dame" in text and "ratings unchanged" in text
    assert "First two out: S4, S5" in text and "First two out: S4" in BR.alt_text(snap)
    assert len(BR.alt_text(snap)) <= 1000 and BR.render(snap).size == (2400, 1350)


def test_draft():
    site, espn, games = setup()
    bot = tempfile.mkdtemp()
    BD.draft_bracket(site, espn, games, "none.json", bot)
    BD.draft_bracket(site, espn, games, "none.json", bot)           # once per week
    assert open(os.path.join(bot, "new.txt")).read().split() == ["20260013"]
    d = json.load(open(os.path.join(bot, "drafts.json")))["20260013"]
    assert d["kind"] == "bracket" and BD.image(d).size == (2400, 1350) and not BD.auto_ok(d)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
