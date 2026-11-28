"""Game results post on their own: which drafts qualify, the Telegram card has no buttons, and auto.txt
lists each with its Telegram message id. Telegram is a stand-in. Run: python tests/test_auto_post.py"""
import json
import os
import sys
import tempfile
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import bot_drafts as BD  # noqa: E402

SENT = []


class Resp:
    status_code = 200

    def __init__(self, mid):
        self.mid = mid

    def json(self):
        return {"ok": True, "result": {"message_id": self.mid}}

    def raise_for_status(self):
        pass


def fake_post(url, data=None, files=None, timeout=None):
    SENT.append(data)
    return Resp(100 + len(SENT))


class Img:
    def save(self, f, **kw):
        f.write(b"png")


def test_auto_ok():
    today = date(2026, 11, 28)
    game = {"impact": {"x": 1}, "day": "2026-11-28"}
    assert BD.auto_ok(game, today)
    assert BD.auto_ok({**game, "day": "2026-11-27"}, today)          # a late game, after midnight
    assert not BD.auto_ok({**game, "day": "2026-11-26"}, today)      # a backlog after an outage
    assert not BD.auto_ok({**game, "day": "2026-11-29"}, today)
    assert not BD.auto_ok({"kind": "cfp", "cfp": {}, "day": "2026-11-28"}, today)   # CFP cards keep the tap


def test_send_auto():
    import requests
    bot = tempfile.mkdtemp()
    today = BD.datetime.now(BD.ZoneInfo("America/New_York")).date().isoformat()
    drafts = {"11": {"post": "A beats B", "length": 9, "impact": {"x": 1}, "day": today},
              "12": {"post": "C beats D", "length": 9, "impact": {"x": 1}, "day": "2026-01-01"},
              "202613": {"kind": "cfp", "post": "CFP", "length": 3, "cfp": {}, "label": "CFP ranking, week 13"}}
    BD.save(os.path.join(bot, "drafts.json"), drafts)
    open(os.path.join(bot, "new.txt"), "w").write("11\n12\n202613")
    os.environ.update(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1")
    requests.post, BD.image, BD.SEND_GAP = fake_post, lambda d: Img(), 0
    BD.send(bot, auto=True)
    assert "reply_markup" not in SENT[0] and "posting to X" in SENT[0]["caption"]
    assert "reply_markup" in SENT[1] and "reply_markup" in SENT[2]
    assert open(os.path.join(bot, "auto.txt")).read() == "11 101\n"

    SENT.clear()
    BD.send(bot)                                   # RESULTS_AUTO_POST=off: buttons on every draft
    assert all("reply_markup" in s for s in SENT)
    assert open(os.path.join(bot, "auto.txt")).read() == ""

    del os.environ["TELEGRAM_BOT_TOKEN"]           # no Telegram: the post still goes out
    BD.send(bot, auto=True)
    assert open(os.path.join(bot, "auto.txt")).read() == "11 \n"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
