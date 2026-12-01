"""Answering one X post from a Claude Code session (Dan, 1 Dec 2026): the same lookups and number check the reply
bot uses, without a model. The skill .claude/skills/answer-post/SKILL.md walks through it.

  answer_post.py look <lookup> [field=value ...] [--facts FILE]
        One lookup (reply_facts.LOOKUPS: rankings, team, matchup, conference, polls, games, upcoming, stakes,
        what_if), printed, and appended to the facts file, so the check knows which numbers were looked up.
  answer_post.py check "<caption>" [--facts FILE]
        The bot's checks on a caption: every number must be in a lookup (the facts file) or the rules, the brand
        words, 280 characters at most, no links, @handles, hashtags or emoji, no prediction or disclaimer wording.
        Prints OK, or the problems.
  answer_post.py link <post id or URL> "<caption>"
        X's reply box under that post, with the caption filled in (Dan attaches the card and taps Post).
  answer_post.py lookups
        The lookups and their fields.

The facts file defaults to answer_post_facts.txt in the system temp folder; start a new post with --facts on a
new file (or delete it) so one post's numbers don't pass another's check.
"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reply_agent as A  # noqa: E402
import reply_book as R  # noqa: E402
import reply_facts as X  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FACTS = os.path.join(tempfile.gettempdir(), "answer_post_facts.txt")


def book():
    return R.Book(os.path.join(ROOT, "site"), os.path.join(ROOT, "data", "bot"))


def fields(pairs):
    out = {}
    for p in pairs:
        if "=" not in p:
            sys.exit(f"fields are field=value, got {p!r}")
        k, v = p.split("=", 1)
        out[k] = int(v) if re.fullmatch(r"-?\d+", v) else v
    return out


def look(name, pairs, facts):
    text = X.run(book(), name, fields(pairs))
    with open(facts, "a") as f:
        f.write(f"## {name} {' '.join(pairs)}\n{text}\n\n")
    return text


def check(caption, facts):
    b = book()
    seen = [X.primer(A.README), A.user_text("", "", b)]
    if os.path.exists(facts):
        seen.append(open(facts).read())
    return A.problems(caption, *X.allowed(*seen))


def post_id(s):
    m = re.search(r"(\d{6,20})", s)
    if not m:
        sys.exit("give a post id or an x.com link")
    return m.group(1)


def main(argv):
    facts = FACTS
    if "--facts" in argv:
        i = argv.index("--facts")
        facts = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if not argv:
        sys.exit(__doc__)
    cmd, rest = argv[0], argv[1:]
    if cmd == "look" and rest:
        print(look(rest[0], rest[1:], facts))
    elif cmd == "check" and len(rest) == 1:
        why = check(rest[0], facts)
        print("OK" if not why else "Problems:\n- " + "\n- ".join(why))
        print(f"({len(rest[0])} characters)")
        sys.exit(1 if why else 0)
    elif cmd == "link" and len(rest) == 2:
        import reply_bot
        print(reply_bot.intent_link(post_id(rest[0]), rest[1]))
    elif cmd == "lookups":
        for t in X.LOOKUPS:
            props = t["parameters"]["properties"]
            print(f"{t['name']}({', '.join(props)}): {t['description']}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
