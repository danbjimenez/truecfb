"""TrueCFB: publish the Projected CFP Bracket for the site (site/bracket.json and site/bracket.png).

Run by the jobs after run_all.py, once the betting lines are fetched (fetch_lines.py). The page
(site/bracket.html, js/bracket.js) draws the bracket from bracket.json; bracket.png is the same card the bot
posts (bracket_card.py). Nothing here computes a published rating: the projection is the engine re-run with
the unplayed title games added, as bracket_card.py explains, and it never changes site/data.json.

When there is no bracket (not late in a season, or no title games on the schedule yet), bracket.json says so
and the page shows a short note.

Usage: build_bracket.py <site_dir> <espn_schedule.parquet> <games.csv> <lines.json>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bracket_card as BR  # noqa: E402
from card import slug  # noqa: E402


def to_hex(c):
    return "#" + "".join(f"{v:02x}" for v in c)


def main():
    site_dir, espn_path, games_csv, lines_path = sys.argv[1:5]
    out = os.path.join(site_dir, "bracket.json")
    snap = BR.snapshot(site_dir, espn_path, games_csv, lines_path) if os.path.exists(espn_path) else None
    if snap is None:
        D = json.load(open(os.path.join(site_dir, "data.json")))
        json.dump({"available": False, "season": D["current"]["season"]}, open(out, "w"))
        print("no bracket at the current point: bracket.json marks it unavailable")
        return
    lines = json.load(open(lines_path)) if os.path.exists(lines_path) else {}
    teams = snap["teams"] + snap["first_out"]
    page = dict(snap, available=True, lines_fetched=lines.get("fetched"),
                bars={t["team"]: to_hex(BR.bar_color(snap["colors"].get(t["team"]))) for t in teams},
                slugs={t["team"]: slug(t["team"]) for t in teams},
                post=BR.post_text(snap), alt=BR.alt_text(snap))
    json.dump(page, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    BR.render(snap).save(os.path.join(site_dir, "bracket.png"), optimize=True)
    print(f"bracket published: {len(snap['teams'])} teams, {len(snap['projected'])} title games projected")


if __name__ == "__main__":
    main()
