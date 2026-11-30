"""TrueCFB vs the CFP ranking, or vs the AP poll: a card (2400 x 1350) and a short post for X, made each
week the committee publishes a ranking (and, since 29 Nov 2026, each week's AP poll, in the same design).

snapshot(..., poll="cfp" or "ap") picks the poll. In the snapshot each team's "cfp_rank" holds the compared
poll's rank (the key keeps its first name so CFP drafts saved before then still redraw), and "poll" says
which poll it is; a snapshot without "poll" is a CFP one.

The left tower is the TrueCFB top 25 (P position, team, record, Team Rating), the right one the poll's 25
(# rank, team, record, and how many spots higher (▲) or lower (▼) the poll has the team than TrueCFB). A
line joins each team, all the same width; the top 12 in full color, the rest faded. Teams on only one list
start or end at a note under that list. Racing look since 30 Nov 2026 (docs/BRAND.md); TrueCFB is always
the base, on the left; blue for higher and orange for lower.

Everything is drawn from snapshot(), which reads only the engine's site/rankings.json, so the same
snapshot always gives the same image and text. The bot saves the snapshot in the draft and draws the
card again from it when posting.

Usage: cfp_card.py <site_dir> <data_dir> <out.png> [cfp|ap]     (prints the post and its length)
"""
import json
import os
import sys

# The words for each poll: (column title, short name, the poll in a sentence, the post's opener, off-list note)
LABELS = {"cfp": {"col": "CFP committee", "short": "CFP", "the": "the CFP ranking", "new": "the new CFP ranking",
                  "whose": "the committee's", "who": "the committee", "not": "Not ranked by CFP"},
          "ap": {"col": "AP poll", "short": "AP", "the": "the AP poll", "new": "this week's AP poll",
                 "whose": "the AP's", "who": "the AP", "not": "Not in the AP top 25"}}


def lab(snap):
    return LABELS[snap.get("poll", "cfp")]

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ---------- data ----------

def snapshot(site_dir, data_dir, poll="cfp"):
    """The numbers the card and post need, from site/rankings.json, or None when the current point has no
    full ranking from that poll. Holds the teams in either top 25, with their colors, so a redraw is identical."""
    R = json.load(open(os.path.join(site_dir, "rankings.json")))
    colors = json.load(open(os.path.join(data_dir, "team_colors.json")))
    teams = R["teams"]
    key = f"{poll}_rank"
    ranked = [t for t in teams if t.get(key)]
    ranks = sorted(t[key] for t in ranked)
    # The committee never ties; the AP can, so it only needs 25 teams ranked 1 to 25.
    if len(ranked) != 25 or (ranks != list(range(1, 26)) if poll == "cfp" else max(ranks) > 25):
        return None
    keep = [t for t in teams if t["rank"] <= 25 or t.get(key)]
    return {"season": R["season"], "point": R["point"], "poll": poll,
            "teams": [{"rank": t["rank"], "team": t["team"], "rating": t["rating"], "wins": t["wins"],
                       "losses": t["losses"], "cfp_rank": t.get(key), "color": colors.get(t["team"])}
                      for t in keep]}


def lists(snap):
    teams = snap["teams"]
    ours = sorted([t for t in teams if t["rank"] <= 25], key=lambda t: t["rank"])
    cfp = sorted([t for t in teams if t["cfp_rank"]], key=lambda t: t["cfp_rank"])
    outside = sorted([t for t in cfp if t["rank"] > 25], key=lambda t: t["rank"])   # CFP's 25, outside the TrueCFB top 25
    not_ranked = [t for t in ours if not t["cfp_rank"]]   # TrueCFB top 25, not ranked by the CFP
    same12 = len({t["team"] for t in ours[:12]} & {t["team"] for t in cfp[:12]})
    return ours, cfp, outside, not_ranked, same12


def headline(snap):
    same12, L = lists(snap)[4], lab(snap)
    if same12 == 12:
        return f"Same top 12 as {L['who']}. Different order."
    return f"{same12} of the TrueCFB top 12 are in {L['whose']} top 12"



def cfp_gap(t):
    """How many spots higher (+) or lower (−) the poll has the team than TrueCFB."""
    return t["rank"] - t["cfp_rank"]


def signed(n):
    return ("+" if n > 0 else "−") + str(abs(n))


# ---------- text ----------

def post_text(snap):
    ours, cfp, outside, not_ranked, same12 = lists(snap)
    in_both = sum(1 for t in ours if t["cfp_rank"])
    by_gap = sorted(cfp, key=cfp_gap)
    higher = [t for t in reversed(by_gap) if cfp_gap(t) > 0][:2]
    lower = [t for t in by_gap if cfp_gap(t) < 0][:2]
    L = lab(snap)
    pair = lambda t: f"{t['team']} {t['rank']}/{t['cfp_rank']}"
    lines = [f"TrueCFB vs {L['new']}: " + ("same top 12, different order." if same12 == 12
                                          else f"{same12} of the top 12 match."), "",
             f"{in_both} of the TrueCFB top 25 are in the {L['short']}'s."]
    if higher:
        lines.append(f"{L['short']} higher (TrueCFB/{L['short']}): " + ", ".join(pair(t) for t in higher))
    if lower:
        lines.append((f"{L['short']} lower: " if higher else f"{L['short']} lower (TrueCFB/{L['short']}): ")
                     + ", ".join(pair(t) for t in lower))
    if not_ranked:
        lines.append(L["not"] + ": " + ", ".join(t["team"] for t in not_ranked))
    # No link, not even a bare "truecfb.com": X turns it into a link and charges $0.20 a post.
    # The address is on the card.
    return "\n".join(lines)


def alt_text(snap):
    ours, cfp, outside, not_ranked, _ = lists(snap)
    """Every number on the card in words, within X's 1,000-character limit for alt text."""
    def one(t):
        return f"{t['team']} {t['rank']}/{t['cfp_rank'] or 'NR'} ({t['rating']:.1f})"
    rows = [one(t) for t in ours] + [one(t) for t in outside]
    L = lab(snap)
    return (f"TrueCFB top 25 beside the {L['col']}'s 25, {snap['season']}, games {snap['point'].lower()}. "
            + headline(snap).rstrip(".") + f". Ranks as TrueCFB/{L['short']}, Team Rating in brackets: " + "; ".join(rows) + ".")


# ---------- card ----------
# Racing look (Dan, 30 Nov 2026; docs/BRAND.md "Look"), the same pieces as the Live Leaderboard (src/look.py):
# carbon, the red wordmark tab, TrueCFB's order as a tower of P positions on the left, the poll's on the right
# (# ranks, as everywhere for AP and CFP), a line in each team's color joining the two. The lines are drawn at
# 6x on their own strip and scaled down, so their edges stay smooth.

LS = 6                                # the line strip's drawing scale
XL, XR = 408, 792                     # where the lines start and end (layout pixels)
TOP, RH = 142, 17.6                   # row 1's top; row height (25 rows, then one for the notes)
STRIP = (396, TOP - 4, 804, TOP + 26 * RH + 4)


def head(snap):
    """The card's headline, in capitals on the card."""
    same12 = lists(snap)[4]
    return "Same top 12, different order" if same12 == 12 else f"{same12} of the top 12 match"


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def lum(c):
    v = [(x / 255) / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def line_color(hexcolor):
    """The team's main color, lightened until it reads on carbon (3:1, the site chart's rule)."""
    import look as L
    c, bl = rgb(hexcolor or "#8a8a96"), lum(rgb(L.CARBON))
    for _ in range(20):
        if (max(lum(c), bl) + .05) / (min(lum(c), bl) + .05) >= 3:
            break
        c = [round(v + (255 - v) * .12) for v in c]
    return tuple(c)


def fade(c, k=.4):
    """Blend toward carbon, so the lines outside the top 12 sit back."""
    import look as L
    return tuple(round(x + (y - x) * k) for x, y in zip(c, rgb(L.CARBON)))


def curve(d, x0, y0, x1, y1, w, c, n=160):
    """A smooth S-curve (cubic Bezier, flat at both ends) filled as one polygon, in strip pixels."""
    k = (x1 - x0) * 0.45
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, cc, dd = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        px = a * x0 + b * (x0 + k) + cc * (x1 - k) + dd * x1
        py = (a + b) * y0 + (cc + dd) * y1
        tx = 3 * (1 - t) ** 2 * k + 6 * (1 - t) * t * (x1 - x0 - 2 * k) + 3 * t ** 2 * k
        ty = 6 * (1 - t) * t * (y1 - y0)
        ln = (tx * tx + ty * ty) ** .5 or 1
        pts.append((px, py, -ty / ln, tx / ln))
    h = w / 2
    Q = lambda x, y: (round((x - STRIP[0]) * LS), round((y - STRIP[1]) * LS))
    d.polygon([Q(px + nx * h, py + ny * h) for px, py, nx, ny in pts]
              + [Q(px - nx * h, py - ny * h) for px, py, nx, ny in reversed(pts)], fill=c)


def render(snap):
    import look as L
    ours, cfp, outside, not_ranked, same12 = lists(snap)
    lb = lab(snap)
    c = L.Card()
    y = lambda i: TOP + (i - 1) * RH                  # a row's top
    ym = lambda i: y(i) + (RH - 1.6) / 2              # a row's middle
    y_off = ym(26) + 2

    c.brand_tab(f"vs {lb['the']}, {snap['point'].lower().replace('through', 'games through')}")
    text = head(snap).upper()
    c.text((40, 96), text, c.fit(text, 560, 900, 34, widths=(125, 112, 100)), L.WHITE, "lm")

    # Across the top, right: how many teams the two lists share
    in25 = sum(1 for t in ours if t["cfp_rank"])
    for x0, x1, kick, line, val in ((624, 884, "Top 12", f"In both top 12s", f"{same12}/12"),
                                    (896, 1160, "Top 25", f"In both top 25s", f"{in25}/25")):
        c.rect((x0, 22, x1, 116), L.ASPHALT)
        c.text((x0 + 16, 42), kick.upper(), L.font(700, 12), L.DIM, "lm")
        c.text((x1 - 14, 88), val, L.wide(900, 32), L.WHITE, "rm")
        c.text((x0 + 16, 92), line, L.font(700, 15), L.WHITE, "lm")

    # Column heads
    hf = L.font(700, 10)
    c.text((40 + 46, TOP - 6), "TRUECFB", hf, L.DIM, "ls")
    c.text((XL - 12, TOP - 6), "RATING", hf, L.WHITE, "rs")
    c.text((XR + 12 + 46, TOP - 6), lb["col"].upper(), hf, L.DIM, "ls")
    c.text((1160, TOP - 6), "VS TRUECFB", hf, L.WHITE, "rs")

    # Rows: TrueCFB on the left (P positions), the poll on the right (# ranks); the top 12 a shade lighter
    def row(x0, x1, i, label, team, p1=False):
        y0 = y(i)
        c.rect((x0, y0, x1, y0 + RH - 1.6), L.ASPHALT if i <= 12 else L.ROW)
        if p1 is None:
            c.rect((x0, y0, x0 + 34, y0 + RH - 1.6), L.LINE)
            c.text((x0 + 17, ym(i) + .5), label, L.font(800, 10.5), L.WHITE, "mm")
        else:
            c.pos_box(x0, y0, x0 + 34, y0 + RH - 1.6, label, p1=p1, size=10.5)
        c.sliver(x0 + 37, y0 + 2.5, x0 + 40, y0 + RH - 4, team)
        c.logo(team, x0 + 51, ym(i), 14)
    NAME, REC = L.font(700, 12.5), L.font(500, 10)
    for t in ours:
        i = t["rank"]
        row(40, XL - 6, i, f"P{i}", t["team"], p1=i == 1)
        name = t["team"].upper()
        c.text((40 + 62, ym(i) + .5), name, NAME, L.WHITE, "lm")
        c.text((40 + 62 + c.width(name, NAME) + 6, ym(i) + 1), f"{t['wins']}-{t['losses']}", REC, L.DIM, "lm")
        c.text((XL - 12, ym(i) + .5), f"{t['rating']:.1f}", L.font(800, 12.5), L.WHITE, "rm")
    for t in cfp:
        i = t["cfp_rank"]
        row(XR + 6, 1160, i, f"#{i}", t["team"], p1=None)
        name = t["team"].upper()
        x = XR + 6 + 62
        c.text((x, ym(i) + .5), name, NAME, L.WHITE, "lm")
        c.text((x + c.width(name, NAME) + 6, ym(i) + 1), f"{t['wins']}-{t['losses']}", REC, L.DIM, "lm")
        c.move(1154, ym(i) + .5, cfp_gap(t), size=11)       # the poll has the team higher (blue) or lower (orange)

    # Teams on one list only
    nf = L.font(600, 11)
    if outside:
        s = "OUTSIDE THE TOP 25: " + ", ".join(f"{t['team']} P{t['rank']}" for t in outside)
        c.text((XL - 12, y_off), s, c.fit(s, XL - 52, 600, 11), L.DIM, "rm")
    if not_ranked:
        s = lb["not"].upper() + ": " + ", ".join(t["team"] for t in not_ranked)
        c.text((XR + 12, y_off), s, c.fit(s, 1160 - XR - 12, 600, 11), L.DIM, "lm")

    # Lines, on a 6x strip: the rest first, then the top 12 on top
    sw, sh = round((STRIP[2] - STRIP[0]) * LS), round((STRIP[3] - STRIP[1]) * LS)
    strip = Image.new("RGB", (sw, sh), L.CARBON)
    sd = ImageDraw.Draw(strip)
    segs = [(t, ym(t["rank"]), ym(t["cfp_rank"]) if t["cfp_rank"] else y_off) for t in ours]
    segs += [(t, y_off, ym(t["cfp_rank"])) for t in outside]
    top12 = lambda t: t["rank"] <= 12 or (t["cfp_rank"] or 99) <= 12
    for t, y0, y1 in sorted(segs, key=lambda s: top12(s[0])):
        col = line_color(t["color"])
        if not top12(t):
            col = fade(col)
        curve(sd, XL, y0, XR, y1, 2.4, col)
        for x, yy in ((XL, y0), (XR, y1)):
            r = 3
            sd.ellipse([round((x - r - STRIP[0]) * LS), round((yy - r - STRIP[1]) * LS),
                        round((x + r - STRIP[0]) * LS), round((yy + r - STRIP[1]) * LS)], fill=col)
    strip = strip.resize((round((STRIP[2] - STRIP[0]) * L.S), round((STRIP[3] - STRIP[1]) * L.S)), Image.LANCZOS)
    # Paste only the middle (the gap between the two towers), so no row is covered
    m0, m1 = XL - 6 - STRIP[0], XR + 6 - STRIP[0]
    strip = strip.crop((round(m0 * L.S), 0, round(m1 * L.S), strip.height))
    c.img.paste(strip, (round((XL - 6) * L.S), round(STRIP[1] * L.S)))
    c.footer(f"P = TrueCFB position, # = {lb['short']} rank. Arrows: {lb['short']} has the team higher (blue) or lower (orange).")
    return c.img


def main():
    site_dir, data_dir, out = sys.argv[1:4]
    poll = sys.argv[4] if len(sys.argv) > 4 else "cfp"
    snap = snapshot(site_dir, data_dir, poll)
    if snap is None:
        sys.exit(f"the current point has no full {poll.upper()} ranking")
    render(snap).save(out, optimize=True)
    import game_impact as GI
    text = post_text(snap)
    print(out, "\n" + text, f"\n[{GI.weighted_length(text)} of {GI.MAX_POST}]")


if __name__ == "__main__":
    main()
