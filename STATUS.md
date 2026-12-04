# Projectstatus (gepauzeerd op 4 december 2026)

Alles staat op GitHub, branch `claude/garmin-watch-face-earth-qew9hy`.

## 1. "1930's minimalist" watch face — `1930s-minimalist/`

**Status: werkt in de simulator, klaar om naar de Connect IQ Store te gaan.**

Getest in de simulator: fenix 8 Pro (454 px) en Forerunner 265 (416 px); alle 5 kleuren
(o.a. midnight blue en sand), always-on, en de datavelden hartslag, batterij, VO2 max, stress
en temperatuur.

**Waar je verder gaat:**
1. Op de Mac: `cd ~/Youtubetest && git checkout 1930s-minimalist/manifest.xml && git pull`
   (zet de apparatenlijst terug naar de goede lijst van 21 ronde AMOLED-horloges;
   de lokale lijst van 67 horloges met MIP-modellen liet de export mislukken).
2. VS Code: `Cmd+Shift+P` → *Monkey C: Export Project* → `.iq`-bestand.
3. Screenshots per kleur maken in de simulator (*File → Save Screenshot*).
4. Uploaden via https://apps.garmin.com/developer/upload — tekst voor de store staat in
   `1930s-minimalist/README.md` (sectie 4).

Belangrijk: bewaar `~/Youtubetest/developer_key` veilig (back-up!). Het staat in `.gitignore`
en gaat dus niet naar GitHub. Store-updates moeten altijd met dezelfde sleutel.

Documenten: ontwerp `docs/superpowers/specs/2026-12-02-1930s-minimalist-design.md`,
plan `docs/superpowers/plans/2026-12-02-1930s-minimalist.md`.

## 2. "Aarde" watch face (aarde met dag/nacht-grens) — gepauzeerd

**Status: ontwerp en bouwplan goedgekeurd, nog niet gebouwd.** Mockups staan in `mockups/`.

Documenten: ontwerp `docs/superpowers/specs/2026-12-02-aarde-watchface-design.md`,
plan `docs/superpowers/plans/2026-12-02-aarde-watchface.md`.

Verder gaan: open Claude Code in `~/Youtubetest` op de Mac en vraag
"Bouw het plan in docs/superpowers/plans/2026-12-02-aarde-watchface.md".
