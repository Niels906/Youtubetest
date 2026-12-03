"""Generate per-screen-size assets for the '1930's minimalist' watch face.

Outputs (relative to the project root given as argv[1], default: parent dir):
  resources-round-NxN/drawables/dial_dark.png  grey sunburst, tinted per theme on the watch
  resources-round-NxN/drawables/dial_sand.png  full-colour sunburst for the light sand theme
  resources-round-NxN/drawables/drawables.xml
  resources-round-NxN/fonts/*.fnt + *.png + fonts.xml   (AngelCode BMFont, from Inter)
  resources/drawables/launcher_icon.png

Geometry is defined at 454 px (radius 227) like mockups/mockup.py and scaled.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZES = [360, 390, 416, 454]
TINT_HEADROOM = 1.35          # texture = luminance / headroom; watch tint = base * headroom
SUB_RATIO = 0.82              # subdial disc is darker than the dial
SAND_BASE = (222, 210, 186)
SAND_SUB = (208, 195, 170)

FONT_FILE = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_FILE_TXT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
ASCII = "".join(chr(c) for c in range(32, 127))
FONT_CHARSETS = {
    "Numerals": "0123456789",
    "DateFont": " 0123456789ADEFHIMNORSTUW",
    "LabelFont": ASCII + "°♥",
    "ValueFont": ASCII + "°♥",
    "TinyFont": "0123456789",
}
FONT_SPECS = {  # id: (size at 454, font file)
    "Numerals": (27, FONT_FILE),
    "DateFont": (21, FONT_FILE),
    "LabelFont": (13.5, FONT_FILE_TXT),
    "ValueFont": (12, FONT_FILE),
    "TinyFont": (10.5, FONT_FILE),
}


def _fields(n, ss=2):
    m = n * ss
    c = m / 2
    y, x = np.mgrid[0:m, 0:m].astype(np.float32)
    dx, dy = x - c, y - c
    r = np.sqrt(dx * dx + dy * dy) / c
    th = np.arctan2(dx, -dy)
    return m, c, x, y, dx, dy, r, th


def _sheen(th, amp, brush_amp):
    sheen = 1 + amp * np.cos(2 * (th - math.radians(-40)))
    rng = np.random.default_rng(3)
    brush = np.convolve(rng.normal(0, 1, 3600).astype(np.float32), np.ones(3) / 3, mode="same")
    bi = ((th + math.pi) / (2 * math.pi) * 3599).astype(int)
    return sheen + brush[bi] * brush_amp


def _subdial_mask(n, m, c, dx, y, scale):
    """yield (mask, rings, ) for both subdials"""
    for cy in (-85, 85):
        sy = c + cy * scale * (m / n)
        rr = np.sqrt(dx * dx + (y - sy) ** 2) / (scale * (m / n))   # in 454-units
        yield rr < 60, rr


def texture_dark(n):
    m, c, x, y, dx, dy, r, th = _fields(n)
    s = n / 454
    sheen = _sheen(th, 0.32, 0.035)
    lum = sheen * (1 - 0.35 * np.clip(r, 0, 1) ** 2.2)
    for mask, rr in _subdial_mask(n, m, c, dx, y, s):
        rings = 1 + 0.10 * np.sin(rr * 2 * math.pi / 2.2)
        lum[mask] = (SUB_RATIO * rings * (sheen * 0.6 + 0.4))[mask]
    g = np.clip(lum / TINT_HEADROOM, 0, 1)
    img = Image.fromarray((g * 255).astype(np.uint8), "L").resize((n, n), Image.LANCZOS)
    return img.convert("RGB")


def texture_sand(n):
    m, c, x, y, dx, dy, r, th = _fields(n)
    s = n / 454
    sheen = _sheen(th, 0.10, 0.015)
    vign = 1 - 0.10 * np.clip(r, 0, 1) ** 2.2
    col = np.array(SAND_BASE, np.float32)[None, None] / 255 * (sheen * vign)[..., None]
    sub = np.array(SAND_SUB, np.float32) / 255
    for mask, rr in _subdial_mask(n, m, c, dx, y, s):
        rings = 1 + 0.05 * np.sin(rr * 2 * math.pi / 2.2)
        col[mask] = sub[None] * (rings * (sheen * 0.6 + 0.4))[mask][:, None]
    col = np.clip(col, 0, 1)
    return Image.fromarray((col * 255).astype(np.uint8), "RGB").resize((n, n), Image.LANCZOS)


def write_bmfont(fid, size_px, font_file, charset, outdir):
    font = ImageFont.truetype(font_file, max(6, round(size_px)))
    ascent, descent = font.getmetrics()
    glyphs = []
    for ch in charset:
        l, t, r, b = font.getbbox(ch, anchor="ls")
        w, h = max(0, r - l), max(0, b - t)
        glyphs.append((ch, l, t, w, h, round(font.getlength(ch))))
    # simple shelf packing
    pad, page_w = 2, 256
    while True:
        x = y = shelf = 0
        placed = []
        for g in glyphs:
            w, h = g[3], g[4]
            if x + w + pad > page_w:
                x, y, shelf = 0, y + shelf + pad, 0
            placed.append((x, y))
            x += w + pad
            shelf = max(shelf, h)
        page_h = y + shelf + pad
        if page_h <= page_w * 2:
            break
        page_w *= 2
    page = Image.new("RGBA", (page_w, page_h), (255, 255, 255, 0))
    for (ch, l, t, w, h, adv), (px, py) in zip(glyphs, placed):
        if w and h:
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).text((-l, -t), ch, font=font, fill=255, anchor="ls")
            glyph = Image.new("RGBA", (w, h), (255, 255, 255, 0))
            glyph.putalpha(mask)
            page.alpha_composite(glyph, (px, py))
    base = fid.lower()
    page.save(os.path.join(outdir, f"{base}_0.png"))
    lines = [
        f'info face="Inter" size={round(size_px)} bold=0 italic=0 charset="" unicode=1 '
        f'stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing=1,1',
        f"common lineHeight={ascent + descent} base={ascent} scaleW={page_w} scaleH={page_h} pages=1 packed=0",
        f'page id=0 file="{base}_0.png"',
        f"chars count={len(glyphs)}",
    ]
    for (ch, l, t, w, h, adv), (px, py) in zip(glyphs, placed):
        lines.append(f"char id={ord(ch)} x={px} y={py} width={w} height={h} "
                     f"xoffset={l} yoffset={ascent + t} xadvance={adv} page=0 chnl=15")
    with open(os.path.join(outdir, f"{base}.fnt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def launcher_icon(path):
    k = 4
    n = 80 * k
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, n - 1, n - 1], fill=(24, 40, 78, 255))
    c = n / 2
    for h in range(12):
        a = math.radians(h * 30)
        x, y = c + math.sin(a) * 33 * k, c - math.cos(a) * 33 * k
        d.ellipse([x - 2.2 * k, y - 2.2 * k, x + 2.2 * k, y + 2.2 * k], fill=(236, 238, 242, 255))
    for ang, ln, w in [(-60, 20, 3), (40, 30, 2)]:
        a = math.radians(ang)
        d.line([(c, c), (c + math.sin(a) * ln * k, c - math.cos(a) * ln * k)], fill=(214, 218, 224, 255), width=w * k)
    d.ellipse([c - 3 * k, c - 3 * k, c + 3 * k, c + 3 * k], fill=(214, 218, 224, 255))
    img.resize((80, 80), Image.LANCZOS).save(path)


def build(root, sizes=SIZES):
    for n in sizes:
        rdir = os.path.join(root, f"resources-round-{n}x{n}")
        ddir, fdir = os.path.join(rdir, "drawables"), os.path.join(rdir, "fonts")
        os.makedirs(ddir, exist_ok=True)
        os.makedirs(fdir, exist_ok=True)
        texture_dark(n).save(os.path.join(ddir, "dial_dark.png"), optimize=True)
        texture_sand(n).save(os.path.join(ddir, "dial_sand.png"), optimize=True)
        with open(os.path.join(ddir, "drawables.xml"), "w") as f:
            f.write('<drawables>\n'
                    '    <bitmap id="DialDark" filename="dial_dark.png" automaticPalette="false" dithering="none" />\n'
                    '    <bitmap id="DialSand" filename="dial_sand.png" automaticPalette="false" dithering="none" />\n'
                    '</drawables>\n')
        s = n / 454
        xml = ["<fonts>"]
        for fid, (size, ff) in FONT_SPECS.items():
            write_bmfont(fid, size * s, ff, FONT_CHARSETS[fid], fdir)
            xml.append(f'    <font id="{fid}" filename="{fid.lower()}.fnt" antialias="true" />')
        xml.append("</fonts>")
        with open(os.path.join(fdir, "fonts.xml"), "w") as f:
            f.write("\n".join(xml) + "\n")
    icon_dir = os.path.join(root, "resources", "drawables")
    os.makedirs(icon_dir, exist_ok=True)
    launcher_icon(os.path.join(icon_dir, "launcher_icon.png"))


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
    build(os.path.abspath(root))
    print("assets written to", os.path.abspath(root))
