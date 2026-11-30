# The @truecfb X bot

Live since 23 Nov 2026. After every FBS final, the result card and a short post go out on @truecfb on their own (since 28 Nov 2026, Dan's call; before that each needed his tap). Telegram shows each card as it posts, then the link under it; a failed post gets a **Try again** button. The weekly CFP card, and any result more than a day old (a backlog after an outage), still waits for **Post to X** or **Skip**. The site's numbers also update after every game.

To go back to approving every result: set the GitHub repository variable `RESULTS_AUTO_POST` to `off`.

**No AI in the loop.** The engine does the math, a fixed template writes the post, and the card is drawn from the same numbers. About $0.02 per post in X fees (post $0.015 + alt text $0.005).

## The post

```
Texas keeps its #2 spot in the TrueCFB ranking with a 16-6 win over #62-ranked Texas A&M. Texas's Team Rating stays level at 76.1.
#HookEm #GigEm
```

A headline since 28 Nov 2026 (`game_impact.headline`), the winner first: its new TrueCFB rank ("moves up to", "keeps its … spot", "slips to … despite"), the score and the loser's rank going in ("upsets" when the loser was ranked at least 5 spots higher; "road win", "overtime win" where they apply), then the winner's Team Rating change as the card shows it, then the loser's new rank if it moved. FCS teams are named as FCS. Bowl and playoff games put the game's name on the first line. Sentences drop from the end if a post would go over 280. The winner's hashtag comes first.

No links (a link raises the X fee to $0.20) and no account mentions (X's automation rules do not allow automated mentions of accounts that did not opt in), so teams get hashtags instead. The card holds the detail; the long text version (`game_impact.post_text`) is the image's alt text.

## How it runs

1. **Cloudflare Worker** (`worker/index.js`, the same `truecfb` Worker that serves the site; `wrangler.jsonc`)
   - Cron every 5 minutes. Inside the game window (noon to 4am US Eastern) it checks the CollegeFootballData live scoreboard: every run on Saturdays, every third run on other days. About 2,600 calls a month, within the 5,000 on CFBD Tier 1.
   - New finals not in `site/live.json` start `game-final.yml` on GitHub.
   - `POST /hooks/telegram` takes Dan's button taps (Post to X, Try again): checks the secret header (first 40 hex of SHA-256 of the bot token) and Dan's chat id, removes the buttons, and starts `post-to-x.yml`. Skip just marks the draft.
   - The Worker never holds the X keys and never computes a rating.
2. **`.github/workflows/game-final.yml`**: downloads data, adds same-day finals from the CFBD API (`src/fill_live_finals.py`), re-runs every season (`run_all.py`), drafts posts for new finals (`src/bot_drafts.py` → `game_impact.py`, `card.py`), commits site numbers and `data/bot/drafts.json`, sends each card to Telegram (no buttons, marked "posting to X"), then starts `post-to-x.yml` for each new result from today or yesterday (`bot_drafts.auto_ok`; ids in `data/bot/auto.txt`). Shares the `site-data` queue with the scheduled refresh.
3. **`.github/workflows/post-to-x.yml`**: redraws the same card from the saved result, uploads it (X v2 media upload with OAuth 1.0a; falls back to v1.1), sets the alt text, posts, records it in `data/bot/posted.json`, and replies in Telegram with the link. A game is never posted twice.
4. **`.github/workflows/telegram-setup.yml`**: one-time setup. Without a chat id it messages the chat id to whoever wrote to the bot (inside Telegram, not the public logs); with one, it registers the webhook.

From final whistle to post: about 5 to 10 minutes.

5. **CFP ranking post** (`.github/workflows/refresh.yml`): after each refresh, `bot_drafts.py cfp` checks whether the site's current point carries a CFP ranking with no draft yet. If so it drafts "TrueCFB vs the CFP ranking" (`src/cfp_card.py`: a 2400 × 1350 slopegraph of the TrueCFB top 25 beside the committee's 25, and a fixed-template post with no link: the address is on the card), commits it with the new numbers, and sends it to Telegram. The draft id is season × 100 + the ranking's week (202613), never a game id, so the same buttons, Worker and `post-to-x.yml` post it. The Tuesday-night refresh picks up each ranking; selection day's final ranking comes in on the Sunday afternoon run.

6. **Top 25 post** (`.github/workflows/refresh.yml`, since 29 Nov 2026): after the CFP step, `bot_drafts.py top25` checks whether the site's current point is a finished week ("Through week 13", the regular-season final or the season final) with no draft yet. If so it drafts "TrueCFB Top 25" (`src/top25_card.py`: a 2400 × 1350 card of the top 25 in two columns with record, the Team Rating as its parts (Win/Loss + opponent strength + margin + venue, season averages from the published schedule file) and the move since the week before, and a fixed-template post in Dan's format since 29 Nov 2026: "Week 13 Rankings are live!", the three biggest drops and climbs in the top 25 ("Oregon 12th ➡️ 21st"; teams tied on a move share a line, "Arizona & Iowa both +3 spots"), "Category Kings 👑" (the top-25 leaders in Win/Loss, opponent strength and margin, as the card shows them) and #CFP #CFB #CFBPlayoff; no link. It runs past 280 characters, which @truecfb's X Premium allows; the draft also keeps a 280-character version without Category Kings, and post-to-x.yml posts that one if X refuses the long one). It waits for Dan's **Post to X** tap like the CFP card. Draft id: season × 1000 + the week (2026013; 900 the regular-season final, 999 the season final), never a game or CFP id. The Sunday-morning refresh picks up each finished week.

7. **TrueCFB Projected CFP Bracket post** (`.github/workflows/refresh.yml`, since 29 Nov 2026): once conference title games are on ESPN's schedule, `bot_drafts.py bracket` drafts the "TrueCFB Projected CFP Bracket" for each finished week (`src/bracket_card.py`): the CFP's 2026-27 selection rules applied to the TrueCFB ranking (the ACC, Big 12, Big Ten and SEC champions; the highest-ranked champion of the other six conferences; Notre Dame if top 12; then at-large; seeds by rank, top 4 get byes; 5-12, 6-11, 7-10, 8-9). A title game already played counts its real result. One not yet played is projected as a win for the higher-ranked team by the betting spread (Dan's call, 29 Nov 2026): `src/fetch_lines.py` reads the lines from CollegeFootballData (the consensus line, else the median of the books; `CFBD_API_KEY`), the margin is the spread rounded up to a whole point (a 1-point win where no line is posted), and the engine is re-run with those results added (`reply_whatif.py`). The field, seeds and first two out come from that projected ranking, the card says the title games are projected and labels those champions "Projected SEC champion". Spreads are used only here, for a projection; no spread ever enters a published rating. A title game whose opponent is not set leaves that champion out (the draft records whether it could change the field). The card shows the field and the first two out, never winners. Draft id: season × 10000 + the week (20260013). It waits for Dan's tap. Rules source: the CFP Management Committee's 23 Jan 2026 announcement (format kept for 2026-27); re-check them each season.

8. **TrueCFB vs the AP poll post** (`.github/workflows/refresh.yml`, since 29 Nov 2026): the CFP comparison card's design with the AP poll on the right (`cfp_card.py`, `poll="ap"`: "AP poll" column, "(+#)/(−#) vs TrueCFB", "Not in the AP top 25"). `bot_drafts.py ap` drafts it once the site's current point carries an AP poll that matches a saved week (the Sunday-afternoon refresh, after the AP comes out). Draft id: season × 100 + 50 + the poll's week (202664). It waits for Dan's tap.

## Accounts and secrets

- X developer app `truecfb-bot` under @truecfb: pay-per-use credits, OAuth 1.0a Read and write. The account carries X's automated label.
- CollegeFootballData Patreon Tier 1 ($1/mo) on the same email as the API key (live scoreboard).
- Telegram bot `truecfb_bot`.
- **GitHub secrets:** `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET`, `CFBD_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- **Reply bot** (`docs/REPLY-BOT.md`, off until set): GitHub secret `XAI_API_KEY` (Grok; `ANTHROPIC_API_KEY` only if Claude is ever used), GitHub variables `X_USER_ID`, `REPLIES_LIVE` (posting on), `REPLY_PROVIDER` / `REPLY_MODEL` (optional); Cloudflare secrets `X_BEARER_TOKEN` (read-only) and `X_USER_ID`, and `X_CLIENT_SECRET` (the app's OAuth 2.0 client secret: X's push of mentions to `/hooks/x`; cannot post on its own).
- **Cloudflare secrets** (Production only): `CFBD_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `GITHUB_DISPATCH_TOKEN` (fine-grained token `truecfb-worker-dispatch`: this repo only, Actions read/write; **expires in about a year**, then the Worker cannot start jobs).

## Hashtags

`data/team_hashtags.json`: one tag per FBS team (138). A fan rallying cry where it is well established and points to one team (91); otherwise the plain team name. Built from general knowledge plus a couple of published lists, not checked team by team. Worth a look: South Carolina, Clemson, NC State, South Florida, Washington, Rutgers. Tags never affect a rating; PRs welcome.

## X rules this is built around

- Automated informational posts are allowed; automated mentions of accounts that did not opt in are not.
- Self-serve API replies are only accepted when the author tagged or quoted @truecfb (since 23 Feb 2026).
- AI reply bots: as of 23 Nov 2026 the Help Center automation rules still require X's prior written approval, while the developer docs dropped that on 17 Nov 2026. See `docs/REPLY-BOT.md` for the reply bot plan.

## Cleanup and one-off posts (30 Nov 2026)

- **Delete bot posts** (`delete-posts.yml`, by hand, type DELETE to confirm): deletes every post in `data/bot/posted.json` from @truecfb and marks each `deleted_at`. Entries stay, so the bot never posts the same game twice. Posts made by hand are not in the log and are not touched. Used once, for the switch to the racing look.
- **Queue posts** (`queue-posts.yml`, by hand): rebuilds this week's Live Leaderboard draft if it was never posted, and/or drafts a one-off note from `data/bot/notes/<YYYYMMDDNN>.txt` with a repo image (the intro post: `2026113001` with `assets/brand/x-header.png`). Both go to Telegram for a tap.

