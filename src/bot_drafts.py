"""TrueCFB X bot: draft a post for every new final, send it to Telegram, and (game-final.yml) post it.

  draft:  bot_drafts.py draft <games.csv> <src_dir> <season> <bot_dir> <site_dir> [game ids, comma-separated]
          Finds finals not handled yet (the ids given, plus any of the season's games from the last two
          game days), runs game_impact for each, saves the drafts in <bot_dir>/drafts.json, and lists
          handled games in <site_dir>/live.json, which the Cloudflare Worker reads so it stops asking.
          Writes the ids of the new drafts to <bot_dir>/new.txt for the send step.
  send:   TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... bot_drafts.py send <bot_dir> [auto]
          Sends each new draft to Telegram as its result card (card.py) with the short post as the
          caption and Post and Skip buttons. Run it after the drafts are committed, because the post
          step reads drafts.json from the repo. With "auto" (game-final.yml, since 28 Nov 2026), a game
          result from today or yesterday (US Eastern) goes without buttons, marked "posting to X", and
          its id and Telegram message id are written to <bot_dir>/auto.txt; the job then starts
          post-to-x.yml for each, which replies under the card with the link. CFP drafts and older
          results keep the buttons.
  cfp:    bot_drafts.py cfp <site_dir> <data_dir> <polls_dir> <bot_dir>
          When the current point on the site carries a CFP ranking that has no draft yet, drafts the
          "TrueCFB vs the CFP ranking" post (cfp_card.py) and writes its id to <bot_dir>/new.txt. The
          id is season * 100 + the ranking's week (202613), which can never be a game id, so the same
          Telegram buttons and post-to-x.yml handle it.
  bracket: bot_drafts.py bracket <site_dir> <espn_schedule.parquet> <games.csv> <lines.json> <bot_dir>
          When the site's current point is a finished week and conference title games are on the schedule,
          drafts the "TrueCFB Projected CFP Bracket" (bracket_card.py: the CFP's selection rules on the TrueCFB ranking,
          with unplayed title games projected as wins for the higher-ranked team by the betting spread) and adds its id
          to <bot_dir>/new.txt. Id: season * 10000 + the week (20260013). It waits for Dan's tap.
  ap:     bot_drafts.py ap <site_dir> <data_dir> <polls_dir> <bot_dir>
          When the current point carries an AP poll with no draft yet, drafts "TrueCFB vs the AP poll" (the CFP
          card's design, cfp_card.py with poll="ap"; since 29 Nov 2026) and adds its id to new.txt (run it after
          cfp, which starts the file). Id: season * 100 + 50 + the poll's week (202664). Waits for Dan's tap.
  top25:  bot_drafts.py top25 <site_dir> <bot_dir>
          When the site's current point is a finished week with no draft yet, drafts the weekly "TrueCFB
          Top 25" post (top25_card.py) and adds its id to <bot_dir>/new.txt (run it after cfp, which starts
          the file). The id is season * 1000 + the week (2026013; 900 the regular-season final, 999 the
          season final). It waits for Dan's tap like the CFP card. With "again" it rebuilds a draft that was
          made but never posted (30 Nov 2026: week 13's draft, redrawn with the new wording).
  note:   bot_drafts.py note <bot_dir> <id> <image> <text_file>
          A one-off post with a fixed image from the repo (the intro post, 30 Nov 2026). Id: a date and a number,
          YYYYMMDDNN (2026113001), which can never be a game, CFP, Top 25 or bracket id. Waits for Dan's tap.

Every number in a draft comes from the engine through game_impact.py. Nothing here changes a rating.
"""
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import game_impact as GI  # noqa: E402
import card as CARD  # noqa: E402
import cfp_card as CFP  # noqa: E402
import top25_card as T25  # noqa: E402
import bracket_card as BR  # noqa: E402

KEEP_DRAFTS = 400        # drafts kept in drafts.json (about five Saturdays)
SEND_TRIES = 4           # tries per draft when Telegram is busy (waits as asked, up to a minute each)
SEND_GAP = 1.1           # seconds between drafts
AUTO_DAYS = 1            # results posted on their own: today's or yesterday's games (US Eastern)


def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")


def draft(games_csv, src_dir, season, bot_dir, site_dir, given):
    live_path = os.path.join(site_dir, "live.json")
    live = load(live_path, {"season": season, "handled": []})
    if int(live.get("season", season)) != season:
        live = {"season": season, "handled": []}
    handled = set(int(x) for x in live["handled"])

    g = E.load_games(games_csv)
    s = g[g.season == season]
    days = sorted(s.day.unique())[-2:]
    candidates = set(int(x) for x in s[s.day.isin(days)].game_id) | (given & set(int(x) for x in s.game_id))
    new = sorted(candidates - handled)
    missing = sorted(given - set(int(x) for x in s.game_id))
    if missing:
        print("final on the scoreboard but not in the games table yet:", missing)

    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    made = []
    if new:
        F = E.margin_curve(g); V = E.home_edge(g, F)
        teams = GI.season_teams(s)
        for gid in new:
            row = s[s.game_id == gid].iloc[0]
            res = GI.impact(s[s.day <= row.day], gid, F, V, teams)
            text = GI.short_post(res, GI.team_tags(res))
            # The card is drawn again from "impact" when it is posted, so the same image goes out.
            drafts[str(gid)] = {"post": text, "length": GI.weighted_length(text), "alt": GI.post_text(res),
                                "day": res["day"], "matchup_rating": res["matchup_rating"],
                                "teams": [t["team"] for t in res["teams"]], "impact": res,
                                "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            made.append(gid)
            print(f"--- draft {gid} ({drafts[str(gid)]['length']} of {GI.MAX_POST})\n{text}\n")
    # Keep the newest drafts only.
    if len(drafts) > KEEP_DRAFTS:
        drafts = dict(sorted(drafts.items(), key=lambda kv: kv[1]["created"])[-KEEP_DRAFTS:])
    save(os.path.join(bot_dir, "drafts.json"), drafts)
    live["handled"] = sorted(handled | set(new))
    live["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    save(live_path, live)
    with open(os.path.join(bot_dir, "new.txt"), "w") as f:
        f.write("\n".join(str(x) for x in made))
    print(f"new drafts: {len(made)} | handled this season: {len(live['handled'])}")


ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def image(d):
    """The draft's card, drawn again from the numbers saved in the draft (a note's image is a repo file)."""
    if d.get("kind") == "note":
        from PIL import Image
        return Image.open(os.path.join(ROOT, d["image"])).convert("RGB")
    if d.get("kind") == "cfp":
        return CFP.render(d["cfp"])
    if d.get("kind") == "ap":
        return CFP.render(d["poll"])
    if d.get("kind") == "top25":
        return T25.render(d["top25"])
    if d.get("kind") == "bracket":
        return BR.render(d["bracket"])
    return CARD.render(d["impact"])


def cfp_week(snap, polls_dir, poll="cfp"):
    """The week of the saved ranking (CFP, or AP) the snapshot shows, or None when it matches none of them.
    The snapshot's "cfp_rank" holds that poll's rank (cfp_card.snapshot)."""
    path = os.path.join(polls_dir, f"{snap['season']}.json")
    regular = load(path, {}).get("regular", {})
    shown = sorted((t["cfp_rank"], t["team"]) for t in snap["teams"] if t["cfp_rank"])
    for w in sorted(regular, key=int, reverse=True):
        if sorted((int(rk), team) for rk, team in regular[w].get(poll, [])) == shown:
            return int(w)
    return None


def draft_ap(site_dir, data_dir, polls_dir, bot_dir):
    snap = CFP.snapshot(site_dir, data_dir, poll="ap")
    if snap is None:
        print("no AP poll at the current point: no AP draft")
        return
    week = cfp_week(snap, polls_dir, "ap")
    if week is None:
        print("the AP poll on the site matches no saved week: no AP draft")
        return
    add_draft(bot_dir, str(snap["season"] * 100 + 50 + week),
              {"kind": "ap", "post": CFP.post_text(snap), "alt": CFP.alt_text(snap),
               "label": f"AP poll, week {week}", "poll": snap})


def draft_cfp(site_dir, data_dir, polls_dir, bot_dir):
    open(os.path.join(bot_dir, "new.txt"), "w").close()
    snap = CFP.snapshot(site_dir, data_dir)
    if snap is None:
        print("no CFP ranking at the current point: no CFP draft")
        return
    week = cfp_week(snap, polls_dir)
    if week is None:
        print("the CFP ranking on the site matches no saved week: no CFP draft")
        return
    key = str(snap["season"] * 100 + week)
    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    if key in drafts or key in load(os.path.join(bot_dir, "posted.json"), {}):
        print(f"CFP draft {key} already made")
        return
    text = CFP.post_text(snap)
    drafts[key] = {"kind": "cfp", "post": text, "length": GI.weighted_length(text), "alt": CFP.alt_text(snap),
                   "label": f"CFP ranking, week {week}", "cfp": snap,
                   "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    save(os.path.join(bot_dir, "drafts.json"), drafts)
    with open(os.path.join(bot_dir, "new.txt"), "w") as f:
        f.write(key)
    print(f"--- CFP draft {key} ({drafts[key]['length']} of {GI.MAX_POST})\n{text}\n")


def auto_ok(d, today=None):
    """A game result recent enough to post without a tap. A backlog after an outage, or a CFP card, is not."""
    if d.get("kind") in ("cfp", "ap", "top25", "bracket", "note") or not d.get("impact") or not d.get("day"):
        return False
    today = today or datetime.now(ZoneInfo("America/New_York")).date()
    return 0 <= (today - date.fromisoformat(d["day"])).days <= AUTO_DAYS


def add_draft(bot_dir, key, entry):
    """Save a draft (unless one with this id exists or was posted) and add its id to new.txt."""
    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    if key in drafts or key in load(os.path.join(bot_dir, "posted.json"), {}):
        print(f"draft {key} already made")
        return
    drafts[key] = dict(entry, length=GI.weighted_length(entry["post"]),
                       created=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    save(os.path.join(bot_dir, "drafts.json"), drafts)
    path = os.path.join(bot_dir, "new.txt")
    ids = [x for x in open(path).read().split() if x] if os.path.exists(path) else []
    with open(path, "w") as f:
        f.write("\n".join(ids + [key]))
    print(f"--- draft {key} ({drafts[key]['length']} of {GI.MAX_POST})\n{entry['post']}\n")


def draft_bracket(site_dir, espn_path, games_csv, lines_path, bot_dir):
    snap = BR.snapshot(site_dir, espn_path, games_csv, lines_path) if os.path.exists(espn_path) else None
    if snap is None:
        print("no bracket at the current point (not a finished week, or no title games on the schedule)")
        return
    add_draft(bot_dir, str(BR.key(snap)), {"kind": "bracket", "post": BR.post_text(snap), "alt": BR.alt_text(snap),
                                           "label": f"Projected CFP Bracket, {BR.when(snap)}", "bracket": snap})


def draft_top25(site_dir, bot_dir, again=False):
    snap = T25.snapshot(site_dir)
    if snap is None:
        print("the current point is not a finished week: no Top 25 draft")
        return
    key = str(T25.key(snap))
    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    if key in load(os.path.join(bot_dir, "posted.json"), {}) or (key in drafts and not again):
        print(f"Top 25 draft {key} already made")
        return
    text = T25.post_text(snap)
    drafts[key] = {"kind": "top25", "post": text, "length": GI.weighted_length(text), "alt": T25.alt_text(snap),
                   "post_short": T25.post_short(snap),
                   "label": f"Top 25, {T25.when(snap)}", "top25": snap,
                   "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    save(os.path.join(bot_dir, "drafts.json"), drafts)
    path = os.path.join(bot_dir, "new.txt")
    ids = [x for x in open(path).read().split() if x] if os.path.exists(path) else []
    with open(path, "w") as f:
        f.write("\n".join(ids + [key]))
    print(f"--- Top 25 draft {key} ({drafts[key]['length']} of {GI.MAX_POST})\n{text}\n")


def draft_note(bot_dir, key, image_path, text_file):
    if not (len(key) == 10 and key.isdigit()):
        sys.exit("a note's id is YYYYMMDDNN")
    if not os.path.exists(os.path.join(ROOT, image_path)):
        sys.exit(f"no image at {image_path}")
    text = open(os.path.join(ROOT, text_file)).read().strip()
    if key in load(os.path.join(bot_dir, "posted.json"), {}):
        print(f"note {key} already posted")
        return
    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    drafts[key] = {"kind": "note", "post": text, "length": GI.weighted_length(text), "alt": text, "image": image_path,
                   "label": "Note", "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    save(os.path.join(bot_dir, "drafts.json"), drafts)
    path = os.path.join(bot_dir, "new.txt")
    ids = [x for x in open(path).read().split() if x] if os.path.exists(path) else []
    with open(path, "w") as f:
        f.write("\n".join([i for i in ids if i != key] + [key]))
    print(f"--- note {key} ({drafts[key]['length']} of {GI.MAX_POST})\n{text}\n")


def send_card(gid, d, auto=False):
    """One draft to Telegram: the card as a photo, the short post as the caption, and the buttons (none when
    it is posting on its own). Returns the Telegram message id."""
    import io
    import requests
    png = io.BytesIO()
    image(d).save(png, format="PNG", optimize=True)
    tag = d.get("label", f"game {gid}") + (" \u00b7 posting to X" if auto else "")
    size = f"{d['length']}/280" if d["length"] <= 280 else \
        f"{d['length']}, a long post (Premium); {GI.weighted_length(d['post_short'])} if X refuses it" if d.get("post_short") \
        else f"{d['length']}/280"
    caption = f"{d['post']}\n\n[{size} \u00b7 {tag}]"
    data = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "caption": caption}
    if not auto:
        data["reply_markup"] = json.dumps({"inline_keyboard": [[{"text": "Post to X", "callback_data": f"post:{gid}"},
                                                                {"text": "Skip", "callback_data": f"skip:{gid}"}]]})
    # The game is already marked handled, so a draft that never arrives is lost: retry when Telegram
    # says to slow down (429, which a cluster of finals can trigger) or has a passing error (5xx).
    for attempt in range(SEND_TRIES):
        try:
            r = requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendPhoto",
                              data=data,
                              files={"photo": (f"{gid}.png", png.getvalue(), "image/png")}, timeout=60)
        except requests.ConnectionError:
            if attempt == SEND_TRIES - 1:
                raise
            time.sleep(2 ** (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            if attempt == SEND_TRIES - 1:
                break
            try:
                wait = int(r.json().get("parameters", {}).get("retry_after", 0))
            except ValueError:
                wait = 0
            time.sleep(min(max(wait, 2 ** (attempt + 1)), 60))
            continue
        break
    r.raise_for_status()
    return r.json().get("result", {}).get("message_id")


def send(bot_dir, auto=False):
    path = os.path.join(bot_dir, "new.txt")
    ids = [x for x in open(path).read().split() if x] if os.path.exists(path) else []
    drafts = load(os.path.join(bot_dir, "drafts.json"), {})
    auto_ids = [g for g in ids if auto and g in drafts and auto_ok(drafts[g])]
    to_post = {}   # game id -> Telegram message id ("" when the card did not reach Telegram): auto.txt

    def write_auto():
        with open(os.path.join(bot_dir, "auto.txt"), "w") as f:
            f.write("".join(f"{g} {to_post.get(g) or ''}\n" for g in auto_ids))

    if not ids:
        write_auto()
        print("nothing to send")
        return
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
        write_auto()   # the posts still go out; Telegram only shows them
        print("::warning::TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set: drafts saved but not sent")
        return
    failed = []
    for i, gid in enumerate(ids):
        d = drafts.get(gid)
        if not d:
            continue
        if i:
            time.sleep(SEND_GAP)  # Telegram asks bots for about one message a second per chat
        try:
            to_post[gid] = send_card(gid, d, auto=gid in auto_ids)
        except Exception as err:  # keep going; one bad send should not block the rest
            failed.append(gid)
            # requests puts the URL, which holds the bot token, in its errors; never print it.
            why = str(err).replace(os.environ["TELEGRAM_BOT_TOKEN"], "<token>")
            print(f"::warning::could not send draft {gid} to Telegram: {why}")
    write_auto()
    print(f"sent {len(ids) - len(failed)} of {len(ids)} drafts to Telegram; {len(auto_ids)} to post on their own")
    if failed:
        # A red run, so GitHub emails Dan: these drafts are saved in drafts.json but never reached him.
        sys.exit(f"drafts not delivered to Telegram: {','.join(failed)}")


def main():
    cmd = sys.argv[1]
    if cmd == "draft":
        games_csv, src_dir, season, bot_dir, site_dir = sys.argv[2:7]
        given = set(int(x) for x in (sys.argv[7] if len(sys.argv) > 7 else "").replace(" ", "").split(",") if x)
        draft(games_csv, src_dir, int(season), bot_dir, site_dir, given)
    elif cmd == "ap":
        draft_ap(*sys.argv[2:6])
    elif cmd == "cfp":
        draft_cfp(*sys.argv[2:6])
    elif cmd == "bracket":
        draft_bracket(*sys.argv[2:7])
    elif cmd == "top25":
        draft_top25(*sys.argv[2:4], again=len(sys.argv) > 4 and sys.argv[4] == "again")
    elif cmd == "note":
        draft_note(*sys.argv[2:6])
    elif cmd == "send":
        send(sys.argv[2], auto=len(sys.argv) > 3 and sys.argv[3] == "auto")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
