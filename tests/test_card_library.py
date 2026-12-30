"""Tests for the answer-card library: every card in card_library.CARDS draws for its team counts, the game-by-game
card holds the published numbers, and the skill's catalog names every card.

  python tests/test_card_library.py        (or: python -m pytest tests)
"""
import json
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import card_library as CL  # noqa: E402
import game_by_game_card as G  # noqa: E402
import reply_book as R  # noqa: E402

BOOK = R.Book(os.path.join(ROOT, "site"), os.path.join(ROOT, "data", "bot"))
Y = BOOK.current
ORDER = sorted(BOOK.teams(Y), key=lambda t: BOOK.team(t, Y)["rank"])


def test_every_card_draws():
    out = os.path.join(tempfile.mkdtemp(), "card.png")
    for name, card in CL.CARDS.items():
        lo, hi = card["teams"]
        pool = BOOK.conferences(Y) if card.get("takes") == "conferences" else ORDER
        for n in sorted({lo, hi}):
            snap, alt = CL.make(BOOK, name, pool[:n], out)
            json.dumps(snap)                          # saved with a draft
            assert os.path.getsize(out) > 10000 and 0 < len(alt) <= 1000, name
        try:
            CL.make(BOOK, name, pool[:hi + 1], out)
            raise AssertionError(f"{name} took {hi + 1} teams")
        except ValueError:
            pass


def test_game_by_game_is_the_published_numbers():
    a, b = ORDER[9], ORDER[11]
    s = G.snapshot(BOOK, b, a)
    assert [t["team"] for t in s["teams"]] == [a, b]
    for t in s["teams"]:
        games = BOOK.games(t["team"], Y)
        assert len(t["games"]) == len(games)
        assert sorted(g["gr"] for g in t["games"]) == sorted(g[6] for g in games)
        assert [g["gr"] for g in t["games"]] == sorted((g["gr"] for g in t["games"]), reverse=True)
        assert (t["wins"], t["losses"]) == (BOOK.team(t["team"], Y)["wins"], BOOK.team(t["team"], Y)["losses"])
    assert G.render(s).size == (1920, 2400)


def test_preview_caption_follows_the_card():
    import preview_card as P
    a, b = ORDER[4], ORDER[9]
    s = P.snapshot(BOOK, b, a, seeds={b: 5, a: 12}, host=b, label="CFP first round")
    assert [t["team"] for t in s["teams"]] == [b, a]            # the host on the left, even when rated lower
    text = P.caption(s)
    lines = text.split("\n")
    assert lines[0] == f"Matchup Breakdown: {b} & {a}" and len(lines) >= 8
    d = P.diffs(s)
    for k, lab in P.LABELS:                                     # each edge is the card's own difference
        line = next(x for x in lines if x.startswith(lab + ":"))
        assert line.endswith("even") if d[k] == 0 else line.endswith(f"+{abs(d[k]):.1f}")
    assert "ahead in TrueCFB" in P.hook(s) or "exact tie" in P.hook(s)
    assert P.render(s).size == (1920, 2400) and "CFP first round: 5 " in P.alt(s)


def test_title_week_is_marked():
    import h2h_card as H
    s = H.snapshot(BOOK, ORDER[0], ORDER[1])
    keys = [k for k in BOOK.snaps(Y) if k not in ("w1", "final")] + (["final"] if "final" in BOOK.snaps(Y) else [])
    cg = H.title_week(BOOK, Y, keys)
    if cg:
        assert s["weeks"].count("CG") == 1 and len(s["weeks"]) == len(s["teams"][0]["path"])
        assert all(g["date"].startswith("12-") for g in s["title_games"])


def test_the_skill_names_every_card():
    cards = open(os.path.join(ROOT, ".claude", "skills", "answer-post", "CARDS.md")).read()
    for name in CL.CARDS:
        assert f"## {name}" in cards, name


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
