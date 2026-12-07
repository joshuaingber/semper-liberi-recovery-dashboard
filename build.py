"""
Build the static dashboard into docs/ (GitHub Pages).

Inputs (no record-level data is read here):
  pipeline/out/aggregates.json   suppressed aggregate tables from pipeline/aggregate.py
  data/cache/context.json        public CDC/Census context from data/fetch_context.py
  data/cache/wv_counties.geojson WV county boundaries (data/geo.py)

Output: docs/index.html (one page, inline SVG, no chart library), docs/data/*.csv,
docs/data/aggregates.json, and the WVU logo.

Design system copied from the WV Real Estate Report: tokens in data/constants.py,
layout in assets/report.css (verbatim) + assets/dashboard.css (additions).

Run:  python build.py
"""
from __future__ import annotations

import csv
import html
import json
import shutil
from datetime import date
from pathlib import Path

from data.constants import (COUNTIES, CSS_TOKENS_DARK, CSS_TOKENS_LIGHT,
                            GOOGLE_FONTS_IMPORT, PANHANDLE)
from data.geo import load_wv_geojson, project_counties

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
AGG_DIR = ROOT / "pipeline" / "out"
CONTEXT = ROOT / "data" / "cache" / "context.json"
TITLE = "TEST SITE: Semper Liberi Recovery Village Dashboard (proof of concept, synthetic data)"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def long_date(d: date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def month_label(key: str) -> str:
    y, m = key.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def token_css() -> str:
    return (":root {\n" + CSS_TOKENS_LIGHT + "\n}\n"
            "@media (prefers-color-scheme: dark) {\n"
            '  :root:not([data-theme="light"]) {\n' + CSS_TOKENS_DARK + "\n  }\n}\n")


def build_context(ctx: dict) -> tuple[dict, list[list], list[list]]:
    """Rates per 100,000 for the map (latest common month) and the trend lines."""
    pop = ctx["pop"]

    def rate(count, fips, key):
        if count == "S":
            return "S"
        if count is None:
            return None
        yr = str(min(int(key[:4]), 2025))
        return 1e5 * count / pop[fips][yr]

    county = ctx["county"]
    latest = max(max(v) for v in county.values() if v)
    mp = {f: rate(county[f].get(latest), f, latest) for f in COUNTIES}

    months = sorted(set(k for v in county.values() for k in v) | set(ctx["state"]))
    months = [m for m in months if m >= "2020-01"]
    trend = []
    for f in ("54003", "54037"):
        trend.append({"name": PANHANDLE[f], "vals": [rate(county[f].get(m), f, m) for m in months]})
    trend.append({"name": "West Virginia",
                  "vals": [rate(ctx["state"].get(m), "54000", m) for m in months]})
    morgan = [county["54065"].get(m) for m in months if county["54065"].get(m) is not None]
    hidden = sum(v == "S" for v in morgan)
    note = (f"Morgan County is left out: NCHS hides its count in {hidden} of {len(morgan)} months "
            f"because it was between 1 and 9. County series end {month_label(latest)}; "
            f"the state series ends {month_label(max(ctx['state']))}. Provisional data; recent months may rise.")
    payload = {"map": {f: (round(v, 2) if isinstance(v, float) else v) for f, v in mp.items()},
               "mapMonth": month_label(latest), "months": months,
               "trend": [{"name": s["name"], "vals": [round(v, 2) if isinstance(v, float) else v
                                                      for v in s["vals"]]} for s in trend],
               "trendNote": note,
               "asOf": long_date(date.fromisoformat(ctx["cdc_as_of"])) if ctx.get("cdc_as_of") else "unknown"}
    map_rows = [[COUNTIES[f], payload["map"][f]] for f in sorted(COUNTIES, key=COUNTIES.get)]
    trend_rows = [[m] + [s["vals"][i] for s in payload["trend"]] for i, m in enumerate(months)]
    return payload, map_rows, trend_rows


def write_csv(path: Path, header: list, rows: list, notes: list[str]):
    with open(path, "w", newline="") as f:
        for n in notes:
            f.write(f"# {n}\n")
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    agg = json.loads((AGG_DIR / "aggregates.json").read_text())
    ctx = json.loads(CONTEXT.read_text())
    proj = project_counties(load_wv_geojson())
    ctx_payload, map_rows, trend_rows = build_context(ctx)

    D = {"meta": agg["meta"], "T": agg["tables"], "ctx": ctx_payload,
         "geo": {"W": proj["W"], "H": proj["H"], "paths": proj["paths"]},
         "names": COUNTIES, "built": long_date(date.today())}

    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "data").mkdir(parents=True)
    (DOCS / ".nojekyll").write_text("")
    for logo in ("local-knowledge-logo.svg", "local-knowledge-logo-white.svg"):
        shutil.copy(ASSETS / logo, DOCS / logo)
    for p in AGG_DIR.glob("*.csv"):
        shutil.copy(p, DOCS / "data" / p.name)
    shutil.copy(AGG_DIR / "aggregates.json", DOCS / "data" / "aggregates.json")
    src = "Source: CDC NCHS VSRR provisional drug overdose death counts; Census Vintage 2025 population. Real public data."
    write_csv(DOCS / "data" / "odmap.csv", ["county", "deaths_per_100k_12mo"], map_rows,
              [src, f"12 months ending {ctx_payload['mapMonth']}. S = NCHS-suppressed (1-9 deaths)."])
    write_csv(DOCS / "data" / "odtrend.csv", ["month"] + [s["name"] for s in ctx_payload["trend"]],
              trend_rows, [src, "12-month-ending deaths per 100,000. S = NCHS-suppressed."])

    page = "\n".join([
        "<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(TITLE)}</title>",
        '<meta name="description" content="Demonstration recovery-housing outcomes dashboard built on synthetic resident data, with real CDC overdose context.">',
        '<meta name="robots" content="noindex">',
        GOOGLE_FONTS_IMPORT,
        "<style>", token_css(), (ASSETS / "report.css").read_text(),
        (ASSETS / "dashboard.css").read_text(), "</style>", "</head>", "<body>",
        (ASSETS / "body.html").read_text(),
        "<script>const D=" + json.dumps(D, separators=(",", ":")) + ";</script>",
        "<script>", (ASSETS / "dashboard.js").read_text(), "</script>",
        "</body>", "</html>"])
    (DOCS / "index.html").write_text(page)
    print(f"build: docs/index.html ({len(page) // 1024} KB), {len(list((DOCS / 'data').iterdir()))} data files")


if __name__ == "__main__":
    main()
