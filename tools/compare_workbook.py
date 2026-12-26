"""Parity gate: an evaluated workbook must agree with result.json.

    soffice --headless --convert-to xlsx --outdir /tmp/eval \
        excel/Stair_Design_IS456.xlsx
    python tools/compare_workbook.py /tmp/eval/Stair_Design_IS456.xlsx \
        Projects/2026-12-26/ci-bench/outputs/result.json

Pass the CONVERTED file, never the openpyxl-written one: with
data_only=True an uncalculated workbook returns None for every formula
and the gate would pass vacuously.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

NORM = {"PASS": "PASS", "WARN": "PASS", "FAIL": "FAIL", "N/A": "N/A"}


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _engine(res: dict) -> dict[str, dict]:
    return {c["name"]: c for c in res["checks"]}


def _workbook(path: Path):
    wb = openpyxl.load_workbook(path, data_only=True)
    reg = wb["Check_Register"]
    hdr = [reg.cell(1, c).value for c in range(1, reg.max_column + 1)]
    col = {str(h).strip().lower(): i + 1 for i, h in enumerate(hdr) if h}
    for need in ("name", "status"):
        if need not in col:
            raise SystemExit(f"Check_Register has no {need!r} column")
    rows = {}
    for r in range(2, reg.max_row + 1):
        name = reg.cell(r, col["name"]).value
        if not name:
            continue
        rows[str(name).strip()] = {
            "status": str(reg.cell(r, col["status"]).value or "").strip().upper(),
            "sheet": (str(reg.cell(r, col["sheet"]).value).strip()
                      if "sheet" in col else ""),
            "actual": reg.cell(r, col["actual"]).value if "actual" in col else None,
        }
    tabs = {n.split()[0]: n for n in wb.sheetnames if n.startswith("CS-")}
    return rows, tabs, wb


def main() -> int:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    wb_path, res_path = Path(sys.argv[1]), Path(sys.argv[2])
    res = json.loads(res_path.read_text())
    eng = _engine(res)
    rows, tabs, wb = _workbook(wb_path)
    fails: list[str] = []

    for code in sorted({c.get("sheet") for c in res["checks"]}):
        if code and code not in tabs:
            fails.append(f"missing tab for {code}")

    if len(rows) != len(eng):
        fails.append(f"register has {len(rows)} rows for {len(eng)} engine checks")

    for name, c in eng.items():
        got = rows.get(name)
        if got is None:
            fails.append(f"register missing check: {name}")
            continue
        want = NORM.get(str(c["status"]).upper(), "FAIL")
        if got["status"] != want:
            fails.append(f"{name}: engine {c['status']} vs workbook {got['status']}")
        ea, wa = _f(c.get("actual")), _f(got["actual"])
        if ea is not None and wa is not None and abs(ea - wa) > 1e-6:
            fails.append(f"{name}: actual {ea} vs workbook {wa}")
        if c.get("sheet") and got["sheet"] and got["sheet"] != c["sheet"]:
            fails.append(f"{name}: sheet {c['sheet']} vs workbook {got['sheet']}")

    for code, tab in tabs.items():
        ws = wb[tab]
        own = [r["status"] for r in rows.values() if r["sheet"] == code]
        worst = ("FAIL" if "FAIL" in own else
                 "N/A" if own and all(s == "N/A" for s in own) else "PASS")
        got = str(ws["F1"].value or "").strip().upper()
        if got != worst:
            fails.append(f"{tab}: F1 {got or '(empty)'} but rows say {worst}")

    if fails:
        print(f"FAIL  {len(fails)} discrepancies")
        for f in fails:
            print("  -", f)
        return 1
    print(f"OK  {len(rows)} checks, {len(tabs)} tabs, verdicts agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
