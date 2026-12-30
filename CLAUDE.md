# TrueCFB: working notes for Claude

TrueCFB is Dan Jimenez's open-source college football ranking, positioned as college football's live leaderboard: every FBS team rated on results alone, with a public, deterministic formula (2026.4, 29 Nov 2026; versions are year.release, and 2026.1 was released as v1.0 on 21 Nov 2026). Live at truecfb.com, posts as @truecfb on X. This repo is the whole project: formula, site, data jobs and the X bot.

Read before changing things:
- `README.md`: the rules, exact definitions, anchor games, how to run it.
- `docs/DESIGN.md`: goals, why each setting has its value, rejected ideas, future-version ideas.
- `docs/BRAND.md`: naming, wording and visual rules (the site, the cards, the posts).
- `docs/X-BOT.md`: how the X bot runs, accounts, secrets, X's rules.

## Rules that never bend

- **The formula is fixed at 2026.4.** No change to a rule or a number without a new version, recorded in the README's version history, with every season re-run. Display, data plumbing and site work are not formula changes, but must leave every published number unchanged; check that before calling it done.
- **Write the name TrueCFB** (never all capitals) and the version as **2026.4** (year.release, no "v"; code reads it from `engine.VERSION`).
- **Rating, never score.** Game Rating (one team, one game), Team Rating, Conference Rating, Matchup Rating (the pot two teams split). "Score" means points on the scoreboard only.
- **Blind to the jersey, in the math only:** nothing but results goes into a rating (no reputation, recruiting, coaches or brand). It is not a design rule: cards and the site may show team logos and colors anywhere they help (Dan, 29 Nov 2026). Blue = higher, orange = lower; never red as a verdict. Purple and green follow F1 timing (Dan, 29 Nov 2026): purple = best of everyone (the week's best Game Rating), green = a team's own personal best, always with a tag (BEST, PB) so color is never the only signal (the standard is in `docs/BRAND.md`).
- **Every number in a post or card comes from the engine.** Result posts and cards use fixed templates. Replies (since 24 Nov 2026, Dan's call) are written by a model that looks up the engine's published numbers (any college football question since 25 Nov), and code rejects any reply with a number those lookups did not return. No model ever decides a number.
- 2020 is a throwaway year: flagged unreliable, never special-cased.

## Map

| Path | What |
|---|---|
| `src/engine.py` | The formula (the only place ratings are computed) |
| `src/build_games.py`, `src/fetch_data.py`, `src/fill_live_finals.py` | Game data: public files, plus same-day finals from the CFBD API |
| `src/run_all.py` | Re-runs every season 2014 to now and writes the site's data files |
| `src/build_pages.py`, `src/templates/team.html` | Called by `run_all.py`: team pages (`site/team/<slug>.html`), the parts of `index.html` and `team.html` between `<!--gen:...-->` markers, `rankings.json`, `llms.txt`, `sitemap.xml` |
| `src/fetch_polls.py`, `src/fetch_colors.py` | AP/CFP polls and team colors (display only) |
| `src/game_impact.py` | What one game changed; post text |
| `src/look.py`, `src/brand_assets.py` | The racing look (Saira, carbon, red frame) shared by the redrawn cards; the avatar, X header, favicon and share image |
| `src/card.py` | The 1200 × 675 Final (result) card; its old color tokens still serve the cards not yet redrawn |
| `src/cfp_card.py` | The weekly "TrueCFB vs the CFP ranking" card and post |
| `src/answer_post.py`, `.claude/skills/answer-post/` | Answering one post from a Claude Code session: Dan pastes a link, the session looks up the numbers, writes the caption in his voice, checks it like the bot does, and builds a card for the argument. Each answer is logged in the skill's EXAMPLES.md and teaches CARDS.md |
| `src/card_library.py`, `src/game_by_game_card.py`, `src/season_card.py`, `src/neighbors_card.py`, `src/conference_card.py`, `src/preview_card.py` | The answer-card library: one card per kind of question (head to head, side by side, stack up, game by game, one team's season, a team vs its CFP/AP neighbors, conference vs conference, a playoff or bowl game preview with its post), grown with each reply |
| `src/h2h_card.py` | Comparison cards for a shared post about teams: 2 head to head, 3-4 side by side, 5-16 a table (reply bot) |
| `src/top25_card.py`, `src/bracket_card.py` | The weekly Live Leaderboard (Top 25) card and post; the Projected CFP Bracket card and post (title games projected by the betting spread) |
| `src/bubble_cards.py` | Playoff-bubble cards (face-off, Record vs Strength), drawn by hand |
| `src/best_wins_card.py` | Best wins of the season (top 25 Game Ratings in a win), drawn by hand |
| `src/fetch_lines.py`, `src/build_bracket.py` | Betting lines from CFBD (display only); the site's `/bracket` page data (`site/bracket.json`, `site/bracket.png`) |
| `src/bot_drafts.py`, `src/bot_post.py` | X bot: drafts to Telegram, posting |
| `src/reply_bot.py`, `reply_agent.py`, `reply_facts.py`, `reply_book.py`, `reply_whatif.py`, `reply_model.py` | Reply bot (`docs/REPLY-BOT.md`): the model (Grok by default) answers any college football question, looking up the engine's numbers as it needs them (what-ifs re-run the engine from `site/whatif.json`); code checks every number |
| `site/` | The static site (Cloudflare serves it); `site/live.json` = finals the bot has handled |
| `worker/index.js` | Cloudflare Worker: scoreboard check, Telegram hook, X's push of mentions (`/hooks/x`; set up with `src/x_push.py`) |
| `.github/workflows/` | `refresh.yml` (3×/week + daily in Dec/Jan), `game-final.yml`, `post-to-x.yml`, `reply-draft.yml`, `post-reply.yml`, `reply-eval.yml`, `x-push.yml`, `telegram-setup.yml`, `release.yml`, `queue-posts.yml` (one-off drafts to Telegram), `delete-posts.yml` (one-time cleanup of the bot's posts) |
| `data/` | Polls, CFP finals, team colors, team hashtags, bot drafts and posted log (downloaded game files are not committed) |

## Running locally

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/fetch_data.py data/schedules data/espn
python src/build_games.py data/schedules data/espn data/games.csv data/latest_poll.json
python src/run_all.py data/games.csv src data/latest_poll.json site data/cfp_final.json data/polls
python src/game_impact.py data/games.csv src 2026 --text      # latest game day's posts
```

A full re-run takes about 15 seconds. After changing anything in `src/`, re-run and confirm the site's data files are unchanged (`git diff --stat site/`) unless a change was intended. Team pages and the generated parts of `index.html` and `team.html` are rewritten on every run: edit `src/templates/team.html` or `src/build_pages.py`, not the output.

Since 2026.3 exact ties are ordered by name (`engine.by_rating`, a stable sort), so local runs should match what the GitHub jobs publish; before that, the order of tied teams could differ on an Apple Silicon Mac.

## How we work

- **Answering posts:** scheduled and automatic posts run through the Telegram bot; one-off answers (Dan pastes an X link here) use the `answer-post` skill (since 1 Dec 2026).

- Branch, open a PR, and merge when Dan says "merge". Cloudflare deploys `main` automatically (branch previews build too).
- The jobs commit to `main` on their own (ratings, drafts, posted log). Pull before starting work.
- Dan prefers short, scannable answers and honest assessments over reassurance.

## Open work

- **Every finished game counts (Dan, 19 Dec 2026):** once a season's first bowl is played, `run_all.py` closes the regular season from the saved selection-day CFP ranking, so bowl and playoff games count with no manual step. Each year, add that season's selection date to `SELECTION` in `run_all.py` (2027 is not in yet), and add the checked final 25 to `data/cfp_final.json` when convenient (it wins over the polls).
- **Reply bot:** live since 26 Nov 2026 (`REPLIES_LIVE` on; every reply still needs Dan's Post reply tap). Dan chose not to file X's written-approval request (X's 17 Nov developer docs say none is needed). Next: push mentions to the Worker (X Activity API) instead of polling.
- **Security settings (Dan, from the 23 Nov 2026 review):** in GitHub, an `x-bot` environment limited to `main` holding the four `X_*` secrets (then add `environment: x-bot` to post-to-x.yml), a ruleset on `main` blocking force-push and deletion, GitHub-owned actions only with SHA pinning required, email privacy, Dependabot alerts on. In Cloudflare, a WAF rule allowing `/hooks/telegram` only from Telegram's IP ranges (`149.154.160.0/20`, `91.108.4.0/22`).
- **Site content from the agent** (later): beyond X posts, Dan wants the agent to write content for the site and keep the data fresh. Setup stays Claude + Cloudflare + GitHub Actions; self-hosting on a Mac mini was considered and dropped.
- **Hashtags:** review the flagged teams in `data/team_hashtags.json`.
- **"Predict" page** (later epic): enter future results and see how the rankings would change.
- **Design system:** add the site's header band, nav and footer as components.
- `GITHUB_DISPATCH_TOKEN` (Cloudflare) expires about Nov 2027.
