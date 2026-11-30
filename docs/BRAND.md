# TrueCFB brand rules

The full design system (colors, type, components, wordmark files) lives in a Claude artifact; the site's tokens and component styles are in `site/css/site.css`, and the fonts are in `site/fonts/` (TTF copies for the result card in `assets/fonts/`).

## Words

- **The name is always written TrueCFB**: capital T, lowercase "rue", capital CFB. Everywhere: titles, headings, labels, navigation, body text, posts and cards. Never all capitals, even inside a heading that is otherwise uppercase by style (the stylesheet's `.nm` class keeps the name's capitals).
- **The version is written 2026.4**: year.release, no "v" (2026.1 was released as "v1.0"), in copy, code and docs.
- **Every TrueCFB number is a rating, never a score.** "Score" only means points on the scoreboard (28-20).
  - **Game Rating**: what one team earns for one game, usually 0 to 100 (no limit since 2026.4).
  - **Team Rating**: the average of a team's Game Ratings.
  - **Conference Rating**: the plain average of its members' Team Ratings.
  - **Matchup Rating**: the pot the two teams in a game split, 100 plus both teams' strengths.
  - **Strength**: how far a team is rated above or below 50 (Team Rating − 50); what it adds to an opponent's Game Rating, win or lose. Called the "bonus" before 27 Nov 2026 (Dan's call: "bonus" reads oddly when it is negative).
- **Tagline:** "Unbiased, Deterministic, Open Source Rankings". "Deterministic" is kept on purpose, for the analytics audience.
- **Site description line:** "Every FBS team rated on results alone. Every game counts. Open source formula."
- **Chart titles:** "Team Rating History", "Conference Rating History".
- **Voice:** fan terms; describes, never predicts; no hype, no emoji (one exception, Dan's format for the weekly Top 25 post, 29 Nov 2026: "➡️" in the moves and "Category Kings 👑"). A what-if is not a prediction: the reply bot may say what a win or a loss would do to a team's rating and rank (the engine re-run with that one result added), never who will win (Dan's call, 26 Nov 2026). Playoff and committee questions get an analyst's answer, never a disclaimer up front: where the team stands in TrueCFB and with the committee, the margin a win needs to move it up, and which other results would help; never what the committee will do (Dan's call, 28 Nov 2026). Replies read like an analyst talking, not a stat line. Every reply is "here is what TrueCFB's numbers say about your question": the answer in words, then the math behind it (who they beat, where, by how much), then what's next when it helps. Never what TrueCFB can't do, doesn't rate or won't predict; a question the numbers only partly cover still gets what the results show (Dan's call, 28 Nov 2026).

## Numbers

- One decimal on ratings. Signed changes, strengths and gaps, with a real minus sign (−) in images and on the site.
- "NR" for not ranked. Tabular figures.

## Look

- Barlow Condensed (display) and IBM Plex Sans (body). Field green (#1f6b45) header band; light theme by default.
- **Blind to the jersey, visually:** ratings never see the jersey, and the brand shows almost none of it. No helmets or mascots; team names are plain text and bars are the same green.
  - Logos appear in one place: beside each team's name on the result card (Dan, 27 Nov 2026), so fans can find their game in the feed.
  - The TrueCFB bracket card is the other place logos appear, with each team's bar in its main color (Dan, 29 Nov 2026).
  - Two exceptions, both charts where a line follows a team: the Rankings page's "Top 25 through the season" chart, and the lines on the CFP comparison card. Each team's line is in its main color (from `data/team_colors.json`), darkened to at least 3:1 against the background. Names stay in the text color. Colors are never an input to a rating.
- **Blue means higher than the comparison, orange means lower.** Never red or green as a verdict.
- **Better and worse, one standard** (also in the design system, "Better and worse"):
  - Color the number, never its label or the team name. `up` #1d5fa8 is higher or better, `down` #b0561a is lower or worse; equal is "=" in muted. For ranks a smaller number is higher.
  - Every change also carries a sign or an arrow (+1.2, −1.3, ▲3, ▼5); color is never the only signal.
  - **Change chip:** the signed change in a pill, text `up` on `up-tint` #e3ecf7 or `down` on `down-tint` #f6e9df, body font at 600.
  - **Compared value:** two numbers head to head (a game's two Game Ratings, a new rank) take `up`/`down` themselves, display font at 700.
  - **Before → after:** old value muted, muted arrow, new value in ink at 700; a change chip sits between the old value and the arrow (56.5 −1.3 → 55.2).
  - Display type stops at 700. Cards use the design system's share-card sizes (about 3× the site); nothing that must be read goes below 16px on a 1200 × 675 card.
- Text runs the full width of its panel or column (no 65-character cap).

## Result card (X posts)

1200 × 675, drawn by `src/card.py` from the game's `game_impact` result (designed 27 Nov 2026):
- **Scoreboard band** (field green): visitor on the left, home on the right, each with logo, name, record and score; the loser's score faded; FINAL (OT) and the date between.
- **Matchup Rating:** the two Team Ratings as a sum with small logos, "55.2 + 65.6 = 120.8", one decimal so it adds up, and its percentile among the season's FBS games. Postseason points are added as their own term.
- **Game Rating:** the two Game Ratings as compared values (higher blue, lower orange) with their percentile among the season's Game Ratings, a split bar, and under each team its sum in rule order: win or loss + opponent + margin + venue (+ postseason or the 0 to 100 limit on results saved before 2026.3 / 2026.4), each number over a small label.
- **Team Rating:** before, change chip, → after.
- **TrueCFB rank:** before → after, the new rank in blue or orange, with a ▲/▼ chip.
- Section labels sit in the center column, between the two teams; the visitor's numbers are flush left, the home team's flush right; 1px rules between sections; wordmark and truecfb.com in the footer.
- The ripple to past opponents is in the alt text, not on the card. An FCS team's column says it is not rated.

## CFP comparison card (X posts), and the AP version

2400 × 1350 (the 1200 × 675 layout at 2×), drawn by `src/cfp_card.py` each week the committee publishes a ranking.
- **TrueCFB is the base, on the left:** rank, team, Team Rating, record. The committee is on the right, titled "CFP committee": rank, team, and, right-aligned in its own column headed "vs TrueCFB" (mirroring Team Rating), how many spots higher (+, blue) or lower (−, orange) the committee has the team than TrueCFB, in brackets.
- A smooth line joins each team, in the team's main color. Every line is the same width (no bold); the top 12 are in full color on a shaded panel, the rest faded.
- Teams on only one list start or end at a note under that list ("Outside top 25", "Not ranked by CFP").
- No key: the brackets and lines explain themselves. Footer as on the result card: wordmark, tagline, truecfb.com.
- "TrueCFB" without the version on the card and in the post.
- **The AP version** (29 Nov 2026) is the same card with the AP poll on the right: column title "AP poll", the headline and post name the AP ("11 of the TrueCFB top 12 are in the AP's top 12", "TrueCFB vs this week's AP poll"), and the off-list note reads "Not in the AP top 25".

## Top 25 card (X posts)

2400 × 1350, drawn by `src/top25_card.py` when a week's games are all final (designed 29 Nov 2026).
- **Header band:** "TrueCFB Top 25 · 2026, games through week 13" and the #1 as the headline ("Georgia stays #1", "… moves up to #1").
- **Two columns,** 1 to 13 and 14 to 25: rank in green, team in ink, record muted, then the math (Dan, 29 Nov 2026): the team's season averages of Win/Loss (70 a win, 30 a loss), opponent strength, margin and venue, "=", and the Team Rating in green; then a change chip for the move since the week before (▲ blue, ▼ orange, = muted, NEW for a team not ranked before). The arrows are drawn shapes; the card fonts have no ▲ ▼.
- The band's right side says it in words: "Team Rating = the season average of every Game Rating (parts rounded): win 70 or loss 30 + opponent's strength + margin + venue".
- Plain text only: no logos, no team colors. Teams that fell out are listed under the right column ("Out: Missouri (was 24)").
- Footer as on the CFP card: wordmark, tagline, truecfb.com.

## TrueCFB Projected CFP Bracket card (X posts)

2400 × 1350, drawn by `src/bracket_card.py` late in the season (redesigned 29 Nov 2026 after a bracket graphic Dan liked).
- **A dark card:** field green darkened to near black, white text, soft green for secondary text and bracket lines. Title "TrueCFB Projected CFP Bracket" (Dan, 29 Nov 2026; the name keeps its capitals), and under it "If the CFP used the TrueCFB ranking · 2026, games through week 13".
- **Team bars in each team's main color with its logo** on a white disc (Dan's call, 29 Nov 2026: the bracket is the third place logos and team colors appear). Colors are darkened until white text reads (3:1). On each bar: the name in capitals, record and how the team got in ("SEC champion", "At-large", "Notre Dame, top 12"; its TrueCFB rank only when that differs from its seed), and the Team Rating at the right.
- **First round on the left, quarterfinals on the right.** In each first-round pair the visitor (lower seed) is on top and the home team (higher seed) below, as on a scoreboard and the result card (Dan's call). Pairs run 12/5, 9/8, 11/6, 10/7. Each quarterfinal sits level with its first-round pair (the winner's empty slot on top, the bye team below), and the bracket line runs straight across at the pair's middle into the gap between the two, with no jog (Dan, 29 Nov 2026). Big white seed numbers sit left of each bar. No Matchup Ratings (Dan, 29 Nov 2026) and no winners filled in: TrueCFB describes, it does not pick.
- **First two out** (Dan, 29 Nov 2026): the two highest-ranked teams not in the field, on bars of their own under the bracket, set well apart from it so they do not read as part of the field (Dan), labeled "FIRST TWO OUT", with record, TrueCFB rank and Team Rating. The post names them too.
- **Projected title games** (Dan, 29 Nov 2026): a title game not yet played counts as a win for the higher-ranked team by the betting spread, and the ratings, records, seeds and first two out on the card are the engine's projection with those results. The subtitle says so ("title games projected: the higher-rated team wins by the betting spread"), and those champions read "Projected SEC champion". No small-type footnotes on the card. The footer carries the wordmark, the CFP's rules in one line, and truecfb.com.

## The site, after the posted cards (facelift, 29 Nov 2026)

Dan asked for the site to use what the X cards settled:
- **Rankings page:** the Top 25 card's math as columns: Win/Loss, Opp. strength, Margin, Venue (each the season average of that part of the team's Game Ratings, muted), then "= Team Rating" in green, then the rank move since the point before (▲ blue, ▼ orange, =), then the CFP and AP columns. A note above the legend says the formula in words. On a phone the four parts fold into one line under the team name and the move column folds away. The team's own Strength column is gone from this table (it is still on team pages).
- **Team pages:** a strip under the Team Rating shows how it adds up (Win/Loss + Opp. strength + Margin + Venue, = Team Rating in a green box), and every game shows its own math under its name ("70 win +12.3 opp. strength +2.5 margin −3.0 home"), with the Game Rating in green. The Matchup Rating left the game rows (it is still in the history chart's labels).
- **CFP Bracket page** (`/bracket`, in the nav after Rankings): the Projected CFP Bracket card drawn in HTML on the same dark field-green panel, team bars in their colors with logos (the bracket's exception to the jersey rule), first round left and quarterfinals right with straight bracket lines, the first two out set apart below, then how the title games were projected and the CFP's rules. On a phone it stays a bracket, compact (Dan, 29 Nov 2026: a flat list read wrong): 40px bars with seed, logo, name (two lines if needed) and Team Rating, the same straight lines; record and how each team got in move to "The field" table under the bracket, which every width shows. The posted card is linked as an image (`/bracket.png`, also the page's share image). Logos on the site are 96-pixel copies in `site/logos/`.

## Playoff-bubble cards (X posts, 29 Nov 2026)

Two cards for the argument over the last playoff spots, drawn by `src/bubble_cards.py` (by hand for now). "The bubble" is every team the AP or the committee ranks 7 to 14 (7 added for Wake Forest, Dan) in its latest list (Dan: that is the bubble people argue about; TrueCFB is the measuring stick). The committee's ranking is used only when it is as current as the AP poll; one from before the latest games is left out (the bubble is then the AP's 7 to 14).
- **The bubble, measured:** one row per team (in AP order), the team on a bar in its color with its logo, then AP and CFP rank, TrueCFB rank, Team Rating (green), record, Win/Loss, Opp. strength, Margin, wins over the TrueCFB top 25, best win and worst loss (opponent, score, Game Rating). In each column the best value is blue and the worst orange.
- **Record vs Strength** (Dan's title): the AP top 25 placed by the TrueCFB numbers, strength of schedule (average opponent strength, across) and record (win/loss + margin, up), each shown by its logo alone, with no name or rank (Dan, 29 Nov 2026). Diagonal lines are TrueCFB Team Ratings (a rating is the two added, plus a small venue part). The chart fills the card; no side panel (Dan, 29 Nov 2026).
- A three-rankings slope chart was tried and dropped (Dan: not interesting).
- These extend the jersey exception (Dan, 29 Nov 2026): team colors and logos mark the teams on these cards as on the bracket card; nothing but results goes into a rating.

## Best wins card (X post, 29 Nov 2026)

`src/best_wins_card.py` (by hand for now; Dan's idea, after a bar chart of winners by resume value): the season's 25 highest Game Ratings in a win over an FBS team, one bar each, best first. Every bar starts at 70, the Game Rating of a plain win, and the axis says so ("a win starts at 70"); the header gives the math (70 for a win + Opp. strength + Margin + Venue). The bar is in the winner's color with its logo on top and the Game Rating above; under the line, the score, at or vs, and the logo of the team beaten. Equal published Game Ratings share a rank. The opponent's strength is its Team Rating now, as on the team pages, so a win's Game Rating moves with the opponent's season. Team colors and logos follow the bubble cards' exception.

