"""TrueCFB brand images in the racing look (src/look.py, docs/BRAND.md "Mark"), drawn from code so they stay in step.

  assets/brand/avatar.png       400 x 400  the X avatar: "True" over "CFB" (CFB on the red angled tab), on carbon
  assets/brand/x-header.png    1500 x 500  the X header: the wordmark tab and the line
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


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    out = os.path.join(root, "assets", "brand")
    os.makedirs(out, exist_ok=True)
    mark(400).save(os.path.join(out, "avatar.png"), optimize=True)
    banner(1500, 500, 64, 26).save(os.path.join(out, "x-header.png"), optimize=True)
    mark(64).save(os.path.join(root, "site", "favicon.png"), optimize=True)
    mark(180).save(os.path.join(root, "site", "apple-touch-icon.png"), optimize=True)
    banner(1200, 630, 58, 24).save(os.path.join(root, "site", "og.png"), optimize=True)
    print("wrote avatar, X header, favicon, apple-touch-icon, og image")


if __name__ == "__main__":
    main()
