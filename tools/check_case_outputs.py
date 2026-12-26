"""Gate: committed case output trees must hold the full sheet set.

Catches the failure that started this: an outputs/ tree left behind by an
older sheet register, where files are simply absent and nothing notices.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from staircase import sheets as sheet_mod


def _trees(calc: Path):
    yield calc
    yield from sorted(d for d in calc.iterdir()
                      if d.is_dir() and d.name.startswith("option-"))


def main() -> int:
    fails: list[str] = []
    for calc in sorted((ROOT / "Projects").glob("*/*/outputs/calc")):
        for tree in _trees(calc):
            got = tuple(sorted(p.name.split("_")[0]
                               for p in tree.glob("CS-*.txt")))
            rel = tree.relative_to(ROOT)
            if got != sheet_mod.EXPECTED_CODES:
                missing = set(sheet_mod.EXPECTED_CODES) - set(got)
                fails.append(f"{rel}: {len(got)} sheets, "
                             f"missing {sorted(missing)}")
            if not (tree / "index.txt").exists():
                fails.append(f"{rel}: index.txt missing")
    if fails:
        print("FAIL")
        for f in fails:
            print("  -", f)
        print("\nregenerate with tools/run_case.py, "
              "do not hand-edit outputs/")
        return 1
    print("OK  every committed calc tree holds the full sheet set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
