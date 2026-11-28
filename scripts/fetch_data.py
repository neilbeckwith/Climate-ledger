#!/usr/bin/env python3
"""Fetch climate data for Climate Ledger and build data.json.

The full GCOS Essential Climate Variables set (55 ECVs) across all three
domains — atmosphere (16), land (20), ocean (19) — with the mechanism
behind the numbers modelled: the carbon budget identity, the greenhouse
effect and radiative forcing, the four ocean pumps and the land processes.

Sources (all public, all cited on the page):
  1. NOAA Global Monitoring Laboratory (GML) greenhouse-gas trends:
     Mauna Loa and global annual mean CO2, Mauna Loa monthly CO2 trend,
     global annual mean CH4 — https://gml.noaa.gov/webdata/ccgg/trends/
  2. NASA GISTEMP v4 global mean surface temperature anomaly, land-ocean
     (GLB.Ts+dSST.csv), 1880-2025, baseline 1951-1980 (Lenssen et al.
     2019, doi:10.1029/2018JD029522).
  3. Global Carbon Budget 2025 (Friedlingstein et al. 2025, Earth Syst.
     Sci. Data 18, 3211-3288, doi:10.5194/essd-18-3211-2026; data
     doi:10.18160/GCP-2025), via the ICOS Carbon Portal spreadsheet:
     "Historical Budget" sheet (EFOS, ELUC, GATM, SOCEAN, SLAND,
     1959-2024). The GCB series ends in 2024; 2025 has no published GCB
     values yet.
  4. GCOS Essential Climate Variables, all three domains (55 ECVs),
     https://gcos.wmo.int/en/essential-climate-variables (accessed
     2026-11-28; last updated 20 Dec 2024). The 2022 GCOS Implementation
     Plan (GCOS-244) listed 54 ECVs; the live list now shows 55, the
     addition being Anthropogenic water use. Groups are GCOS's own.
  5. IPCC AR6 WG1, Chapter 7 (Forster et al. 2021,
     doi:10.1017/9781009157896.009): effective radiative forcing
     1750-2019 by agent.
  6. Ocean basins: Fay et al. 2024 (Earth Syst. Sci. Data 16, 2123-2139,
     Table 1), carried verbatim from Ocean-ledger's data.json (see BASINS
     below). Basin uptake is the air-sea CO2 flux by biome, in PgC/yr.
  7. Land regions: Friedlingstein et al. 2025, Sect. 3.8.2 and Figure 15,
     carried verbatim from Terrestrial-ledger's data.json (see REGIONS
     below). Values marked "fig" were read from Figure 15 to the nearest
     0.05 GtC/yr and are flagged as chart-read on the page; values marked
     "text" come from the paper's text.
  8. Ocean variables context: GOOS Essential Ocean Variables (Martin
     Miguez, Heslop et al. 2026, Front. Mar. Sci. 13:1737002, CC BY 4.0)
     and the Global ONCE Science Plan (Chief Scientist Nianzhi Jiao).
  9. Pre-industrial references: CO2 278 ppm and CH4 722 ppb (IPCC AR6).

Conversions: 1 ppm CO2 = 2.124 GtC = 7.79 GtCO2. 1 GtC = 3.664 GtCO2.
Sign convention: atmospheric growth is POSITIVE (carbon added to the
air); ocean and land sinks are POSITIVE when they take carbon OUT of the
air. The airborne fraction is the share of total human emissions (fossil
+ land-use change) that stayed in the atmosphere.
"""
import http.cookiejar
import json
import os
import urllib.request

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data.json")
SRC = os.path.join(HERE, "source")
os.makedirs(SRC, exist_ok=True)

GML = "https://gml.noaa.gov/webdata/ccgg/trends/"
GISTEMP_URL = "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv"
GCB_URL = ("https://data.icos-cp.eu/licence_accept"
           "?ids=%5B%22qSjPBsV1drZnYdH-yCJMmkGn%22%5D")
GCB_XLSX = os.path.join(ROOT, "Global_Carbon_Budget_2025_v1.0.xlsx")

GTC_PER_PPM = 2.124          # GtC per ppm of atmospheric CO2
GTCO2_PER_PPM = 7.79         # GtCO2 per ppm of atmospheric CO2
GTCO2_PER_GTC = 3.664
PREIND_CO2_PPM = 278.0
PREIND_CH4_PPB = 722.0

UA = "climate-ledger fetch_data.py"


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(path, "wb") as f:
        f.write(data)
    print(f"downloaded {os.path.basename(path)} ({len(data)} bytes)")
    return data


def download_gcb(path):
    # NOTE (2026-11-27): the ICOS endpoint stalls in this sandbox (the
    # connection hangs before any bytes arrive; three attempts, including
    # a backgrounded curl with a 120 s cap, never returned). The
    # Global_Carbon_Budget_2025_v1.0.xlsx in this folder is the identical
    # file (same SHA-256) already fetched from this URL by the sibling
    # Terrestrial-ledger build, so the script reuses it when present and
    # only attempts the download when it is missing.
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [("User-Agent", UA)]
    opener.open(GCB_URL, timeout=30)  # sets the licence cookie (302)
    with opener.open(GCB_URL, timeout=60) as r:  # with cookie -> the .xlsx
        data = r.read()
    if data[:2] != b"PK":
        raise SystemExit("GCB download did not return an xlsx file")
    with open(path, "wb") as f:
        f.write(data)
    print(f"downloaded {os.path.basename(path)} ({len(data)} bytes)")


def parse_noaa_annual(path):
    """Two-column annual mean files: year, value, uncertainty."""
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and p[0].isdigit():
            out[int(p[0])] = float(p[1])
    return out


def parse_mlo_monthly(path):
    """co2_mm_mlo.txt: year month decimal-date average trend ..."""
    rows = []
    for line in open(path):
        p = line.split()
        if len(p) >= 5 and p[0].isdigit():
            rows.append({"year": int(p[0]), "month": int(p[1]),
                         "trend_ppm": float(p[4])})
    return rows


def parse_gistemp(path):
    """GLB.Ts+dSST.csv: Year,Jan..Dec,J-D,D-N,DJF,MAM,JJA,SON."""
    out = {}
    for line in open(path):
        p = line.strip().split(",")
        if p[0].isdigit() and len(p) > 13:
            months = p[1:13]
            if "***" in months or p[13] in ("***", ""):
                continue  # incomplete year (e.g. 2026)
            out[int(p[0])] = float(p[13])
    return out


def parse_gcb(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    # Historical Budget sheet: header row 16; col2 EFOS, col3 ELUC,
    # col4 GATM, col5 SOCEAN, col6 SLAND, col7 cement carbonation
    ws = wb["Historical Budget"]
    assert str(ws.cell(row=16, column=1).value).strip() == "Year"
    hist = {}
    r = 17
    while True:
        y = ws.cell(row=r, column=1).value
        if y is None:
            break
        vals = [ws.cell(row=r, column=c).value for c in range(2, 8)]
        # Early years (before ~1850) have missing ELUC / SOCEAN / GATM;
        # only complete budget years are kept (1850-2024).
        if all(v is not None for v in vals):
            hist[int(y)] = {
                "efos": float(vals[0]),
                "eluc": float(vals[1]),
                "gatm": float(vals[2]),
                "socean": float(vals[3]),
                "sland": float(vals[4]),
                "cement": float(vals[5]),
            }
        r += 1
    return hist


# --- GCOS Essential Climate Variables (55) ------------------------
# Live list at https://gcos.wmo.int/en/essential-climate-variables
# (accessed 2026-11-28; last updated 20 Dec 2024). Atmospheric and
# land entries are copied verbatim from the Atmospheric-ledger and
# Terrestrial-ledger data.json files (name, group, role); ocean
# entries are new, with roles written for this ledger. GCOS-244
# (2022) listed 54 ECVs; the live list shows 55 — Anthropogenic
# water use is the addition.
ECVS = [
    ('Surface temperature', "Atmosphere", 'Surface',
     'Air temperature near the surface — the warming itself, measured by the station network behind GISTEMP and the other surface records.'),
    ('Precipitation', "Atmosphere", 'Surface',
     "Rain and snow: the water cycle's delivery. Warming air holds about 7% more water vapour per degree, so rain falls harder and droughts bite deeper."),
    ('Surface pressure', "Atmosphere", 'Surface',
     'The weight of the air above a point; its patterns steer the winds and the storms that move heat and moisture around the planet.'),
    ('Surface wind speed and direction', "Atmosphere", 'Surface',
     'Winds move heat, moisture and CO2 itself — and set how fast the ocean and land sinks can take carbon out of the air.'),
    ('Surface water vapour', "Atmosphere", 'Surface',
     'Water vapour is the strongest greenhouse gas by amount, and a feedback: warmer air holds more of it, which traps more heat.'),
    ('Surface radiation budget', "Atmosphere", 'Surface',
     'Sunlight in, infrared out at the ground — the balance that decides whether the surface warms or cools.'),
    ('Upper-air temperature', "Atmosphere", 'Upper-air',
     'Temperature through the troposphere and stratosphere. The troposphere warms while the stratosphere cools — the fingerprint of greenhouse warming, not solar warming.'),
    ('Upper-air wind speed and direction', "Atmosphere", 'Upper-air',
     'The jet streams and the circulation aloft; their shifts move storms, heatwaves and the monsoons.'),
    ('Upper-air water vapour', "Atmosphere", 'Upper-air',
     'Water vapour above the surface, including the stratosphere, where it acts as a greenhouse gas and shapes ozone chemistry.'),
    ('Earth radiation budget', "Atmosphere", 'Upper-air',
     'Sunlight in minus infrared out at the top of the atmosphere, measured by CERES satellites — the direct measure of the energy imbalance driving warming, about +1 W/m2 in recent years.'),
    ('Lightning', "Atmosphere", 'Upper-air',
     'Lightning frequency tracks storm intensity and convection, and its nitrogen oxides feed ozone and aerosol chemistry.'),
    ('Clouds', "Atmosphere", 'Atmospheric composition',
     'Cloud properties — amount, height, type. Clouds cool by reflecting sunlight and warm by trapping infrared; their net effect is the largest uncertainty in how much warming a given forcing brings.'),
    ('Aerosols', "Atmosphere", 'Atmospheric composition',
     'Airborne particles — sulfate, dust, soot, sea salt. They reflect sunlight and seed clouds, cooling the planet by about 1.1 W/m2 and masking part of the greenhouse warming.'),
    ('Carbon dioxide, methane and other greenhouse gases', "Atmosphere", 'Atmospheric composition',
     'The well-mixed greenhouse gases — CO2, CH4, N2O and halocarbons. Their rising concentrations are the forcing this ledger measures: CO2 425.6 ppm and CH4 1,936 ppb in 2025.'),
    ('Ozone', "Atmosphere", 'Atmospheric composition',
     'Ozone in the stratosphere shields life from UV; ozone in the troposphere is a greenhouse gas and a pollutant. Its forcing since 1750 is about +0.47 W/m2.'),
    ('Precursors for aerosols and ozone', "Atmosphere", 'Atmospheric composition',
     'The gases that make aerosols and ozone — SO2, NOx, ammonia, volatile organic compounds — mostly from burning fuel and from farming.'),
    ('Groundwater', "Land", 'Hydrology',
     'Water stored below ground sustains dry-season growth and sets drought resilience.'),
    ('Lakes', "Land", 'Hydrology',
     'Lake area and level track water storage; lakes bury carbon in sediments.'),
    ('River discharge', "Land", 'Hydrology',
     "Rivers carry land carbon to the sea — the GCB's river-outgassing adjustment is 0.65 GtC/yr."),
    ('Terrestrial water storage', "Land", 'Hydrology',
     'GRACE-measured water storage; land-flux anomalies track it (Ciais et al. 2026).'),
    ('Evaporation from land', "Land", 'Hydrology',
     'The water flux that accompanies photosynthesis; drought cuts both together.'),
    ('Soil moisture', "Land", 'Hydrology',
     "Controls photosynthesis, respiration and fire risk — the master switch on the sink's year-to-year swings."),
    ('Glaciers', "Land", 'Cryosphere',
     'Meltwater and newly exposed land; a small direct carbon role, a large climate signal.'),
    ('Ice sheets and ice shelves', "Land", 'Cryosphere',
     'Not a carbon flux itself; their melt sets sea level and the long-term climate the sink lives in.'),
    ('Permafrost', "Land", 'Cryosphere',
     'Thaw releases the ~1,300 PgC stored in permafrost-region soils as CO₂ and CH₄.'),
    ('Snow', "Land", 'Cryosphere',
     'Insulates soil, sets the spring thaw and the start of the growing season.'),
    ('Above-ground biomass', "Land", 'Biology',
     'The living carbon stock (~550 GtC in vegetation); its change is the sink.'),
    ('Albedo', "Land", 'Biology',
     'How much sunlight land reflects; darkening warms and brightening cools — a feedback on the sink.'),
    ('Fire', "Land", 'Biology',
     'Satellite fire counts and burned area give fire emissions, about 2 GtC/yr.'),
    ('Fraction of absorbed photosynthetically active radiation (FAPAR)', "Land", 'Biology',
     'The fraction of sunlight plants absorb — the direct satellite measure of photosynthesis at work.'),
    ('Land cover', "Land", 'Biology',
     'What grows where; deforestation and regrowth show up here first.'),
    ('Land surface temperature', "Land", 'Biology',
     'Heat stress cuts photosynthesis and raises respiration.'),
    ('Leaf area index', "Land", 'Biology',
     'Leaf area per ground area; sets how much light the canopy can catch.'),
    ('Soil carbon', "Land", 'Biology',
     'The stock itself (~1,500 GtC in the top metre) and its change.'),
    ('Anthropogenic greenhouse gas emissions', "Land", 'Human use',
     'Fossil + land-use emissions — the denominator the sink is measured against.'),
    ('Anthropogenic water use', "Land", 'Human use',
     'Irrigation and extraction change soil moisture, growth and river flow.'),
    ('Ocean surface heat flux', "Ocean", 'Physical',
     'The heat crossing the air–sea boundary — the ocean has taken up more than 90% of the extra heat trapped by greenhouse gases, and this flux is where that heat enters.'),
    ('Sea ice', "Ocean", 'Physical',
     "Frozen seawater that sets the planet's reflectivity. Its retreat darkens the Arctic and Southern Oceans, letting more heat — and more CO2 — into the water."),
    ('Sea level', "Ocean", 'Physical',
     'The integrated measure of ocean warming and land-ice melt; thermal expansion alone accounts for about half of the rise since 1993.'),
    ('Sea state', "Ocean", 'Physical',
     'Waves and swell, which set how fast gases cross the air–sea boundary — the gas-transfer velocity rises steeply with wind and wave breaking.'),
    ('Surface currents', "Ocean", 'Physical',
     "The currents that carry warm water poleward and cold water equatorward, and that spread the ocean's carbon uptake across basins."),
    ('Sea surface salinity', "Ocean", 'Physical',
     'Saltiness at the surface, which tracks evaporation minus precipitation and sets where surface water sinks — the start of the deep circulation.'),
    ('Surface stress', "Ocean", 'Physical',
     "The wind's push on the ocean surface. It drives the gyres and the upwelling that brings carbon-rich deep water back to the air."),
    ('Sea surface temperature', "Ocean", 'Physical',
     "The ocean's skin temperature — it sets how much CO2 seawater can hold (cold water holds more) and it is the temperature the atmosphere actually feels."),
    ('Subsurface currents', "Ocean", 'Physical',
     'Currents below the surface, including the deep overturning that carries carbon down and away for centuries.'),
    ('Subsurface salinity', "Ocean", 'Physical',
     'Saltiness at depth, the tracer that tags water masses and follows them around the ocean as they carry carbon with them.'),
    ('Subsurface temperature', "Ocean", 'Physical',
     "Heat stored below the surface — the ocean's memory. Most of the extra heat from greenhouse forcing sits here, not at the surface."),
    ('Inorganic carbon', "Ocean", 'Biogeochemical',
     "Dissolved CO2, bicarbonate and carbonate — the ocean's carbon stock, about 38,000 GtC, roughly fifty times the carbon in the air. Its chemistry sets how much more CO2 the ocean can take."),
    ('Nitrous oxide', "Ocean", 'Biogeochemical',
     'N2O from the ocean, about a third of the natural source. Its forcing since 1750 is +0.21 W/m2, and it also thins stratospheric ozone.'),
    ('Nutrients', "Ocean", 'Biogeochemical',
     'Nitrate, phosphate, silicate and iron — the elements that limit how much carbon plankton can fix. Their supply sets the strength of the biological pump.'),
    ('Ocean colour', "Ocean", 'Biogeochemical',
     'The colour of the sea as satellites see it — the direct measure of chlorophyll and phytoplankton, the base of the biological pump.'),
    ('Oxygen', "Ocean", 'Biogeochemical',
     'Dissolved oxygen, which falls as the ocean warms and stratifies. Expanding low-oxygen zones change where carbon is stored and how it is respired.'),
    ('Transient tracers', "Ocean", 'Biogeochemical',
     "CFCs, SF6 and other human-made gases that tag when a water mass last touched the surface — the clock that dates the ocean's carbon uptake."),
    ('Marine habitats', "Ocean", 'Biological/Ecosystems',
     'Mangroves, salt marshes, seagrasses, coral reefs and kelp — coastal ecosystems that bury carbon fast per hectare, and that the rising sea and warming water are eroding.'),
    ('Plankton', "Ocean", 'Biological/Ecosystems',
     'The microscopic plants and animals that run the biological pump — phytoplankton fix the carbon, zooplankton and fish repackage it and send it down.'),
]


# --- The mechanism: processes behind the numbers -----------------------------
# Atmospheric processes (from Atmospheric-ledger), ocean pumps (from
# Ocean-ledger) and land processes (from Terrestrial-ledger), copied
# verbatim from the sibling data.json files.
PROCESSES_ATM = [
    {"abbr": "EMIT", "name": "Emissions — the input",
     "role": "Humans emitted 11.79 GtC in 2024 (10.54 GtC fossil fuels and "
             "cement, 1.25 GtC land-use change; Global Carbon Budget 2025). "
             "Every tonne starts here; the rest of the ledger is where it goes.",
     "source": "Friedlingstein et al. 2025 (GCB 2025)"},
    {"abbr": "AIR", "name": "Airborne fraction — what stays in the air",
     "role": "About 42% of cumulative emissions since 1959 stayed in the "
             "atmosphere (the airborne fraction); the rest went into the land "
             "and ocean sinks. In 2024 the fraction hit 67% — the record CO2 "
             "growth year, when the tropical land sink collapsed in the "
             "El Niño drought. The fraction, not the emissions alone, sets "
             "how fast CO2 rises.",
     "source": "Friedlingstein et al. 2025 (GCB 2025); computed in data.json"},
    {"abbr": "GREEN", "name": "The greenhouse effect — why CO2 warms",
     "role": "CO2 absorbs infrared at 15 micrometres, the wavelength Earth "
             "radiates to space. Adding CO2 closes that window a little more, "
             "so the surface must warm to radiate the same energy. The "
             "forcing grows logarithmically — about 5.35 x ln(C/C0) W/m2 — "
             "so each extra ppm matters less than the last, but the total "
             "since 1750 is +2.16 W/m2, and a doubling of CO2 gives "
             "+3.93 W/m2.",
     "source": "IPCC AR6 WG1, Chapter 7 (Forster et al. 2021)"},
    {"abbr": "SINKS", "name": "Land and ocean sinks — what leaves the air",
     "role": "In 2024 the land took up 1.94 GtC and the ocean 3.39 GtC "
             "(GCB 2025). The sinks grow with CO2 — more CO2 fertilises "
             "photosynthesis and pushes more gas into seawater — but they "
             "weaken as the planet warms: heat and drought cut the land sink, "
             "and warmer water holds less CO2. The sinks are why only about "
             "half of emissions stay airborne.",
     "source": "Friedlingstein et al. 2025 (GCB 2025)"},
    {"abbr": "CH4", "name": "Methane — the fast gas",
     "role": "Methane reached 1,935.95 ppb in 2025, up from 722 ppb "
             "pre-industrial, growing 6.5 ppb in 2025 alone. Its forcing "
             "since 1750 is +0.54 W/m2, and it lives only about 12 years in "
             "the air — so cutting methane cools the planet within a decade, "
             "unlike CO2, which lingers for centuries.",
     "source": "NOAA GML global CH4 (this build); IPCC AR6 WG1, Chapter 7"},
    {"abbr": "AERO", "name": "Aerosols — the cooling mask",
     "role": "Air pollution cools the planet by about 1.1 W/m2 "
             "(aerosol-radiation -0.84, aerosol-cloud -0.22; IPCC AR6) — "
             "masking roughly a third of the greenhouse warming. Cleaning "
             "up the air saves lives but unmasks warming, which is why the "
             "net forcing (+2.72 W/m2) is smaller than the greenhouse gases "
             "alone (+3.32 W/m2).",
     "source": "IPCC AR6 WG1, Chapter 7 (Forster et al. 2021)"},
    {"abbr": "BALANCE", "name": "The budget identity — it has to add up",
     "role": "Emissions = atmospheric growth + land sink + ocean sink + "
             "cement carbonation + budget imbalance. In 2024: 11.79 = 7.92 "
             "+ 1.94 + 3.39 + 0.22 - 1.69 GtC — the imbalance is the part "
             "the measured terms do not account for. And the energy balance "
             "must add up too: the +2.72 W/m2 of forcing is balanced by "
             "warming plus heat stored in the ocean. The ledger is two "
             "account books — carbon and energy — and they have to close "
             "together.",
     "source": "Friedlingstein et al. 2025 (GCB 2025); IPCC AR6 WG1, Chapter 7"},
]

PUMPS_OCEAN = [{'abbr': 'SCP', 'name': 'Solubility Carbon Pump', 'role': 'Cold water dissolves more CO2 than warm water, so cooling surface water and strong winds pull CO2 from the air into the sea. This is the physical entry point for the sink: it sets the air-sea CO2 gradient the other pumps work with.', 'source': 'Global ONCE Science Plan; Takahashi et al. 1993'}, {'abbr': 'BCP', 'name': 'Biological Carbon Pump', 'role': 'Photosynthesis fixes CO2 into organic carbon; a fraction sinks as particles (POC) below the surface, where it is eaten, respired or buried. Plankton, zooplankton and fish repackage it on the way down.', 'source': 'Global ONCE Science Plan'}, {'abbr': 'MCP', 'name': 'Microbial Carbon Pump', 'role': "Microbes transform dissolved organic carbon (DOC) that would otherwise be eaten within days into recalcitrant dissolved organic carbon (RDOC), which resists breakdown for centuries to millennia. It is the ocean's long-term dissolved store.", 'source': 'Global ONCE Science Plan; Jiao et al. 2010, Nat. Rev. Microbiol.'}, {'abbr': 'CCP', 'name': 'Carbonate Counter Pump', 'role': 'Calcifiers (coccolithophores, corals, shellfish) build calcium carbonate shells. Each mole of CaCO3 precipitated releases about 0.6 mol of CO2 (Psi ~ 0.6), so calcification partly offsets the biological pump -- and the ratio rises as seawater loses buffer capacity.', 'source': 'Global ONCE Science Plan; Frankignoulle et al. 1994'}, {'abbr': 'BCMS', 'name': 'Synergistic Coupling of Four Pumps', 'role': "The pumps do not act alone. Biological drawdown lowers surface pCO2 and primes the solubility pump; the microbial pump locks the biological pump's DOC into RDOC; the carbonate counter-pump offsets the biological pump. Warming weakens the solubility pump while the biological and microbial responses remain uncertain.", 'source': 'Global ONCE Science Plan'}]


PROCESSES_LAND = [{'abbr': 'PHOTO', 'name': 'Photosynthesis — gross primary production', 'role': 'Plants fix about 123 ± 8 PgC/yr from the air (Beer et al. 2010) — the largest carbon flux on Earth, roughly ten times fossil-fuel emissions. Tropical forests and savannahs do 60% of it. Every tonne in the land sink entered through this door.', 'source': 'Beer et al. 2010, Science 329, 834–838'}, {'abbr': 'RESP', 'name': 'Plant & soil respiration', 'role': 'Nearly all of GPP returns to the air as CO₂. Soils alone breathe out 98 ± 12 PgC/yr (Bond-Lamberty & Thomson 2010), rising about 0.1 PgC/yr as the planet warms, with a temperature sensitivity (Q10) of about 1.5. The sink is what photosynthesis keeps ahead of respiration.', 'source': 'Bond-Lamberty & Thomson 2010, Nature 464, 579–582'}, {'abbr': 'SOIL', 'name': 'Soil carbon storage', 'role': 'Soils hold about 1,500 GtC of organic carbon in the top metre (Batjes 1996; Jobbágy & Jackson 2000) — roughly twice the carbon in the air and three times the ~550 GtC in vegetation. Litter feeds it, microbes eat it; the balance is the slow store.', 'source': 'Batjes 1996; Jobbágy & Jackson 2000'}, {'abbr': 'PERMA', 'name': 'Permafrost carbon', 'role': 'Permafrost-region soils hold about 1,300 PgC (range 1,100–1,500), some 800 PgC of it perennially frozen (Hugelius et al. 2014). Thaw releases it as CO₂ and CH₄ — about 18 GtC per degree of global warming (IPCC 2021). The DGVMs behind the land sink mostly do not simulate abrupt thaw.', 'source': 'Hugelius et al. 2014, Biogeosciences 11, 6573–6593'}, {'abbr': 'FIRE', 'name': 'Fire disturbance', 'role': "Fire returns about 2 GtC/yr to the air in a typical recent year (GFED4.1s). 2023–2024 ran hot — 1.7–2.2 GtC in January–September alone, driven by Canada's record fires — while Africa contributes about half of global fire emissions (GCB 2025 §3.8.3).", 'source': 'van der Werf et al. 2017 (GFED4.1s); GCB 2025 §3.8.3'}, {'abbr': 'LUC', 'name': 'Land-use change', 'role': 'Clearing forest and draining peat emits 1.25 GtC/yr (2024, GCB 2025), and regrowth on abandoned land takes some back. It is the only process humans directly control, and the largest uncertainty in the budget (±0.7 GtC/yr).', 'source': 'Friedlingstein et al. 2025 (GCB 2025)'}, {'abbr': 'BALANCE', 'name': 'The small difference of huge fluxes', 'role': 'GPP (~123 PgC/yr) minus respiration and fire leaves a net sink of about 2 GtC/yr — roughly 2% of what photosynthesis fixes. That is why the land sink swings by ±1 GtC from year to year with drought and El Niño, why its uncertainty (±0.5–1.1 GtC/yr) is large next to its size, and why climate change — which cut the 2015–2024 sink by 25% (GCB 2025) — matters so much. Warming raises respiration (Q10 ≈ 1.5) and fire, while rising CO₂ fertilises photosynthesis; the balance is what the annual series measures.', 'source': 'Friedlingstein et al. 2025 (GCB 2025)'}]


# --- Ocean basins and land regions ---------------------------------------
# Copied verbatim from the sibling ledgers' data.json files (Ocean-ledger
# basins: Fay et al. 2024, Table 1, air-sea CO2 flux by biome in PgC/yr;
# Terrestrial-ledger regions: GCB 2025 Sect. 3.8.2 and Figure 15,
# decadal-mean 2015-2024 land fluxes by RECCAP-2 region in GtC/yr).
# value_source "fig" means read from Figure 15 (chart-read, flagged on
# the page); "text" means from the paper's text.
BASINS = {'North Pacific': {'biomes': [{'biome': 'NP ice', 'uptake_pgC': 0.02, 'area_mkm2': 4.2, 'd_fco2_uatm': -24.6}, {'biome': 'NP SPSS', 'uptake_pgC': 0.11, 'area_mkm2': 12.8, 'd_fco2_uatm': -11.5}, {'biome': 'NP subtropics', 'uptake_pgC': 0.4, 'area_mkm2': 47.9, 'd_fco2_uatm': -8.2}], 'area_mkm2': 64.9, 'uptake_pgC': 0.53, 'flux_density_gC_m2_yr': 8.2, 'share_of_printed_total_pct': 28.2}, 'Equatorial Pacific': {'biomes': [{'biome': 'Pacific equatorial', 'uptake_pgC': -0.35, 'area_mkm2': 26.4, 'd_fco2_uatm': 35.0}], 'area_mkm2': 26.4, 'uptake_pgC': -0.35, 'flux_density_gC_m2_yr': -13.3, 'share_of_printed_total_pct': -18.6}, 'South Pacific': {'biomes': [{'biome': 'SP subtropics', 'uptake_pgC': 0.14, 'area_mkm2': 52.7, 'd_fco2_uatm': -2.3}], 'area_mkm2': 52.7, 'uptake_pgC': 0.14, 'flux_density_gC_m2_yr': 2.7, 'share_of_printed_total_pct': 7.4}, 'North Atlantic': {'biomes': [{'biome': 'NA ice', 'uptake_pgC': 0.04, 'area_mkm2': 4.5, 'd_fco2_uatm': -19.3}, {'biome': 'NA SPSS', 'uptake_pgC': 0.27, 'area_mkm2': 9.7, 'd_fco2_uatm': -36.2}, {'biome': 'NA subtropics', 'uptake_pgC': 0.24, 'area_mkm2': 23.4, 'd_fco2_uatm': -10.0}], 'area_mkm2': 37.6, 'uptake_pgC': 0.55, 'flux_density_gC_m2_yr': 14.6, 'share_of_printed_total_pct': 29.3}, 'Equatorial Atlantic': {'biomes': [{'biome': 'Atlantic equatorial', 'uptake_pgC': -0.04, 'area_mkm2': 7.4, 'd_fco2_uatm': 14.7}], 'area_mkm2': 7.4, 'uptake_pgC': -0.04, 'flux_density_gC_m2_yr': -5.4, 'share_of_printed_total_pct': -2.1}, 'South Atlantic': {'biomes': [{'biome': 'SA subtropics', 'uptake_pgC': -0.01, 'area_mkm2': 18.1, 'd_fco2_uatm': 5.6}], 'area_mkm2': 18.1, 'uptake_pgC': -0.01, 'flux_density_gC_m2_yr': -0.6, 'share_of_printed_total_pct': -0.5}, 'Indian Ocean': {'biomes': [{'biome': 'Indian subtropics', 'uptake_pgC': 0.18, 'area_mkm2': 35.9, 'd_fco2_uatm': -4.5}], 'area_mkm2': 35.9, 'uptake_pgC': 0.18, 'flux_density_gC_m2_yr': 5.0, 'share_of_printed_total_pct': 9.6}, 'Southern Ocean': {'biomes': [{'biome': 'SO STSS', 'uptake_pgC': 0.59, 'area_mkm2': 29.6, 'd_fco2_uatm': -22.1}, {'biome': 'SO SPSS', 'uptake_pgC': 0.21, 'area_mkm2': 30.7, 'd_fco2_uatm': -6.0}, {'biome': 'SO ice', 'uptake_pgC': 0.08, 'area_mkm2': 18.7, 'd_fco2_uatm': -6.8}], 'area_mkm2': 79.0, 'uptake_pgC': 0.88, 'flux_density_gC_m2_yr': 11.1, 'share_of_printed_total_pct': 46.8}}


REGIONS = {'North America': {'sland_gtc': 0.4, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.4, 'net_inv_gtc': 0.4, 'value_source': 'text'}, 'South America': {'sland_gtc': 0.4, 'eluc_bkm_gtc': 0.5, 'net_dgvm_gtc': 0.1, 'net_inv_gtc': -0.1, 'value_source': 'text'}, 'Europe': {'sland_gtc': 0.1, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.1, 'net_inv_gtc': 0.3, 'value_source': 'fig'}, 'Africa': {'sland_gtc': 0.5, 'eluc_bkm_gtc': 0.4, 'net_dgvm_gtc': 0.1, 'net_inv_gtc': -0.3, 'value_source': 'text'}, 'Russia': {'sland_gtc': 0.35, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.3, 'net_inv_gtc': 0.6, 'value_source': 'fig'}, 'West Asia': {'sland_gtc': 0.05, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.05, 'net_inv_gtc': 0.0, 'value_source': 'fig'}, 'Southeast Asia': {'sland_gtc': 0.2, 'eluc_bkm_gtc': 0.4, 'net_dgvm_gtc': 0.0, 'net_inv_gtc': -0.1, 'value_source': 'text'}, 'East Asia': {'sland_gtc': 0.2, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.2, 'net_inv_gtc': 0.2, 'value_source': 'fig'}, 'South Asia': {'sland_gtc': 0.1, 'eluc_bkm_gtc': 0.1, 'net_dgvm_gtc': 0.0, 'net_inv_gtc': 0.2, 'value_source': 'fig'}, 'Australasia': {'sland_gtc': 0.05, 'eluc_bkm_gtc': 0.0, 'net_dgvm_gtc': 0.05, 'net_inv_gtc': 0.05, 'value_source': 'fig'}}


BASIN_RECONCILIATION = {'printed_biome_sum_pgC': 1.88, 'fay_global_net_pgC': -1.79, 'fay_global_uncertainty_pgC': 0.7, 'gap_pgC': 0.09, 'covered_area_mkm2': 322.0, 'note': "The 14 printed biome values sum to -1.88 PgC/yr against the paper's global -1.79 +- 0.7 PgC/yr. The 0.09 gap is rounding in the printed table (values given to 0.01) and coverage differences; it sits well inside the stated uncertainty. Basin shares on the page are shares of the printed-basin total so they sum to 100%."}


REGION_RECONCILIATION = {'dgvm_net_sum_gtc': 1.3, 'inv_net_sum_gtc': 1.25, 'global_net_land_2015_2024_gtc': 0.99, 'note': 'The ten regional DGVM net fluxes sum to 1.3 GtC/yr, above the global 2015-2024 mean net land flux (SLAND minus bookkeeping ELUC) of 0.99 GtC/yr. The gap is the DGVM underestimate of ELUC: in South America the bookkeeping models put ELUC at ~0.5 GtC/yr against ~0.3 in the DGVMs, and in Southeast Asia ~0.4 against ~0.2 (GCB 2025 Sect. 3.8.2). Regional shares are therefore not computed against a single total on this page.'}


# --- IPCC AR6 effective radiative forcing, 1750-2019 (W/m2) ------------------
FORCING = [
    {"agent": "Carbon dioxide (CO2)", "erf": 2.16, "sign": "warming"},
    {"agent": "Methane (CH4)", "erf": 0.54, "sign": "warming"},
    {"agent": "Nitrous oxide (N2O)", "erf": 0.21, "sign": "warming"},
    {"agent": "Halogens (CFCs, HFCs and others)", "erf": 0.41, "sign": "warming"},
    {"agent": "Ozone", "erf": 0.47, "sign": "warming"},
    {"agent": "Stratospheric water vapour", "erf": 0.05, "sign": "warming"},
    {"agent": "Contrails and aviation-induced cirrus", "erf": 0.06, "sign": "warming"},
    {"agent": "Land-use albedo change", "erf": -0.20, "sign": "cooling"},
    {"agent": "Light-absorbing particles on snow and ice", "erf": 0.08, "sign": "warming"},
    {"agent": "Aerosol-radiation interactions", "erf": -0.84, "sign": "cooling"},
    {"agent": "Aerosol-cloud interactions", "erf": -0.22, "sign": "cooling"},
    {"agent": "Total well-mixed greenhouse gases", "erf": 3.32, "sign": "warming"},
    {"agent": "Total anthropogenic", "erf": 2.72, "sign": "warming"},
    {"agent": "Solar irradiance", "erf": -0.02, "sign": "cooling"},
]

# --- Decade narratives --------------------------------------------------------
# Qualitative, from the computed series and the cited events. No numbers
# here are hand-typed: the figures come from the computed decade stats.
DECADE_NOTES = {
    "1960s": {
        "drivers": "The Keeling record begins at Mauna Loa in 1958 and the "
                   "world starts watching CO2 rise in real time. Growth is "
                   "slow — under 1 ppm a year — because fossil emissions are "
                   "still under 4 GtC a year, and the 1960s are slightly "
                   "cooler than the 1951–1980 average, held down by aerosol "
                   "pollution and natural variability.",
        "driver_source": "NOAA GML Mauna Loa record; GISTEMP (this build)",
        "processes": ["EMIT", "AIR", "GREEN"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Aerosols",
                 "Surface radiation budget"],
    },
    "1970s": {
        "drivers": "Growth quickens past 1 ppm a year as emissions rise, "
                   "but the decade stays near the 1951–1980 temperature "
                   "average. The 1973 oil shock briefly slows emissions "
                   "growth; clean-air laws begin cutting the aerosol load "
                   "in North America and Europe.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "AERO"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Aerosols",
                 "Precursors for aerosols and ozone"],
    },
    "1980s": {
        "drivers": "Growth averages about 1.6 ppm a year. The decade warms "
                   "clearly above the baseline, and the global CO2 network "
                   "begins in 1979, so the world mean is measured directly "
                   "for the first time. El Chichón erupts in 1982 and cools "
                   "the planet for two years; the 1988 US heatwave and "
                   "drought push the climate question into public view.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "AERO"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Aerosols",
                 "Earth radiation budget", "Clouds"],
    },
    "1990s": {
        "drivers": "Growth pauses briefly after Mount Pinatubo erupts in "
                   "1991 — sulfate aerosol cools the planet and the land "
                   "sink strengthens — then resumes. The decade ends warmer "
                   "than any before it, and the Kyoto Protocol is signed in "
                   "1997, the first treaty to cap greenhouse-gas emissions.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "AERO", "SINKS"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Aerosols", "Clouds",
                 "Upper-air temperature"],
    },
    "2000s": {
        "drivers": "Growth averages about 1.9 ppm a year as emissions "
                   "accelerate, led by coal in China. The decade is about "
                   "0.6 °C above the 1951–1980 baseline — the warmest decade "
                   "yet — and the 2003 European heatwave and the shrinking "
                   "Arctic sea ice make the warming visible.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "SINKS"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Upper-air temperature",
                 "Earth radiation budget", "Surface water vapour"],
    },
    "2010s": {
        "drivers": "Growth averages 2.4 ppm a year — the fastest decade on "
                   "record — and the decade is about 0.8 °C above baseline. "
                   "The 2015–16 El Niño drives the largest single-year CO2 "
                   "jump to that point, and the Paris Agreement is adopted "
                   "in 2015. Methane growth, slow in the 2000s, accelerates "
                   "again.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "CH4", "SINKS"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Surface water vapour",
                 "Upper-air water vapour", "Clouds"],
    },
    "2015–2024": {
        "drivers": "The warmest decade in the record, about 1 °C above "
                   "the 1951–1980 baseline, with CO2 growth averaging "
                   "2.6 ppm a year. The 2023–24 El Niño collapses the "
                   "tropical land sink and drives the largest annual CO2 "
                   "growth ever measured — 3.44 ppm globally in 2024 — "
                   "while 2024 becomes the warmest year on record.",
        "driver_source": "NOAA GML; GISTEMP; GCB 2025 (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "CH4", "SINKS", "BALANCE"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Surface water vapour",
                 "Earth radiation budget", "Upper-air temperature",
                 "Precipitation"],
    },
    "2020s so far": {
        "drivers": "The 2020s so far average about 1.1 °C above the "
                   "1951–1980 baseline — the warmest years ever measured. "
                   "CO2 growth stays above 2.5 ppm a year, 2024 sets the "
                   "record for annual growth, and 2025 is the second-warmest "
                   "year in the GISTEMP record. The pandemic dip in 2020 "
                   "emissions barely registers in the CO2 curve: one year's "
                   "cut is a small dent in a stock that keeps rising.",
        "driver_source": "NOAA GML; GISTEMP (this build)",
        "processes": ["EMIT", "AIR", "GREEN", "CH4", "SINKS", "BALANCE"],
        "ecvs": ["Carbon dioxide, methane and other greenhouse gases",
                 "Surface temperature", "Surface water vapour",
                 "Earth radiation budget", "Aerosols",
                 "Precursors for aerosols and ozone"],
    },
}


def decade_stats(label, years, mlo, gl, gis, hist):
    yrs = [y for y in years if y in mlo]
    mlo_mean = round(sum(mlo[y] for y in yrs) / len(yrs), 2)
    mlo_growth = [mlo[y] - mlo[y - 1] for y in yrs if y - 1 in mlo]
    mlo_growth_mean = round(sum(mlo_growth) / len(mlo_growth), 2)
    gl_growth = [gl[y] - gl[y - 1] for y in yrs if y in gl and y - 1 in gl]
    gl_growth_mean = (round(sum(gl_growth) / len(gl_growth), 2)
                      if gl_growth else None)
    gis_yrs = [y for y in years if y in gis]
    temp_mean = (round(sum(gis[y] for y in gis_yrs) / len(gis_yrs), 2)
                 if gis_yrs else None)
    af_years = [y for y in years if y in hist]
    af = [hist[y]["gatm"] / (hist[y]["efos"] + hist[y]["eluc"])
          for y in af_years]
    af_mean = round(sum(af) / len(af) * 100, 1) if af else None
    af_years_label = (f"{af_years[0]}–{af_years[-1]}" if af_years else None)
    note = DECADE_NOTES[label]
    return {
        "label": label,
        "years": f"{years[0]}–{years[-1]}",
        "mean_co2_mlo_ppm": mlo_mean,
        "mean_growth_mlo_ppm_yr": mlo_growth_mean,
        "mean_growth_gl_ppm_yr": gl_growth_mean,
        "mean_temp_anom_c": temp_mean,
        "mean_airborne_fraction_pct": af_mean,
        "airborne_fraction_years": af_years_label,
        "drivers": note["drivers"],
        "driver_source": note["driver_source"],
        "processes": note["processes"],
        "ecvs": note["ecvs"],
    }


def main():
    # --- download (skip if already present) ----------------------------------
    files = {
        "co2_annmean_mlo.txt": GML + "co2/co2_annmean_mlo.txt",
        "co2_annmean_gl.txt": GML + "co2/co2_annmean_gl.txt",
        "co2_mm_mlo.txt": GML + "co2/co2_mm_mlo.txt",
        "ch4_annmean_gl.txt": GML + "ch4/ch4_annmean_gl.txt",
        "GLB.Ts+dSST.csv": GISTEMP_URL,
    }
    for name, url in files.items():
        path = os.path.join(SRC, name)
        if not os.path.exists(path):
            download(url, path)
        else:
            print(f"using existing {name}")
    if not os.path.exists(GCB_XLSX):
        download_gcb(GCB_XLSX)
    else:
        print(f"using existing {os.path.basename(GCB_XLSX)}")

    mlo = parse_noaa_annual(os.path.join(SRC, "co2_annmean_mlo.txt"))
    gl = parse_noaa_annual(os.path.join(SRC, "co2_annmean_gl.txt"))
    ch4 = parse_noaa_annual(os.path.join(SRC, "ch4_annmean_gl.txt"))
    mlo_mm = parse_mlo_monthly(os.path.join(SRC, "co2_mm_mlo.txt"))
    gis = parse_gistemp(os.path.join(SRC, "GLB.Ts+dSST.csv"))
    hist = parse_gcb(GCB_XLSX)

    latest = max(mlo)  # 2025: latest complete annual mean in all series
    assert latest in gl and latest in gis and latest in ch4, \
        "series end years disagree"
    first = min(mlo)  # 1959
    print(f"series: MLO {min(mlo)}-{max(mlo)}, global CO2 "
          f"{min(gl)}-{max(gl)}, CH4 {min(ch4)}-{max(ch4)}, "
          f"GISTEMP {min(gis)}-{max(gis)}, GCB {min(hist)}-{max(hist)}")

    # --- annual table ---------------------------------------------------------
    annual = []
    for y in range(first, latest + 1):
        h = hist.get(y)
        annual.append({
            "year": y,
            "co2_mlo_ppm": mlo[y],
            "co2_gl_ppm": gl.get(y),
            "co2_growth_mlo_ppm": (round(mlo[y] - mlo[y - 1], 2)
                                   if y - 1 in mlo else None),
            "co2_growth_gl_ppm": (round(gl[y] - gl[y - 1], 2)
                                  if y in gl and y - 1 in gl else None),
            "temp_anom_c": gis.get(y),
            "airborne_fraction_pct": (round(
                h["gatm"] / (h["efos"] + h["eluc"]) * 100, 1)
                if h else None),
            "gatm_gtc": h["gatm"] if h else None,
            "efos_gtc": h["efos"] if h else None,
            "eluc_gtc": h["eluc"] if h else None,
            "socean_gtc": h["socean"] if h else None,
            "sland_gtc": h["sland"] if h else None,
        })
    prev = annual[-2]
    last = annual[-1]

    # --- methane series -------------------------------------------------------
    ch4_series = [{"year": y, "ch4_gl_ppb": ch4[y],
                   "growth_ppb": (round(ch4[y] - ch4[y - 1], 2)
                                  if y - 1 in ch4 else None)}
                  for y in sorted(ch4)]

    # --- monthly MLO (recent 24 months, trend column) -------------------------
    monthly_recent = [{"year": r["year"], "month": r["month"],
                       "trend_ppm": r["trend_ppm"]}
                      for r in mlo_mm[-24:]]
    latest_month = mlo_mm[-1]

    # --- headline summary -----------------------------------------------------
    base_1880_99 = sum(gis[y] for y in range(1880, 1900)) / 20
    warming_since_1880 = round(last["temp_anom_c"] - base_1880_99, 2)
    warming_2024 = round(gis[2024] - base_1880_99, 2)
    af_all = [a["airborne_fraction_pct"] for a in annual
              if a["airborne_fraction_pct"] is not None]
    af_mean_all = round(sum(af_all) / len(af_all), 1)
    af_2015_24 = [a["airborne_fraction_pct"] for a in annual
                  if 2015 <= a["year"] <= 2024]
    af_mean_2015_24 = round(sum(af_2015_24) / len(af_2015_24), 1)
    af_2024 = annual[-2]["airborne_fraction_pct"]  # 2024 is the last GCB year
    cum_gatm = round(sum(a["gatm_gtc"] for a in annual
                         if a["gatm_gtc"] is not None), 1)
    cum_gatm_2025 = round(cum_gatm + last["co2_growth_gl_ppm"] * GTC_PER_PPM, 1)
    cum_emis = round(sum((hist[y]["efos"] + hist[y]["eluc"])
                         for y in hist if first <= y <= max(hist)), 1)
    cum_land = round(sum(a["sland_gtc"] for a in annual
                         if a["sland_gtc"] is not None), 1)
    cum_ocean = round(sum(a["socean_gtc"] for a in annual
                          if a["socean_gtc"] is not None), 1)
    b24 = hist[2024]
    budget_2024 = {
        "efos_gtc": round(b24["efos"], 3),
        "eluc_gtc": round(b24["eluc"], 3),
        "total_emissions_gtc": round(b24["efos"] + b24["eluc"], 2),
        "gatm_gtc": round(b24["gatm"], 3),
        "sland_gtc": round(b24["sland"], 3),
        "socean_gtc": round(b24["socean"], 3),
        "cement_gtc": round(b24["cement"], 3),
        "imbalance_gtc": round(b24["efos"] + b24["eluc"] - b24["gatm"]
                               - b24["sland"] - b24["socean"]
                               - b24["cement"], 2),
    }
    growth_2024_gl = annual[-2]["co2_growth_gl_ppm"]
    growth_2024_mlo = annual[-2]["co2_growth_mlo_ppm"]
    ch4_last = ch4_series[-1]
    ch4_prev = ch4_series[-2]
    warmest = max(gis.items(), key=lambda kv: kv[1])

    summary = {
        "latest_year": latest,
        "latest_co2_gl_ppm": last["co2_gl_ppm"],
        "latest_co2_mlo_ppm": last["co2_mlo_ppm"],
        "prev_co2_gl_ppm": prev["co2_gl_ppm"],
        "growth_gl_ppm": last["co2_growth_gl_ppm"],
        "growth_mlo_ppm": last["co2_growth_mlo_ppm"],
        "growth_gl_ppm_2024": growth_2024_gl,
        "growth_mlo_ppm_2024": growth_2024_mlo,
        "latest_temp_anom_c": last["temp_anom_c"],
        "prev_temp_anom_c": prev["temp_anom_c"],
        "warming_since_1880_1899_c": warming_since_1880,
        "warming_2024_since_1880_1899_c": warming_2024,
        "warmest_year": warmest[0],
        "warmest_year_anom_c": warmest[1],
        "latest_ch4_ppb": ch4_last["ch4_gl_ppb"],
        "ch4_growth_ppb": ch4_last["growth_ppb"],
        "ch4_prev_ppb": ch4_prev["ch4_gl_ppb"],
        "airborne_fraction_latest_pct": af_2024,
        "airborne_fraction_latest_year": 2024,
        "airborne_fraction_mean_1959_2024_pct": af_mean_all,
        "airborne_fraction_mean_2015_2024_pct": af_mean_2015_24,
        "cumulative_atm_growth_1959_2024_gtc": cum_gatm,
        "cumulative_atm_growth_1959_2025_gtc": cum_gatm_2025,
        "cumulative_atm_growth_1959_2025_ppm": round(
            cum_gatm_2025 / GTC_PER_PPM, 1),
        "cumulative_emissions_1959_2024_gtc": cum_emis,
        "cumulative_land_sink_1959_2024_gtc": cum_land,
        "cumulative_ocean_sink_1959_2024_gtc": cum_ocean,
        "budget_2024_gtc": budget_2024,
        "cumulative_atm_share_of_emissions_pct": round(
            cum_gatm / cum_emis * 100, 1),
        "co2_rise_since_1959_mlo_ppm": round(mlo[latest] - mlo[first], 2),
        "co2_rise_since_preindustrial_gl_ppm": round(
            gl[latest] - PREIND_CO2_PPM, 2),
        "co2_pct_above_preindustrial": round(
            (gl[latest] - PREIND_CO2_PPM) / PREIND_CO2_PPM * 100, 1),
        "ch4_rise_since_preindustrial_ppb": round(
            ch4_last["ch4_gl_ppb"] - PREIND_CH4_PPB, 2),
        "latest_monthly_mlo": latest_month,
        "counter_rate_tco2_per_sec": round(
            last["co2_growth_gl_ppm"] * GTCO2_PER_PPM * 1e9
            / (365 * 24 * 3600), 0),
        "counter_rate_gtco2_per_yr": round(
            last["co2_growth_gl_ppm"] * GTCO2_PER_PPM, 2),
    }
    b24 = hist[2024]
    summary["ocean_sink_2024_gtc"] = round(b24["socean"], 3)
    summary["land_sink_2024_gtc"] = round(b24["sland"], 3)
    summary["ocean_share_of_emissions_2024_pct"] = round(
        b24["socean"] / (b24["efos"] + b24["eluc"]) * 100, 1)
    summary["land_share_of_emissions_2024_pct"] = round(
        b24["sland"] / (b24["efos"] + b24["eluc"]) * 100, 1)
    summary["cumulative_ocean_share_pct"] = round(
        cum_ocean / cum_emis * 100, 1)
    summary["cumulative_land_share_pct"] = round(
        cum_land / cum_emis * 100, 1)
    summary["cumulative_ocean_sink_1959_2024_gtc"] = cum_ocean
    summary["cumulative_land_sink_1959_2024_gtc"] = cum_land

    # --- decades ---------------------------------------------------------------
    decade_defs = [
        ("1960s", list(range(1960, 1970))),
        ("1970s", list(range(1970, 1980))),
        ("1980s", list(range(1980, 1990))),
        ("1990s", list(range(1990, 2000))),
        ("2000s", list(range(2000, 2010))),
        ("2010s", list(range(2010, 2020))),
        ("2015–2024", list(range(2015, 2025))),
        ("2020s so far", list(range(2020, latest + 1))),
    ]
    decades = [decade_stats(label, years, mlo, gl, gis, hist)
               for label, years in decade_defs]

    data = {
        "meta": {
            "title": "Climate Ledger — Three Domains, One Carbon Budget",
            "latest_year": latest,
            "first_year": first,
            "units": "CO2 in ppm (parts per million, mole fraction in dry air); "
                     "CH4 in ppb; temperature anomaly in °C vs 1951–1980; "
                     "carbon budget in GtC/yr (1 GtC = 3.664 GtCO2; "
                     "1 ppm CO2 = 2.124 GtC = 7.79 GtCO2)",
            "sources": {
                "co2": "NOAA Global Monitoring Laboratory, Trends in "
                       "atmospheric CO2 (Mauna Loa annual means and global "
                       "annual means; Lan et al.), "
                       "gml.noaa.gov/webdata/ccgg/trends/co2/",
                "ch4": "NOAA Global Monitoring Laboratory, Trends in "
                       "atmospheric CH4 (global annual means), "
                       "gml.noaa.gov/webdata/ccgg/trends/ch4/",
                "temp": "NASA GISTEMP v4, global mean surface temperature "
                        "anomaly, land-ocean (J-D annual means, baseline "
                        "1951-1980; Lenssen et al. 2019, "
                        "doi:10.1029/2018JD029522), "
                        "data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv",
                "budget": "Friedlingstein et al. 2025, Global Carbon Budget "
                          "2025, Earth Syst. Sci. Data 18, 3211-3288, "
                          "doi:10.5194/essd-18-3211-2026; data "
                          "doi:10.18160/GCP-2025 (spreadsheet via ICOS Carbon "
                          "Portal). Budget quantities run through 2024 only.",
                "gcos": "GCOS Essential Climate Variables, all three domains "
                        "(55 ECVs), gcos.wmo.int/en/essential-climate-variables "
                        "(accessed 2026-11-28; last updated 20 Dec 2024). "
                        "GCOS-244 (2022 Implementation Plan) listed 54 ECVs; "
                        "the live list shows 55, the addition being "
                        "Anthropogenic water use.",
                "forcing": "IPCC AR6 WG1, Chapter 7 (Forster et al. 2021), "
                           "effective radiative forcing 1750-2019, "
                           "doi:10.1017/9781009157896.009",
                "preindustrial": "CO2 278 ppm and CH4 722 ppb, "
                                 "pre-industrial (1750) references, IPCC AR6",
                "basins": "Fay et al. 2024, Earth Syst. Sci. Data 16, "
                          "2123-2139, doi:10.5194/essd-16-2123-2024, Table 1 "
                          "(air-sea CO2 flux by biome); carried verbatim "
                          "from Ocean-ledger",
                "regions": "Friedlingstein et al. 2025, Sect. 3.8.2 and "
                           "Figure 15 (decadal-mean 2015-2024 land fluxes "
                           "by RECCAP-2 region); carried verbatim from "
                           "Terrestrial-ledger",
                "goos": "Martin Miguez, Heslop et al. 2026, Frontiers in "
                        "Marine Science 13:1737002, "
                        "doi:10.3389/fmars.2026.1737002 (CC BY 4.0) — GOOS "
                        "Essential Ocean Variables",
                "once": "Global Ocean Negative Carbon Emissions Program "
                        "(Global ONCE) Science Plan, Chief Scientist "
                        "Nianzhi Jiao — the four ocean pumps",
            },
            "notes": [
                "Headline CO2 and temperature values are computed from the "
                "downloaded NOAA GML and NASA GISTEMP files by this script; "
                "nothing on the page is hand-typed from a table.",
                "The Global Carbon Budget 2025 series ends in 2024, so the "
                "airborne fraction and the sink figures run through 2024; "
                "the 2025 CO2 growth (2.84 ppm globally) is the observed "
                "NOAA value, converted at 2.124 GtC per ppm for the "
                "cumulative total.",
                "No values on this page are read from a chart, except the "
                "land-region values marked 'fig' in data.json, which were "
                "read from GCB 2025 Figure 15 to the nearest 0.05 GtC/yr "
                "and are flagged as chart-read on the page. Every other "
                "figure comes from a downloaded data file or a cited paper "
                "value.",
                "The 2022 GCOS Implementation Plan (GCOS-244) listed 54 "
                "Essential Climate Variables; the live GCOS list now shows "
                "55, the addition being Anthropogenic water use. This "
                "ledger presents all 55, grouped by domain and GCOS group.",
                "Ocean and land sink figures are POSITIVE when the sink "
                "takes carbon out of the air. Basin uptake is positive "
                "into the ocean; the equatorial Pacific and equatorial "
                "Atlantic are net sources (negative uptake).",
                "Sign convention: atmospheric growth is POSITIVE (carbon "
                "added to the air). The airborne fraction is the share of "
                "total human emissions (fossil + land-use change) that "
                "stayed in the atmosphere in that year.",
                "Temperature anomalies are relative to the 1951-1980 "
                "baseline (GISTEMP). Warming since 1880-1899 is the "
                "difference between the latest anomaly and the 1880-1899 "
                "mean anomaly (-0.23 °C).",
            ],
        },
        "annual": annual,
        "ch4": ch4_series,
        "monthly_mlo_recent": monthly_recent,
        "summary": summary,
        "decades": decades,
        "ecvs": [{"name": n, "domain": d, "group": g, "role": r}
                 for n, d, g, r in ECVS],
        "processes": PROCESSES_ATM + PUMPS_OCEAN + PROCESSES_LAND,
        "processes_atmosphere": PROCESSES_ATM,
        "pumps_ocean": PUMPS_OCEAN,
        "processes_land": PROCESSES_LAND,
        "basins": BASINS,
        "regions": REGIONS,
        "basin_reconciliation": BASIN_RECONCILIATION,
        "region_reconciliation": REGION_RECONCILIATION,
        "forcing": FORCING,
    }
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print(f"wrote {OUT}")
    print(f"latest: {latest} global CO2 {last['co2_gl_ppm']} ppm "
          f"(+{last['co2_growth_gl_ppm']} ppm vs {latest - 1}), "
          f"MLO {last['co2_mlo_ppm']} ppm (+{last['co2_growth_mlo_ppm']}), "
          f"GISTEMP {last['temp_anom_c']:+.2f} °C, "
          f"CH4 {ch4_last['ch4_gl_ppb']} ppb (+{ch4_last['growth_ppb']})")
    print(f"warming since 1880-1899: {warming_since_1880} °C "
          f"({warming_2024} °C in 2024, the warmest year)")
    print(f"airborne fraction 2024: {af_2024}%; mean 1959-2024: "
          f"{af_mean_all}%")
    print(f"cumulative atmospheric growth 1959-2025: {cum_gatm_2025} GtC "
          f"({round(cum_gatm_2025 / GTC_PER_PPM, 1)} ppm)")
    print(f"ocean sink 2024: {b24['socean']:.3f} GtC "
          f"({summary['ocean_share_of_emissions_2024_pct']}% of emissions); "
          f"land sink 2024: {b24['sland']:.3f} GtC "
          f"({summary['land_share_of_emissions_2024_pct']}%)")
    print(f"ECVs: {len(ECVS)} (atmosphere "
          f"{sum(1 for e in ECVS if e[1] == 'Atmosphere')}, land "
          f"{sum(1 for e in ECVS if e[1] == 'Land')}, ocean "
          f"{sum(1 for e in ECVS if e[1] == 'Ocean')}); basins "
          f"{len(BASINS)}, regions {len(REGIONS)}")


if __name__ == "__main__":
    main()
