"""TrueCFB: betting spreads for games not yet played, from CollegeFootballData (display only).

Used for one thing: the TrueCFB bracket projects each conference title game not yet played as a win
for the higher-rated team by the betting spread (Dan, 29 Nov 2026). A spread never goes into a rating
of a game that was played; the formula stays results only.

Writes <out.json>: {"season": 2026, "fetched": "...", "games": {"<game id>": {"spread": -3.5,
"provider": "consensus"}}}, the spread from the home team's side (negative = home favored), one per game:
the "consensus" line when CFBD has one, else the median of the providers' spreads.

Usage: CFBD_API_KEY=... fetch_lines.py <season> <out.json>
Without a key it writes an empty file, so the bracket still draws (title games then count as 1-point wins).
"""
import json
import os
import statistics
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://api.collegefootballdata.com/lines"


def pick(lines):
    """One spread for a game: the consensus line, else the median of the providers'."""
    have = [ln for ln in lines if ln.get("spread") is not None]
    if not have:
        return None
    for ln in have:
        if str(ln.get("provider", "")).lower() == "consensus":
            return float(ln["spread"]), "consensus"
    return float(statistics.median(float(ln["spread"]) for ln in have)), "median of " + ", ".join(
        sorted(str(ln.get("provider")) for ln in have))


def main():
    season, out = int(sys.argv[1]), sys.argv[2]
    data = {"season": season, "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "games": {}}
    key = os.environ.get("CFBD_API_KEY")
    if not key:
        print("::warning::CFBD_API_KEY is not set: no betting lines")
    else:
        q = urllib.parse.urlencode({"year": season, "seasonType": "regular"})
        req = urllib.request.Request(f"{API}?{q}", headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                games = json.load(r)
        except Exception as err:   # the bracket still draws without lines
            print(f"::warning::could not fetch betting lines: {err}")
            games = []
        for g in games:
            p = pick(g.get("lines") or [])
            if p and g.get("homeScore") is None:
                data["games"][str(g["id"])] = {"spread": p[0], "provider": p[1],
                                               "home": g.get("homeTeam"), "away": g.get("awayTeam")}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(data, open(out, "w"), indent=1)
    print(f"betting lines for {len(data['games'])} games not yet played")


if __name__ == "__main__":
    main()
