"""
Small-cell suppression rules. Standard library only.

The rule follows the CMS cell-size suppression policy: no published count may be
between 1 and 10. Zero may be shown. Suppressed cells are written as the string
"S" in JSON and CSV output, so a reader can tell them apart from a true zero or
a missing value.

Three rules:
  1. count(n): hide n if 1 <= n <= 10.
  2. rate(num, den): hide the rate if den < 11, or if num or (den - num) is
     1-10. Otherwise a published rate plus a published denominator would let a
     reader back out a small count.
  3. Complementary suppression on any table that also publishes totals: if a
     row or column has exactly one hidden cell, hide the next-smallest nonzero
     cell too, so the hidden value can't be found by subtraction. Repeat until
     no row or column has a lone hidden cell.
"""
from __future__ import annotations

MIN_CELL = 11
S = "S"


def count(n: int):
    return S if 1 <= n < MIN_CELL else n


def rate(num: int, den: int, digits: int = 1):
    if den < MIN_CELL or 1 <= num < MIN_CELL or 1 <= den - num < MIN_CELL:
        return S
    return round(100.0 * num / den, digits)


def _fix_line(raw: list[int], out: list) -> bool:
    """One row or column: if exactly one cell is hidden, hide the next smallest."""
    hidden = [i for i, v in enumerate(out) if v == S]
    if len(hidden) != 1:
        return False
    cands = [i for i, v in enumerate(out) if v != S and raw[i] > 0]
    if not cands:
        return False
    j = min(cands, key=lambda i: raw[i])
    out[j] = S
    return True


def vector(raw: list[int]) -> list:
    """Suppress a 1-D distribution whose total is published."""
    out = [count(v) for v in raw]
    _fix_line(raw, out)
    return out


def table(raw: list[list[int]]) -> list[list]:
    """Suppress a 2-D table whose row and column totals are both published."""
    out = [[count(v) for v in row] for row in raw]
    changed = True
    while changed:
        changed = False
        for r in range(len(raw)):
            changed |= _fix_line(raw[r], out[r])
        for c in range(len(raw[0]) if raw else 0):
            col_raw = [raw[r][c] for r in range(len(raw))]
            col_out = [out[r][c] for r in range(len(raw))]
            if _fix_line(col_raw, col_out):
                changed = True
                for r in range(len(raw)):
                    out[r][c] = col_out[r]
    return out
