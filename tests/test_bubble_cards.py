"""The playoff-bubble cards draw from the published site files: the right teams, posts that fit X, alt
text that fits, and every card at 2400 x 1350. Run: python tests/test_bubble_cards.py"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import bubble_cards as B  # noqa: E402
import game_impact as GI  # noqa: E402


def test_cards():
    snap = B.snapshot(os.path.join(ROOT, "site"), os.path.join(ROOT, "data"))
    b = B.bubble(snap)
    assert all(7 <= (t["ap"] or 99) <= 14 or 7 <= (t["cfp"] or 99) <= 14 for t in b) and len(b) >= 7
    if snap["ap_week"] and (snap["cfp_week"] or 0) < snap["ap_week"]:   # a stale committee ranking is left out
        assert not snap["use_cfp"] and all(t["cfp"] is None for t in b)
    for t in b:   # the four parts add up to the published Team Rating (each rounded to 0.1)
        assert abs(sum(t["parts"]) - t["rating"]) <= 0.21, t
    posts, alts = B.posts(snap), B.alts(snap)
    assert [t["ap"] for t in snap["ap25"]] == sorted(t["ap"] for t in snap["ap25"]) and len(snap["ap25"]) >= 25
    for name, fn in (("face_off", B.face_off), ("scatter", B.scatter)):
        assert GI.weighted_length(posts[name]) <= 280 and "truecfb.com" not in posts[name]
        assert len(alts[name]) <= 1000
        assert fn(snap).size == (2400, 1350)


if __name__ == "__main__":
    test_cards()
    print("ok test_cards")
