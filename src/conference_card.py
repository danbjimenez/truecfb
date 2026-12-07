"""TrueCFB conference-vs-conference card (1920 x 2400, 4:5): two conferences side by side, members lined up by
depth (each conference's best against the other's best, second against second, and so on), with the higher
Team Rating in each pair lit blue. For "Conference A is nowhere near Conference B": it shows where one is
stronger at the top and the other deeper. Made 4 Dec 2026 for a Big 12 vs Big Ten post; part of the
answer-card library (card_library.py).

  snapshot(book, a, b) -> the published numbers (site/data.json, history.json), saved with a draft
  render(snap)         -> the PNG
  alt(snap)            -> alt text

Usage: conference_card.py <site_dir> <out.png> <conference a> <conference b>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look as L  # noqa: E402

MAX_ROWS = 18           # the most members any conference has


def snapshot(book, a, b):
    y = book.current
    ratings, tc = book.data["ratings"][str(y)], book.data["team_conf"][str(y)]
    out = []
    for c in (a, b):
        info = book.conf(c, y)
        members = sorted((t for t, cc in tc.items() if cc == c and t in ratings), key=lambda t: ratings[t][1])
        out.append({"conf": c, "rating": info["rating"], "rank": info["rank"], "of": info["of"],
                    "members": [{"team": t, "rating": ratings[t][0], "rank": ratings[t][1]} for t in members]})
    out.sort(key=lambda c: c["rank"])
    return {"season": y, "when": book.when(y), "confs": out}


def render(snap):
    c = L.Card(size=L.TALL)
    a, b = snap["confs"]
    c.brand_tab(f"Conference vs conference, {snap['when']}")
    title = f"{a['conf']} vs {b['conf']}".upper()
    c.text((40, 92), title, c.fit(title, c.w - 80, 900, 40, widths=(125, 110, 100)), L.WHITE)
    c.text((40, 142), "Each conference's teams lined up best to best. The higher Team Rating in each pair is blue.",
           c.fit("Each conference's teams lined up best to best. The higher Team Rating in each pair is blue.",
                 c.w - 80, 500, 16), L.DIM)
    top, gapx = 182, 20
    colw = (c.w - 80 - gapx) / 2
    for i, cf in enumerate((a, b)):
        x0 = 40 + i * (colw + gapx)
        c.rect((x0, top, x0 + colw, top + 74), L.ASPHALT)
        c.text((x0 + 18, top + 26), cf["conf"].upper(), c.fit(cf["conf"].upper(), colw - 150, 800, 22, widths=(125, 110, 100)),
               L.WHITE, "lm")
        c.text((x0 + 18, top + 54), f"Conference Rating, #{cf['rank']} of {cf['of']}", L.font(500, 13), L.DIM, "lm")
        c.text((x0 + colw - 18, top + 38), L.num(cf["rating"]), L.font(800, 36), L.WHITE, "rm")
    n = max(len(a["members"]), len(b["members"]))
    rows_top = top + 86
    rowh = min(52, (c.h - 120 - rows_top) / n)
    for j in range(n):
        pair = [cf["members"][j] if j < len(cf["members"]) else None for cf in (a, b)]
        vals = [p["rating"] for p in pair if p]
        best = max(vals) if len(vals) == 2 and vals[0] != vals[1] else None
        for i, m in enumerate(pair):
            x0 = 40 + i * (colw + gapx)
            y0, y1 = rows_top + j * rowh, rows_top + (j + 1) * rowh - 6
            cy = (y0 + y1) / 2
            if m is None:
                continue
            c.rect((x0, y0, x0 + colw, y1), L.ROW)
            c.sliver(x0, y0, x0 + 5, y1, m["team"])
            c.text((x0 + 18, cy), f"#{m['rank']}", L.font(700, 15), L.DIM, "lm")
            lx = x0 + 84
            nx = lx + 24 if c.logo(m["team"], lx, cy, rowh * 0.62) else x0 + 66
            hot = best is not None and m["rating"] == best
            rv = L.num(m["rating"])
            rf = L.font(800 if hot else 600, 18)
            rx = x0 + colw - 16
            c.text((rx, cy), rv, rf, L.UP if hot else L.WHITE, "rm")
            room = rx - c.width(rv, rf) - 14 - nx
            c.text((nx, cy), m["team"], c.fit(m["team"], room, 600, 17), L.WHITE, "lm")
    c.footer("Conference Rating = the plain average of its teams' Team Ratings. Results only.")
    return c.img


def alt(snap):
    parts = [f"Conference vs conference, TrueCFB, {snap['when']}."]
    for cf in snap["confs"]:
        ms = "; ".join(f"#{m['rank']} {m['team']} {L.num(m['rating'])}" for m in cf["members"])
        parts.append(f"{cf['conf']}: Conference Rating {L.num(cf['rating'])} (#{cf['rank']} of {cf['of']}). {ms}.")
    return " ".join(parts)


if __name__ == "__main__":
    from reply_book import Book
    site, out, ca, cb = sys.argv[1:5]
    snap = snapshot(Book(site), ca, cb)
    render(snap).save(out, optimize=True)
    print(out)
    print("ALT:", alt(snap))
