"""
Constants for the Semper Liberi Recovery Village outcomes dashboard (demonstration).

Geography (55 WV counties), WVU design tokens, and public-data endpoints. The
design system is copied from the West Virginia Real Estate Report
(github.com/joshuaingber/wv-real-estate-report) so the two read as one family.

Everything here is standard library only: the pipeline that touches resident
records must run on a provider's machine with no installs.
"""
from __future__ import annotations

STATE_FIPS = "54"

COUNTIES = {
    "54001": "Barbour", "54003": "Berkeley", "54005": "Boone", "54007": "Braxton",
    "54009": "Brooke", "54011": "Cabell", "54013": "Calhoun", "54015": "Clay",
    "54017": "Doddridge", "54019": "Fayette", "54021": "Gilmer", "54023": "Grant",
    "54025": "Greenbrier", "54027": "Hampshire", "54029": "Hancock", "54031": "Hardy",
    "54033": "Harrison", "54035": "Jackson", "54037": "Jefferson", "54039": "Kanawha",
    "54041": "Lewis", "54043": "Lincoln", "54045": "Logan", "54047": "McDowell",
    "54049": "Marion", "54051": "Marshall", "54053": "Mason", "54055": "Mercer",
    "54057": "Mineral", "54059": "Mingo", "54061": "Monongalia", "54063": "Monroe",
    "54065": "Morgan", "54067": "Nicholas", "54069": "Ohio", "54071": "Pendleton",
    "54073": "Pleasants", "54075": "Pocahontas", "54077": "Preston", "54079": "Putnam",
    "54081": "Raleigh", "54083": "Randolph", "54085": "Ritchie", "54087": "Roane",
    "54089": "Summers", "54091": "Taylor", "54093": "Tucker", "54095": "Tyler",
    "54097": "Upshur", "54099": "Wayne", "54101": "Webster", "54103": "Wetzel",
    "54105": "Wirt", "54107": "Wood", "54109": "Wyoming",
}

# The Eastern Panhandle counties shown as context lines.
PANHANDLE = {"54003": "Berkeley", "54037": "Jefferson", "54065": "Morgan"}

GEOJSON_URL = (
    "https://raw.githubusercontent.com/plotly/datasets/master/"
    "geojson-counties-fips.json"
)

# ── Public context data (verified 2026-12-06) ─────────────────────────────────
# CDC NCHS VSRR provisional county-level drug overdose death counts. Each value
# is a 12-month-ending count; NCHS suppresses counts of 1-9.
CDC_COUNTY_OD = "https://data.cdc.gov/resource/gb4e-yj24.json"
# CDC NCHS VSRR provisional state drug overdose death counts (12-month-ending).
CDC_STATE_OD = "https://data.cdc.gov/resource/xkb8-kh2a.json"
# Census Vintage 2025 county population estimates.
CENSUS_POP = (
    "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/"
    "counties/totals/co-est2025-alldata.csv"
)

SOURCES = {
    "cdc_county": ("CDC NCHS, VSRR Provisional County-Level Drug Overdose Death Counts",
                   "https://data.cdc.gov/NCHS/VSRR-Provisional-County-Level-Drug-Overdose-Death-Counts/gb4e-yj24"),
    "cdc_state": ("CDC NCHS, VSRR Provisional Drug Overdose Death Counts",
                  "https://data.cdc.gov/NCHS/VSRR-Provisional-Drug-Overdose-Death-Counts/xkb8-kh2a"),
    "census": ("U.S. Census Bureau, Vintage 2025 County Population Estimates",
               "https://www.census.gov/programs-surveys/popest.html"),
}

FONTS_IMPORT = (
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource-variable/besley@5/index.css">'
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource-variable/atkinson-hyperlegible-next@5/index.css">'
)

# Local Knowledge Partners brand tokens (design pass by Bryan Cutsinger, Dec 2026).
# Roles: --syn yellow means "synthetic" and nothing else. --mf orange and the --r ramp
# mean "real public data" (the CDC section) and nothing else. Resident series use
# blue (--sf), violet (--c2), light blue (--c6) and red (--c3): no green.
CSS_TOKENS_LIGHT = """\
  --ground:#F4F7FB; --surface:#FFFFFF; --ink:#0A1626; --ink-2:#3A4A5F; --muted:#5C6C81;
  --rule:#D2DAE5; --rule-strong:#8C9AAE;
  --heading:#081525; --link:#1F57C7; --focus:#2B6BE6;
  --line:#2A78D6; --area:rgba(42,120,214,.12); --sf:#1C5CAB; --on-sf:#FFFFFF;
  --c2:#6250D6; --c2-ink:#4E3CC2; --on-c2:#FFFFFF; --c3:#C0392B; --c6:#9EC5F4; --on-c6:#0A1626;
  --mf:#EB6834; --on-mf:#0A1626; --c4:#6250D6; --c5:#EB6834;
  --hatch:#8F9AAB; --hatch-bg:#E9EEF4;
  --syn:#F2C230; --syn-ink:#0A1626;
  --sel-core:#081525; --map-edge:#F4F7FB; --loc:#2B6BE6;
  --s0:#EAF0F7; --s1:#CDE2FB; --s2:#9EC5F4; --s3:#6DA7EC; --s4:#2A78D6; --s5:#1C5CAB; --s6:#0D366B;
  --r0:#FBEADF; --r1:#F8C5A6; --r2:#F3A67E; --r3:#EE8A58; --r4:#D96B35; --r5:#C2531D; --r6:#8E3A12;
  --display:"Besley Variable","Besley",Rockwell,"Roboto Slab",Georgia,serif;
  --body:"Atkinson Hyperlegible Next Variable","Atkinson Hyperlegible Next","Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif;"""

CSS_TOKENS_DARK = """\
  --ground:#081525; --surface:#0C1C30; --ink:#E8EEF6; --ink-2:#BAC7D8; --muted:#93A3B8;
  --rule:#1B3352; --rule-strong:#4A6382;
  --heading:#FFFFFF; --link:#93C4F6; --focus:#93C4F6;
  --line:#6DA7EC; --area:rgba(109,167,236,.16); --sf:#6DA7EC; --on-sf:#081525;
  --c2:#9B8CF0; --c2-ink:#B3A8F5; --on-c2:#081525; --c3:#EF7B6C; --c6:#1A47A6; --on-c6:#FFFFFF;
  --mf:#F08A5A; --on-mf:#081525; --c4:#9B8CF0; --c5:#F08A5A;
  --hatch:#5A7192; --hatch-bg:#11253D;
  --syn:#F2C230; --syn-ink:#0A1626;
  --sel-core:#FFFFFF; --map-edge:#081525; --loc:#93C4F6;
  --s0:#11253D; --s1:#E3EDFB; --s2:#BCD6F7; --s3:#8CBAF1; --s4:#4F93E8; --s5:#2868D2; --s6:#1A47A6;
  --r0:#2A1A14; --r1:#F8C5A6; --r2:#F3A67E; --r3:#EE8A58; --r4:#D96B35; --r5:#C2531D; --r6:#8E3A12;"""
