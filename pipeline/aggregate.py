"""
Turn a recovery-residence records export into a publishable, de-identified
aggregate file. Standard library only: runs with any Python 3.9+ and needs no
installs and no network.

THIS SCRIPT IS MEANT TO RUN ON THE PROVIDER'S OWN COMPUTER. The record-level
CSV files go in; only aggregates.json and the aggregate CSVs come out. Nothing
is uploaded anywhere. Review the output folder before sending it to anyone.

What it does:
  1. Reads the residents and drug-screen CSVs (columns listed in schema.md).
  2. Uses names only never and dates of birth only to compute 10-year age bands.
     Admission, discharge and test dates are reduced to month or quarter.
  3. Builds every table the dashboard shows.
  4. Applies small-cell suppression (pipeline/suppress.py): counts 1-10 hidden,
     rates hidden when they would reveal one, complementary suppression on
     tables with totals.
  5. Audits its own output and refuses to write if any person count of 1-10
     survives.

Run (demo, on synthetic data):
  python -m pipeline.aggregate
Run (provider, on a real export):
  python -m pipeline.aggregate --residents path/to/residents.csv \
      --tests path/to/ua_tests.csv --as-of 2026-11-30 --out path/to/out
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from pipeline import suppress as sp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_OF_STATE = "Outside West Virginia"


# ── Input ─────────────────────────────────────────────────────────────────────

def read_csv(path: Path) -> tuple[list[dict], bool]:
    """Rows of a CSV, skipping '#' comment lines. Flags the synthetic marker."""
    with open(path, newline="") as f:
        lines = f.readlines()
    synthetic = any("SYNTHETIC" in ln for ln in lines if ln.startswith("#"))
    body = [ln for ln in lines if not ln.startswith("#")]
    return list(csv.DictReader(body)), synthetic


def d(s: str):
    return date.fromisoformat(s) if s else None


def month_key(x: date) -> str:
    return f"{x.year}-{x.month:02d}"


def quarter_key(x: date) -> str:
    return f"{x.year} Q{(x.month - 1) // 3 + 1}"


def months_between(a: date, b: date):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield date(y, m, 15)
        m += 1
        if m == 13:
            y, m = y + 1, 1


# ── Tables ────────────────────────────────────────────────────────────────────

def tbl(title, columns, rows, count_cols=(), note=""):
    """A table record. count_cols names the columns that hold person counts,
    which the audit checks."""
    return {"title": title, "columns": columns, "rows": rows,
            "count_cols": list(count_cols), "note": note}


def build(res: list[dict], tests: list[dict], cfg: dict, as_of: date) -> dict:
    grads = set(cfg["graduation_types"])
    for r in res:
        r["_a"] = d(r["admit_date"])
        r["_d"] = d(r["discharge_date"])
        r["_end"] = r["_d"] or as_of
        r["_los"] = (r["_end"] - r["_a"]).days
        r["_grad"] = r["discharge_type"] in grads
    res = [r for r in res if r["_a"] <= as_of]
    discharged = [r for r in res if r["_d"]]
    current = [r for r in res if not r["_d"]]
    T = {}

    # KPIs
    los = [r["_los"] for r in discharged]
    emp90 = [r for r in res if r["employed_day90"] in ("Y", "N")]
    yr_ago = date(as_of.year - 1, as_of.month, min(as_of.day, 28))
    t12 = [t for t in tests if yr_ago < d(t["test_date"]) <= as_of]
    beds = 0
    for start, n in cfg["bed_schedule"]:
        if d(start) <= as_of:
            beds = n
    T["kpis"] = tbl("Headline measures", ["measure", "value", "unit", "basis"], [
        ["Residents served since opening", sp.count(len(res)), "people", "all admissions"],
        ["Living in the village now", sp.count(len(current)), "people", f"of {beds} beds"],
        ["Median length of stay", round(statistics.median(los)) if len(los) >= sp.MIN_CELL else sp.S,
         "days", f"{sp.count(len(discharged))} discharges"],
        ["Graduated", sp.rate(sum(r["_grad"] for r in discharged), len(discharged)), "%",
         "share of all discharges"],
        ["Employed at day 90", sp.rate(sum(r["employed_day90"] == "Y" for r in emp90), len(emp90)),
         "%", "residents still in the village at day 90"],
        ["Negative drug screens, past 12 months",
         sp.rate(sum(t["result"] == "Negative" for t in t12), len(t12)), "%",
         f"{sp.count(len(t12))} screens"],
    ], count_cols=())

    # Monthly census vs capacity
    first = min(r["_a"] for r in res)
    rows = []
    for m in months_between(first, as_of):
        n = sum(1 for r in res if r["_a"] <= m < r["_end"] or (r["_a"] <= m and not r["_d"]))
        cap = 0
        for start, b in cfg["bed_schedule"]:
            if d(start) <= m:
                cap = b
        rows.append([month_key(m), sp.count(n), cap])
    T["census"] = tbl("Residents in the village, mid-month", ["month", "residents", "beds"],
                      rows, count_cols=["residents"])

    # Admissions by quarter (sum = residents served, so complementary applies)
    q = Counter(quarter_key(r["_a"]) for r in res)
    keys = sorted(q)
    vals = sp.vector([q[k] for k in keys])
    T["admissions"] = tbl("Admissions by quarter", ["quarter", "admissions"],
                          [[k, v] for k, v in zip(keys, vals)], count_cols=["admissions"])

    # Retention: Kaplan-Meier, event = discharge other than graduation
    checkpoints = [0, 30, 60, 90, 120, 180, 270, 365]
    rows, surv, prev = [], 1.0, 0
    ordered = sorted(res, key=lambda r: r["_los"])
    for t in checkpoints:
        # step through event times in (prev, t]
        for day in sorted({r["_los"] for r in ordered if prev < r["_los"] <= t}):
            at_risk = sum(1 for r in ordered if r["_los"] >= day)
            events = sum(1 for r in ordered if r["_los"] == day and r["_d"] and not r["_grad"])
            if at_risk:
                surv *= 1 - events / at_risk
        at_risk_t = sum(1 for r in ordered if r["_los"] >= t)
        rows.append([t, round(100 * surv, 1) if at_risk_t >= sp.MIN_CELL else sp.S,
                     sp.count(at_risk_t)])
        prev = t
    T["retention"] = tbl("Share who had not left before graduating, by day in residence",
                         ["day", "pct_retained", "at_risk"], rows, count_cols=["at_risk"],
                         note="Kaplan-Meier estimate. Graduation and current residence are censored.")

    # Phase flow
    def reached(r, p):
        return p == 1 or bool(r.get(f"phase{p}_date"))
    rows_raw, labels = [], []
    for p, name in cfg["phases"].items():
        p = int(p)
        entered = [r for r in res if reached(r, p)]
        nxt = int(p) + 1
        moved = [r for r in entered if (reached(r, nxt) if str(nxt) in cfg["phases"] else r["_grad"])]
        left = [r for r in entered if r not in moved and r["_d"]]
        here = [r for r in entered if r not in moved and not r["_d"]]
        rows_raw.append([len(moved), len(left), len(here)])
        labels.append((p, name, len(entered)))
    sup = sp.table(rows_raw)
    T["phases"] = tbl("Movement through the phases",
                      ["phase", "name", "entered", "moved_on", "left", "still_in_phase"],
                      [[p, n, sp.count(e)] + s for (p, n, e), s in zip(labels, sup)],
                      count_cols=["entered", "moved_on", "left", "still_in_phase"],
                      note="Moved on from the last phase means graduated.")

    # Discharge outcomes by year (row = year, col = group)
    groups = cfg["discharge_groups"]
    inv = {t: g for g, ts in groups.items() for t in ts}
    years = sorted({r["_d"].year for r in discharged})
    raw = [[sum(1 for r in discharged if r["_d"].year == y and inv.get(r["discharge_type"]) == g)
            for g in groups] for y in years]
    sup = sp.table(raw)
    T["discharges"] = tbl("How residents left, by year of discharge",
                          ["year"] + list(groups) + ["total"],
                          [[y] + s + [sp.count(sum(rr))] for y, s, rr in zip(years, sup, raw)],
                          count_cols=list(groups) + ["total"])

    # GPRA-style intake vs 6-month follow-up (paired)
    fu = [r for r in res if r["gpra_6mo_completed"] == "Y"]
    # Plain-language labels: the use and arrest items ask about the 30 days before
    # each interview (intake, then six months later).
    items = [("Has a job", "employed", True), ("Has stable housing", "stable_housing", True),
             ("Used alcohol or drugs (prior 30 days)", "any_use_30d", False),
             ("Arrested (prior 30 days)", "arrested_30d", False)]
    rows = []
    for label, key, up in items:
        a = sum(r[f"gpra_intake_{key}"] == "Y" for r in fu)
        b = sum(r[f"gpra_6mo_{key}"] == "Y" for r in fu)
        rows.append([label, sp.rate(a, len(fu)), sp.rate(b, len(fu)), "higher" if up else "lower"])
    due = [r for r in res if r["gpra_6mo_completed"] in ("Y", "N")]
    T["gpra"] = tbl("At intake and six months later, same residents",
                    ["measure", "intake_pct", "six_month_pct", "better_if"], rows,
                    note=f"{sp.count(len(fu))} residents completed a six-month follow-up "
                         f"({sp.rate(len(fu), len(due))}% of those due). Includes people who had left.")

    # Employment trajectory
    rows = []
    for label, col in [("Intake", "employed_intake"), ("Day 30", "employed_day30"),
                       ("Day 90", "employed_day90"), ("Day 180", "employed_day180")]:
        base = [r for r in res if r[col] in ("Y", "N")]
        rows.append([label, sp.rate(sum(r[col] == "Y" for r in base), len(base)), sp.count(len(base))])
    T["employment"] = tbl("Employed, among residents still in the village at each point",
                          ["point", "pct_employed", "residents"], rows, count_cols=["residents"])

    # Drug screens by quarter
    byq = defaultdict(lambda: [0, 0])
    for t in tests:
        td = d(t["test_date"])
        if td <= as_of:
            byq[quarter_key(td)][0] += 1
            byq[quarter_key(td)][1] += t["result"] == "Negative"
    T["screens"] = tbl("Drug screens by quarter", ["quarter", "screens", "pct_negative"],
                       [[k, sp.count(n), sp.rate(neg, n)] for k, (n, neg) in sorted(byq.items())],
                       note="Screens are tests, not people. The same suppression rule is applied anyway.")

    # Graduation rate by MOUD status at admission
    rows = []
    for label, flag in [("On MOUD at admission", "Y"), ("Not on MOUD", "N")]:
        g = [r for r in discharged if r["moud_at_admit"] == flag]
        rows.append([label, sp.rate(sum(r["_grad"] for r in g), len(g)), sp.count(len(g))])
    T["moud"] = tbl("Graduation rate by medication for opioid use disorder (MOUD) at admission",
                    ["group", "pct_graduated", "discharges"], rows, count_cols=["discharges"])

    # Who: county of origin, referral source, age band
    c = Counter(r["county_of_origin"] if r["county_of_origin"].startswith("54") else OUT_OF_STATE
                for r in res)
    keys = sorted(c, key=lambda k: (k == OUT_OF_STATE, k))
    vals = sp.vector([c[k] for k in keys])
    T["origin"] = tbl("County of origin", ["fips", "residents"],
                      [[k, v] for k, v in zip(keys, vals)], count_cols=["residents"],
                      note="Counties with no residents are omitted (zero).")

    c = Counter(r["referral_source"] for r in res)
    keys = sorted(c, key=lambda k: -c[k])
    T["referral"] = tbl("Referral source", ["source", "residents"],
                        [[k, v] for k, v in zip(keys, sp.vector([c[k] for k in keys]))],
                        count_cols=["residents"])

    def band(r):
        dob = d(r["date_of_birth"])
        a = r["_a"]
        age = a.year - dob.year - ((a.month, a.day) < (dob.month, dob.day))
        return "18-24" if age < 25 else "25-34" if age < 35 else "35-44" if age < 45 \
            else "45-54" if age < 55 else "55+"
    c = Counter(band(r) for r in res)
    keys = ["18-24", "25-34", "35-44", "45-54", "55+"]
    T["age"] = tbl("Age at admission", ["age", "residents"],
                   [[k, v] for k, v in zip(keys, sp.vector([c[k] for k in keys]))],
                   count_cols=["residents"])
    return T


# ── Audit and output ──────────────────────────────────────────────────────────

def audit(T: dict) -> list[str]:
    """Every person-count cell must be 0, >= 11, or 'S'."""
    bad = []
    for name, t in T.items():
        idx = [t["columns"].index(c) for c in t["count_cols"]]
        for row in t["rows"]:
            for i in idx:
                v = row[i]
                if isinstance(v, int) and 1 <= v < sp.MIN_CELL:
                    bad.append(f"{name}: {row}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--residents", default=ROOT / "synthetic/export/residents.csv", type=Path)
    ap.add_argument("--tests", default=ROOT / "synthetic/export/ua_tests.csv", type=Path)
    ap.add_argument("--config", default=HERE / "config.json", type=Path)
    ap.add_argument("--as-of", default="2026-11-30")
    ap.add_argument("--out", default=HERE / "out", type=Path)
    a = ap.parse_args(argv)

    res, syn1 = read_csv(a.residents)
    tests, syn2 = read_csv(a.tests)
    cfg = json.loads(a.config.read_text())
    as_of = date.fromisoformat(a.as_of)
    T = build(res, tests, cfg, as_of)

    bad = audit(T)
    if bad:
        raise SystemExit("Refusing to write: unsuppressed small counts\n" + "\n".join(bad))

    a.out.mkdir(parents=True, exist_ok=True)
    meta = {"program": cfg["program"], "as_of": a.as_of[:7], "synthetic": syn1 or syn2,
            "min_cell": sp.MIN_CELL, "phases": cfg["phases"]}
    (a.out / "aggregates.json").write_text(json.dumps({"meta": meta, "tables": T}, indent=1))
    for name, t in T.items():
        with open(a.out / f"{name}.csv", "w", newline="") as f:
            if meta["synthetic"]:
                f.write("# SYNTHETIC DATA - demonstration only, not Semper Liberi results\n")
            f.write(f"# {t['title']}. 'S' = suppressed (1-10 people, or would reveal such a count).\n")
            w = csv.writer(f)
            w.writerow(t["columns"])
            w.writerows(t["rows"])
    print(f"aggregate: {len(T)} tables -> {a.out}  (synthetic={meta['synthetic']}, audit passed)")


if __name__ == "__main__":
    main()
