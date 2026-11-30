"""Tests for the "TrueCFB vs the CFP ranking" card and post (src/cfp_card.py). No X, no keys.

  python tests/test_cfp_card.py        (or: python -m pytest tests)

Checks the post fits X and has no link (X charges $0.20 for a post with one), the alt text fits X, every number in the post and alt text is one the engine
published in site/rankings.json, the brand words hold, and the same snapshot always draws the same card.
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import cfp_card as C  # noqa: E402
import game_impact as GI  # noqa: E402

SITE, DATA = os.path.join(ROOT, "site"), os.path.join(ROOT, "data")


def snap(poll="cfp"):
    s = C.snapshot(SITE, DATA, poll)
    if s is None:   # the current point has no ranking from that poll (before the first one, or a week between)
        print(f"skipped: no {poll.upper()} ranking at the current point")
    return s


def published(s):
    R = json.load(open(os.path.join(SITE, "rankings.json")))
    out = {str(R["season"]), "12", "25"} | set(re.findall(r"\d+", R["point"]))
    for t in R["teams"]:
        for k in ("rank", "cfp_rank", "ap_rank", "wins", "losses"):
            if t[k] is not None:
                out.add(str(t[k]))
        out.add(f"{t['rating']:.1f}")
    return out


def test_post_and_alt(poll="cfp"):
    s = snap(poll)
    if s is None:
        return
    post, alt = C.post_text(s), C.alt_text(s)
    assert GI.weighted_length(post) <= GI.MAX_POST, GI.weighted_length(post)
    # The same pattern as reply_templates.check: a bare domain is a link to X too.
    assert not re.search(r"https?://|www\.|\.(com|org|net|io)\b", post, re.I), "the post has a link"
    assert "@" not in post
    assert len(alt) <= 1000, len(alt)
    ok = published(s)
    for text in (post, alt):
        nums = re.findall(r"\d+(?:\.\d)?", text)
        bad = [n for n in nums if n not in ok]
        assert not bad, f"numbers not from the engine: {bad}"
        assert "TRUECFB" not in text and "Truecfb" not in text
        assert not re.search(r"\bscore", text, re.I)


def test_render_is_deterministic(poll="cfp"):
    s = snap(poll)
    if s is None:
        return
    a, b = C.render(s), C.render(json.loads(json.dumps(s)))   # as saved in drafts.json and read back
    assert a.size == (1920, 2400)
    assert a.tobytes() == b.tobytes()


def test_ap():
    test_post_and_alt("ap")
    test_render_is_deterministic("ap")
    s = snap("ap")
    if s is not None:
        assert s["poll"] == "ap" and C.post_text(s).startswith("TrueCFB vs this week's AP poll:")
        assert "committee" not in C.post_text(s) + C.alt_text(s) + C.headline(s)


def test_headline_fits():
    """The card's headline fits across the 4:5 card, narrowing from wide type if it must, never shrinking."""
    import look as L
    c = L.Card(size=L.TALL)
    for n in range(0, 13):
        text = ("Same top 12, different order" if n == 12 else f"{n} of the top 12 match").upper()
        f = c.fit(text, c.w - 80, 900, 44, widths=(125, 112, 100))
        assert c.width(text, f) <= c.w - 80 and f.size == 44 * L.S


if __name__ == "__main__":
    test_post_and_alt()
    test_render_is_deterministic()
    test_ap()
    test_headline_fits()
    print("ok")
