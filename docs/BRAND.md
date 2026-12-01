# TrueCFB brand rules

The look changed on 29 Nov 2026 (Dan): a racing look in the F1 broadcast style, with college football words. The kit with mockups is a Claude artifact (https://claude.ai/artifact/2m4Jyc2LkXMXuJcsu5Ba9q). In code: the card pieces are `src/look.py`, the brand images `src/brand_assets.py` (avatar, X header, favicon, share image), the site's tokens `site/css/site.css`, the font `site/fonts/saira-latin-standard-normal.woff2` and `assets/fonts/saira-variable.ttf` (SIL Open Font License, `assets/fonts/OFL-saira.txt`). The CFP and AP comparison, bracket and best-wins cards were redrawn in it on 30 Nov 2026; the bubble cards (drawn by hand) and the site's bracket page still use the older look.

## Positioning (29 Nov 2026)

- **Line:** "College football's live leaderboard." Two ideas carry it:
  - **The Live Leaderboard:** every FBS team in one order, re-rated within minutes of every final. The polls update once a week; the leaderboard updates every game.
  - **The Gap:** every team measured by how far it sits behind P1 (and the team just ahead), in Team Rating.
- **Explainer:** "Every game re-rates every game." **Story:** "Built by a former NASCAR race engineer."
- **X bio:** "College football's live leaderboard. Every FBS team re-rated after every final. One public formula. Built by a former NASCAR race engineer."
- The name stays TrueCFB (Dan, 29 Nov 2026).

## Words

- **The name is always written TrueCFB**: capital T, lowercase "rue", capital CFB. Everywhere: titles, headings, labels, navigation, body text, posts and cards. Never all capitals, even inside a heading that is otherwise uppercase by style (the stylesheet's `.nm` class keeps the name's capitals).
- **The version is written 2026.4**: year.release, no "v" (2026.1 was released as "v1.0"), in copy, code and docs.
- **Every TrueCFB number is a rating, never a score.** "Score" only means points on the scoreboard (28-20).
  - **Game Rating**: what one team earns for one game, usually 0 to 100 (no limit since 2026.4).
  - **Team Rating**: the average of a team's Game Ratings.
  - **Conference Rating**: the plain average of its members' Team Ratings.
  - **Matchup Rating**: the pot the two teams in a game split, 100 plus both teams' strengths.
  - **Strength**: how far a team is rated above or below 50 (Team Rating − 50); what it adds to an opponent's Game Rating, win or lose. Called the "bonus" before 27 Nov 2026 (Dan's call: "bonus" reads oddly when it is negative).
- **Racing look, college football words** (Dan, 29 Nov 2026). A racing word stays only if it is plain English to a fan who has never watched a race: **P1, P2** for TrueCFB positions (# stays for AP and CFP ranks), **gap**, **leader**, **lead changes**, and the tags **BEST** and **PB**. Not used: timing tower, race report, fastest lap, podium, drop zone, constructors, interval, lights out, the grid, laps led, race trace, pit wall, checkered flag. Say Leaderboard or Top 25, Final, best Game Rating of the week, first teams out, Conferences, gap to next. No "Top 3".
- **Card footer line:** "Live leaderboard: every FBS team re-rated after every final". The old tagline ("Unbiased, Deterministic, Open Source Rankings") stays only on cards not yet redrawn.
- **Site description line:** "Every FBS team rated on results alone. Every game counts. Open source formula."
- **Chart titles:** "Team Rating History", "Conference Rating History".
- **Voice:** fan terms; describes, never predicts; no hype, no emoji (one exception, Dan's format for the weekly Top 25 post, 29 Nov 2026: "➡️" in the moves and "Category Kings 👑"). A what-if is not a prediction: the reply bot may say what a win or a loss would do to a team's rating and rank (the engine re-run with that one result added), never who will win (Dan's call, 26 Nov 2026). Playoff and committee questions get an analyst's answer, never a disclaimer up front: where the team stands in TrueCFB and with the committee, the margin a win needs to move it up, and which other results would help; never what the committee will do (Dan's call, 28 Nov 2026). Replies read like an analyst talking, not a stat line. Every reply is "here is what TrueCFB's numbers say about your question": the answer in words, then the math behind it (who they beat, where, by how much), then what's next when it helps. Never what TrueCFB can't do, doesn't rate or won't predict; a question the numbers only partly cover still gets what the results show (Dan's call, 28 Nov 2026).

## Numbers

- One decimal on ratings. Signed changes, strengths and gaps, with a real minus sign (−) in images and on the site.
- "NR" for not ranked. Tabular figures.

## Look

- **Cards are carbon** (#15151e) with asphalt panels (#24242e) and white type; **the site is light** with a carbon header. No green band anywhere.
- **Signal red** (#e3120b) frames the brand: the wordmark's angled tab, P1's box, the LIVE tag, a new leader. It never colors a number.
- **Type: Saira**, one variable family in two widths: wide (125%) and heavy for headlines and the wordmark, normal width for towers, tables and text. Tabular figures. Team names in capitals on cards; TrueCFB never in capitals.
- **The mark:** "True" stacked over "CFB", CFB on the red angled tab, on carbon (the X avatar, favicon and app icon). **Track versions** (Dan, 30 Nov 2026): the X header puts the line inside a four-cornered track and the avatar's mark inside a circle track, with the current top 16 on the track as cars (their logos), spaced by their gap to P1 and running counterclockwise, the way racing graphics show intervals. They run single file (Dan, 30 Nov 2026: 25 cars clumped up): teams a few tenths apart keep a car's length or so between them, so near the back the spacing shows the order more than the exact gap. A checkered start/finish line sits at the top of each track (Dan, 30 Nov 2026), with P1 the car closest to crossing it and the field trailing back around the lap; three fading white streaks behind each car hint at speed. `src/brand_assets.py` draws them from the published ranking, so they can be redrawn any week. The wordmark on cards and the site is TrueCFB in the red tab.
- Square corners; no pills, no rounded panels, no spaced-out capital labels, no facts chained with dots on cards.
- **Team logos and colors are free to use** (Dan, 29 Nov 2026): "blind to the jersey" describes the math (nothing but results goes into a rating), not the look. Cards and the site may show logos and team colors wherever they help fans find their team. Team colors come from `data/team_colors.json`, darkened where text or a background needs contrast. A team color never means better or worse.
- **Blue means higher than the comparison, orange means lower.** Never red as a verdict.
- **Purple and green work like F1 timing** (Dan, 29 Nov 2026). Purple is the best of everyone: the week's best Game Rating, a season best. Green is a team's own personal best: a new season-high position, Team Rating or Game Rating. Purple beats green. Every purple or green mark carries its tag (BEST, PB), so color is never the only signal; green and orange can look alike to color-blind readers.
- **Better and worse, one standard** (also in the design system, "Better and worse"):
  - Color the number, never its label or the team name. `up` #1d5fa8 is higher or better, `down` #b0561a is lower or worse; equal is "=" in muted. For ranks a smaller number is higher.
  - Every change also carries a sign or an arrow (+1.2, −1.3, ▲3, ▼5); color is never the only signal.
  - **Change chip:** the signed change in a pill, text `up` on `up-tint` #e3ecf7 or `down` on `down-tint` #f6e9df, body font at 600.
  - **Compared value:** two numbers head to head (a game's two Game Ratings, a new rank) take `up`/`down` themselves, display font at 700.
  - **Before → after:** old value muted, muted arrow, new value in ink at 700; a change chip sits between the old value and the arrow (56.5 −1.3 → 55.2).
  - Display type stops at 700. Cards use the design system's share-card sizes (about 3× the site); nothing that must be read goes below 16px on a 1200 × 675 card.
- **Every card posted to X is 4:5** (Dan, 30 Nov 2026: made to look best expanded on a phone, where a tall card fills the screen's width and shows about twice the area of a 16:9 one): 1920 × 2400, a 960 × 1200 layout at 2× (`look.TALL`). Lists run as one column of rows; panels sit side by side under the headline. The bubble cards (drawn by hand) are still 16:9.
- Text runs the full width of its panel or column (no 65-character cap).

## Final card (X posts; the result card)

1920 × 2400 (4:5 since 30 Nov 2026), drawn by `src/card.py` from the game's `game_impact` result (redesigned 29 Nov 2026 in the racing look). Top to bottom: the two teams, "How each Game Rating adds up", and "What moved" in two panels side by side:
- The red tab with TrueCFB, then "FINAL, SAT NOV 28" ("FINAL (OT)" after overtime).
- **Two team rows, visitor on top:** the position after the game in a white box (P1's box red; "FCS" for an FCS team), a sliver in the team's color, the logo, the name in capitals with record and Home/Road/Neutral site, the score (the loser's dimmed), and the Game Rating, blue for the higher and orange for the lower. The season's best Game Rating so far is purple with a BEST tag; a team's own best of the season gets a green PB tag.
- **The math:** for each rated team a strip of its Game Rating's parts (Win 70 or Loss 30, Opp. strength, Margin, Venue; Limit or Postseason on results saved before 2026.3 / 2026.4) and a white box with the total.
- **What moved:** per team, Team Rating before → after with the change (blue up, orange down), position before → after with ▲/▼, and the gap to P1 after the game ("LEADER" for P1).
- Footer: the line and truecfb.com. The ripple to past opponents stays in the alt text. The Matchup Rating is no longer on the card.

## CFP comparison card (X posts), and the AP version

1920 × 2400, **4:5** (a 960 × 1200 layout at 2×), drawn by `src/cfp_card.py` each week the committee publishes a ranking, and each week's AP poll. Racing look since 30 Nov 2026. Tall because 25 rows on a 16:9 card were too small to read on a phone (Dan, 30 Nov 2026); `look.TALL` is the size, for any other long list.
- Red wordmark tab ("vs the CFP ranking, games through week 13"), the headline in wide capitals ("11 of the top 12 match", or "Same top 12, different order"), and under it two blocks side by side: in both top 12s (11/12) and in both top 25s (22/25).
- **TrueCFB is the base, on the left:** a tower of rows like the Live Leaderboard (P box, P1 red, color sliver, logo, name and record, Team Rating). The poll is on the right, titled "CFP committee" or "AP poll": # box (gray), sliver, logo, name and record, and, in a column headed "vs TrueCFB", how many spots higher (▲ blue) or lower (▼ orange) the poll has the team than TrueCFB (= when the same). The top 12 rows are a shade lighter.
- A smooth line joins each team, in the team's main color lightened to read on carbon. Every line is the same width; the top 12 in full color, the rest faded. Lines are drawn at 6× on their own strip so the edges stay smooth.
- Teams on only one list start or end at a note under that list ("Outside the top 25: Boise State P26", "Not ranked by CFP").
- Footer: "P = TrueCFB position, # = CFP rank" and what the arrows mean, truecfb.com.
- "TrueCFB" without the version on the card and in the post.
- **The AP version** (29 Nov 2026) is the same card with the AP poll on the right; the post and alt text name the AP, and the off-list note reads "Not in the AP top 25".

## Live Leaderboard card (X posts; the weekly Top 25)

1920 × 2400 (4:5 since 30 Nov 2026), drawn by `src/top25_card.py` when a week's games are all final (redesigned 29 Nov 2026 in the racing look):
- The red tab with TrueCFB and "LIVE LEADERBOARD, GAMES THROUGH WEEK 13", the headline under it ("GEORGIA STAYS P1", "… TAKES P1").
- **Under the headline, two panels side by side:** the Gap from P2 to P1 ("Texas to Georgia 0.2") and the week's best Game Rating in purple with its BEST tag ("USC, 45-10 at UCLA 97.5").
- **One tower,** P1 to P25. Each row: the position box (P1 red), a team-color sliver, the team's logo on a white disc (read like a car number on a timing tower, Dan, 30 Nov 2026), team in capitals and record, a green PB tag when the team is at its best position of the season, the math (season averages of Win/Loss, Opp. strength, Margin, Venue) in dim type, the Team Rating, the gap to P1 ("LEADER" for P1), and the move (▲ blue, ▼ orange, = dim, NEW).
- Teams that fell out are listed under the tower ("OUT: Missouri (was P24)").
- The post keeps Dan's format, with positions as P-numbers ("USC P22 ➡️ P15") and the opener "Week 13 Leaderboard is live!".

## TrueCFB Projected CFP Bracket card (X posts)

1920 × 2400 (4:5), drawn by `src/bracket_card.py` late in the season. Racing look since 30 Nov 2026 (it replaced the field-green design of 29 Nov). The site's bracket page links it as `/bracket.png`, so its share image is 4:5 too.
- Red wordmark tab ("Projected CFP Bracket, games through week 13"), the headline "If the CFP used the Leaderboard", and under it, when title games are projected, one dim line saying how ("the higher-rated team wins by the betting spread").
- **The Gap at the cut line**, a full-width panel under the headline: how far the first team out trails the last at-large team in ("Iowa to Texas Tech 1.7").
- **First round on the left, quarterfinals on the right**, each team a Leaderboard row: seed in the white box, color sliver, logo, name over record, how it got in ("Projected SEC champion", "At-large", "Notre Dame, top 12") and its TrueCFB position when it differs from the seed (P25), Team Rating at the right. In each first-round pair the visitor (lower seed) is on top and the home team (higher seed) below (Dan's call). Pairs run 12/5, 9/8, 11/6, 10/7; each quarterfinal sits level with its pair (the winner's outlined slot on top, the bye team below), joined by straight gray bracket lines. No Matchup Ratings and no winners filled in: TrueCFB describes, it does not pick.
- **First two out** (Dan, 29 Nov 2026): two rows of their own under the bracket, set apart, each with a gray "OUT" box.
- **Projected title games** (Dan, 29 Nov 2026): a title game not yet played counts as a win for the higher-ranked team by the betting spread, and the ratings, records, seeds and first two out on the card are the engine's projection with those results. Footer: the CFP's rules in one line, truecfb.com.

## Comparison cards (X replies and quote posts, 1 Dec 2026)

For a post Dan shares in Telegram that compares or argues about teams (`src/h2h_card.py`, 4:5). **Two teams**, head to head: The higher-ranked team on the left. Each team: P box (red for P1), color sliver, logo, name, record and conference, CFP and AP ranks, Team Rating. Then the gap in Team Rating; the Team Rating split into its four average parts (win/loss, opponent strength, margin, venue) with a bar from the middle toward the team each part favors, in that team's color; their game if they played, each team's best win and lowest Game Rating; and each team's position after every week (below P50 sits on the bottom line, "P50+"). Line and bar colors are the team colors lightened to read on carbon; when the two look alike (same hue family), the second team's turns white. The post's text is the caption: what the numbers say, not the card's numbers again.

**Three or four teams** (same file, "Side by side"): a standings strip (P box, logo, record, conference, CFP and AP, gap to the top team, Team Rating); a grid with a column per team (logo and color bar on top) for the four parts, best win and lowest Game Rating, the best in each row in white and the rest dimmed; their games against each other (up to four); the position chart with a line per team. Look-alike colors go white, then light gray, then gray.

**Five to 16 teams** ("How they stack up"): a table, one row per team (P box, logo, name, record, Team Rating) and a column for each of the four parts, with a thin bar under each value from the column's lowest to its highest and the best in white. Fewer teams get taller rows, bigger type and each team's best win under its name. More than 16 gets no card.

## The site, after the posted cards (facelift, 29 Nov 2026)

Dan asked for the site to use what the X cards settled:
- **Rankings page:** the Top 25 card's math as columns: Win/Loss, Opp. strength, Margin, Venue (each the season average of that part of the team's Game Ratings, muted), then "= Team Rating" in green, then the rank move since the point before (▲ blue, ▼ orange, =), then the CFP and AP columns. A note above the legend says the formula in words. On a phone the four parts fold into one line under the team name and the move column folds away. The team's own Strength column is gone from this table (it is still on team pages).
- **Team pages:** a strip under the Team Rating shows how it adds up (Win/Loss + Opp. strength + Margin + Venue, = Team Rating in a green box), and every game shows its own math under its name ("70 win +12.3 opp. strength +2.5 margin −3.0 home"), with the Game Rating in green. The Matchup Rating left the game rows (it is still in the history chart's labels).
- **CFP Bracket page** (`/bracket`, in the nav after Rankings): the Projected CFP Bracket card drawn in HTML on the same dark field-green panel, team bars in their colors with logos, first round left and quarterfinals right with straight bracket lines, the first two out set apart below, then how the title games were projected and the CFP's rules. On a phone it stays a bracket, compact (Dan, 29 Nov 2026: a flat list read wrong): 40px bars with seed, logo, name (two lines if needed) and Team Rating, the same straight lines; record and how each team got in move to "The field" table under the bracket, which every width shows. The posted card is linked as an image (`/bracket.png`, also the page's share image). Logos on the site are 96-pixel copies in `site/logos/`.

## Playoff-bubble cards (X posts, 29 Nov 2026)

Two cards for the argument over the last playoff spots, drawn by `src/bubble_cards.py` (by hand for now). "The bubble" is every team the AP or the committee ranks 7 to 14 (7 added for Wake Forest, Dan) in its latest list (Dan: that is the bubble people argue about; TrueCFB is the measuring stick). The committee's ranking is used only when it is as current as the AP poll; one from before the latest games is left out (the bubble is then the AP's 7 to 14).
- **The bubble, measured:** one row per team (in AP order), the team on a bar in its color with its logo, then AP and CFP rank, TrueCFB rank, Team Rating (green), record, Win/Loss, Opp. strength, Margin, wins over the TrueCFB top 25, best win and worst loss (opponent, score, Game Rating). In each column the best value is blue and the worst orange.
- **Record vs Strength** (Dan's title): the AP top 25 placed by the TrueCFB numbers, strength of schedule (average opponent strength, across) and record (win/loss + margin, up), each shown by its logo alone, with no name or rank (Dan, 29 Nov 2026). Diagonal lines are TrueCFB Team Ratings (a rating is the two added, plus a small venue part). The chart fills the card; no side panel (Dan, 29 Nov 2026).
- A three-rankings slope chart was tried and dropped (Dan: not interesting).

## Best wins card (X post, 29 Nov 2026)

`src/best_wins_card.py` (by hand for now; Dan's idea, after a bar chart of winners by resume value): the season's 25 highest Game Ratings in a win over an FBS team, one bar each, best first. Every bar starts at 70, the Game Rating of a plain win, and the axis says so ("a win starts at 70"); the header gives the math (70 for a win + Opp. strength + Margin + Venue). Racing look and 4:5 since 30 Nov 2026: one row per win (rank box, the winner's sliver, logo and name, the score, at or vs and the team beaten), then a bar from 70 to the Game Rating, capped in the winner's color; the season's best is purple with a BEST panel under the headline. Equal published Game Ratings share a rank. The opponent's strength is its Team Rating now, as on the team pages, so a win's Game Rating moves with the opponent's season.

