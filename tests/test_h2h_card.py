"""Tests for the comparison cards (2 teams, 3-4, a table of 5-16) and how the reply bot picks the teams. No model, no X, no keys.

  python tests/test_h2h_card.py        (or: python -m pytest tests)
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import h2h_card as H  # noqa: E402
import reply_agent as A  # noqa: E402
import reply_book as R  # noqa: E402
import reply_model as M  # noqa: E402

BOOK = R.Book(os.path.join(ROOT, "site"), os.path.join(ROOT, "data", "bot"))
Y = BOOK.current
ORDER = sorted(BOOK.teams(Y), key=lambda t: BOOK.team(t, Y)["rank"])


def pairs():
    """The top two; a pair that played each other; a top team and one far down the list."""
    top = ORDER[0]
    met = next((g[1] for g in BOOK.games(top, Y) if g[1] in ORDER[:40]), None)
    return [(ORDER[0], ORDER[1]), (top, met) if met else (ORDER[2], ORDER[3]), (ORDER[4], ORDER[90])]


def test_snapshot_is_the_published_numbers():
    for a, b in pairs():
        s = H.snapshot(BOOK, b, a)
        json.dumps(s)                                   # saved with the draft
        hi, lo = s["teams"]
        assert hi["rank"] < lo["rank"], "higher-ranked team on the left"
        for t in s["teams"]:
            info = BOOK.team(t["team"], Y)
            assert (t["rank"], t["rating"], t["wins"], t["losses"]) == (info["rank"], info["rating"], info["wins"], info["losses"])
            assert abs(sum(t["parts"].values()) - t["rating"]) <= 0.25, t     # the four parts add up to the Team Rating
            assert t["path"][-1] == t["rank"] and len(t["path"]) == len(s["weeks"])
        if s["meeting"]:
            ga, gb = s["meeting"]
            assert ga["opp"] == lo["team"] and gb["opp"] == hi["team"] and (ga["pf"], ga["pa"]) == (gb["pa"], gb["pf"])


def test_groups_and_tables():
    for n in (3, 4, 5, 9, 16):
        teams = ORDER[n:2 * n] if n < 16 else ORDER[:16]
        s = H.snapshot(BOOK, *reversed(teams))
        json.dumps(s)
        assert [t["team"] for t in s["teams"]] == teams, "best first"
        assert H.render(s).size == (1920, 2400) and len(H.alt(s)) <= 1000
        if n <= 4:
            names = set(teams)
            for g in s["games"]:
                assert g["team"] in names and g["opp"] in names
        else:
            assert s["games"] == [] and s["meeting"] is None
    assert A.CARD_MAX == H.MAX_TEAMS


def test_card_draws():
    for a, b in pairs():
        s = H.snapshot(BOOK, a, b)
        assert H.render(s).size == (1920, 2400)
        assert len(H.alt(s)) <= 1000 and a in H.alt(s)


def reply(text, card=None):
    a = {"reply": text, "skip": False, "note": "the matchup"}
    if card is not None:
        a["card"] = card
    return ("reply", a)


class Fake:
    def __init__(self, *turns):
        self.turns, self.sent, self.usage, self.model = list(turns), [], [], "grok-test"

    def __call__(self, system, tools, provider=None, model=None):
        self.tools = tools
        return self

    def say(self, text, images=()):
        self.sent.append(text)

    def step(self):
        turn = self.turns.pop(0) if self.turns else []
        return [{"id": f"c{i}", "name": n, "args": a} for i, (n, a) in enumerate(turn)]

    def answer(self, results):
        pass


def ask(fake, picked):
    real = M.chat
    M.chat = fake
    try:
        return A.answer(BOOK, "Is Utah really better than BYU?", "", picked=picked)
    finally:
        M.chat = real


def test_the_model_names_the_card_teams():
    look = ("matchup", {"team_a": "Utah", "team_b": "BYU"})
    text = "On results alone Utah has the edge, and its record is what puts it there."
    fake = Fake([look], [reply(text, ["Utah", "BYU", "Texas Tech"])])
    res = ask(fake, {"mode": "quote", "note": ""})
    assert res["status"] == "drafted" and res["card"] == ["Utah", "BYU", "Texas Tech"] and res["pairs"] == [["Utah", "BYU"]]
    assert A.CARD_ASK in fake.sent[0]
    assert "card" in next(t for t in fake.tools if t["name"] == "reply")["parameters"]["properties"]
    # a mention (not a picked post) is not asked for a card
    fake = Fake([look], [reply(text)])
    res = ask(fake, None)
    assert res["card"] is None and A.CARD_ASK not in fake.sent[0]


def test_card_for_picks_the_teams():
    import reply_bot as RB
    snap, line = RB.card_for(BOOK, {"card": ["utah", "BYU"], "pairs": []})
    assert {t["team"] for t in snap["teams"]} == {"Utah", "BYU"} and "head to head" in line
    snap, line = RB.card_for(BOOK, {"card": ORDER[:3] + [ORDER[0]], "pairs": []})
    assert [t["team"] for t in snap["teams"]] == ORDER[:3] and "side by side" in line, "repeats dropped"
    snap, line = RB.card_for(BOOK, {"card": ORDER[:16], "pairs": []})
    assert len(snap["teams"]) == 16 and "table" in line
    snap, line = RB.card_for(BOOK, {"card": ORDER[:17], "pairs": []})
    assert snap is None and "16 at most" in line
    snap, _ = RB.card_for(BOOK, {"card": None, "pairs": [["Georgia", "Texas"], ["Utah", "BYU"]]})
    assert {t["team"] for t in snap["teams"]} == {"Utah", "BYU"}, "the last matchup looked up"
    assert RB.card_for(BOOK, {"card": None, "pairs": []}) == (None, None)
    snap, line = RB.card_for(BOOK, {"card": ["Utah", "Not A Team"], "pairs": []})
    assert snap is None and line.startswith("No card")
    assert RB.card_for(BOOK, {"card": ["Utah", "utah"], "pairs": []}) == (None, None)


def test_card_goes_to_telegram_with_the_reply_button():
    import tempfile
    import reply_bot as RB
    snap = H.snapshot(BOOK, "Utah", "BYU")
    out = os.path.join(tempfile.mkdtemp(), "outbox.json")
    json.dump([{"id": "555", "mode": "quote", "picked": True, "reply": "Utah's record is the difference.",
                "card": snap, "text": "draft"}], open(out, "w"))
    photos, messages = [], []
    keep = RB.requests.post, RB.tg, os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")

    class Ok:
        status_code = 200
    RB.requests.post = lambda url, data=None, files=None, **k: photos.append((url, data, files)) or Ok()
    RB.tg = lambda method, body: messages.append(body)
    os.environ.update(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1")
    try:
        RB.send(out)
    finally:
        RB.requests.post, RB.tg = keep[0], keep[1]
        for k, v in zip(("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"), keep[2:]):
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    url, data, files = photos[0]
    assert url.endswith("/sendPhoto") and files["photo"][1][:8] == b"\x89PNG\r\n\x1a\n"
    assert data["caption"].startswith("Utah's record is the difference.") and RB.CARD_TIP in data["caption"]
    button = json.loads(data["reply_markup"])["inline_keyboard"][0][0]
    assert button["text"] == "Reply on X (you send it)" and "in_reply_to=555" in button["url"]
    assert messages and messages[0]["text"] == "draft"          # the draft with its buttons still follows


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
