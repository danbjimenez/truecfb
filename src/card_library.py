"""TrueCFB's library of answer cards (Dan, 1 Dec 2026): one entry per kind of question fans ask, each with the card
that answers it. The answer-post skill (.claude/skills/answer-post/) picks from here, and a card built for a new
kind of question is added here once Dan has used it, so the library grows with every reply.

Each entry: the question it answers, how many teams it takes, and its module, which has
snapshot(book, *teams) -> published numbers, render(snap) -> PNG, alt(snap) -> alt text.

The weekly cards (Live Leaderboard top25_card.py, CFP/AP comparison cfp_card.py, bracket bracket_card.py, best
wins best_wins_card.py, bubble cards bubble_cards.py) answer some questions too; WEEKLY lists their commands.

  card_library.py list
  card_library.py make <card> <out.png> <team> [<team> ...]      (prints the alt text)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

CARDS = {
    "head_to_head": {
        "question": "Who's better, A or B? Why is A above B? A vs B.",
        "teams": (2, 2), "module": "h2h_card",
        "shows": "positions, Team Ratings, the gap, the four parts side by side, their game, best wins, "
                 "lowest Game Ratings, position by week"},
    "side_by_side": {
        "question": "Rank these three or four teams. Which of A, B, C deserves it?",
        "teams": (3, 4), "module": "h2h_card",
        "shows": "standings with gaps, a column per team for the four parts, best win, lowest Game Rating, their "
                 "games against each other, position by week"},
    "stack_up": {
        "question": "How does this group or conference stack up? Rank these five or more.",
        "teams": (5, 16), "module": "h2h_card",
        "shows": "a table, a row per team: Team Rating and the four parts, best win when there's room"},
    "game_by_game": {
        "question": "A résumé claim: all they have is one win, their schedule is soft, that close win counts "
                    "too much, their losses are bad.",
        "teams": (2, 2), "module": "game_by_game_card",
        "shows": "every game of both seasons, highest Game Rating first, with the opponent's rank now"},
}

WEEKLY = {
    "top25_card": ("The current top 25 / the leaderboard", "python src/top25_card.py site out.png"),
    "cfp_card": ("TrueCFB vs the CFP ranking or AP poll", "python src/cfp_card.py site data out.png cfp|ap"),
    "best_wins_card": ("The best wins of the season", "python src/best_wins_card.py site data out.png"),
    "bubble_cards": ("The playoff bubble", "python src/bubble_cards.py site data out_dir"),
}


def module(name):
    import importlib
    return importlib.import_module(CARDS[name]["module"])


def make(book, name, teams, out):
    """Draw card `name` for `teams` (engine spellings) into `out`. Returns (snapshot, alt text)."""
    lo, hi = CARDS[name]["teams"]
    if not lo <= len(teams) <= hi:
        raise ValueError(f"{name} takes {lo}" + (f" to {hi}" if hi != lo else "") + f" teams, got {len(teams)}")
    m = module(name)
    snap = m.snapshot(book, *teams)
    m.render(snap).save(out, optimize=True)
    return snap, m.alt(snap)


def main(argv):
    if argv[:1] == ["list"]:
        for k, v in CARDS.items():
            lo, hi = v["teams"]
            print(f"{k} ({lo}{'' if lo == hi else f'-{hi}'} teams): {v['question']}\n    shows {v['shows']}")
        print("\nWeekly cards that can answer a question too:")
        for k, (q, cmd) in WEEKLY.items():
            print(f"{k}: {q}\n    {cmd}")
    elif argv[:1] == ["make"] and len(argv) >= 4 and argv[1] in CARDS:
        import reply_book as R
        import reply_facts as X
        book = R.Book(os.path.join(ROOT, "site"), os.path.join(ROOT, "data", "bot"))
        teams = [X.team_name(book, t, book.current) for t in argv[3:]]
        _, alt = make(book, argv[1], teams, argv[2])
        print(argv[2], "\nALT:", alt)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
