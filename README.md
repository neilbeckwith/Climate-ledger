# Climate Ledger — Three Domains, One Carbon Budget

A static web app: the whole climate system in one ledger — atmospheric
CO₂ from Mauna Loa and the global network, 1959–2025, and the global
temperature anomaly it drives; the ocean sink by basin; the land sink by
region; and the full set of 55 GCOS Essential Climate Variables across
all three domains — explained by the carbon budget identity, the
greenhouse effect and radiative forcing, and the four ocean pumps and
the land mechanisms behind the numbers.

**Live site:** [neilbeckwith.github.io/Climate-ledger](https://neilbeckwith.github.io/Climate-ledger/)

## What it shows

- **The active ledger (live counter)** — tonnes of CO₂ added to the air
  since the page opened, and a live running cumulative total since 1959.
  This spreads the latest observed annual growth (2025: +2.84 ppm
  globally, 22.12 GtCO₂/yr, about 702 tonnes a second) evenly across the
  year; it is an estimate, not a measurement.
- **The budget identity** — 2024: 11.79 = 7.92 (air) + 3.39 (ocean) +
  1.94 (land) + 0.22 (cement) − 1.69 (imbalance) GtC. Emissions,
  atmospheric growth, both sinks, cement carbonation and the published
  imbalance, so the account visibly closes.
- **Historic trend** — Mauna Loa CO₂ and the GISTEMP temperature anomaly
  on one chart, 1959–2025: CO₂ from 315.98 ppm to 427.35 ppm, temperature
  from near the 1951–1980 average to +1.19 °C. Record growth year 2024
  (+3.53 ppm at Mauna Loa); warmest year 2024 (+1.28 °C).
- **The ocean domain** — the 2024 sink of 3.39 GtC/yr (28.8% of
  emissions) split across 8 basins (Fay et al. 2024, Table 1): the
  Southern Ocean takes 0.88 PgC/yr, the North Atlantic 0.55 and the
  North Pacific 0.53, while the equatorial Pacific (−0.35) and equatorial
  Atlantic (−0.04) are net sources. Plus the four ocean pumps —
  solubility, biological, microbial and carbonate counter — and their
  synergistic coupling, in the Global ONCE framing.
- **The land domain** — the 2024 sink of 1.94 GtC/yr (16.5% of
  emissions) split across 10 RECCAP-2 regions, decadal mean 2015–2024
  (GCB 2025 Sect. 3.8.2 and Figure 15), with bookkeeping land-use
  emissions and DGVM and inventory net fluxes alongside. Values read
  from Figure 15 are flagged as chart-read on the page. Plus the land
  mechanisms: photosynthesis (~123 PgC/yr), respiration, soil carbon
  (~1,500 GtC), permafrost (~1,300 PgC), fire and land-use change.
- **The atmosphere domain** — the processes behind the numbers:
  emissions (11.79 GtC in 2024), the airborne fraction (42.3% mean
  since 1959, 67.2% in 2024), the greenhouse effect (CO₂ forcing
  +2.16 W/m² since 1750, doubling +3.93 W/m²), the land and ocean sinks,
  methane (1,935.95 ppb in 2025, +0.54 W/m²), aerosols (about
  −1.1 W/m², masking a third of the greenhouse warming), and the budget
  identity that has to close.
- **The forcing ledger** — effective radiative forcing 1750–2019 by agent
  (IPCC AR6): CO₂ +2.16, CH₄ +0.54, N₂O +0.21, halogens +0.41, ozone
  +0.47, aerosols −1.06, total anthropogenic +2.72 W/m².
- **Every year** — annual means 1959–2025: global and Mauna Loa CO₂,
  both growth rates, temperature anomaly and airborne fraction, sortable,
  with CSV download.
- **Compare decades** — three pickers, side by side. Growth averaged
  0.86 ppm/yr in the 1960s, 1.64 in the 1980s, 2.40 in the 2010s and 2.58
  in 2015–2024; temperature 0.03 °C below baseline in the 1960s, 0.98 °C
  above in 2015–2024.
- **Three domains, one budget** — 237.7 GtC added to the air 1959–2025
  (111.9 ppm), 43.1% of the 537.3 GtC humans emitted 1959–2024; the
  ocean took 27.2% and the land 22.0%. Since pre-industrial times CO₂
  is up 147.6 ppm (+53.1%) and CH₄ up 1,214 ppb.
- **GCOS Essential Climate Variables** — all 55 ECVs by domain and GCOS
  group (Atmosphere 16, Land 20, Ocean 19), with each variable's role in
  the ledger. The 2022 GCOS Implementation Plan (GCOS-244) listed 54
  ECVs; the live list shows 55, the addition being Anthropogenic water
  use — noted on the page.
- **CSV downloads** — annual series and decade table.

## Data

- CO₂: NOAA Global Monitoring Laboratory annual means — global
  425.63 ppm in 2025 (+2.84 ppm vs 2024), Mauna Loa 427.35 ppm (+2.74).
  Global series starts 1979; Mauna Loa starts 1959 (monthly from 1958).
  Latest monthly reading: October 2026 trend, 429.98 ppm.
- CH₄: NOAA GML global annual mean, 1,935.95 ppb in 2025 (+6.48 ppb),
  up from 722 ppb pre-industrial. Series starts 1984.
- Temperature: NASA GISTEMP v4 annual (J-D) anomaly vs 1951–1980,
  +1.19 °C in 2025; +1.41 °C warmer than the 1880–1899 mean. Warmest year
  2024 (+1.28 °C); 2025 is the second-warmest.
- Budget: Global Carbon Budget 2025 — 2024 emissions 11.79 GtC,
  atmospheric growth 7.92 GtC, land sink 1.94 GtC, ocean sink 3.39 GtC,
  airborne fraction 67.2% in 2024 (record), 42.3% mean 1959–2024. The
  budget series ends in 2024; 2025 budget quantities do not exist yet.
- Ocean basins: Fay et al. 2024, Table 1 (air–sea CO₂ flux by biome),
  carried verbatim from Ocean-ledger.
- Land regions: Friedlingstein et al. 2025, Sect. 3.8.2 and Figure 15
  (decadal-mean 2015–2024 land fluxes by RECCAP-2 region), carried
  verbatim from Terrestrial-ledger; values read from Figure 15 are
  flagged as chart-read.
- Forcing: IPCC AR6 WG1, Chapter 7 (effective radiative forcing
  1750–2019, central estimates).
- Variables: GCOS ECV list (gcos.wmo.int/en/essential-climate-variables),
  all three domains, accessed 2026-11-28 (last updated 20 Dec 2024).
- Ocean variables context: GOOS Essential Ocean Variables (Martín
  Míguez, Heslop et al. 2026, Front. Mar. Sci. 13:1737002, CC BY 4.0);
  Global ONCE Science Plan (Chief Scientist Nianzhi Jiao).

No values on this page are read from a chart, except the land-region
values marked "fig" in data.json, which were read from GCB 2025 Figure
15 to the nearest 0.05 GtC/yr and are flagged as chart-read on the page.
Every other figure is computed from a downloaded data file by
`scripts/fetch_data.py`, or is a cited paper value.

`data.json` is built by `scripts/fetch_data.py` from the NOAA GML trend
files, the NASA GISTEMP table and the Global Carbon Budget 2025
spreadsheet, with the ECV list, ocean basins and land regions carried
from the sibling ledgers' data.json files (see the provenance comments
in the script). Re-run it to refresh the data when a new Global Carbon
Budget is published or the annual means are updated. Note: the ICOS
download endpoint stalls in this sandbox (connection hangs before any
bytes arrive), so the GCB spreadsheet in this folder is the identical
file (same SHA-256) already fetched from that URL by the sibling
Terrestrial-ledger build; the script reuses it when present and only
attempts the download when it is missing. Sources are credited in the
captions on the page and in the Methods section.

## Run locally

```bash
cd climate-ledger
python3 -m http.server 8000
# open http://127.0.0.1:8000/
```

No build step, no dependencies. `index.html` + `styles.css` + `app.js` + `data.json`.

## Deploy

- **GitHub Pages:** publish this folder as-is to a new public repo
  (`Climate-ledger`) with Pages enabled. A workflow like the
  carbon-ledge one (`.github/workflows/deploy-pages.yml`) can publish it
  on push.
- **Any static host** (Vercel, Netlify, etc.): publish this folder as-is.

This repo is not created yet — build locally, present to Neil, push only
after he approves that specific push.
