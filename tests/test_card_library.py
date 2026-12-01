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
        for n in sorted({lo, hi}):
            snap, alt = CL.make(BOOK, name, ORDER[:n], out)
            json.dumps(snap)                          # saved with a draft
            assert os.path.getsize(out) > 10000 and 0 < len(alt) <= 1000, name
        try:
            CL.make(BOOK, name, ORDER[:hi + 1], out)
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


def test_the_skill_names_every_card():
    cards = open(os.path.join(ROOT, ".claude", "skills", "answer-post", "CARDS.md")).read()
    for name in CL.CARDS:
        assert f"## {name}" in cards, name


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
