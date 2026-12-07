# Input schema for `pipeline/aggregate.py`

These column names are our layout, **not** Behave Health's field names. Behave's
Live Reports can export CSV. Build one report per file below, then rename or
reorder its columns to match. Lines starting with `#` are ignored.

Dates are `YYYY-MM-DD`. Yes/no fields are `Y`, `N`, or blank (not asked or not
reached yet).

## `residents.csv`: one row per residential episode

| Column | Meaning | Published? |
|---|---|---|
| `resident_id` | Behave client ID | Never. Not read. |
| `full_name` | Name | Never. Not read. |
| `date_of_birth` | DOB | Only as a 10-year age band |
| `sex` | M / F | Not shown in the demo |
| `county_of_origin` | 5-digit FIPS, or any non-WV code (e.g. `OOS-MD`) | County counts, suppressed |
| `referral_source` | Free category | Counts, suppressed |
| `house` | House name | Not shown |
| `admit_date`, `discharge_date` | Episode dates; blank discharge = current | Month or quarter only |
| `discharge_type` | Category; mapped to groups in `config.json` | Counts by year, suppressed |
| `current_phase` | 1-3 for current residents | Phase counts |
| `phase2_date`, `phase3_date` | Date the resident moved up | Phase counts |
| `moud_at_admit` | On medication for opioid use disorder at admission | Rate, suppressed |
| `employed_intake`, `employed_day30`, `employed_day90`, `employed_day180` | Employed at each point (blank if not in residence then) | Rates |
| `meetings_per_week` | Average recovery meetings attended | Not shown in the demo |
| `gpra_intake_*`, `gpra_6mo_*` | `any_use_30d`, `arrested_30d`, `stable_housing`, `employed` | Paired rates |
| `gpra_6mo_completed` | `Y` done, `N` due but missed, blank not yet due | Follow-up rate |

## `ua_tests.csv`: one row per drug screen

| Column | Meaning |
|---|---|
| `resident_id` | Links to residents (never published) |
| `test_date` | Date of screen (quarter only is published) |
| `result` | `Negative` or `Positive` |

## `config.json`

Program facts that aren't in the records: bed counts over time, phase names,
which discharge types count as graduation, and how discharge types group. The
demo values are placeholders.

## Open questions for Semper Liberi

- The real phase structure and when residents move between phases.
- Which Behave reports hold employment, meeting attendance and GPRA items.
- The measures the grant agreement requires.
