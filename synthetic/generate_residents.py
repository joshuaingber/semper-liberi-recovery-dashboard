"""
SYNTHETIC DATA GENERATOR. Every record this writes is invented. No row describes
a real person, and no aggregate built from these rows is a Semper Liberi result.

Purpose: produce a stand-in for the CSV files a recovery residence could export
from Behave Health (Live Reports -> CSV), so the de-identification pipeline and
the dashboard can be built and tested without anyone outside the provider ever
seeing real records.

Column names are our guess at a sensible export layout, NOT Behave Health's
actual field names. pipeline/schema.md lists each column so the provider can map
their real report columns onto it.

Assumptions (all invented, all tunable below):
  - Beds open in steps from 8 (June 2020) to 48 (September 2025).
  - Three in-residence phases: 1 Stabilization (day 0), 2 Employment and
    responsibility (day 60), 3 Independence (day 180). Graduates either move to
    independent housing or sign a Recovery Village lease. Hartiens should
    confirm or replace this structure.
  - Outcome rates are set to plausible, unremarkable values. They are not
    calibrated to any published recovery-housing study.

Run:  python -m synthetic.generate_residents      (seeded; same output every run)
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261206
AS_OF = date(2026, 11, 30)
OUT = Path(__file__).resolve().parent / "export"

# (date beds become available, beds added)
BED_SCHEDULE = [(date(2020, 6, 1), 8), (date(2021, 4, 1), 8), (date(2022, 3, 1), 8),
                (date(2023, 5, 1), 8), (date(2024, 6, 1), 8), (date(2025, 9, 1), 8)]
HOUSES = ["House A", "House B", "House C", "House D", "House E", "House F"]

COUNTY_WEIGHTS = [("54003", 38), ("54037", 14), ("54065", 5), ("54027", 3), ("54057", 2),
                  ("54039", 4), ("54061", 3), ("54031", 1), ("54023", 1), ("54011", 2),
                  ("54033", 2), ("54107", 2), ("54081", 2), ("54049", 1), ("54077", 1),
                  ("OOS-MD", 9), ("OOS-VA", 7), ("OOS-PA", 3)]
REFERRALS = [("Mountaineer Recovery Center", 45), ("Other residential treatment", 20),
             ("Drug or treatment court", 13), ("Hospital, ED or detox", 10),
             ("Self or family", 12)]

DISCHARGE = {
    "early": [("Left before completion", 55), ("Relapse or rule violation", 35),
              ("Transferred to higher level of care", 10)],
    "mid": [("Left before completion", 35), ("Relapse or rule violation", 30),
            ("Moved to other stable housing", 25), ("Incarcerated", 10)],
    "complete": [("Graduated: independent housing", 70),
                 ("Graduated: Recovery Village lease", 30)],
}


def pick(rng, pairs):
    vals, w = zip(*pairs)
    return rng.choices(vals, weights=w)[0]


def bern(rng, p):
    return "Y" if rng.random() < p else "N"


def make_resident(rng, rid, admit, house):
    referral = pick(rng, REFERRALS)
    moud = rng.random() < 0.55
    from_tx = referral in ("Mountaineer Recovery Center", "Other residential treatment")
    p_complete = 0.38 + (0.06 if from_tx else 0) + (0.04 if moud else 0)
    p_early = 0.30 - (0.05 if from_tx else 0)
    u = rng.random()
    fate = "complete" if u < p_complete else ("early" if u < p_complete + p_early else "mid")
    if fate == "early":
        los = min(44, max(1, int(rng.expovariate(1 / 16)) + 1))
    elif fate == "mid":
        los = rng.randint(45, 199)
    else:
        los = int(min(560, max(181, rng.gammavariate(6, 50))))
    dtype = pick(rng, DISCHARGE[fate])
    discharge = admit + timedelta(days=los)
    current = discharge > AS_OF
    days_in = (AS_OF - admit).days if current else los

    age = int(rng.triangular(19, 63, 31))
    dob = admit - timedelta(days=age * 365 + rng.randint(0, 364))
    good = 1.0 if fate == "complete" else (0.75 if fate == "mid" else 0.5)

    def emp_at(d, base):
        if days_in < d:
            return ""
        return bern(rng, base * (0.75 + 0.35 * good))

    phase2 = admit + timedelta(days=60) if days_in >= 60 and rng.random() < 0.92 else None
    phase3 = (admit + timedelta(days=180)
              if phase2 and days_in >= 180 and rng.random() < 0.9 else None)
    phase = 3 if phase3 else (2 if phase2 else 1)

    # GPRA-style items: intake and 6-month follow-up (past-30-day reference).
    use_in = bern(rng, 0.25 if from_tx else 0.75)
    arrest_in = bern(rng, 0.14 + (0.12 if referral == "Drug or treatment court" else 0))
    housed_in = bern(rng, 0.22)
    emp_in = bern(rng, 0.18)
    fu_due = admit + timedelta(days=182) <= AS_OF
    fu_done = fu_due and rng.random() < (0.85 if fate != "early" else 0.45)
    if fu_done:
        stayed = days_in >= 182
        use_6 = bern(rng, 0.10 if stayed else 0.42)
        arrest_6 = bern(rng, 0.03 if stayed else 0.13)
        housed_6 = bern(rng, 0.96 if stayed else 0.48)
        emp_6 = bern(rng, 0.74 if stayed else 0.40)
    else:
        use_6 = arrest_6 = housed_6 = emp_6 = ""

    return {
        "resident_id": f"R{rid:05d}",
        "full_name": f"Synthetic Resident {rid:04d}",
        "date_of_birth": dob.isoformat(),
        "sex": "F" if rng.random() < 0.38 else "M",
        "county_of_origin": pick(rng, COUNTY_WEIGHTS),
        "referral_source": referral,
        "house": house,
        "admit_date": admit.isoformat(),
        "discharge_date": "" if current else discharge.isoformat(),
        "discharge_type": "" if current else dtype,
        "current_phase": phase if current else "",
        "phase2_date": phase2.isoformat() if phase2 else "",
        "phase3_date": phase3.isoformat() if phase3 else "",
        "moud_at_admit": "Y" if moud else "N",
        "employed_intake": emp_in,
        "employed_day30": emp_at(30, 0.35),
        "employed_day90": emp_at(90, 0.62),
        "employed_day180": emp_at(180, 0.74),
        "meetings_per_week": round(min(14, max(0, rng.gauss(4.5, 1.5))), 1),
        "gpra_intake_any_use_30d": use_in,
        "gpra_intake_arrested_30d": arrest_in,
        "gpra_intake_stable_housing": housed_in,
        "gpra_intake_employed": emp_in,
        "gpra_6mo_completed": "Y" if fu_done else ("N" if fu_due else ""),
        "gpra_6mo_any_use_30d": use_6,
        "gpra_6mo_arrested_30d": arrest_6,
        "gpra_6mo_stable_housing": housed_6,
        "gpra_6mo_employed": emp_6,
        "_fate": fate, "_los": days_in,
    }


def ua_tests(rng, res):
    """Roughly weekly random drug screens while in residence."""
    admit = date.fromisoformat(res["admit_date"])
    end = date.fromisoformat(res["discharge_date"]) if res["discharge_date"] else AS_OF
    relapse = res["discharge_type"] == "Relapse or rule violation"
    tests, d = [], admit + timedelta(days=rng.randint(1, 4))
    while d < end:
        late = relapse and (end - d).days < 15
        p_pos = 0.6 if late else (0.07 if (d - admit).days < 30 else 0.03)
        tests.append({"resident_id": res["resident_id"], "test_date": d.isoformat(),
                      "result": "Positive" if rng.random() < p_pos else "Negative"})
        d += timedelta(days=rng.randint(5, 9))
    return tests


def main():
    rng = random.Random(SEED)
    residents, rid = [], 1
    bed_no = 0
    for opened, n in BED_SCHEDULE:
        for _ in range(n):
            house = HOUSES[bed_no // 8]
            bed_no += 1
            t = opened
            while True:
                admit = t + timedelta(days=rng.randint(3, 21))
                if admit > AS_OF:
                    break
                r = make_resident(rng, rid, admit, house)
                rid += 1
                residents.append(r)
                if not r["discharge_date"]:
                    break
                t = date.fromisoformat(r["discharge_date"])
    residents.sort(key=lambda r: r["admit_date"])
    tests = [t for r in residents for t in ua_tests(rng, r)]

    OUT.mkdir(parents=True, exist_ok=True)
    cols = [c for c in residents[0] if not c.startswith("_")]
    with open(OUT / "residents.csv", "w", newline="") as f:
        f.write("# SYNTHETIC DATA - invented records, not real people, not Semper Liberi results\n")
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(residents)
    with open(OUT / "ua_tests.csv", "w", newline="") as f:
        f.write("# SYNTHETIC DATA - invented records, not real people, not Semper Liberi results\n")
        w = csv.DictWriter(f, fieldnames=["resident_id", "test_date", "result"])
        w.writeheader()
        w.writerows(tests)
    cur = sum(1 for r in residents if not r["discharge_date"])
    print(f"synthetic: {len(residents)} residents ({cur} current), {len(tests)} drug screens")


if __name__ == "__main__":
    main()
