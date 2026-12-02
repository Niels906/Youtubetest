"""Mockup of the Earth watch face (454x454, Fenix 8 Pro AMOLED)."""
import math, sys, datetime as dt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX = sys.argv[1]
OUT = sys.argv[2]
S = 454          # screen size
SS = 2           # supersampling
N = S * SS
R_GLOBE = 196    # globe radius (screen px)

day = np.asarray(Image.open(f"{TEX}/earth-blue-marble.jpg").convert("RGB"), dtype=np.float32) / 255
night = np.asarray(Image.open(f"{TEX}/earth-night.jpg").convert("RGB"), dtype=np.float32) / 255
TH, TW, _ = day.shape

FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_L = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def subsolar(t):
    """Subsolar lat/lon (deg) for a UTC datetime (NOAA approximation)."""
    doy = t.timetuple().tm_yday
    hr = t.hour + t.minute / 60
    g = 2 * math.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lon = -15 * (hr - 12 + eot / 60)
    return math.degrees(decl), lon


def render_globe(lat0, lon0, t_utc):
    r = R_GLOBE * SS
    c = N / 2
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    px = (x + 0.5 - c) / r
    py = -(y + 0.5 - c) / r
    rho2 = px * px + py * py
    inside = rho2 <= 1
    pz = np.sqrt(np.clip(1 - rho2, 0, 1))
    # inverse orthographic: view vector -> lat/lon
    p0, l0 = math.radians(lat0), math.radians(lon0)
    lat = np.arcsin(np.clip(pz * math.sin(p0) + py * math.cos(p0), -1, 1))
    lon = l0 + np.arctan2(px, pz * math.cos(p0) - py * math.sin(p0))
    u = ((lon / (2 * math.pi) + 0.5) % 1) * (TW - 1)
    v = (0.5 - lat / math.pi) * (TH - 1)
    ui, vi = u.astype(int), np.clip(v.astype(int), 0, TH - 1)
    dcol = day[vi, ui]
    ncol = night[vi, ui]
    # sun elevation at each point
    slat, slon = map(math.radians, subsolar(t_utc))
    cosz = (np.sin(lat) * math.sin(slat) + np.cos(lat) * math.cos(slat) * np.cos(lon - slon))
    elev = np.degrees(np.arcsin(np.clip(cosz, -1, 1)))
    # day factor: soft twilight from -6 deg (night) to +4 deg (day)
    k = np.clip((elev + 6) / 10, 0, 1)
    k = k * k * (3 - 2 * k)
    light = 0.80 + 0.35 * np.clip(np.sin(np.radians(np.clip(elev, 0, 90))) ** 0.5, 0, 1)
    dlit = np.clip(dcol * light[..., None] * 1.15, 0, 1) ** 0.85
    # city lights: warm tint, boosted, only in night side
    red = ncol[..., 0:1]
    city = np.clip((red - 0.08) * 1.9, 0, 1) ** 0.9 * np.array([1.0, 0.80, 0.50])
    nbase = dcol * 0.07 + np.array([0.0, 0.006, 0.025])  # faint continents
    ncol2 = np.clip(nbase + city, 0, 1)
    col = dlit * k[..., None] + ncol2 * (1 - k[..., None])
    # limb darkening + atmosphere
    limb = 0.75 + 0.25 * pz
    col = col * limb[..., None]
    img = np.zeros((N, N, 3), np.float32)
    img[inside] = col[inside]
    # atmosphere glow ring (day side only)
    rho = np.sqrt(rho2)
    ring = np.exp(-((rho - 1.0) / 0.018) ** 2) * (rho > 0.97)
    # sun direction for ring brightness: approx using elevation at limb point
    # compute lat/lon at limb point along same direction
    nx, ny = px / np.maximum(rho, 1e-6), py / np.maximum(rho, 1e-6)
    latl = np.arcsin(np.clip(ny * math.cos(p0), -1, 1))
    lonl = l0 + np.arctan2(nx, -ny * math.sin(p0))
    cl = np.sin(latl) * math.sin(slat) + np.cos(latl) * math.cos(slat) * np.cos(lonl - slon)
    rk = np.clip((cl + 0.15) / 0.4, 0, 1)
    img += (ring * rk)[..., None] * np.array([0.35, 0.6, 1.0]) * 0.9
    img = np.clip(img, 0, 1)
    out = Image.fromarray((img * 255).astype(np.uint8)).resize((S, S), Image.LANCZOS)
    return out


def hand_poly(cx, cy, ang, length, w_base, w_tip, tail):
    a = math.radians(ang)
    dx, dy = math.sin(a), -math.cos(a)
    nx, ny = -dy, dx
    tx, ty = cx - dx * tail, cy - dy * tail
    hx, hy = cx + dx * length, cy + dy * length
    return [(tx + nx * w_base, ty + ny * w_base), (hx + nx * w_tip, hy + ny * w_tip),
            (hx + dx * w_tip * 1.2, hy + dy * w_tip * 1.2),
            (hx - nx * w_tip, hy - ny * w_tip), (tx - nx * w_base, ty - ny * w_base)]


def draw_face(globe, local, fields, aod=False):
    W = S * 4
    img = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    if not aod:
        img.paste(globe.resize((W, W), Image.LANCZOS).convert("RGBA"), (0, 0))
    ov = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    c = W / 2
    sc = 4
    # hour ticks in the black ring around the globe
    if not aod:
        for i in range(60):
            a = math.radians(i * 6)
            major = i % 5 == 0
            r1 = (224 if not major else 214) * sc
            r2 = 226 * sc
            if i == 0:
                r1 = 206 * sc
            w = (3 if major else 1) * sc
            col = (255, 255, 255, 230) if major else (180, 190, 200, 120)
            d.line([(c + math.sin(a) * r1, c - math.cos(a) * r1),
                    (c + math.sin(a) * r2, c - math.cos(a) * r2)], fill=col, width=int(w))
        # data fields
        f_val = ImageFont.truetype(FONT, 26 * sc)
        f_lab = ImageFont.truetype(FONT_L, 13 * sc)
        pos = {"top": (c, 112 * sc), "bottom": (c, 342 * sc),
               "left": (118 * sc, c), "right": (336 * sc, c)}
        for key, (val, lab, colr) in fields.items():
            x, y = pos[key]
            bw, bh = 104 * sc, 56 * sc
            d.rounded_rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2],
                                radius=18 * sc, fill=(0, 0, 0, 120))
            d.text((x, y - 6 * sc), val, font=f_val, fill=(255, 255, 255, 255), anchor="mm")
            d.text((x, y + 17 * sc), lab, font=f_lab, fill=colr, anchor="mm")
    # hands
    h, m = local.hour % 12, local.minute
    ah = (h + m / 60) * 30
    am = m * 6
    for ang, ln, wb, wt, tail in [(ah, 118, 9, 6, 22), (am, 182, 7, 4, 26)]:
        poly = [(px * sc + 0, py * sc) for px, py in hand_poly(S / 2, S / 2, ang, ln, wb, wt, tail)]
        if aod:
            d.polygon(poly, outline=(200, 200, 200, 255), width=2 * sc)
        else:
            # shadow
            sh = [(px + 3 * sc, py + 4 * sc) for px, py in poly]
            d.polygon(sh, fill=(0, 0, 0, 110))
            d.polygon(poly, fill=(250, 250, 250, 255), outline=(20, 20, 20, 255), width=int(1.5 * sc))
    if not aod:
        d.ellipse([c - 9 * sc, c - 9 * sc, c + 9 * sc, c + 9 * sc], fill=(250, 250, 250, 255),
                  outline=(20, 20, 20, 255), width=2 * sc)
        d.ellipse([c - 3 * sc, c - 3 * sc, c + 3 * sc, c + 3 * sc], fill=(255, 140, 40, 255))
    else:
        d.ellipse([c - 7 * sc, c - 7 * sc, c + 7 * sc, c + 7 * sc], outline=(200, 200, 200, 255), width=2 * sc)
    img = Image.alpha_composite(img, ov)
    img = img.resize((S, S), Image.LANCZOS)
    # round mask (watch screen)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, S - 1, S - 1], fill=255)
    outimg = Image.new("RGB", (S, S), (0, 0, 0))
    outimg.paste(img.convert("RGB"), (0, 0), mask)
    return outimg


LAT, LON = 52.09, 5.12  # Utrecht
FIELDS = {
    "top": ("wo 2", "december", (150, 200, 255, 255)),
    "left": ("62", "♥ hartslag", (255, 110, 110, 255)),
    "right": ("8.432", "stappen", (130, 230, 150, 255)),
    "bottom": ("78%", "batterij", (255, 205, 90, 255)),
}
scenes = [
    ("13:10", dt.datetime(2026, 12, 2, 12, 10), "Middag"),
    ("16:25", dt.datetime(2026, 12, 2, 15, 25), "Zonsondergang"),
    ("21:40", dt.datetime(2026, 12, 2, 20, 40), "Avond"),
]
panels = []
for name, t_utc, label in scenes:
    local = t_utc + dt.timedelta(hours=1)
    g = render_globe(LAT, LON, t_utc)
    face = draw_face(g, local, FIELDS)
    face.save(f"{OUT}/mockup-{label.lower()}.png")
    panels.append((face, f"{label} · {name}"))
aod = draw_face(None, dt.datetime(2026, 12, 2, 21, 40), FIELDS, aod=True)
aod.save(f"{OUT}/mockup-always-on.png")
panels.append((aod, "Always-on · 21:40"))

# contact sheet
pad, lab_h = 30, 50
sheet = Image.new("RGB", (pad + len(panels) * (S + pad), S + 2 * pad + lab_h), (28, 30, 34))
sd = ImageDraw.Draw(sheet)
fl = ImageFont.truetype(FONT, 24)
for i, (p, lab) in enumerate(panels):
    x = pad + i * (S + pad)
    sd.ellipse([x - 6, pad - 6, x + S + 5, pad + S + 5], fill=(60, 62, 66))
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    sheet.paste(p, (x, pad), m)
    sd.text((x + S / 2, pad + S + 32), lab, font=fl, fill=(230, 230, 230), anchor="mm")
sheet.save(f"{OUT}/mockup-overzicht.png")
print("ok")
