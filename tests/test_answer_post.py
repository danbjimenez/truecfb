"""Tests for answer_post.py, the lookups and number check used when Dan pastes a post into a Claude Code session.

  python tests/test_answer_post.py        (or: python -m pytest tests)
"""
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import answer_post as AP  # noqa: E402

B = AP.book()
ORDER = sorted(B.teams(B.current), key=lambda t: B.team(t, B.current)["rank"])


def test_lookups_feed_the_check():
    facts = os.path.join(tempfile.mkdtemp(), "facts.txt")
    a, b = ORDER[0], ORDER[1]
    text = AP.look("matchup", [f"team_a={a}", f"team_b={b}"], facts)
    assert f"{a}:" in text and open(facts).read().count("## matchup") == 1
    rating = f"{B.team(a, B.current)['rating']:.1f}"
    assert AP.check(f"{a} sits at {rating}.", facts) == []
    assert any("not in your lookups" in p for p in AP.check(f"{a} sits at 99.9.", facts))
    assert any("not in your lookups" in p for p in AP.check(f"{a} sits at {rating}.", facts + ".none"))


def test_fields_and_link():
    assert AP.fields(["season=2025", "team=BYU"]) == {"season": 2025, "team": "BYU"}
    assert AP.post_id("https://x.com/someone/status/2127432732061966467?s=46") == "2127432732061966467"
    import reply_bot
    assert reply_bot.intent_link("2127432732061966467", "Same record.").endswith("in_reply_to=2127432732061966467&text=Same+record.")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
