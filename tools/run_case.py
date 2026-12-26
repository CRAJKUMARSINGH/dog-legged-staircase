"""Run one named design case into Projects/<date>/<case>/{inputs,outputs}.

Standing order: every design run gets a date-named case folder with the
inputs and outputs kept strictly separate.

    python tools/run_case.py --date 2026-12-26 --case stair-01 \
        --inputs Projects/2026-12-26/stair-01/inputs/design.json \
        --compare --drawings

inputs/design.json is a flat dict of Input field names, e.g.
    {"waist": 180, "method": "segmented", "beam_depth": 600}
Missing keys fall back to Input defaults. The file is copied into the case
folder if it lives elsewhere.
"""
import argparse
import contextlib
import io
import json
import shutil
import sys
from dataclasses import fields
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from staircase.design import Input, design
from staircase.calcsheet import render as render_calcsheet
from staircase.compare import compare
from staircase.report import print_compare, print_design, to_json


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--case", required=True, help="case slug, e.g. stair-01")
    ap.add_argument("--inputs", type=Path,
                    help="JSON file of Input fields (copied into inputs/)")
    ap.add_argument("--compare", action="store_true",
                    help="run all four landing arrangements")
    ap.add_argument("--drawings", action="store_true",
                    help="also emit DXF sheets + PDF into outputs/")
    ap.add_argument("--dwg", action="store_true",
                    help="try DXF->DWG via ODA File Converter")
    args = ap.parse_args()

    case_dir = ROOT / "Projects" / args.date / args.case
    in_dir, out_dir = case_dir / "inputs", case_dir / "outputs"
    in_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- inputs ----
    valid = {f.name for f in fields(Input)}
    params = {}
    src = args.inputs
    if src and src.exists():
        params = json.loads(src.read_text())
        unknown = set(params) - valid
        if unknown:
            print(f"warning: ignoring unknown input keys {sorted(unknown)}",
                  file=sys.stderr)
        params = {k: v for k, v in params.items() if k in valid}
    dest = in_dir / "design.json"
    if src and Path(src).resolve() != dest.resolve():
        shutil.copy2(src, dest)
    else:
        dest.write_text(json.dumps(params, indent=2))
    print(f"inputs : {dest}")

    inp = Input(**params)

    # ---- run ----
    buf = io.StringIO()
    if args.compare:
        r = compare(inp)
        with contextlib.redirect_stdout(buf):
            print_compare(r)
        rc = 0 if r["recommendation"]["option"] != "none" else 1
        (out_dir / "result.json").write_text(
            json.dumps(r, indent=2, default=str))
    else:
        r = design(inp)
        with contextlib.redirect_stdout(buf):
            print_design(r)
        rc = 0 if r["ok"] else 1
        (out_dir / "result.json").write_text(to_json(r))

    sheet = out_dir / "computation_sheet.md"
    sheet.write_text(render_calcsheet(r))
    print(f"sheet  : {sheet}")

    report = out_dir / "report.txt"
    report.write_text(buf.getvalue())
    print(f"report : {report}")
    print(f"result : {out_dir / 'result.json'}")
    print(f"exit   : {rc}  (0 = pass/recommended, 1 = fail/none)")

    # ---- drawings ----
    if args.drawings:
        from staircase.draw import build as build_drawings, to_dwg
        from staircase.pdf import build as build_pdf
        sheets_dir = out_dir / "sheets"
        dres = r
        if args.compare:
            # drawings need a design() dict; use the recommended support
            from dataclasses import replace
            rec = r["recommendation"]["option"]
            support = "wall" if rec == "A" else "beam"
            dres = design(replace(inp, method="segmented",
                                  landing_support=support))
            for k in ("option_b", "option_c", "option_d"):
                if r[k]["ends"]:
                    dres["ends"] = [{"kind": e["kind"], "data": e["data"]}
                                    for e in r[k]["ends"]]
                    break
        sheets = build_drawings(dres, sheets_dir)
        for name, p in sheets.items():
            print(f"{name}: {p}")
        if args.dwg:
            for dxf in list(sheets.values()):
                if not to_dwg(dxf):
                    print("DWG: ODA File Converter not found, DXF only")
                    break
        sheet_text = (out_dir / "computation_sheet.md").read_text()
        pdf = build_pdf(r, sheets, out_dir / "report.pdf", sheets_dir / "tmp",
                        sheet_text=sheet_text)
        print(f"pdf    : {pdf}")

    return rc


if __name__ == "__main__":
    sys.exit(main())
