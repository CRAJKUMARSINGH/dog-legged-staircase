"""Gate: every committed case folder must be complete and consistent.

A crashed run leaves result.json and no sheets. A hand-made folder leaves
neither. check_sheets.py exercises only its own temp trees, so nothing else
catches either.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from staircase import sheets as sheet_mod

COVERAGE = (f"SHEETS {len(sheet_mod.EXPECTED_CODES)}/"
            f"{len(sheet_mod.EXPECTED_CODES)} emitted")


def _trees(calc: Path):
    yield calc
    yield from sorted(d for d in calc.iterdir()
                      if d.is_dir() and d.name.startswith("option-"))


def _check_case(case: Path, fails: list[str], strict_calc: bool) -> None:
    rel = case.relative_to(ROOT)
    if not (case / "inputs" / "design.json").exists():
        fails.append(f"{rel}: no inputs/design.json")
    out = case / "outputs"
    if not out.is_dir():
        fails.append(f"{rel}: no outputs/ directory")
        return

    res_p = out / "result.json"
    if not res_p.exists():
        fails.append(f"{rel}: no outputs/result.json (crashed or hand-made)")
        return
    try:
        res = json.loads(res_p.read_text())
    except json.JSONDecodeError as exc:
        fails.append(f"{rel}: result.json is not JSON ({exc})")
        return

    emitted = (res.get("sheet_coverage") or {}).get("emitted")
    if emitted != len(sheet_mod.EXPECTED_CODES):
        fails.append(f"{rel}: sheet_coverage.emitted is {emitted!r}")

    calc = out / "calc"
    if not calc.is_dir():
        if strict_calc or (out / "computation_sheet.md").exists():
            fails.append(f"{rel}: computation sheet present but calc/ missing")
        return

    for tree in _trees(calc):
        got = tuple(sorted(p.name.split("_")[0]
                           for p in tree.glob("CS-*.txt")))
        rel_tree = tree.relative_to(ROOT)
        if got != sheet_mod.EXPECTED_CODES:
            missing = set(sheet_mod.EXPECTED_CODES) - set(got)
            fails.append(f"{rel_tree}: {len(got)} sheets, "
                         f"missing {sorted(missing)}")
        if not (tree / "index.txt").exists():
            fails.append(f"{rel_tree}: index.txt missing")

    report = out / "report.txt"
    if not report.exists():
        fails.append(f"{rel}: no report.txt")
    elif COVERAGE not in report.read_text():
        fails.append(f"{rel}: report.txt has no '{COVERAGE}' line")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict-calc", action="store_true",
                    help="require calc/ even when --no-calc was used")
    args = ap.parse_args()

    cases = sorted(p for p in (ROOT / "Projects").glob("*/*") if p.is_dir())
    if not cases:
        print("FAIL\n  - no case folders under Projects/")
        return 1

    fails: list[str] = []
    for case in cases:
        _check_case(case, fails, args.strict_calc)

    if fails:
        print("FAIL")
        for f in fails:
            print("  -", f)
        print("\nregenerate with tools/run_case.py; "
              "do not hand-edit outputs/")
        return 1
    print(f"OK  {len(cases)} case folders complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
