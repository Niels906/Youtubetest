# Aarde Watch Face Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Een Connect IQ watch face voor de Fenix 8 Pro AMOLED met analoge wijzers, 4 instelbare datavelden en een aardbol gecentreerd op de gebruiker met live dag/nacht-grens en stadslichten.

**Architecture:** Python-tools (`tools/`) renderen offline een raster van dag- en nachtbollen (392×392) als Connect IQ-resources. Het horloge (`source/`) kiest de bol voor de huidige locatie, berekent de zonnestand en stelt elke ≥4 minuten in een BufferedBitmap de bol samen (dag, dan nacht per 3-px-strook geclipt achter de −6°-grens, schemer-overlays). `onUpdate` tekent per minuut buffer, streepjes, velden en wijzers.

**Tech Stack:** Python 3 + numpy + Pillow + pytest (tools); Monkey C / Connect IQ SDK ≥ 7 (watch face).

**Spec:** `docs/superpowers/specs/2026-12-02-aarde-watchface-design.md`

## Global Constraints

- Scherm 454×454; bol diameter 392 px, gecentreerd (offset 31,31).
- Raster: lengte elke 15° (−180…165, 24 waarden); breedtebanden +60, +45, +30, +15, 0, −15, −30, −45. Terugschaalvolgorde bij te groot: banden +60,+40,+20,0,−20,−40 → lagere JPG-kwaliteit → lengte 20°.
- Schemerzone zonhoogte −6° … +4°; nachtbol getoond waar zonhoogte < −6°.
- Recompositie als andere rastercel of ≥ 4 minuten verstreken.
- Geen secondewijzer, geen `onPartialUpdate`, geen GPS aanzetten, geen webrequests.
- Velden: datum, hartslag, stappen, Body Battery, batterij %, zonsopkomst/-ondergang, temperatuur, calorieën, hoogte, meldingen. Standaard: boven datum, links hartslag, rechts stappen, onder batterij. Ontbrekende data → "--".
- Standaardlocatie 52,09 N / 5,12 O. Teksten in het Nederlands.
- Bronbeelden: `earth-blue-marble.jpg` en `earth-night.jpg` (4096×2048) uit npm-pakket `three-globe`; niet in git, gedownload door `tools/fetch_textures.sh`.
- Monkey C kan in de bouwomgeving niet gecompileerd worden; Monkey C-logica die rekent (zon, raster, terminator) krijgt een Python-tweeling met tests, en de Monkey C-versie volgt de Python-versie regel voor regel.

## Review Focus

1. Locatie op of over de datumgrens (lon 179,9 / −179,9) → kiest cel −180, niet crashen of lege bol. (Task 2 test)
2. Locatie poolwaarts van +60/−45 (Svalbard 78 N, Antarctica −75) → dichtstbijzijnde band. (Task 2 test)
3. Poolnacht/middernachtzon: rij waar hele strook nacht of hele strook dag is → interval leeg of vol, geen NaN. (Task 3 test)
4. Geen enkele locatiebron beschikbaar bij eerste start → standaardlocatie, bol zichtbaar. (Task 7 simulatorcheck)
5. Velden zonder data (geen hartslagsensor, geen weer, Body Battery null) → "--", geen crash. (Task 8 simulatorcheck)

---

### Task 1: Zonnestand (Python)

**Files:** Create `tools/sunpos.py`, `tools/tests/test_sunpos.py`, `tools/requirements.txt` (numpy, pillow, pytest)

**Interfaces:**
- Produces: `subsolar(t: datetime) -> tuple[float, float]` (lat°, lon° van subsolair punt, t in UTC); `sun_elevation(lat: float, lon: float, t: datetime) -> float` (graden).

- [ ] Step 1: tests:
  - `test_equinox`: `subsolar(datetime(2026,3,20,12,0))` → lat binnen ±0,6 van 0.
  - `test_solstice`: `subsolar(datetime(2026,6,21,12,0))[0]` binnen ±0,3 van 23,44; 2026-12-21 → −23,44.
  - `test_noon_lon`: lon van `subsolar(datetime(2026,12,2,12,0))` binnen ±0,5 van −2,7 (tijdvereffening +11 min).
  - `test_sunset_utrecht`: `sun_elevation(52.09, 5.12, t)` wisselt van teken tussen 15:20 en 15:35 UTC op 2026-12-02 (zonsondergang ~16:28 lokaal, refractie genegeerd).
- [ ] Step 2: `pytest tools/tests/test_sunpos.py -v` → FAIL (module ontbreekt).
- [ ] Step 3: implementeer met de NOAA-formules uit `mockups/mockup.py:subsolar`.
- [ ] Step 4: tests → PASS.
- [ ] Step 5: commit `feat(tools): sun position`.

### Task 2: Raster en bolrenderer (Python)

**Files:** Create `tools/grid.py`, `tools/globe.py`, `tools/fetch_textures.sh`, `tools/tests/test_grid.py`, `tools/tests/test_globe.py`; `.gitignore` += `tools/textures/`

**Interfaces:**
- Produces: `LAT_BANDS: list[int]`, `LON_STEP: int`, `nearest_cell(lat: float, lon: float) -> tuple[int, int]`; `cell_id(lat_c: int, lon_c: int, kind: str) -> str` → bv. `"G_N45_E015_D"` / `"G_S30_W120_N"` (kind "D"/"N"); `render_day(lat0, lon0, size=392) -> PIL.Image`; `render_night(lat0, lon0, size=392) -> PIL.Image`; `view_vectors(size) -> (px, py, pz, inside)` (genormaliseerde schijfcoördinaten, gedeeld met Task 3).

- [ ] Step 1: tests:
  - `test_nearest_cell_basic`: (52.09, 5.12) → (45, 0); (−33.9, 151.2) → (−30, 150).
  - `test_dateline`: (10, 179.9) → (15, −180); (10, −179.9) → (15, −180).
  - `test_poles`: (78, 15) → (60, 15); (−75, 0) → (−45, 0).
  - `test_cell_id`: `cell_id(-30, -120, "N") == "G_S30_W120_N"`, `cell_id(0, 0, "D") == "G_N00_E000_D"`.
  - `test_day_center_color`: `render_day(0, 20)` midden-pixel is land (Afrika: R>G>B niet blauw-dominant); `render_day(0, -30)` midden is oceaan (B > R).
  - `test_night_no_haze`: `render_night(72, -40)` (Groenland) — gemiddelde helderheid midden 40×40 < 12/255; `render_night(48.85, 2.35)` midden 20×20 heeft max-R > 120 (Parijs licht).
  - `test_corners_black`: hoekpixels van beide beelden zijn (0,0,0).
- [ ] Step 2: tests → FAIL.
- [ ] Step 3: implementeer; renderer = inverse orthografische projectie uit `mockups/mockup.py:render_globe` zonder zonbelichting, 2× supersampling + LANCZOS. Dag: `clip(dcol*1.15)**0.85`, randverduistering `0.75+0.25*pz`. Nacht: `city = clip((R-0.08)*1.9)**0.9 * [1,0.80,0.50]` + `dcol*0.07 + [0,0.006,0.025]`, zelfde randverduistering. `fetch_textures.sh` doet `npm pack three-globe` in een tijdelijke map en kopieert de twee jpg's naar `tools/textures/`. `nearest_cell` normaliseert lon naar [−180,180) en rondt af naar veelvoud van LON_STEP met wrap.
- [ ] Step 4: tests → PASS.
- [ ] Step 5: commit `feat(tools): globe grid and renderer`.

### Task 3: Terminator per strook (Python-referentie)

**Files:** Create `tools/terminator.py`, `tools/preview.py`, `tools/tests/test_terminator.py`

**Interfaces:**
- Consumes: `subsolar`, `view_vectors`.
- Produces: `night_interval(row_y: float, view_lat: float, view_lon: float, sun_lat: float, sun_lon: float, threshold_deg: float) -> tuple[float, float] | None` — x-interval in genormaliseerde schijfcoördinaten [−1,1] op hoogte `row_y` (y omhoog positief) waar zonhoogte < threshold; `None` = geen nacht; volledige koorde = hele rij nacht. `compose(day_img, night_img, view_lat, view_lon, t, strip=3) -> PIL.Image` (exacte nabootsing van horlogemethode). `preview.py <lat> <lon> <iso-utc> <out.png>` maakt volledige wijzerplaat-preview.

Algoritme (bepalend, door horloge 1-op-1 overgenomen): zon-eenheidsvector `s` in kijkframe (x rechts, y op, z naar kijker) via rotatie over view_lon en view_lat. Op rij y met koorde-halfbreedte `w = sqrt(1-y²)`, parametriseer `x = w cos t`, `z = w sin t`, t∈[0,π]. Zonhoogte-sinus `f(t) = s.x·w·cos t + s.z·w·sin t + s.y·y = A cos(t−φ) + C` met `A = w·hypot(s.x,s.z)`, `φ = atan2(s.z,s.x)`, `C = s.y·y`. Nacht ⇔ `f(t) < sin(threshold)`. Los `cos(t−φ) < (sin(thr)−C)/A` op; snijd met [0,π]; geef interval terug als x = w cos t (gesorteerd). Randen: A≈0 → hele rij of niets op basis van C.

- [ ] Step 1: tests:
  - `test_matches_pixels`: voor 3 scenario's (Utrecht 2026-12-02 12:10, 15:25, 20:40 UTC) en elke 7e rij: elke pixel op die rij met per-pixel zonhoogte < −6° ligt binnen het interval (tolerantie 1,5 px op schaal 196) en omgekeerd.
  - `test_polar_night_full_row`: view (60, 0), t=2026-12-21 00:00 → rij y=0,9 geeft hele koorde.
  - `test_midnight_sun_none`: view (60, 0), t=2026-06-21 12:00 → rij y=0,9 geeft `None`.
  - `test_no_nan`: rij y=±1,0 en y=0 → geen NaN.
  - `test_compose_close_to_reference`: `compose` vs per-pixel blend (mockup-methode) gemiddelde absolute fout < 8/255.
- [ ] Step 2: tests → FAIL.
- [ ] Step 3: implementeer. `compose`: dagbeeld; dan 4 schemerlagen voor drempels +4, +1.5, −1, −3.5 (elk zwart met alpha 45 over `night_interval(..., drempel)`); omdat de intervallen genest zijn, stapelen de lagen en wordt het richting −6° geleidelijk donkerder. Stem de alpha af op `test_compose_close_to_reference`; dan nachtbeeld geclipt op interval(−6°); dan atmosfeerrand (zie mockup) als boog alleen waar rand-zonhoogte > −8°.
- [ ] Step 4: tests → PASS; `python tools/preview.py 52.09 5.12 2026-12-02T15:25 /tmp/p.png` en visueel naast `mockups/mockup-zonsondergang.png` leggen.
- [ ] Step 5: commit `feat(tools): strip terminator and preview`.

### Task 4: Assetgenerator met groottebudget

**Files:** Create `tools/generate_assets.py`, `tools/tests/test_generate.py`; output `resources/drawables/globe/*.png`, `resources/drawables/globe.xml`, `source/GlobeIndex.mc`

**Interfaces:**
- Consumes: `LAT_BANDS`, `LON_STEP`, `cell_id`, `render_day`, `render_night`.
- Produces: resource-ID's `Rez.Drawables.G_..._D/_N`; `source/GlobeIndex.mc` met `function globeResource(latIdx as Number, lonIdx as Number, night as Boolean) as ResourceId` (gegenereerde switch/array) en constanten `GLOBE_LAT_BANDS as Array<Number>`, `GLOBE_LON_STEP as Number`. CLI: `python tools/generate_assets.py [--bands default|six] [--quality 80] [--lon-step 15] [--limit LAT,LON]`.

- [ ] Step 1: tests (met `--limit 45,0` om één cel te renderen in tmp-dir): XML bevat `<bitmap id="G_N45_E000_D" filename="globe/G_N45_E000_D.png" packingFormat="jpg" ...>`; GlobeIndex.mc bevat beide ID's; de generator print `TOTAL_BYTES=<n>`.
- [ ] Step 2: FAIL. Step 3: implementeer (alle 192 cellen × 2 standaard; voor de budgetschatting JPG in-memory opslaan op de gekozen kwaliteit en optellen). Step 4: PASS; volledige run, noteer totale grootte in `README.md`.
- [ ] Step 5: commit `feat(tools): asset generator` (gegenereerde PNG's niet committen; `.gitignore` += `resources/drawables/globe/`; wel `globe.xml` en `GlobeIndex.mc` committen zodat het project compileert na `generate_assets.py`).

### Task 5: Projectskelet, zon- en rastermodule (Monkey C)

**Files:** Create `manifest.xml`, `monkey.jungle`, `resources/strings/strings.xml`, `resources/properties.xml`, `resources/settings/settings.xml`, `resources/drawables/drawables.xml` (launcher-icoon), `source/AardeApp.mc`, `source/SunPos.mc`, `source/Grid.mc`, `source/tests/SunPosTest.mc`

**Interfaces:**
- Produces: `module SunPos { function subsolar(utcSec as Number) as Array<Float> /*[lat,lon]*/ }`; `module Grid { function nearestCell(lat as Float, lon as Float) as Array<Number> /*[latIdx, lonIdx]*/ }`; properties `Field0..Field3` (Number, enum van Task 8, standaard 0,1,2,4 voor boven/links/rechts/onder → datum, hartslag, stappen, batterij) en `HomeLat`/`HomeLon` (Float, 52.09/5.12).

- [ ] Step 1: `(:test)` functies die exact dezelfde waarden als Task 1/2-tests controleren (equinox, zonnewende, Utrecht→cel (45,0), datumgrens, polen).
- [ ] Step 2: implementeer; manifest type `watchface`, producten = Fenix 8 Pro-varianten (ID's opzoeken in SDK Manager; verwacht `fenix8pro47mm`, `fenix8pro51mm`), min API 5.0.0, permissions `Positioning`, `SensorHistory`, `UserProfile`, `ComplicationSubscriber` niet nodig.
- [ ] Step 3: gebruiker: `Monkey C: Run Tests` in VS Code → alle tests groen. (Niet in bouwomgeving uit te voeren; markeer als "ongeverifieerd" in commit-bericht.)
- [ ] Step 4: commit `feat: project skeleton, sun position and grid`.

### Task 6: Bolcompositie (Monkey C)

**Files:** Create `source/Terminator.mc`, `source/GlobeLayer.mc`

**Interfaces:**
- Consumes: `SunPos.subsolar`, `globeResource`, `Grid.nearestCell`.
- Produces: `module Terminator { function nightInterval(rowY as Float, viewLat as Float, viewLon as Float, sunLat as Float, sunLon as Float, thresholdDeg as Float) as Array<Float>? }` (zelfde algoritme als Task 3); `class GlobeLayer { function initialize(); function update(lat as Float, lon as Float, utcSec as Number) as Void /*hercomponeert alleen als cel anders of ≥240 s*/; function draw(dc as Dc) as Void /*tekent buffer op (31,31)*/ }`.

- [ ] Step 1: `(:test)` voor `nightInterval` met 3 rij-waarden uit Task 3 (verwachte getallen uit de Python-run in de test zetten).
- [ ] Step 2: implementeer. Buffer: `Graphics.createBufferedBitmap({:width=>392,:height=>392})` (ref bewaren, `.get()` bij tekenen). Laad dag/nacht-bitmaps alleen tijdens compositie en laat ze daarna los (geheugen). Per strook van 3 px: `setClip(x0, y, x1-x0, 3)` + `drawBitmap(0,0,night)`; schemer met `setFill(Graphics.createColor(alpha,0,0,0))` + `fillRectangle`; `clearClip()` aan het eind. Atmosfeerrand met `setPenWidth(3)` + `drawArc` in segmenten van 10°.
- [ ] Step 3: gebruiker draait simulator op 2026-12-02 16:25 Utrecht; screenshot vergelijkbaar met `mockups/mockup-zonsondergang.png`. Ook: "Simulation → Watch Face Diagnostics" toont gemiddelde uitvoertijd `onUpdate` < 30 ms zonder recompositie.
- [ ] Step 4: commit `feat: globe composition with live terminator`.

### Task 7: Locatie en hoofdweergave

**Files:** Create `source/LocationSource.mc`, `source/AardeView.mc`, `source/Hands.mc`

**Interfaces:**
- Consumes: `GlobeLayer`, properties `HomeLat/HomeLon`.
- Produces: `module LocationSource { function current() as Array<Float> /*[lat,lon] graden*/ }` — volgorde: `Activity.getActivityInfo().currentLocation` → `Weather.getCurrentConditions().observationLocationPosition` → `Storage.getValue("lastLoc")` → properties; slaat elke nieuwe bron-positie op onder `"lastLoc"`. `module Hands { function drawFilled(dc, hour as Number, min as Number) as Void; function drawOutline(dc, hour, min, shiftX as Number, shiftY as Number) as Void }` — vormen en maten uit `mockups/mockup.py:hand_poly` (uur: lengte 118, basis 9, tip 6, staart 22; minuut: 182, 7, 4, 26; middenstip r9 wit + r3 oranje #FF8C28).

- [ ] Step 1: implementeer `AardeView.onUpdate`: `GlobeLayer.update(...)`, `draw`, 60 uurstreepjes (stralen 214–226 major, 224–226 minor, 12-uur 206–226; kleuren als mockup), velden (Task 8, tot dan placeholder), `Hands.drawFilled`. `onEnterSleep`/`onExitSleep` zetten `isSleeping`; in slaap alleen `Hands.drawOutline` (pen 2, grijs #C8C8C8) met verschuiving `(minuut % 5) − 2` px in x en y als `System.getDeviceSettings().requiresBurnInProtection`.
- [ ] Step 2: gebruiker: simulator zonder GPS-data en zonder weer → Utrecht-bol zichtbaar (Review Focus 4); "Set Position" in simulator naar Sydney → bol springt naar (−30,150) bij volgende minuut; AOD-modus aan → alleen omtrekken, Burn-in-checker groen.
- [ ] Step 3: commit `feat: main view, hands, location and AOD`.

### Task 8: Datavelden en instellingen

**Files:** Create `source/Fields.mc`; Modify `resources/settings/settings.xml`, `resources/strings/strings.xml`, `source/AardeView.mc`

**Interfaces:**
- Produces: `module Fields { enum { DATE=0, HEART=1, STEPS=2, BODYBATT=3, BATTERY=4, SUN=5, TEMP=6, CALORIES=7, ALTITUDE=8, NOTIFS=9 } function value(kind as Number) as String; function label(kind as Number) as String; function color(kind as Number) as Number; function draw(dc, kind as Number, cx as Number, cy as Number) as Void }`. Posities: boven (227,112), links (118,227), rechts (336,227), onder (227,342); vlakje 104×56, radius 18, zwart alpha 120.

Labels/kleuren: DATE "wo 2"/"december" #96C8FF; HEART waarde/"♥ hartslag" #FF6E6E; STEPS met punt als duizendtal/"stappen" #82E696; BODYBATT/"body battery" #64B4FF; BATTERY "78%"/"batterij" #FFCD5A; SUN eerstvolgende "16:28"/"zon onder" of "zon op" #FFA050; TEMP "7°"/"temperatuur" #C8C8FF; CALORIES/"kcal" #FF9664; ALTITUDE "12 m"/"hoogte" #B4DCB4; NOTIFS/"meldingen" #DCDCDC. SUN gebruikt `Weather.getSunset/getSunrise` met de locatie van `LocationSource`.

- [ ] Step 1: implementeer; elke `value` vangt null af → "--" (Review Focus 5). Dagnamen/maanden Nederlands via `Gregorian.info(..., FORMAT_LONG)` taal van het horloge.
- [ ] Step 2: gebruiker: in simulator voor elk van de 10 types een veld zetten via "File → Edit Persistent Storage/Settings"; met sensordata uit → overal "--", geen crash.
- [ ] Step 3: commit `feat: configurable data fields`.

### Task 9: README en oplevering

**Files:** Modify `README.md`

- [ ] Step 1: Nederlands: wat het is (met mockup-afbeelding), vereisten (VS Code, Monkey C-extensie, Connect IQ SDK, Python 3, Node/npm), `tools/fetch_textures.sh` → `pip install -r tools/requirements.txt` → `python tools/generate_assets.py`, compileren, simulator, sideload via USB (`GARMIN/APPS`), instellingen in Garmin Connect, gemeten assetgrootte en wat te doen als de build te groot is (`--bands six`, `--quality 70`, `--lon-step 20`). NASA-bronvermelding.
- [ ] Step 2: `pytest tools/tests -v` → alles PASS.
- [ ] Step 3: commit `docs: README`.
