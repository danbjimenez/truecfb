"""TrueCFB reply bot: answer posts that tag @truecfb, in draft mode first. Plan: docs/REPLY-BOT.md.

  draft:  reply_bot.py draft <site_dir> <bot_dir> <outbox.json>
          Reads new mentions of @truecfb (newer than the last one handled), skips what should not get a
          reply, and has the model answer each one (reply_agent.py): it looks up TrueCFB's numbers as it
          needs them and writes the reply, and code checks every number and rule. Saves the drafts in
          <bot_dir>/replies.json, the newest handled mention in <site_dir>/replies.json (the Cloudflare
          Worker reads it so it stops asking), and the Telegram messages to send in <outbox.json>
          (not committed).
  send:   reply_bot.py send <outbox.json>
          Sends each draft to Telegram with Post reply and Skip buttons (Skip only while posting is
          off). Run it after replies.json is committed: the post job reads the draft from the repo.
  post:   reply_bot.py post <bot_dir> <mention id> [telegram message id] [reply|quote]
          Posts one approved draft as a reply to the post that tagged @truecfb, or as a quote post of a
          post Dan picked that does not tag @truecfb (X allows API replies only to posts that do). Only
          when REPLIES_LIVE is "true".

A post Dan picks: he shares its link with the Telegram bot (with a note, if he likes); the Worker starts
the draft job with REPLY_POST (the post id) and REPLY_NOTE, and the job drafts an answer to that one post.

Environment: X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET (OAuth 1.0a, @truecfb);
X_USER_ID (optional; looked up once if missing); TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID;
XAI_API_KEY or ANTHROPIC_API_KEY with REPLY_PROVIDER / REPLY_MODEL (reply_model.py); REPLIES_LIVE.

The repo is public, so replies.json keeps only post ids, what the bot looked up, the reply text and
what happened; never the text people wrote. Opt-outs are kept as hashes of the user id.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import requests
from requests_oauthlib import OAuth1

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reply_agent as A  # noqa: E402
import reply_book as R  # noqa: E402
import reply_facts as X  # noqa: E402

HANDLE = "truecfb"
API = "https://api.x.com/2"
MAX_DRAFTS_PER_RUN = 10          # a pile-up under a popular post waits for the next run
MAX_PER_USER_PER_THREAD = 1      # one reply per person per conversation
KEEP = 2000                      # entries kept in replies.json
FIRST_LOOK_HOURS = 2             # with no history yet, only mentions this recent count
OPT_OUT = re.compile(r"^\s*(stop|unsubscribe|opt[\s-]?out)\b", re.I)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


def save(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")


def who(user_id):
    """A user id as stored in the public repo: a short hash, enough to match, not to look up."""
    return hashlib.sha256(f"truecfb:{user_id}".encode()).hexdigest()[:16]


def live():
    return os.environ.get("REPLIES_LIVE", "").strip().lower() == "true"


def auth():
    return OAuth1(os.environ["X_API_KEY"], os.environ["X_API_SECRET"],
                  os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"])


def x_error(r):
    try:
        j = r.json()
        return f"{j.get('title', '')} {j.get('detail', '')}".strip() or json.dumps(j.get("errors", j))[:200]
    except ValueError:
        return r.text[:200]


def scrub(err):
    """Error text without the Telegram token (requests puts the URL in its errors)."""
    text = str(err)
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    return text.replace(token, "<token>") if token else text


# ---------- Telegram ----------

def tg(method, body):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    r = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=body, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Telegram {method} {r.status_code}: {r.text[:200]}")
    return r.json()


def tell(text, reply_to=None):
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
        print(text)
        return
    body = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text[:4000],
            "link_preview_options": {"is_disabled": True}}
    if reply_to:
        body["reply_parameters"] = {"message_id": int(reply_to), "allow_sending_without_reply": True}
    try:
        tg("sendMessage", body)
    except Exception as err:
        print(f"::warning::Telegram message failed: {scrub(err)}")


# ---------- X ----------

def my_id(a):
    uid = os.environ.get("X_USER_ID", "").strip()
    if uid:
        return uid
    r = requests.get(f"{API}/users/me", auth=a, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"X users/me {r.status_code}: {x_error(r)}")
    uid = r.json()["data"]["id"]
    print(f"@{HANDLE} user id: {uid} (set it as X_USER_ID: a GitHub variable, and in Cloudflare for the Worker)")
    return uid


FIELDS = {"tweet.fields": "author_id,conversation_id,created_at,referenced_tweets,entities,possibly_sensitive,in_reply_to_user_id,attachments",
          "expansions": "referenced_tweets.id,attachments.media_keys,referenced_tweets.id.attachments.media_keys",
          "media.fields": "type,url,preview_image_url"}


def with_images(posts, above, media):
    for t in posts + list(above.values()):   # the photos (or a video's still) in each post, as URLs
        keys = (t.get("attachments") or {}).get("media_keys", [])
        t["images"] = [u for u in (media.get(k, {}).get("url") or media.get(k, {}).get("preview_image_url") for k in keys) if u]


def one_post(a, pid):
    """A post Dan picked, with the post it replies to or quotes, in the shape mentions() returns."""
    r = requests.get(f"{API}/tweets/{pid}", params=FIELDS, auth=a, timeout=30)
    if r.status_code != 200 or not r.json().get("data"):
        raise RuntimeError(f"X post {pid}: {r.status_code} {x_error(r)}")
    j = r.json()
    above = {t["id"]: t for t in j.get("includes", {}).get("tweets", [])}
    media = {m["media_key"]: m for m in j.get("includes", {}).get("media", [])}
    posts = [j["data"]]
    with_images(posts, above, media)
    return posts, above


def mentions(a, uid, since_id):
    """New posts that mention @truecfb, oldest first, with the posts they reply to or quote. Each post gets
    "images": the URLs of its photos (a video's still image), for the model to read."""
    params = {"max_results": 100, **FIELDS}
    if since_id:
        params["since_id"] = since_id
    else:
        start = datetime.now(timezone.utc) - timedelta(hours=FIRST_LOOK_HOURS)
        params["start_time"] = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    posts, above, media, token = [], {}, {}, None
    for _ in range(5):   # at most 500 mentions a run
        if token:
            params["pagination_token"] = token
        r = requests.get(f"{API}/users/{uid}/mentions", params=params, auth=a, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"X mentions {r.status_code}: {x_error(r)}")
        j = r.json()
        posts += j.get("data", [])
        above.update({t["id"]: t for t in j.get("includes", {}).get("tweets", [])})
        media.update({m["media_key"]: m for m in j.get("includes", {}).get("media", [])})
        token = j.get("meta", {}).get("next_token")
        if not token:
            break
    with_images(posts, above, media)
    return sorted(posts, key=lambda p: int(p["id"])), above


def parent_of(post, above):
    for ref in post.get("referenced_tweets", []):
        if ref["type"] in ("replied_to", "quoted") and ref["id"] in above:
            return above[ref["id"]]
    return None


def question_text(text):
    """The post without the @handles at its start (replies begin with them)."""
    return re.sub(r"^(\s*@\w+)+\s*", "", text).strip()


# ---------- draft ----------

def draft(site_dir, bot_dir, outbox_path):
    state_path = os.path.join(bot_dir, "replies.json")
    state = load(state_path, {"newest": None, "items": {}})
    optout_path = os.path.join(bot_dir, "optout.json")
    optout = set(load(optout_path, {"users": []})["users"])
    a = auth()
    uid = my_id(a)
    pick = os.environ.get("REPLY_POST", "").strip()
    note = os.environ.get("REPLY_NOTE", "").strip()[:300]
    if pick:
        if not re.fullmatch(r"\d{1,20}", pick):
            sys.exit("REPLY_POST must be a post id")
        try:
            posts, above = one_post(a, pick)
        except RuntimeError as err:
            save(outbox_path, [{"id": None, "text": f"Could not read that post: {scrub(err)}"}])
            print(err)
            return
        print(f"picked post {pick}")
    else:
        posts, above = mentions(a, uid, state.get("newest"))
        print(f"{len(posts)} new mention(s)")
    book = R.Book(site_dir, bot_dir)
    seen_threads = {(i.get("user"), i.get("thread")) for i in state["items"].values() if i.get("status") in ("drafted", "posted")}
    outbox, skipped, drafted = [], [], 0

    for p in posts:
        pid, user = p["id"], who(p.get("author_id", ""))
        picked = None
        if pick:
            # A link Dan sends is always drafted (Dan, 1 Dec 2026): again if it was drafted or answered before,
            # and @truecfb's own posts too. The draft says when @truecfb already answered it.
            old = state["items"].get(pid, {})
            own = p.get("author_id") == uid
            tagged = own or uid in {m.get("id") for m in p.get("entities", {}).get("mentions", [])}
            before = [x for x in old.get("earlier", []) + [old.get("reply_id")] if x]
            picked = {"mode": "reply" if tagged else "quote", "note": note, "before": before}
        else:
            state["newest"] = pid if not state.get("newest") or int(pid) > int(state["newest"]) else state["newest"]
            if pid in state["items"] or p.get("author_id") == uid:
                continue
            if any(ref["type"] == "retweeted" for ref in p.get("referenced_tweets", [])):
                continue   # a repost of someone else's mention: they did not tag @truecfb themselves
        item = {"at": now(), "user": user, "thread": p.get("conversation_id")}
        if picked:
            item.update({"picked": True, "mode": picked["mode"]})
            if picked["before"]:
                item["earlier"] = picked["before"]
        state["items"][pid] = item
        text = question_text(p.get("text", ""))
        link = f"https://x.com/i/status/{pid}"
        if OPT_OUT.match(text):
            optout.add(user); item["status"] = "opted_out"
            skipped.append(f"opted out (no more replies to them): {link}")
            continue
        if user in optout:
            item["status"] = "skipped"; item["why"] = "opted out"
            if picked:
                skipped.append(f"they asked the bot to stop: {link}")
            continue
        if p.get("possibly_sensitive"):
            item["status"] = "skipped"; item["why"] = "marked sensitive"
            skipped.append(f"marked sensitive: {link}")
            continue
        if not picked and (user, item["thread"]) in seen_threads and MAX_PER_USER_PER_THREAD == 1:
            item["status"] = "skipped"; item["why"] = "already answered them in this thread"
            skipped.append(f"already answered them in this thread: {link}")
            continue
        if drafted >= MAX_DRAFTS_PER_RUN:
            item["status"] = "skipped"; item["why"] = "too many at once"
            skipped.append(f"too many at once: {link}")
            continue
        par = parent_of(p, above)
        par_text = question_text(par.get("text", "")) if par else ""
        images = p.get("images", []) + (par.get("images", []) if par else [])
        res = A.answer(book, text, par_text, images=images, picked=picked)
        # Only the lookup names go in the public file: their fields are the model's words, shaped by the post.
        item.update({"model": res["by"], "lookups": [x.split("(")[0] for x in res["lookups"]][:12]})
        kind = ("Quote post draft (the post does not tag @truecfb, and X allows replies only to posts that do)"
                if picked and picked["mode"] == "quote" else "Reply draft (a post you picked)" if picked else "Reply draft")
        top = [kind + ("" if live() else " (draft mode: posting is off)"), "",
               f"Asked: {text[:500]}", *([f"Your note: {note}"] if picked and note else []), *([f"Above: {par_text[:500]}"] if par_text else []),
               *([f"Images read: {len(images)}"] if images else []),
               *([f"@truecfb already answered this post: https://x.com/{HANDLE}/status/{picked['before'][-1]}"]
                 if picked and picked["before"] else []), link]
        looked = "Looked up: " + (", ".join(res["lookups"]) or "nothing")
        if res["status"] == "declined":
            item["status"] = "skipped"; item["why"] = "model: nothing to answer"   # its note goes to Telegram only
            skipped.append(f"{res['note'] or 'nothing to answer'}: {link}")
            continue
        if res["status"] != "drafted":
            item["status"] = "failed"; item["why"] = "; ".join(res["problems"])[:300]
            outbox.append({"id": None, "text": "\n".join(["No reply draft for this mention"] + top[1:] + [
                "", f"Why: {'; '.join(res['problems'])[:400]}",
                *(["", "The model's reply (not used):", res["rejected"]] if res["rejected"] else []),
                "", looked])})
            continue
        item.update({"status": "drafted", "reply": res["reply"], "by": res["by"]})
        snap, card_line = (card_for(book, res) if picked else (None, None))
        if snap:
            item["card"] = snap
        seen_threads.add((user, item["thread"]))
        drafted += 1
        outbox.append({"id": pid, "mode": item.get("mode", "reply"), "picked": bool(picked), "reply": res["reply"],
                       "card": snap, "text": "\n".join(top + [
            "", f"Reply (written by {res['by']}, every number checked against the engine):", res["reply"],
            "", *([f"Based on: {res['note']}"] if res["note"] else []), *([card_line] if card_line else []), looked])})

    if skipped:
        outbox.append({"id": None, "text": "Mentions not drafted:\n" + "\n".join(f"- {s}" for s in skipped)})
    # keep the newest entries only
    if len(state["items"]) > KEEP:
        state["items"] = dict(sorted(state["items"].items(), key=lambda kv: int(kv[0]))[-KEEP:])
    save(state_path, state)
    save(optout_path, {"about": "Hashes of users who asked @truecfb's reply bot to stop (reply_bot.who).",
                       "users": sorted(optout)})
    if not pick:   # the Worker's record of the newest mention handled; a picked post is not a mention
        save(os.path.join(site_dir, "replies.json"), {"newest": state.get("newest"), "updated": now()})
    save(outbox_path, outbox)
    print(f"{drafted} draft(s), {len(skipped)} not drafted")


def card_for(book, res):
    """The comparison card for a picked post (Dan, 1 Dec 2026): the teams the model named (2 to 16), or failing
    that the last two it looked up with matchup. Returns (snapshot or None, a line for the Telegram draft)."""
    import h2h_card as H
    names = res.get("card") or (res.get("pairs") or [None])[-1]
    if not names:
        return None, None
    try:
        teams = list(dict.fromkeys(X.team_name(book, t, book.current) for t in names))
        if len(teams) < 2:
            return None, None
        if len(teams) > H.MAX_TEAMS:
            return None, f"No card: {len(teams)} teams named, {H.MAX_TEAMS} at most"
        snap = H.snapshot(book, *teams)
    except Exception as err:      # a name that isn't a current FBS team, or a team with no games yet
        return None, f"No card: {str(err)[:120]}"
    n = len(teams)
    kind = "head to head" if n == 2 else "side by side" if n <= 4 else "table"
    return snap, (f"Card ({kind}): {', '.join(t['team'] for t in snap['teams'])} "
                  "(attached when the bot posts; to send it yourself, use the button under the card)")


CARD_TIP = ("To send it yourself with the card: long-press this card and tap Copy, tap Reply on X below, then "
            "long-press in X's reply box and Paste (or save the card to Photos and attach it).")


def card_png(snap):
    import io
    import h2h_card as H
    png = io.BytesIO()
    H.render(snap).save(png, format="PNG", optimize=True)
    return png


def intent_link(post_id, text):
    """X's web intent: opens the reply box under post_id with text filled in."""
    from urllib.parse import urlencode
    return "https://x.com/intent/post?" + urlencode({"in_reply_to": str(int(post_id)), "text": text})


def send(outbox_path):
    outbox = load(outbox_path, [])
    chat = os.environ["TELEGRAM_CHAT_ID"]
    for m in outbox:
        body = {"chat_id": chat, "text": m["text"][:4000], "link_preview_options": {"is_disabled": True}}
        if m["id"]:
            buttons = [{"text": "Skip", "callback_data": f"rskip:{m['id']}"}]
            if live():
                quote = m.get("mode") == "quote"
                buttons.insert(0, {"text": "Post as quote" if quote else "Post reply",
                                   "callback_data": f"{'rquote' if quote else 'rpost'}:{m['id']}"})
            rows = [buttons]
            if m.get("picked") and m.get("reply"):
                # X's own reply box with the text filled in: Dan sends it himself, logged in as @truecfb,
                # so it can go under a post that does not tag @truecfb. Not recorded as posted.
                rows.insert(0, [{"text": "Reply on X (you send it)", "url": intent_link(m["id"], m["reply"])}])
            body["reply_markup"] = {"inline_keyboard": rows}
        if m.get("card"):
            try:
                token = os.environ["TELEGRAM_BOT_TOKEN"]
                data = {"chat_id": chat, "caption": m.get("reply", "")[:1024]}
                if m.get("picked") and m.get("reply") and m.get("id"):
                    # X's reply link carries text only, so the card goes in by hand: copy it here, tap the
                    # button right under it, paste it in X's reply box (Dan, 1 Dec 2026).
                    data["caption"] = (m["reply"] + "\n\n" + CARD_TIP)[:1024]
                    data["reply_markup"] = json.dumps({"inline_keyboard": [[
                        {"text": "Reply on X (you send it)", "url": intent_link(m["id"], m["reply"])}]]})
                r = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", timeout=60, data=data,
                                  files={"photo": ("h2h.png", card_png(m["card"]).getvalue(), "image/png")})
                if r.status_code != 200:
                    raise RuntimeError(f"Telegram sendPhoto {r.status_code}: {r.text[:200]}")
            except Exception as err:
                print(f"::warning::could not send the card to Telegram: {scrub(err)}")
        try:
            tg("sendMessage", body)
        except Exception as err:
            print(f"::warning::could not send to Telegram: {scrub(err)}")
    print(f"sent {len(outbox)} message(s)")


# ---------- post ----------

def post(bot_dir, mention_id, msg_id=None, mode=None):
    mention_id = str(int(mention_id))
    if not live():
        tell("Not posted: posting is off (set the GitHub variable REPLIES_LIVE to true).", msg_id)
        sys.exit("REPLIES_LIVE is not true")
    state_path = os.path.join(bot_dir, "replies.json")
    state = load(state_path, {"newest": None, "items": {}})
    item = state["items"].get(mention_id)
    if not item or not item.get("reply"):
        tell(f"No reply draft for {mention_id}. Nothing posted.", msg_id)
        sys.exit("no draft")
    if item.get("status") == "posted":
        tell(f"Already replied: https://x.com/{HANDLE}/status/{item['reply_id']}", msg_id)
        return
    optout = set(load(os.path.join(bot_dir, "optout.json"), {"users": []})["users"])
    if item.get("user") in optout:
        tell("Not posted: they asked the bot to stop.", msg_id)
        sys.exit("opted out")

    a = auth()
    uid = my_id(a)
    quote = (mode or item.get("mode")) == "quote"
    r = requests.get(f"{API}/tweets/{mention_id}", auth=a, timeout=30,
                     params={"tweet.fields": "author_id,entities,in_reply_to_user_id"})
    data = r.json().get("data") if r.status_code == 200 else None
    if not data:
        item["status"] = "gone"; save(state_path, state)
        tell("Not posted: that post is gone.", msg_id)
        return
    if quote:
        # A quote post of a post Dan picked: it shows on @truecfb's timeline above their post.
        body = {"text": item["reply"], "quote_tweet_id": mention_id}
    else:
        # A reply: the post must tag @truecfb (X only allows API replies when it does).
        tagged = {m.get("id") for m in data.get("entities", {}).get("mentions", [])}
        if uid not in tagged and data.get("author_id") != uid:      # @truecfb may always answer its own post
            tell("Not posted: that post does not tag @truecfb, so X will not take a reply.", msg_id)
            sys.exit("not tagged")
        # Reply to the asker only: leave out everyone else the thread would mention by default.
        others = (tagged | {data.get("in_reply_to_user_id")}) - {data.get("author_id"), uid, None}
        body = {"text": item["reply"], "reply": {"in_reply_to_tweet_id": mention_id}}
        if others:
            body["reply"]["exclude_reply_user_ids"] = sorted(others)
    if item.get("card"):
        import bot_post as BP
        import h2h_card as H
        try:
            body["media"] = {"media_ids": [BP.upload_png(a, card_png(item["card"]), H.alt(item["card"]))]}
        except Exception as err:
            tell(f"Not posted: the head-to-head card did not upload ({scrub(err)}).", msg_id)
            sys.exit("card upload failed")
    r = requests.post(f"{API}/tweets", json=body, auth=a, timeout=30)
    if r.status_code not in (200, 201):
        why = x_error(r)
        item["status"] = "refused"; item["why"] = f"{r.status_code} {why}"[:200]; save(state_path, state)
        tell(f"X refused the {'quote post' if quote else 'reply'} ({r.status_code}): {why}. Check the account before posting more.", msg_id)
        sys.exit(f"X API error {r.status_code}: {why}")
    reply_id = r.json()["data"]["id"]
    item.update({"status": "posted", "reply_id": reply_id, "posted": now()})
    save(state_path, state)
    url = f"https://x.com/{HANDLE}/status/{reply_id}"
    print("quoted:" if quote else "replied:", url)
    tell(f"{'Quote posted' if quote else 'Replied'}: {url}", msg_id)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "draft":
        draft(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "send":
        send(sys.argv[2])
    elif cmd == "post":
        post(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None,
             sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else None)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
