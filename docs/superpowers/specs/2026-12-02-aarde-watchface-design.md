# Ontwerp: "Aarde" watch face voor Garmin Fenix 8 Pro (AMOLED)

Datum: 2026-12-02 · Status: ter goedkeuring

## Doel en waarom

Een analoge watch face waarop je de aarde ziet zoals vanaf de maan: een
beeldvullende bol met echte satellietkleuren, met **jouw locatie in het midden**
en de **echte dag/nacht-grens** die eroverheen schuift. Gaat bij jou de zon onder,
dan schuift de schaduw over het midden ("verduistering") en gaan de stadslichten
aan. Daarbovenop: analoge wijzers en 4 datavelden. Het moet mooi zijn en
energiezuinig.

Referentie-uiterlijk: `mockups/mockup-overzicht.png` (goedgekeurd door de
gebruiker als richting).

## Doelen

- Analoge klok: uur- en minuutwijzer, wit met dunne zwarte rand en zachte schaduw,
  oranje stip in het midden. Uurstreepjes in de zwarte ring rond de bol.
- Aardbol (diameter 392 px op 454×454 scherm) met satellietbeeld (NASA Blue
  Marble) aan de dagkant en stadslichten (NASA Black Marble) aan de nachtkant.
- Echte zonnestand (datum + UTC-tijd) bepaalt de dag/nacht-grens, met zachte
  schemerzone (zonhoogte −6° … +4°). Dunne blauwe atmosfeerrand aan de dagkant.
- Locatie volgt de gebruiker: de bol die het dichtst bij de laatst bekende positie
  ligt, wordt getoond.
- 4 datavelden (boven, links, rechts, onder), per veld instelbaar via de Garmin
  Connect-app. Keuzes: datum, hartslag, stappen, Body Battery, batterij %,
  zonsopkomst/-ondergang (eerstvolgende), temperatuur, calorieën, hoogte,
  meldingen. Standaard: boven datum, links hartslag, rechts stappen, onder
  batterij. Waarde groot + klein gekleurd label, op half-doorzichtig donker vlakje.
- Always-on (AOD): alleen de omtrekken van de wijzers (en middenring) op zwart.
- Zuinig: geen secondewijzer, één update per minuut; zware tekenwerk maar eens
  per paar minuten.

## Niet-doelen

- Geen secondewijzer.
- Geen zelf GPS aanzetten; geen internet/webrequests; geen wolken, maan of
  sterren.
- In eerste instantie alleen Fenix 8 Pro AMOLED (47 mm en 51 mm, beide 454×454).
  Andere 454×454 AMOLED-modellen (Fenix 8 AMOLED, Epix Pro) kunnen later goedkoop
  worden toegevoegd; MIP-horloges niet.

## Anti-doelen (mislukt, ook als het technisch werkt)

- Merkbaar hoger batterijverbruik dan een gewone Garmin-watch face.
- Haperen/vertraging bij pols omhoog.
- Een harde, lelijke lijn als dag/nacht-grens, of grijze "spook"-vlekken aan de
  nachtkant.
- Afgekeurd door Garmin vanwege inbranden (AOD-regels).

## Randvoorwaarden

- Connect IQ (Monkey C). Monkey C is te traag om de bol per pixel te berekenen
  (454² ≈ 206.000 pixels); dus beelden vooraf maken.
- AMOLED AOD-regels: maximaal ~10% van de pixels aan, geen statische grote
  vlakken.
- Bronbeelden: NASA Blue Marble (dag) en Black Marble (nacht), 4096×2048,
  publiek domein (verkregen via npm-pakket `three-globe`).
- Bouwen/testen in de Garmin-simulator gebeurt op de computer van de gebruiker
  (Garmin-servers en accountlogin zijn niet bereikbaar vanuit de bouwomgeving).

## Aanpakken (overwogen)

- **A. Vooraf gemaakte bollen, schaduw live op het horloge — GEKOZEN.**
  Een set bollen (dag + nacht) per raster van posities; het horloge kiest de
  dichtstbijzijnde en legt per minuut de nachtversie over het deel achter de
  dag/nacht-grens. Snel, zuinig, mooi. Nadeel: je staat tot ~7,5° naast het
  midden, en de watch face wordt groot.
- B. Horloge rekent de bol zelf uit een platte kaart. Exact midden en klein, maar
  traag, geheugenintensief, minder scherp en risico op afbreken door Garmin.
- C. Beelden via de telefoon downloaden. Afgevallen: afhankelijk van verbinding
  en server, kost extra batterij.

Gebruiker koos A.

## Ontwerp

### 1. Beeldgenerator (Python, offline, in repo: `tools/`)

- Rendert orthografische bollen (inverse projectie zoals in `mockups/mockup.py`)
  met 2× supersampling, verkleind naar 392×392.
- Raster: lengtegraad elke 15° (24 standen); breedtebanden met middelpunten
  +60, +45, +30, +15, 0, −15, −30, −45 (8). Max. afwijking ~7,5°.
- Per positie twee beelden:
  - **dag**: Blue Marble met lichte gammacorrectie en randverduistering
    (zonder zonbelichting — die doet het horloge).
  - **nacht**: stadslichten uit het rode kanaal van Black Marble (warme tint),
    plus de continenten op ~7% helderheid. Grijze ijs/land-waas wordt zo
    weggefilterd.
- Buiten de bol: zwart (de cirkel wordt op het horloge niet gemaskeerd; de
  beelden zijn zelf al rond met zwarte hoeken).
- Uitvoer naar `resources/drawables/globe/` plus een gegenereerd
  `drawables.xml` met ID's `G_<lat>_<lon>_D` / `_N`.
- **Groottebudget**: de generator rapporteert de totale grootte. Compressie via
  Connect IQ `packingFormat="jpg"` (kwaliteit instelbaar). Past het niet in de
  limiet van de Fenix 8 Pro, dan in deze volgorde terugschalen: breedtebanden
  naar 6 (+60,+40,+20,0,−20,−40), daarna JPG-kwaliteit, daarna lengte naar 20°.
  Resultaat vastleggen in de README.

### 2. Watch face (Monkey C, `source/`)

- **Locatie**, in volgorde van voorkeur:
  1. `Activity.getActivityInfo().currentLocation` (laatste GPS-fix),
  2. `Weather.getCurrentConditions().observationLocationPosition` (komt via de
     telefoon, kost geen GPS),
  3. laatst opgeslagen positie (`Application.Storage`),
  4. standaardlocatie uit instellingen (standaard Utrecht 52,09 N / 5,12 O).
  Nieuwe positie wordt opgeslagen. De bolkeuze verandert alleen als je een
  andere rastercel in komt.
- **Zonnestand**: NOAA-benadering (declinatie + tijdvereffening) → subsolair
  punt (breedte, lengte). Zelfde formule als de mockup.
- **Samenstellen** in een `BufferedBitmap` van 392×392 (via
  `Graphics.createBufferedBitmap`, graphics-pool), opnieuw opbouwen als:
  andere bol gekozen, of ≥ 4 minuten verstreken (grens verschuift 1° per 4 min).
  - Teken eerst de **dag**bol volledig.
  - Daarna per horizontale strook van 3 px: bereken analytisch waar op die rij de
    zonhoogte gelijk is aan −6° (de nachtgrens) en teken de **nacht**bol met
    `setClip` alleen over het nachtdeel van de strook.
  - Schemerzone: over het daggedeelte per strook een paar smalle overlay-banden
    (zonhoogte −6…+4° in 4 stappen) met half-doorzichtig zwart
    (`Graphics.createColor` met alpha), donkerder richting nacht.
  - Dunne atmosfeerrand: boogsegmenten in blauw met alpha, alleen aan de dagkant.
- **Per minuut (`onUpdate`)**: buffer tekenen, uurstreepjes, datavelden,
  wijzers. Geen `onPartialUpdate`.
- **AOD (`onEnterSleep`)**: buffer niet tekenen; alleen wijzeromtrekken (2 px)
  en middenring; positie elke minuut een paar pixels verschuiven tegen inbranden
  als het apparaat `requiresBurnInProtection` meldt.
- **Datavelden**: één klasse per veldtype met `value()` en `label()`; ontbrekende
  data toont "--". Iconen als kleine tekens/gekleurde labels, zoals in de mockup.
- **Instellingen** (`resources/settings`): 4 lijsten voor de velden +
  standaardlocatie (breedte/lengte).

### 3. Testen

- Python (`tools/tests`): zonnestand tegen bekende waarden (bijv. equinox/zonne-
  wende, zonsondergangstijd Utrecht ±3 min), terminatorberekening per rij tegen
  de per-pixel referentie uit de mockup, rasterkeuze voor randgevallen
  (datumgrens 180°, polen).
- Monkey C unit tests (`(:test)`) voor zonnestand en rasterkeuze, uit te voeren
  in de simulator door de gebruiker.
- Visuele check: de generator maakt ook een "preview" van horloge-resultaat
  (Python-implementatie van exact dezelfde strookmethode) om met de mockup te
  vergelijken.

### 4. Oplevering

- Projectstructuur voor VS Code + Monkey C-extensie (`manifest.xml`,
  `monkey.jungle`, `resources/`, `source/`, `tools/`).
- `README.md` (Nederlands): beelden genereren, compileren, in simulator testen,
  op horloge zetten (sideload via USB), en optioneel publiceren.

## Aan de bouwer overgelaten

- Exacte Connect IQ device-ID's van de Fenix 8 Pro-varianten en het minimale
  API-niveau (controleren in de SDK Manager).
- Precieze JPG-kwaliteit en uiteindelijke rasterdichtheid binnen het budget.
- Fijnafstelling van kleuren, lettertypes (systeemfonts van het horloge) en
  wijzervorm, zolang het lijkt op de mockup.

## Keuzes die Claude zelf maakte (te controleren)

- Raster 15° × 8 breedtebanden, met terugschaalvolgorde.
- Schemerzone −6° … +4°; herberekening elke 4 minuten.
- Locatievolgorde met weer-locatie van de telefoon als zuinige tussenstap.
- Standaardlocatie Utrecht.
- Alleen Fenix 8 Pro als doelapparaat in de eerste versie.
