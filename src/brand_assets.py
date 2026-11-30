"""TrueCFB brand images in the racing look (src/look.py, docs/BRAND.md "Mark"), drawn from code so they stay in step.

  assets/brand/avatar.png       400 x 400  the X avatar: "True" over "CFB" (CFB on the red angled tab), on carbon
  assets/brand/x-header.png    1500 x 500  the X header: a four-cornered track around the line, the top 16 on it
                                           as cars (logos) spaced by their gap to P1, counterclockwise
  assets/brand/avatar-track.png 400 x 400  the avatar on a circle track, the top 16 around it
  site/favicon.png               64 x 64   the avatar, small
  site/apple-touch-icon.png     180 x 180
  site/og.png                  1200 x 630  the share image for pages without their own

Usage: brand_assets.py <repo_root>
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look as L  # noqa: E402

LINE = "College football's live leaderboard"
SUB = "Every FBS team re-rated after every final. One public formula."


def mark(size):
    """The stacked mark, square, on carbon (X crops it to a circle)."""
    k = 4                                  # drawn 4x, then scaled down
    n = size * k
    img = Image.new("RGB", (n, n), L.CARBON)
    d = ImageDraw.Draw(img)
    f = L.font(900, n * 0.27 / L.S, 125)
    d.text((n * 0.5, n * 0.43), "True", font=f, fill=L.WHITE, anchor="ms")
    y0, y1 = n * 0.51, n * 0.79
    d.polygon([(n * 0.10, y0), (n * 0.94, y0), (n * 0.89, y1), (n * 0.05, y1)], fill=L.RED)
    d.text((n * 0.49, (y0 + y1) / 2), "CFB", font=f, fill=L.WHITE, anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


def banner(w, h, line_size, sub_size):
    """A wide image: the wordmark tab, the line and the sub-line on carbon, a red rule at the foot."""
    k = 2
    img = Image.new("RGB", (w * k, h * k), L.CARBON)
    d = ImageDraw.Draw(img)
    tab = L.font(900, line_size * 0.62 * k / L.S, 125)
    tw = d.textlength("TrueCFB", font=tab)
    x0, ty, th = int(w * 0.06 * k), int(h * 0.30 * k), int(line_size * 1.05 * k)
    d.polygon([(0, ty), (x0 + tw + 0.04 * w * k, ty), (x0 + tw + 0.04 * w * k - th * 0.33, ty + th), (0, ty + th)], fill=L.RED)
    d.text((x0, ty + th / 2), "TrueCFB", font=tab, fill=L.WHITE, anchor="lm")
    d.text((x0, ty + th + line_size * 1.15 * k), LINE, font=L.font(900, line_size * k / L.S, 125), fill=L.WHITE, anchor="ls")
    d.text((x0, ty + th + (line_size * 1.15 + sub_size * 1.9) * k), SUB, font=L.font(500, sub_size * k / L.S), fill=L.DIM, anchor="ls")
    d.rectangle([0, h * k - 8 * k, w * k, h * k], fill=L.RED)
    return img.resize((w, h), Image.LANCZOS)


def field(site_dir, n):
    """The current top n from the published ranking: [(team, gap to P1)], P1 first."""
    import json
    D = json.load(open(os.path.join(site_dir, "data.json")))
    rows = json.load(open(os.path.join(site_dir, f"rank_{D['current']['season']}.json")))[D["current"]["default"]]
    lead = rows[0][2]
    return [(r[1], round(lead - r[2], 1)) for r in rows[:n]]


def car(img, team, cx, cy, d, ring=None):
    """A team's logo as a car: on a white disc with a thin carbon ring."""
    dr = ImageDraw.Draw(img)
    r = d / 2
    dr.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=ring or L.CARBON)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=L.WHITE)
    p = os.path.join(L.LOGO_DIR, L.slug(team) + ".png")
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        im.thumbnail((int(d * 0.72), int(d * 0.72)), Image.LANCZOS)
        img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def checkers(d, x0, y0, x1, y1, cols, rows, edge):
    """A checkered flag strip filling the box: white and carbon squares, cols across x, rows across y, in a white
    frame `edge` wide so the dark squares don't melt into the carbon around them."""
    d.rectangle([x0 - edge, y0 - edge, x1 + edge, y1 + edge], fill=L.WHITE)
    w, h = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols):
        for j in range(rows):
            if (i + j) % 2:
                d.rectangle([x0 + i * w, y0 + j * h, x0 + (i + 1) * w, y0 + (j + 1) * h], fill=L.CARBON)


def wisp(img, where, d, room):
    """A hint of speed behind a car (Dan, 30 Nov 2026): three thin white streaks trailing from under it, fading
    out. where(s, off) is the point s behind the car's centre and off to its side; room is the distance to the
    next car's centre, and the streaks stop short of it. Drawn before the car, which covers their start."""
    mask = Image.new("L", img.size, 0)
    dm = ImageDraw.Draw(mask)
    fit = min(1.0, max(0.0, (room - d * 0.62) / (d * 1.5 - d * 0.3)))   # tip of the longest streak short of the next car
    for off, length, a0 in ((-0.26, 1.0, 200), (0.0, 1.5, 245), (0.26, 1.1, 200)):
        n = 24
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            s0, s1 = d * (0.3 + length * fit * t0), d * (0.3 + length * fit * t1)
            wd = max(1, int(d * 0.11 * (1 - t0 * 0.6)))
            dm.line([where(s0, off * d), where(s1, off * d)], fill=int(a0 * (1 - t0) ** 1.2), width=wd)
    img.paste(L.WHITE, (0, 0), mask)


def oval(x0, y0, x1, y1, r, step=2.0):
    """A four-cornered track (straights and quarter turns), clockwise from the start of the top straight,
    as dense points with the distance along the track: [(s, x, y)]."""
    import math
    pts = []
    def line(a, b):
        n = max(2, int(math.dist(a, b) / step))
        pts.extend((a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n))
    def arc(cx, cy, a0):
        n = max(4, int(math.pi * r / 2 / step))
        pts.extend((cx + r * math.cos(math.radians(a0 + 90 * t / n)), cy + r * math.sin(math.radians(a0 + 90 * t / n))) for t in range(n))
    line((x0 + r, y0), (x1 - r, y0)); arc(x1 - r, y0 + r, -90)
    line((x1, y0 + r), (x1, y1 - r)); arc(x1 - r, y1 - r, 0)
    line((x1 - r, y1), (x0 + r, y1)); arc(x0 + r, y1 - r, 90)
    line((x0, y1 - r), (x0, y0 + r)); arc(x0 + r, y0 + r, 180)
    out, s = [], 0.0
    for k, (x, y) in enumerate(pts):
        if k:
            s += math.dist(pts[k - 1], (x, y))
        out.append((s, x, y))
    return out


def at(path, s):
    """The point at distance s along the path (wrapping around the lap)."""
    total = path[-1][0]
    s %= total
    lo, hi = 0, len(path) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if path[mid][0] < s:
            lo = mid + 1
        else:
            hi = mid
    return path[lo][1], path[lo][2]


def normal_at(path, s, eps=6.0):
    """The unit normal pointing to the inside of a clockwise path at distance s."""
    import math
    (xa, ya), (xb, yb) = at(path, s - eps), at(path, s + eps)
    dx, dy = xb - xa, yb - ya
    n = math.hypot(dx, dy) or 1.0
    return -dy / n, dx / n          # clockwise on screen (y down): rotating the direction by -90° points inward


def single_file(gaps, span, gap_min):
    """Positions behind P1 for gaps to P1 (P1 first, 0), single file (Dan, 30 Nov 2026: no side-by-side packs):
    spaced in proportion to the gap, but never closer than gap_min, and scaled so the last car sits at span."""
    def place(per):
        out = []
        for g in gaps:
            out.append(max(g * per, out[-1] + gap_min) if out else 0.0)
        return out
    lo, hi = 0.0, span / max(max(gaps), 1e-9)
    for _ in range(50):                         # the largest scale that still fits the span
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if place(mid)[-1] <= span else (lo, mid)
    return place(lo)


def x_header(site_dir, w=1500, h=500, n=16):
    """The X header (Dan, 30 Nov 2026): a four-cornered track around the line, the current top 16 on it as cars
    (their logos), spaced by their gap to P1, running counterclockwise as ovals do. The start/finish line is at the
    top, over the middle (Dan, 30 Nov 2026): P1 is the car closest to crossing it and the field trails back around
    the track, so the open stretch between the last car and the line runs down the left side, where the avatar
    covers the header. Single file, each car trailing speed streaks. Everything sits inside the area X's phone app shows."""
    k = 2
    img = Image.new("RGB", (w * k, h * k), L.CARBON)
    d = ImageDraw.Draw(img)
    # Narrow and low enough to clear the phone's status bar, its back and search buttons, and the avatar
    x0, y0, x1, y1, r = 330 * k, 146 * k, 1170 * k, 436 * k, 104 * k
    path = oval(x0, y0, x1, y1, r)
    bw = 22 * k
    d.rounded_rectangle([x0 - bw, y0 - bw, x1 + bw, y1 + bw], radius=r + bw, fill="#262631")
    d.rounded_rectangle([x0 + bw, y0 + bw, x1 - bw, y1 - bw], radius=r - bw, fill=L.CARBON)
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, outline=L.LINE, width=2 * k)
    cx = w * k / 2
    big = L.font(900, 48 * k / L.S, 125)
    d.text((cx, 258 * k), "College football's", font=big, fill=L.WHITE, anchor="ms")
    d.text((cx, 316 * k), "live leaderboard", font=big, fill=L.WHITE, anchor="ms")
    d.text((cx, 356 * k), "Every FBS team re-rated after every final.", font=L.font(500, 19 * k / L.S), fill=L.DIM, anchor="ms")
    # Distances along the clockwise path; counterclockwise travel means the cars behind P1 sit at larger s.
    straight, side_len, turn = (x1 - x0) - 2 * r, (y1 - y0) - 2 * r, 3.1416 * r / 2
    total = path[-1][0]
    s_line = straight * 0.5                                    # the start/finish line: top straight, middle
    dd = 36 * k
    s_lead = s_line + dd / 2 + 12 * k                          # P1: just short of the line, heading left
    empty = straight * 0.5 + 2 * turn + side_len + straight * 0.12   # open track from the last car to the line
    teams = field(site_dir, n)
    spots = [s_lead + p for p in single_file([g for _, g in teams], total - empty - (s_lead - s_line), dd * 1.6)]
    lx, ly = at(path, s_line)
    sq = bw / 2                                                # two squares deep, four across the track
    checkers(d, lx - sq, ly - bw, lx + sq, ly + bw, 2, 4, 1.5 * k)
    for i in reversed(range(len(teams))):                      # back to front, each car over the streaks behind it
        sp = spots[i]
        room = spots[i + 1] - sp if i + 1 < len(spots) else dd * 3
        def behind(ds, o, sp=sp):
            x, y = at(path, sp + ds)
            nx, ny = normal_at(path, sp + ds)
            return x + nx * o, y + ny * o
        wisp(img, behind, dd, room)
        car(img, teams[i][0], *at(path, sp), dd)
    px, py = at(path, s_lead)
    f = L.font(800, 13 * k / L.S)
    tw = d.textlength("P1", font=f)
    ty = py + bw + 8 * k                                       # under P1, inside the track
    d.rectangle([px - tw / 2 - 6 * k, ty, px + tw / 2 + 6 * k, ty + 22 * k], fill=L.RED)
    d.text((px, ty + 12 * k), "P1", font=f, fill=L.WHITE, anchor="mm")
    d.rectangle([0, h * k - 8 * k, w * k, h * k], fill=L.RED)
    return img.resize((w, h), Image.LANCZOS)


def avatar_track(site_dir, size=400, n=16):
    """The avatar on a circle track (Dan, 30 Nov 2026): True over CFB in the middle, the top 16 around it as cars
    spaced by their gap to P1, counterclockwise, the way F1 shows intervals on a circle instead of a track map.
    The start/finish line is at twelve o'clock, P1 the car closest to crossing it. Single file, with streaks."""
    import math
    k = 4
    N = size * k
    img = Image.new("RGB", (N, N), L.CARBON)
    d = ImageDraw.Draw(img)
    c, R = N / 2, N * 0.395
    m = mark(int(size * 0.56)).resize((int(N * 0.56), int(N * 0.56)), Image.LANCZOS)
    img.paste(m, (int(c - m.width / 2), int(c - m.height / 2)))
    bw = N * 0.035
    d.ellipse([c - R - bw, c - R - bw, c + R + bw, c + R + bw], outline="#262631", width=int(2 * bw))
    d.ellipse([c - R, c - R, c + R, c + R], outline=L.LINE, width=k)
    sq = bw * 0.7                                     # the start/finish line at twelve o'clock, a little wider
    checkers(d, c - sq, c - R - 2 * sq, c + sq, c - R + 2 * sq, 2, 4, 1.5 * k)   # than the track: 2 deep, 4 across
    teams = field(site_dir, n)
    dd = N * 0.086
    lead = 270.0 + math.degrees((dd / 2 + sq + N * 0.016) / R)   # P1 just short of the line (screen angles, y down)
    # the field trails back over 295 degrees, single file; behind P1 is clockwise on screen (y down): a larger angle
    pos = single_file([g for _, g in teams], math.radians(300) * R, dd * 1.42)
    arc = [lead + math.degrees(p / R) for p in pos]
    for i in reversed(range(len(teams))):
        t = math.radians(arc[i])
        room = pos[i + 1] - pos[i] if i + 1 < len(pos) else dd * 3
        def behind(ds, o, t=t):
            u = t + ds / R
            return c + (R + o) * math.cos(u), c + (R + o) * math.sin(u)
        wisp(img, behind, dd, room)
        car(img, teams[i][0], c + R * math.cos(t), c + R * math.sin(t), dd)
    return img.resize((size, size), Image.LANCZOS)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    out = os.path.join(root, "assets", "brand")
    os.makedirs(out, exist_ok=True)
    mark(400).save(os.path.join(out, "avatar.png"), optimize=True)
    site = os.path.join(root, "site")
    x_header(site).save(os.path.join(out, "x-header.png"), optimize=True)
    avatar_track(site).save(os.path.join(out, "avatar-track.png"), optimize=True)
    mark(64).save(os.path.join(root, "site", "favicon.png"), optimize=True)
    mark(180).save(os.path.join(root, "site", "apple-touch-icon.png"), optimize=True)
    banner(1200, 630, 58, 24).save(os.path.join(root, "site", "og.png"), optimize=True)
    print("wrote avatar, X header, favicon, apple-touch-icon, og image")


if __name__ == "__main__":
    main()
