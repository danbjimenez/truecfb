# Answer cards: which card for which question, and how to caption it

The cards live in `src/card_library.py` (`python src/card_library.py list`). Each caption follows "Dan's voice" in `src/reply_agent.py`; the guides below say what each kind of answer should lead with. Grow this file from `EXAMPLES.md`: when a reply teaches something about a kind of question, write it here.

## head_to_head: "Who's better, A or B?" "Why is A above B?"

Card: `make head_to_head out.png A B` (2 teams).
Lookups: `matchup`, then `team` for any game the caption names.
Caption: the verdict in a few words ("Georgia, barely."), then the part of the formula that decides it, in fan terms (the extra win, the tougher schedule, bigger wins), tied to one game. If they played, that game usually leads. If the post has a point, grant it first ("Fair, Iowa has won bigger.").

## side_by_side: "Rank these three or four." "Which of A, B, C deserves the spot?"

Card: `make side_by_side out.png A B C [D]` (3-4 teams).
Lookups: `matchup` for the pair the post cares about most, `team` as needed.
Caption: the order in one line, then what separates the top team (or the team the post is about) from the rest. Don't walk through every team; the card does that.

## stack_up: "How does this conference stack up?" "Rank these five or more."

Card: `make stack_up out.png A B C D E ...` (5-16 teams).
Lookups: `conference` for a conference, `rankings` for a range, `team` for the one team the caption names.
Caption: who's on top and the one thing in the table worth pointing at (a team far higher or lower than people think, and why). Never narrate the table.

## game_by_game: a résumé claim

"All they have is one win." "Their schedule is soft." "That close win counts too much." "Their losses are bad."

Card: `make game_by_game out.png A B` (2 teams, every game, highest Game Rating first).
Lookups: `team` for both, `matchup` for the gap.
Caption: answer the claim with the one or two games that settle it: the win or loss the poster forgot, or the game they're overrating with its Game Rating. Close wins and wins over weak teams already rate lower, so say so with the number when the post complains about one. End with what the gap comes down to.

## Weekly cards that answer questions too

- The top 25, "where's my team": `python src/top25_card.py site out.png`
- TrueCFB vs the CFP or AP: `python src/cfp_card.py site data out.png cfp|ap`. Caption: the biggest difference and the result that explains it, with which rank is whose ("#24 with the committee, #41 in TrueCFB").
- Best wins of the season: `python src/best_wins_card.py site data out.png`
- The playoff bubble: `python src/bubble_cards.py site data out_dir`
