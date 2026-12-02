# 1930's minimalist — Garmin Connect IQ watch face

Analog watch face for round AMOLED Garmin watches: sunburst dial in five colours,
two data subdials, a date window and a text field at 9 o'clock — all configurable.

![overview](mockups/1930s-overview.png)

## Folder layout

| Path | What |
|---|---|
| `manifest.xml`, `monkey.jungle` | Connect IQ project |
| `source/` | Monkey C code (`MinimalistView.mc` is the main drawing code) |
| `resources/` | strings, settings, properties, launcher icon |
| `resources-round-NxN/` | dial textures and fonts per screen size (generated, committed) |
| `tools/make_assets.py` | regenerates `resources-round-*` (Python) |
| `mockups/` | design mockups and the script that renders them |

## 1. Install the tools on the Mac (one time)

1. **VS Code** — download from https://code.visualstudio.com and drag it to Applications.
2. **Java** — the Connect IQ compiler needs it. Easiest: install
   [Temurin 17](https://adoptium.net) (macOS .pkg), or with Homebrew `brew install --cask temurin@17`.
3. **Connect IQ SDK Manager** — https://developer.garmin.com/connect-iq/sdk/ →
   download the macOS version, open the .dmg, drag *SDK Manager* to Applications and start it.
   - Sign in with your Garmin account.
   - Tab **SDK**: download the newest SDK and click **Use as active SDK**.
   - Tab **Devices**: download at least *fenix 8 47mm*, *Venu 2S* (360 px), *vívoactive 5* (390 px)
     and *Forerunner 265* (416 px) to test each screen size. Download all devices in
     `manifest.xml` before you build for the store.
4. **Monkey C extension** — in VS Code: Extensions (`Cmd+Shift+X`) → search *Monkey C* (by Garmin) → Install.
5. **Developer key** — VS Code `Cmd+Shift+P` → *Monkey C: Generate a Developer Key* →
   save it somewhere safe (e.g. `~/garmin/developer_key`). **Keep a backup: store updates
   must be signed with the same key.**
6. Verify: `Cmd+Shift+P` → *Monkey C: Verify Installation* — should report everything OK.

## 2. Run in the simulator

1. VS Code → *File → Open Folder…* → choose `~/Youtubetest/1930s-minimalist`.
2. `Cmd+Shift+P` → *Monkey C: Run* (or press F5) → pick a device, e.g. *fenix847mm*.
   The simulator opens and shows the watch face.
3. Useful simulator menus:
   - *File → Edit Persistent Storage → Edit Application.Properties data* — change theme and fields.
   - *Settings → Display Mode → Always On* (or *Settings → Low Power Mode*) — check always-on.
   - *File → View Watchface Diagnostics* — check update time and burn-in.
   - *Simulation → Activity Data / Sensor data* — fake heart rate, steps, etc.
4. Tests: `Cmd+Shift+P` → *Monkey C: Run Tests*.

If the compiler complains about a product ID in `manifest.xml`, check the exact ID in the
SDK Manager (Devices tab) and correct or remove it.

## 3. Put it on your own watch

`Cmd+Shift+P` → *Monkey C: Build for Device* → pick your watch → a `.prg` file is created.
Connect the watch with USB, copy the `.prg` into `GARMIN/APPS/` on the watch
(on a Mac use *OpenMTP* or *Android File Transfer* if the watch does not show in Finder),
disconnect, and select the face on the watch.

## 4. Publish in the Connect IQ Store

1. `Cmd+Shift+P` → *Monkey C: Export Project* → creates a `.iq` file.
2. Go to https://apps.garmin.com/developer → *Upload an app* → upload the `.iq`.
3. Store listing (suggestion):
   - **Name:** 1930's minimalist
   - **EN:** *A clean, 1930s-inspired analog dial with a sunburst finish in five colours.
     Two subdials and a text field show the data you choose: heart rate, battery, Body Battery,
     steps, stress, VO2 max, sunrise/sunset and more. Battery-friendly always-on mode.*
   - **NL:** *Een strakke analoge wijzerplaat in 1930's stijl met sunburst-afwerking in vijf kleuren.
     Twee subwijzers en een tekstveld tonen de gegevens die jij kiest: hartslag, batterij, Body
     Battery, stappen, stress, VO2 max, zonsopkomst/-ondergang en meer. Zuinige always-on-stand.*
   - Screenshots: take them from the simulator (*File → Save Screenshot*), one per colour.
   - Do not mention or show any watch brand in the listing.

## Regenerating assets (optional)

Only needed if you change textures or fonts:

```bash
cd 1930s-minimalist
python3 -m pip install -r tools/requirements.txt
python3 tools/make_assets.py .
python3 -m pytest tools
```

The fonts use *Inter* (SIL Open Font License); on the Mac install it from https://rsms.me/inter/
and adjust `FONT_FILE` paths at the top of `tools/make_assets.py`.
