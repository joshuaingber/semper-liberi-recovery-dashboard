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

GOOGLE_FONTS_IMPORT = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    "family=Archivo:wdth,wght@62..125,400..900&"
    "family=IBM+Plex+Mono:wght@400;500&"
    'family=Public+Sans:ital,wght@0,400..700;1,400&display=swap">'
)

# Verbatim from the WV Real Estate Report (data/constants.py), plus two roles:
# --syn (synthetic-data banner fill) and --c2/--c3 (extra categorical series).
CSS_TOKENS_LIGHT = """\
  --ground:#F3F5F8; --surface:#FFFFFF; --ink:#12213A; --ink-2:#34425A; --muted:#55617A;
  --rule:#D6DDE6; --rule-strong:#8E99AB;
  --heading:#002855; --link:#002855; --gold:#EEAA00; --gold-text:#7F6310;
  --neg:#8D4638; --pos:#1F6F3F; --focus:#002855;
  --band:#002855; --band-ink:#FFFFFF; --band-muted:#B8C7DB; --band-line:#2B4C77; --band-shape:#0D3A6B; --band-tick:#9FB4CF;
  --line:#002855; --area:rgba(0,40,85,.08); --sf:#002855; --mf:#EEAA00; --hatch:#A9B4C3; --hatch-bg:#EEF1F5;
  --c2:#0062A3; --c3:#8D4638; --c4:#7F6310;
  --syn:#EEAA00; --syn-ink:#12213A;
  --sel-halo:#EEAA00; --sel-core:#12213A; --map-edge:#FFFFFF; --tip-bg:#12213A; --tip-ink:#FFFFFF;
  --s0:#E4EAF1; --s1:#C4D3E4; --s2:#95B3D2; --s3:#6190BF; --s4:#3169A3; --s5:#114782; --s6:#002855;
  --display:"Archivo","Arial Narrow",Arial,sans-serif;
  --body:"Public Sans","Helvetica Neue",Helvetica,Arial,sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;"""

CSS_TOKENS_DARK = """\
  --ground:#07111E; --surface:#0D1B2E; --ink:#E6EBF2; --ink-2:#C3CCD9; --muted:#97A4B7;
  --rule:#1D2E46; --rule-strong:#56667E;
  --heading:#E6EBF2; --link:#9CC2EA; --gold-text:#EEAA00; --neg:#E28B77; --pos:#6CC08E; --focus:#EEAA00;
  --band:#0A2140; --band-ink:#FFFFFF; --band-muted:#A9BAD0; --band-line:#223F66; --band-shape:#14375F; --band-tick:#8FA7C6;
  --line:#9CC2EA; --area:rgba(156,194,234,.12); --sf:#6E9FD6; --mf:#EEAA00; --hatch:#35465E; --hatch-bg:#0D1B2E;
  --c2:#5FB0E8; --c3:#E28B77; --c4:#EEAA00;
  --syn:#EEAA00; --syn-ink:#07111E;
  --sel-halo:#EEAA00; --sel-core:#FFFFFF; --map-edge:#07111E; --tip-bg:#E6EBF2; --tip-ink:#07111E;
  --s0:#17294A; --s1:#1F3B63; --s2:#2A5387; --s3:#3C6EA8; --s4:#5A90C8; --s5:#88B4DF; --s6:#C4DCF3;"""
