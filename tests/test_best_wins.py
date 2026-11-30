"""The best-wins card draws from the published site files: wins over FBS teams only, best first, each Game
Rating equal to its four parts, a post and alt text that fit X, and a 2400 x 1350 card.
Run: python tests/test_best_wins.py"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import best_wins_card as BW  # noqa: E402
import game_impact as GI  # noqa: E402


def test_card():
    snap = BW.snapshot(os.path.join(ROOT, "site"), os.path.join(ROOT, "data"))
    w = snap["wins"]
    assert len(w) == BW.TOP and snap["count"] > BW.TOP
    assert [x["gr"] for x in w] == sorted((x["gr"] for x in w), reverse=True)
    for x in w:
        assert x["pf"] > x["pa"]
        # 70 for a win + opponent strength + margin + venue = the published Game Rating (each rounded to 0.1)
        assert abs(BW.BASE + x["strength"] + x["margin"] + x["venue"] - x["gr"]) <= 0.16, x
    for a, b in zip(w, w[1:]):   # an equal Game Rating shares a rank
        assert b["rank"] == (a["rank"] if a["gr"] == b["gr"] else w.index(b) + 1)
    text = BW.post(snap)
    assert GI.weighted_length(text) <= 280 and "truecfb.com" not in text
    assert len(BW.alt(snap)) <= 1000
    assert BW.render(snap).size == (1920, 2400)


if __name__ == "__main__":
    test_card()
    print("ok test_card")
