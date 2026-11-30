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
               "settings": {"win": [70.0, 80.0], "b": 1.0, "venue": 3.0, "fcs": 25.0},
               "F": [min(m, 40) / 40 for m in range(61)],
               "seasons": {"2026": [{"id": "w13", "label": "Through week 12"}, {"id": "now", "label": "Through week 13"}]}},
              open(os.path.join(d, "data.json"), "w"))
    # Every team: one home win, 30-20, over a team rated 60: 70 + 10 strength + 2.5 margin - 3 venue = 79.5
    game = ["09-05", "Rival", "H", 30, 20, 0, 79.5, 60.0, 0, 0, 0, None, None, "now"]
    json.dump({"start": {}, "games": {t: [game] for t in names}}, open(os.path.join(d, "sched_2026.json"), "w"))
    return d


def test_snapshot_and_text():
    snap = T25.snapshot(site())
    assert T25.key(snap) == 2026013 and len(snap["teams"]) == 25
    assert T25.headline(snap) == "Team 1 takes P1"
    t26 = next(t for t in snap["teams"] if t["team"] == "Team 26")
    assert T25.moved(t26) == 1 and snap["out"] == [{"team": "Team 25", "was": 25, "rank": 26}]
    text = T25.post_text(snap)
    assert "truecfb.com" not in text and len(T25.alt_text(snap)) <= 1000
    assert text.startswith("Week 13 Leaderboard is live!\n\nLosers:\n- Team 2 P1 \u27a1\ufe0f P2")
    assert "Winners:\n- Team 1 & Team 26 both +1 spot\n" in text
    assert "Record: Team 1, Team 2, Team 3 & 22 more" in text           # a big tie is cut short
    assert "Category Kings \U0001f451\nRecord: " in text and text.endswith("#CFP #CFB #CFBPlayoff")
    short = T25.post_short(snap)
    assert GI.weighted_length(short) <= 280 and short.endswith("#CFP #CFB #CFBPlayoff")
    assert T25.render(snap).size == (2400, 1350)
    p = snap["teams"][0]["parts"]
    assert (p["result"], p["strength"], p["margin"], p["venue"]) == (70.0, 10.0, 2.5, -3.0)
    assert set(p) == {"result", "strength", "margin", "venue"}
    # Personal bests and the week's best Game Rating (the racing look)
    assert not any(T25.personal_best(t) for t in snap["teams"])     # only the preseason order before: no PB yet
    assert T25.personal_best({"rank": 6, "best": 7}) and not T25.personal_best({"rank": 7, "best": 7})
    assert snap["best_game"]["gr"] == 79.5


def test_ties_and_openers():
    t = lambda team, was, rank: {"team": team, "was": was, "rank": rank}
    teams = [t("A", 9, 2), t("B", 8, 5), t("C", 7, 4), t("D", 1, 7), t("E", 3, 6)]
    assert T25.movers(teams, up=True) == ["- A P9 \u27a1\ufe0f P2", "- C & B both +3 spots"]
    assert T25.movers(teams, up=False) == ["- D P1 \u27a1\ufe0f P7", "- E P3 \u27a1\ufe0f P6"]
    assert [T25.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23)] == \
        ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd"]
    assert T25.opener({"week": 900}) == "Regular-season final leaderboard is live!"


def test_long_post_falls_back_to_short():
    """X refuses the long post: the post job sends the 280 version instead."""
    import bot_post as BP
    bot = tempfile.mkdtemp()
    BD.save(os.path.join(bot, "drafts.json"), {"2026013": {"kind": "top25", "post": "long " * 70, "post_short": "short",
                                                           "alt": "alt", "top25": T25.snapshot(site())}})
    sent = []

    class R:
        def __init__(self, code, body):
            self.status_code, self._b = code, body

        def json(self):
            return self._b

    def fake_post(url, json=None, **kw):
        if "tweets" in url:
            sent.append(json["text"])
            return R(403, {"title": "Forbidden", "detail": "too long"}) if json["text"].startswith("long") \
                else R(201, {"data": {"id": "77"}})
        return R(200, {"data": {"id": "m1"}})
    BP.requests.post, BP.upload_card = fake_post, lambda auth, d: "m1"
    os.environ.update(X_API_KEY="k", X_API_SECRET="s", X_ACCESS_TOKEN="t", X_ACCESS_SECRET="a")
    os.environ.pop("TELEGRAM_BOT_TOKEN", None)
    sys.argv = ["bot_post.py", bot, "2026013"]
    BP.main()
    assert sent[1] == "short" and json.load(open(os.path.join(bot, "posted.json")))["2026013"]["post_id"] == "77"


def test_not_a_finished_week():
    assert T25.point_week("Week 14 in progress (40 of 60 games final)") is None
    assert T25.point_week("Through the postseason so far") is None
    assert T25.point_week("Regular season final") == 900
    s = site()                                                 # an older point: its parts are not in the files
    D = json.load(open(os.path.join(s, "data.json")))
    D["current"]["default"] = "w13"
    json.dump(D, open(os.path.join(s, "data.json"), "w"))
    assert T25.snapshot(s) is None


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
