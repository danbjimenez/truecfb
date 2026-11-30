"""Delete @truecfb's bot posts from X, once (Dan, 30 Nov 2026: a clean slate for the new look).

Reads <bot_dir>/posted.json (every post the bot made: {draft id: {"post_id", "at"}}), deletes each post that is
not marked deleted yet, and marks it {"deleted_at": ...}. Entries stay in the file so the bot still knows those
drafts were posted and never posts the same game twice. Progress is saved after every post, so a stopped run
picks up where it left off. Posts Dan made by hand are not in the file and are not touched.

X allows a limited number of deletes per 15 minutes; on a 429 the script waits for the window to reset.

Needs X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET (OAuth 1.0a, the @truecfb account).
With --ids (Dan, 30 Nov 2026: a full fresh start), deletes the given post ids instead, the posts made by hand;
X only lets an account delete its own posts, so an id from any other account fails.

Usage: delete_posts.py <bot_dir> [--dry-run] [--ids ID,ID,...]
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

import requests
from requests_oauthlib import OAuth1

API = "https://api.x.com/2/tweets/"
MAX_WAIT = 16 * 60


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def todo(posted):
    return [(k, v["post_id"]) for k, v in posted.items() if v.get("post_id") and not v.get("deleted_at")]


def main():
    bot_dir = sys.argv[1]
    dry = "--dry-run" in sys.argv
    path = os.path.join(bot_dir, "posted.json")
    posted = json.load(open(path))
    extra = sys.argv[sys.argv.index("--ids") + 1] if "--ids" in sys.argv else ""
    ids = [x.strip() for x in extra.split(",") if x.strip()]
    if any(not x.isdigit() for x in ids):
        sys.exit("--ids takes post ids (digits), comma-separated")
    jobs = [(None, x) for x in ids] if ids else todo(posted)
    print(f"{len(jobs)} posts to delete" + (" (dry run)" if dry else ""))
    if dry or not jobs:
        return
    auth = OAuth1(os.environ["X_API_KEY"], os.environ["X_API_SECRET"],
                  os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"])
    done = 0
    for key, pid in jobs:
        while True:
            r = requests.delete(API + pid, auth=auth, timeout=30)
            if r.status_code == 429:
                reset = int(r.headers.get("x-rate-limit-reset", time.time() + 900))
                wait = min(max(reset - time.time(), 5) + 5, MAX_WAIT)
                print(f"rate limited; waiting {wait:.0f}s", flush=True)
                time.sleep(wait)
                continue
            break
        if r.status_code in (200, 404):     # 404: already gone (deleted by hand)
            if key is not None:
                posted[key]["deleted_at"] = now()
                json.dump(posted, open(path, "w"), indent=1)
            done += 1
            print(f"deleted {key or 'post'} ({pid})" if r.status_code == 200 else f"already gone {key or 'post'} ({pid})", flush=True)
        else:
            print(f"::error::could not delete {key} ({pid}): {r.status_code} {r.text[:300]}")
            sys.exit(1)
    print(f"done: {done} of {len(jobs)}")


if __name__ == "__main__":
    main()
