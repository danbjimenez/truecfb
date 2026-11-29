"""The weekly Top 25 card and post: built from the published site files only, the right moves, a post that
fits, and one draft per week. Run: python tests/test_top25.py"""
import json
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import bot_drafts as BD  # noqa: E402
import game_impact as GI  # noqa: E402
import top25_card as T25  # noqa: E402


def site():
    """A tiny site: 30 teams; last week T2 was #1, this week T1 is; T26 climbs in, T25 drops out."""
    d = tempfile.mkdtemp()
    names = [f"Team {i}" for i in range(1, 31)]
    now = [[i + 1, t, 80 - i, 10, 2, None, None] for i, t in enumerate(names)]
    order = ["Team 2", "Team 1"] + names[2:24] + ["Team 25", "Team 26"] + names[26:]
    order = order[:24] + ["Team 25"] + ["Team 26"] + [t for t in names[26:]]
    before = [[i + 1, t, 79 - i, 9, 2, None, None] for i, t in enumerate(order)]
    now[24], now[25] = [25, "Team 26", 56, 10, 2, None, None], [26, "Team 25", 55, 10, 2, None, None]
    json.dump({"w13": before, "now": now}, open(os.path.join(d, "rank_2026.json"), "w"))
    json.dump({"current": {"season": "2026", "default": "now"},
               "seasons": {"2026": [{"id": "w13", "label": "Through week 12"}, {"id": "now", "label": "Through week 13"}]}},
              open(os.path.join(d, "data.json"), "w"))
    return d


def test_snapshot_and_text():
    snap = T25.snapshot(site())
    assert T25.key(snap) == 2026013 and len(snap["teams"]) == 25
    assert T25.headline(snap) == "Team 1 moves up to #1"
    t26 = next(t for t in snap["teams"] if t["team"] == "Team 26")
    assert T25.moved(t26) == 1 and snap["out"] == [{"team": "Team 25", "was": 25, "rank": 26}]
    text = T25.post_text(snap)
    assert GI.weighted_length(text) <= 280 and "truecfb.com" not in text
    assert text.startswith("TrueCFB Top 25, games through week 13. Team 1 moves up to #1.")
    assert "Out: Team 25." in text and len(T25.alt_text(snap)) <= 1000
    assert T25.render(snap).size == (2400, 1350)


def test_not_a_finished_week():
    assert T25.point_week("Week 14 in progress (40 of 60 games final)") is None
    assert T25.point_week("Through the postseason so far") is None
    assert T25.point_week("Regular season final") == 900


def test_one_draft_per_week():
    s, bot = site(), tempfile.mkdtemp()
    open(os.path.join(bot, "new.txt"), "w").write("202613")        # the CFP step ran first
    BD.draft_top25(s, bot)
    BD.draft_top25(s, bot)
    assert open(os.path.join(bot, "new.txt")).read().split() == ["202613", "2026013"]
    d = json.load(open(os.path.join(bot, "drafts.json")))["2026013"]
    assert d["kind"] == "top25" and BD.image(d).size == (2400, 1350) and not BD.auto_ok(d)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
