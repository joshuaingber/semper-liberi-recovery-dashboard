"""
Fetch the public context layer: drug overdose deaths for every WV county and
the state, plus Census population for rates.

Real data, not synthetic. Writes data/cache/context.json. On any network
failure it keeps the previous cache. Set REPORT_OFFLINE=1 to skip the network.

Sources (see data/constants.py):
  - CDC NCHS VSRR provisional county counts (12-month-ending; 1-9 suppressed)
  - CDC NCHS VSRR provisional state counts (12-month-ending)
  - Census Vintage 2025 county population estimates

Run:  python -m data.fetch_context
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from data.constants import (CDC_COUNTY_OD, CDC_STATE_OD, CENSUS_POP, COUNTIES,
                            STATE_FIPS)

CACHE = Path(__file__).resolve().parent / "cache" / "context.json"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _get(url: str, params: dict | None = None) -> bytes:
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def fetch_county() -> tuple[dict, str]:
    """{fips: {"YYYY-MM": count or "S"}} for WV, and the CDC data_as_of date."""
    rows = json.loads(_get(CDC_COUNTY_OD, {
        "statefips": STATE_FIPS, "$limit": 50000,
        "$select": "fips,year,month,provisional_drug_overdose,data_as_of"}))
    out: dict[str, dict] = {f: {} for f in COUNTIES}
    as_of = ""
    for r in rows:
        f = r["fips"].zfill(5)
        if f not in out:
            continue
        key = f"{int(r['year'])}-{int(r['month']):02d}"
        v = r.get("provisional_drug_overdose")
        out[f][key] = int(float(v)) if v not in (None, "") else "S"   # blank = NCHS-suppressed 1-9
        as_of = max(as_of, r.get("data_as_of", "")[:10])
    return out, as_of


def fetch_state() -> dict:
    """{"YYYY-MM": count} for WV, 12-month-ending reported (not predicted) values."""
    rows = json.loads(_get(CDC_STATE_OD, {
        "state": "WV", "indicator": "Number of Drug Overdose Deaths",
        "$limit": 5000, "$select": "year,month,data_value"}))
    out = {}
    for r in rows:
        if r.get("data_value") in (None, ""):
            continue
        m = MONTHS.index(r["month"]) + 1
        out[f"{int(r['year'])}-{m:02d}"] = int(float(r["data_value"]))
    return dict(sorted(out.items()))


def fetch_pop() -> dict:
    """{fips or "54000": {year: pop}} for 2020-2025."""
    text = _get(CENSUS_POP).decode("latin-1")
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        if r["STATE"] != STATE_FIPS:
            continue
        f = STATE_FIPS + r["COUNTY"]
        f = "54000" if r["COUNTY"] == "000" else f
        out[f] = {y: int(r[f"POPESTIMATE{y}"]) for y in range(2020, 2026)}
    return out


def main() -> int:
    if os.environ.get("REPORT_OFFLINE"):
        print("REPORT_OFFLINE set: keeping cached context.json")
        return 0
    try:
        county, as_of = fetch_county()
        state = fetch_state()
        pop = fetch_pop()
    except Exception as e:                                   # keep the old cache
        print(f"fetch failed ({e}); keeping cached context.json", file=sys.stderr)
        return 0 if CACHE.exists() else 1
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({"county": county, "state": state, "pop": pop,
                                 "cdc_as_of": as_of}, indent=0))
    n = sum(len(v) for v in county.values())
    print(f"context: {n} county-months, {len(state)} state-months, as of {as_of}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
