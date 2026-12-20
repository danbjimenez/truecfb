"""A game preview, one game per card and post (Dan, 6 Dec 2026): the head-to-head card (h2h_card.render_two) with
the seeds in the headline and "<label>, at <host>" in the brand tab, for a playoff or bowl game. Shows each team's
position, Team Rating and the four parts it adds up from (win/loss, opponent strength, margin, venue), best win,
lowest Game Rating and position by week, with conference championship weekend marked CG.

  snapshot(book, a, b, seeds=None, host=None, label=None) -> published numbers; the first team is the host (the
                                                             higher seed) and sits on the left
  render(snap)  -> the PNG
  alt(snap)     -> alt text
  caption(snap) -> the post, in Dan's template (his BYU-Indiana post, 6 Dec 2026):

      Matchup Breakdown: BYU & Indiana

      These two teams couldn't be any closer, with an exact tie in TrueCFB!

      Win/Loss: Indiana +0.5
      Opponent Strength: BYU +1.3
      Margin of Victory: Indiana +1.2
      Venue Adj: BYU +0.4

      #GoCougs #Hoosiers

    The hook line is the only line that changes shape: an exact tie, or who is ahead by how much and the part that
    makes up most of it. Each edge is the card's own difference (the parts as published, rounded to 0.1).

Usage: preview_card.py <out.png> "<seed> <team>" "<seed> <team>" [label]      (the first team hosts)
  e.g. preview_card.py out.png "5 Texas" "12 Boise State" "CFP first round"
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2h_card as H  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LABELS = (("result", "Win/Loss"), ("strength", "Opponent Strength"), ("margin", "Margin of Victory"),
          ("venue", "Venue Adj"))
WORD = {"result": "record", "strength": "schedule", "margin": "margin", "venue": "venue"}
DEFAULT_LABEL = "Matchup preview"


def snapshot(book, a, b, seeds=None, host=None, label=None):
    """The head-to-head snapshot with the host (default: the first team) on the left, plus seeds, host and label."""
    snap = H.snapshot(book, a, b)
    host = host or a
    snap["teams"].sort(key=lambda t: t["team"] != host)
    snap["seed"] = dict(seeds or {})
    snap["host"] = host
    snap["label"] = label or DEFAULT_LABEL
    return snap


def render(snap):
    return H.render_two(snap)


def diffs(snap):
    """Each part, host minus visitor, as the card draws it (the difference of the published, rounded parts)."""
    A, B = snap["teams"]
    return {k: round(A["parts"][k] - B["parts"][k], 1) for k, _ in LABELS}


def hook(snap):
    A, B = snap["teams"]
    g = H.gap(snap)
    if g == 0:
        return "These two teams couldn't be any closer, with an exact tie in TrueCFB!"
    lead, sign = (A, 1) if g > 0 else (B, -1)
    d = diffs(snap)
    k = max(d, key=lambda k: sign * d[k])
    if sign * d[k] >= abs(g) / 2:
        return f"{lead['team']} is {H.num(abs(g))} ahead in TrueCFB, and most of it is {WORD[k]}."
    return f"{lead['team']} is {H.num(abs(g))} ahead in TrueCFB, led by {WORD[k]}."


def hashtags(snap, path=None):
    path = path or os.path.join(ROOT, "data", "team_hashtags.json")
    tags = json.load(open(path)).get("teams", {}) if os.path.exists(path) else {}
    return [tags[t["team"]]["tag"] for t in snap["teams"] if t["team"] in tags]


def caption(snap):
    A, B = snap["teams"]
    lines = []
    for k, lab in LABELS:
        v = diffs(snap)[k]
        lines.append(f"{lab}: even" if v == 0 else f"{lab}: {(A if v > 0 else B)['team']} +{H.num(abs(v))}")
    tags = " ".join(hashtags(snap))
    return (f"Matchup Breakdown: {A['team']} & {B['team']}\n\n{hook(snap)}\n\n" + "\n".join(lines)
            + (f"\n\n{tags}" if tags else ""))


def alt(snap):
    A, B = snap["teams"]
    s = snap.get("seed") or {}
    name = lambda t: f"{s[t['team']]} {t['team']}" if t["team"] in s else t["team"]
    head = f"{snap.get('label') or DEFAULT_LABEL}: {name(A)} vs {name(B)}, at {snap.get('host') or A['team']}. "
    return (head + H.alt(snap))[:1000]


def main(argv):
    import reply_book as R
    out, ta, tb, *rest = argv
    def split(s):
        n, _, t = s.partition(" ")
        return (int(n), t) if n.isdigit() else (None, s)
    (sa, a), (sb, b) = split(ta), split(tb)
    book = R.Book(os.path.join(ROOT, "site"), os.path.join(ROOT, "data", "bot"))
    seeds = {t: n for n, t in ((sa, a), (sb, b)) if n is not None}
    snap = snapshot(book, a, b, seeds=seeds, host=a, label=rest[0] if rest else None)
    render(snap).save(out, optimize=True)
    print(out, "\n" + caption(snap), "\nALT:", alt(snap))


if __name__ == "__main__":
    main(sys.argv[1:])
