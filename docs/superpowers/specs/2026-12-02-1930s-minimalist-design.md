# Design: "1930's minimalist" Garmin watch face

Date: 2026-12-02 · Status: awaiting user approval

## Intent

An analog Connect IQ watch face, to be published in the Garmin Connect IQ
Store, inspired by a classic 1930s-style two-register chronograph dial
(reference photo supplied by the user): dark sunburst dial, Arabic numerals
with a dot at each hour, a fine dotted minute ring, slim silver lancet hands,
two guilloché subdials (top and bottom) and a date window at 3. The design's
existing features carry user-selectable data, so the dial stays clean while
every element is useful.

Approved look: `1930s-minimalist/mockups/1930s-overview.png` and
`1930s-minimalist/mockups/1930s-midnight-blue.png` (rendered by
`1930s-minimalist/mockups/mockup.py`; the script is the reference for all
geometry, sizes and colours at 454 px).

## Goals

- Store-ready watch face named **1930's minimalist**.
- Supports **all round AMOLED** Garmin watches (screen sizes 360, 390, 416, 454).
- Five colour themes, selectable in settings:
  midnight blue (default, as in the photo), black, forest green, burgundy, sand
  (sand = light dial with dark numerals and dark hands). Gold accent
  (#D6A22C) for the bottom subdial hand on all themes.
- Four data spots, each user-selectable in settings:
  | Spot | Default | Rendering |
  |---|---|---|
  | Top subdial | Heart rate | hand on 0–200 scale (200 at top, 50 right, 150 left); value "♥ 64" at bottom of subdial |
  | Bottom subdial | Battery % | gold hand on 0–100 scale (100 at top, 25 right, 75 left); value "78%" at bottom of subdial |
  | Date window at 3 | Day of month | dark number in white window |
  | Text at 9 | VO2 max | two lines: label "VO2 MAX" (letter-spaced) / value "52 ml/kg/min" |
- Hands: slim silver shafts with a rounded lancet swelling near the tip (as in
  the reference photo); no seconds hand.
- No brand or product name on the dial.

## Non-goals

- No MIP (64-colour) watches, no rectangular watches.
- No seconds hand, no animations, no web requests, no GPS use.
- No name text on the dial.

## Anti-goals

- Any trademark from the reference watch (brand name, model name, city text,
  logo) on the dial or in the store listing.
- Visible "spokes" or banding in the sunburst; muddy sand theme.
- Noticeably higher battery use than a stock Garmin face; rejection by the
  store for AMOLED burn-in rules.

## Approaches considered

- **A. One grey sunburst texture per screen size, tinted per theme on the
  watch — CHOSEN by user.** Small download, instant theme switching, matches
  the mockup. Needs `Dc.drawBitmap2` with `:tintColor` (Connect IQ ≥ 4.2.1;
  all target devices have it). If a theme (most likely sand) tints poorly, that
  theme gets its own pre-rendered texture.
- B. Pre-rendered background per theme × screen size (~20–30 images). Full
  control, but large download and every new colour costs one image per size.
- C. Sunburst drawn from ~90 vector wedges. No images, but visible spokes and
  no brushed texture.

## Design

### Background texture (offline, Python)

- Generator `1930s-minimalist/tools/make_textures.py` renders, per screen
  size, a greyscale PNG containing: sunburst sheen (two soft lobes, axis −40°),
  fine radial brushing, radial vignette, and the two subdial guilloché discs
  (concentric rings) — same formulas as `mockup.py:dial_background`, but in
  luminance only. Output `resources-round-<size>x<size>/drawables/dial.png`.
- Tint behaviour of `:tintColor` must be checked in the simulator in the first
  task (multiply is assumed). The generator's brightness range is then tuned so
  `texture × theme colour` reproduces the mockup colours. Fallback: per-theme
  texture for any theme that does not match.

### Watch face (Monkey C)

- Project root `1930s-minimalist/` (own `manifest.xml`, `monkey.jungle`).
- Layout uses proportions of screen radius R (all mockup numbers are at
  R = 227 and scale by R/227): minute dots r=214, hour dots r=212 (radius
  4.2), numerals r=186 (size 27 → nearest system/custom font), subdials at
  y = ±85 with radius 60, date window centre x=+140 (30×34), text field
  centre x=−112, y = −10/+12.
- Numerals: a custom bitmap font (Inter Medium) generated per screen size via
  the SDK font tools or a pre-rendered BMFont, so the look matches the
  mockup; small labels use a smaller custom font.
- **Static layer cached**: texture + dots + numerals + subdial rings/ticks/
  scale labels are drawn once into a `BufferedBitmap` (re-made only when the
  theme or settings change). `onUpdate` (once per minute) draws the cache,
  the four data values, subdial hands and the main hands.
- **Always-on**: black background; outline-only main hands (pen ~1.6 px at
  454) in grey #AAAAAA, 12 small hour dots in #6E6E6E; shift a few pixels each
  minute when `requiresBurnInProtection` is set.
- **Data fields**:
  - Gauge sources (subdials): heart rate (0–200), battery %, Body Battery %,
    steps % of goal, stress (0–100), floors % of goal, active minutes % of
    weekly goal, none. Missing data: hand hidden, value "--".
  - Text sources (spot at 9): VO2 max (running, falling back to cycling),
    heart rate, resting heart rate, steps, calories, altitude, next sunrise/
    sunset, temperature, notifications, battery, Body Battery, none.
  - Window sources: day of month (default), weekday abbreviation, none.
- **Settings** (Garmin Connect app): Theme, Top subdial, Bottom subdial, Date
  window, Text at 9.

### Store package

- Launcher icon, 3–5 store screenshots (one per theme, from the simulator),
  description in English (and Dutch), noting that the design is an original
  1930s-style tribute — no reference to the inspiring brand.

### Testing

- Python tests for the texture generator (size, greyscale, subdial discs at
  correct positions).
- Monkey C `(:test)` functions for value→angle mapping of every gauge source
  and for "--" on missing data.
- Simulator checks on one device per screen size (360, 390, 416, 454), each
  theme, AOD mode with the burn-in checker, and Watch Face Diagnostics for
  update time.

## Left to the builder

- Exact list of Connect IQ device IDs (round AMOLED, CIQ ≥ 4.2.1) — pick from
  the SDK Manager.
- Font generation method for numerals.
- Exact tint tuning per theme.

## Calls made by Claude (please check)

- Default theme midnight blue; gold accent fixed for all themes.
- Gauge scales: heart rate 0–200 full circle (user confirmed), percentages
  0–100 full circle.
- Window and text-spot option lists as above.
- Store listing in English with a Dutch translation.
