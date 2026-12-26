"""Command line interface.

    python -m staircase.cli --waist 180
    python -m staircase.cli --method segmented --landing-support beam \
        --beam-width 300 --beam-depth 550 --end-hook
    python -m staircase.cli --compare --json out.json
    python -m staircase.cli --dxf out/stair.dxf --pdf out/stair.pdf --dwg
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .design import Input, design
from .report import print_compare, print_design, to_json


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="staircase",
                                 description="IS 456:2000 RCC stair design "
                                             "(screening aid)")
    ap.add_argument("--height", type=float, default=3000.0,
                    help="floor-to-floor height, mm")
    ap.add_argument("--riser", type=float, default=150.0)
    ap.add_argument("--tread", type=float, default=300.0)
    ap.add_argument("--landing", type=float, default=1200.0,
                    help="landing width, mm")
    ap.add_argument("--flight-width", type=float, default=1200.0)
    ap.add_argument("--waist", type=float, default=None,
                    help="waist depth mm (default span/22)")
    ap.add_argument("--fck", type=float, default=20.0)
    ap.add_argument("--fy", type=int, default=500)
    ap.add_argument("--ll", type=float, default=3.0)
    ap.add_argument("--method", choices=["equivalent_udl", "segmented"],
                    default="equivalent_udl")
    ap.add_argument("--support", choices=["simply_supported", "continuous",
                                          "cantilever"], default="simply_supported")
    ap.add_argument("--landing-support", choices=["beam", "wall"],
                    default="beam")
    ap.add_argument("--wall-thickness", type=float, default=230.0)
    ap.add_argument("--beam-span", type=float, default=3230.0,
                    help="effective beam span, mm (22.2)")
    ap.add_argument("--beam-width", type=float, default=300.0)
    ap.add_argument("--beam-depth", type=float, default=550.0)
    ap.add_argument("--monolithic", action=argparse.BooleanOptionalAction,
                    default=True)
    ap.add_argument("--end-hook", action="store_true",
                    help="90 deg hooks at beam ends (26.2.2.2 credit)")
    ap.add_argument("--masonry-unit", type=float, default=7.5,
                    help="brick unit strength N/mm2 (5/7.5/10/15)")
    ap.add_argument("--mortar", default="M2", choices=["M1", "M2", "M3"])
    ap.add_argument("--column-width", type=float, default=230.0)
    ap.add_argument("--column-depth", type=float, default=230.0)
    ap.add_argument("--column-height", type=float, default=3000.0)
    ap.add_argument("--column-bar", type=int, default=12)
    ap.add_argument("--compare", action="store_true",
                    help="all four landing arrangements side by side")
    ap.add_argument("--json", type=Path, help="write result JSON here")
    ap.add_argument("--dxf", type=Path, help="write drawing sheets (DXF) here")
    ap.add_argument("--dwg", action="store_true",
                    help="also try DXF->DWG via ODA File Converter")
    ap.add_argument("--pdf", type=Path, help="write A3 PDF report here")
    ap.add_argument("--calc", type=Path,
                    help="write computation sheets CS-01..CS-19 to this folder")
    ap.add_argument("--strict", action="store_true",
                    help="treat a padstone defect as a hard failure (exit 1)")
    return ap


def _input_from_args(a) -> Input:
    return Input(floor_height=a.height, target_riser=a.riser, tread=a.tread,
                 landing_width=a.landing, flight_width=a.flight_width,
                 waist=a.waist, fck=a.fck, fy=a.fy, ll=a.ll,
                 support=a.support, method=a.method,
                 landing_support=a.landing_support,
                 wall_thickness=a.wall_thickness, beam_span=a.beam_span,
                 beam_width=a.beam_width, beam_depth=a.beam_depth,
                 monolithic=a.monolithic, end_hook=a.end_hook,
                 masonry_unit=a.masonry_unit, mortar=a.mortar,
                 column_width=a.column_width, column_depth=a.column_depth,
                 column_height=a.column_height, column_bar=a.column_bar)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    inp = _input_from_args(args)

    rc = 0
    dres = None
    if args.compare:
        from .compare import compare
        r = compare(inp)
        print_compare(r)
        rec = r["recommendation"]["option"]
        rc = 0 if rec != "none" else 1
    else:
        r = design(inp)
        print_design(r)
        dres = r
        rc = 0 if r["ok"] else 1

    from .sheets import padstone_defect, padstone_state
    note = padstone_defect(r)
    if note:
        print(f"PADSTONE: {note}", file=sys.stderr)
        rc = 1 if args.strict else 2

    if args.json:
        r["padstone"] = padstone_state(r)
        args.json.write_text(to_json(r))
        print(f"wrote {args.json}")

    if args.calc or args.dxf or args.pdf:
        if args.compare:
            # sheets and drawings need a full design() result; reuse the
            # recommended arrangement's support condition and borrow end data
            # for the column/padstone sheets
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

        if args.calc:
            from . import sheets as sheet_mod
            written = sheet_mod.write(dres, args.calc,
                                      compare=r if args.compare else None)
            print(f"{len(written)} computation sheets -> {args.calc}")

        if args.dxf or args.pdf:
            try:
                from .draw import build as build_drawings, to_dwg
            except ImportError:
                print("drawings extras not installed: pip install -e \".[drawings]\"",
                      file=sys.stderr)
                return 2
            outdir = (args.dxf or args.pdf).parent / "sheets"
            sheets = build_drawings(dres, outdir)
            for name, p in sheets.items():
                print(f"{name}: {p}")
            if args.dwg:
                for dxf in list(sheets.values()):
                    if not to_dwg(dxf):
                        print("DWG: ODA File Converter not found, DXF only")
                        break
            if args.pdf:
                try:
                    from .pdf import build as build_pdf
                except ImportError:
                    print("pdf extras not installed", file=sys.stderr)
                    return 2
                out = build_pdf(dres, sheets, args.pdf, outdir / "tmp",
                                compare=r if args.compare else None)
                print(f"wrote {out}")

    return rc


if __name__ == "__main__":
    sys.exit(main())
