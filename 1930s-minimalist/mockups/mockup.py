"""Mockup renderer for the '1930's minimalist' Garmin watch face (454x454)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
S = 454
K = 4                     # supersampling factor
N = S * K
C = N / 2
FONT_NUM = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_TXT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FONT_SMALL = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

THEMES = {
    "midnight-blue": dict(base=(24, 40, 78), ink=(236, 238, 242), sub=(20, 33, 64), hand=(214, 218, 224)),
    "black":         dict(base=(22, 23, 27), ink=(236, 236, 236), sub=(16, 17, 20), hand=(214, 218, 224)),
    "forest-green":  dict(base=(22, 56, 44), ink=(236, 240, 234), sub=(17, 45, 35), hand=(214, 218, 224)),
    "burgundy":      dict(base=(84, 22, 34), ink=(244, 236, 234), sub=(68, 17, 27), hand=(214, 218, 224)),
    "sand":          dict(base=(222, 210, 186), ink=(38, 40, 46), sub=(208, 195, 170), hand=(52, 58, 72)),
}
GOLD = (214, 162, 44)

# example data
HOUR, MINUTE = 10, 8
HR, BATT, DAY, VO2 = 64, 78, 1, 52


def P(r, deg):
    """polar (screen px, clockwise from 12) -> supersampled xy"""
    a = math.radians(deg)
    return (C + math.sin(a) * r * K, C - math.cos(a) * r * K)


def dial_background(t):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    dx, dy = x - C, y - C
    r = np.sqrt(dx * dx + dy * dy) / (N / 2)
    th = np.arctan2(dx, -dy)
    base = np.array(t["base"], np.float32) / 255
    light = sum(t["base"]) > 450
    amp = 0.10 if light else 0.32
    # sunburst sheen: two soft lobes + fine radial brushing
    sheen = 1 + amp * np.cos(2 * (th - math.radians(-40)))
    rng = np.random.default_rng(3)
    brush = rng.normal(0, 1, 3600).astype(np.float32)
    brush = np.convolve(brush, np.ones(3) / 3, mode="same")
    bi = ((th + math.pi) / (2 * math.pi) * 3599).astype(int)
    sheen = sheen + brush[bi] * (0.015 if light else 0.035)
    vign = 1 - (0.10 if light else 0.35) * np.clip(r, 0, 1) ** 2.2
    col = base[None, None, :] * (sheen * vign)[..., None]
    # subdials: concentric guilloche
    for cy in (-85, 85):
        sy = C + cy * K
        rr = np.sqrt(dx * dx + (y - sy) ** 2) / K
        m = rr < 60
        sub = np.array(t["sub"], np.float32) / 255
        rings = 1 + (0.05 if light else 0.10) * np.sin(rr * 2 * math.pi / 2.2)
        col[m] = (sub[None, :] * rings[m][:, None] * (sheen[m] * 0.6 + 0.4)[:, None])
    col = np.clip(col, 0, 1)
    return Image.fromarray((col * 255).astype(np.uint8)).convert("RGBA")


def text(d, xy, s, size, fill, font=FONT_NUM, anchor="mm", spacing=0):
    f = ImageFont.truetype(font, int(size * K))
    if spacing:
        # manual letter spacing
        widths = [f.getlength(ch) for ch in s]
        total = sum(widths) + spacing * K * (len(s) - 1)
        x = xy[0] - total / 2 if anchor[0] == "m" else xy[0]
        for ch, w in zip(s, widths):
            d.text((x, xy[1]), ch, font=f, fill=fill, anchor="l" + anchor[1])
            x += w + spacing * K
    else:
        d.text(xy, s, font=f, fill=fill, anchor=anchor)


def subdial(d, cy, t, labels, foot, hand_deg, hand_col):
    ink = t["ink"]
    cx = C
    cyy = C + cy * K
    d.ellipse([cx - 60 * K, cyy - 60 * K, cx + 60 * K, cyy + 60 * K], outline=ink + (110,), width=int(0.8 * K))
    for i in range(60):
        a = math.radians(i * 6)
        major = i % 15 == 0
        mid = i % 5 == 0
        r1 = 49 if major else (52 if mid else 55)
        if major or mid or True:
            w = 1.6 if mid else 0.8
            alpha = 255 if mid else 150
            d.line([(cx + math.sin(a) * r1 * K, cyy - math.cos(a) * r1 * K),
                    (cx + math.sin(a) * 58 * K, cyy - math.cos(a) * 58 * K)], fill=ink + (alpha,), width=int(w * K))
    for deg, lab in labels:
        a = math.radians(deg)
        text(d, (cx + math.sin(a) * 38 * K, cyy - math.cos(a) * 38 * K), lab, 10.5, ink + (235,), FONT_SMALL)
    text(d, (cx, cyy + 30 * K), foot, 12, ink + (255,), FONT_NUM)
    # hand
    a = math.radians(hand_deg)
    tip = (cx + math.sin(a) * 50 * K, cyy - math.cos(a) * 50 * K)
    tail = (cx - math.sin(a) * 10 * K, cyy + math.cos(a) * 10 * K)
    d.line([tail, tip], fill=hand_col + (255,), width=int(2.2 * K))
    d.ellipse([cx - 4 * K, cyy - 4 * K, cx + 4 * K, cyy + 4 * K], fill=hand_col + (255,))
    d.ellipse([cx - 1.5 * K, cyy - 1.5 * K, cx + 1.5 * K, cyy + 1.5 * K], fill=t["sub"] + (255,))


def hand(d, deg, length, width, bulge, col, edge, outline_only=False):
    a = math.radians(deg)
    ux, uy = math.sin(a), -math.cos(a)
    nx, ny = -uy, ux

    def pt(along, side):
        return (C + (ux * along + nx * side) * K, C + (uy * along + ny * side) * K)
    # slender shaft with a rounded lancet swelling near the tip (as in the photo)
    w0 = width / 2
    lance_start = 0.62 if bulge else 0.70
    left, right = [pt(-16, w0)], [pt(-16, -w0)]
    for i in range(41):
        sfrac = lance_start + (1 - lance_start) * i / 40
        u = (sfrac - lance_start) / (1 - lance_start)
        wmax = bulge if bulge else w0 * 1.9
        w = w0 * (1 - u) + (wmax - w0 * (1 - u)) * (math.sin(math.pi * u) ** 0.9) if u < 1 else 0
        left.append(pt(length * sfrac, w))
        right.append(pt(length * sfrac, -w))
    poly = left + right[::-1]
    if outline_only:
        d.polygon(poly, outline=col + (255,), width=int(1.6 * K))
    else:
        shadow = [(x + 2.5 * K, y + 3.5 * K) for x, y in poly]
        d.polygon(shadow, fill=(0, 0, 0, 90))
        d.polygon(poly, fill=col + (255,), outline=edge + (255,), width=int(0.7 * K))
        # bevel highlight along spine
        d.line([pt(-10, 0), pt(length * 0.95, 0)], fill=(255, 255, 255, 70), width=int(0.8 * K))


def face(t, aod=False):
    if aod:
        img = Image.new("RGBA", (N, N), (0, 0, 0, 255))
    else:
        img = dial_background(t)
    ov = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ink = t["ink"] if not aod else (150, 150, 150)
    if not aod:
        # minute dots
        for i in range(60):
            if i % 5:
                x, y = P(214, i * 6)
                d.ellipse([x - 1.3 * K, y - 1.3 * K, x + 1.3 * K, y + 1.3 * K], fill=ink + (200,))
        # hour dots + numerals
        for h in range(1, 13):
            x, y = P(212, h * 30)
            d.ellipse([x - 4.2 * K, y - 4.2 * K, x + 4.2 * K, y + 4.2 * K], fill=ink + (255,))
            if h == 3:
                continue
            nx, ny = P(186, h * 30)
            text(d, (nx, ny), str(h), 27, ink + (255,))
        # numeral 3 next to date window
        nx, ny = P(186, 90)
        text(d, (nx, ny), "3", 27, ink + (255,))
        # date window
        wx, wy = C + 140 * K, C
        d.rectangle([wx - 15 * K, wy - 17 * K, wx + 15 * K, wy + 17 * K], fill=t["sub"] + (255,))
        d.rectangle([wx - 13 * K, wy - 15 * K, wx + 13 * K, wy + 15 * K], fill=(238, 238, 236, 255),
                    outline=(120, 124, 132, 255), width=int(0.8 * K))
        text(d, (wx, wy + 1 * K), str(DAY), 21, (40, 42, 48, 255), FONT_NUM)
        # text field at 9
        text(d, (C - 112 * K, C - 10 * K), "VO2 MAX", 13.5, ink + (255,), FONT_TXT, spacing=1.6)
        text(d, (C - 112 * K, C + 12 * K), f"{VO2} ml/kg/min", 13.5, ink + (215,), FONT_TXT, spacing=0.6)
        # subdials
        subdial(d, -85, t, [(0, "200"), (90, "50"), (180, ""), (270, "150")], f"♥ {HR}",
                HR / 200 * 360, t["hand"])
        subdial(d, 85, t, [(0, "100"), (90, "25"), (180, ""), (270, "75")], f"{BATT}%",
                BATT / 100 * 360, GOLD)
        text(d, (C, C + 202 * K), "", 7, ink + (180,))
    else:
        for h in range(12):
            x, y = P(212, h * 30)
            d.ellipse([x - 2.2 * K, y - 2.2 * K, x + 2.2 * K, y + 2.2 * K], fill=(110, 110, 110, 255))
    # main hands
    hc = t["hand"] if not aod else (170, 170, 170)
    edge = (60, 64, 72) if sum(t["base"]) < 450 else (20, 24, 34)
    hand(d, (HOUR % 12 + MINUTE / 60) * 30, 122, 2.4, 4.6, hc, edge, aod)
    hand(d, MINUTE * 6, 204, 2.0, 0, hc, edge, aod)
    if not aod:
        d.ellipse([C - 7 * K, C - 7 * K, C + 7 * K, C + 7 * K], fill=hc + (255,), outline=edge + (255,), width=int(0.7 * K))
        d.ellipse([C - 2.5 * K, C - 2.5 * K, C + 2.5 * K, C + 2.5 * K], fill=edge + (255,))
    else:
        d.ellipse([C - 6 * K, C - 6 * K, C + 6 * K, C + 6 * K], outline=hc + (255,), width=int(1.6 * K))
    img = Image.alpha_composite(img, ov).resize((S, S), Image.LANCZOS).convert("RGB")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, S - 1, S - 1], fill=255)
    out = Image.new("RGB", (S, S), (0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out, mask


faces = []
for name, t in THEMES.items():
    f, mask = face(t)
    f.save(f"{OUT}/1930s-{name}.png")
    faces.append((f, name.replace("-", " ").title(), mask))
f, mask = face(THEMES["midnight-blue"], aod=True)
f.save(f"{OUT}/1930s-always-on.png")
faces.append((f, "Always-on", mask))

pad, lab = 34, 50
cols = 3
rows = math.ceil(len(faces) / cols)
sheet = Image.new("RGB", (pad + cols * (S + pad), pad + rows * (S + pad + lab)), (238, 234, 226))
sd = ImageDraw.Draw(sheet)
fl = ImageFont.truetype(FONT_NUM, 24)
for i, (f, label, mask) in enumerate(faces):
    x = pad + (i % cols) * (S + pad)
    y = pad + (i // cols) * (S + pad + lab)
    sd.ellipse([x - 9, y - 9, x + S + 8, y + S + 8], fill=(178, 182, 188))
    sd.ellipse([x - 3, y - 3, x + S + 2, y + S + 2], fill=(110, 114, 120))
    sheet.paste(f, (x, y), mask)
    sd.text((x + S / 2, y + S + 30), label, font=fl, fill=(50, 50, 55), anchor="mm")
sheet.save(f"{OUT}/1930s-overview.png")
print("ok")
