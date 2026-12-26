# staircase-design

Python + Excel implementation of an IS 456:2000 RCC dog-legged stair design —
flight, landing slab, landing beam (with torsion per 41.3), masonry bearing,
padstone, and column checks (39.3 / 39.6 biaxial). Reproduces the benchmark
hand calc in `docs/worked_example.md`.

**Not a substitute for an engineer's check.** Screening aid only: no crack
width, vibration, fire, seismic, bar marks, laps or bending schedules.

## Install

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"                            # core + pytest
pip install -e ".[drawings]"                       # optional DXF/PDF sheets
```

## CLI

```bash
python -m staircase.cli --waist 180                      # benchmark flight
python -m staircase.cli --method segmented --waist 180 \
    --landing-support beam --end-hook                    # flight+landing+beam
python -m staircase.cli --compare --waist 180            # all 4 arrangements
python -m staircase.cli --compare --json out.json
python tools/sweep.py --clear 3000                       # beam section sweep
python -m staircase.cli --dxf out/stair.dxf --pdf out/stair.pdf --dwg
python excel/build_workbook.py                           # Stair_Design_IS456.xlsx
```

## Benchmark

`python -m staircase.cli --waist 180` → 20 risers R150, going 2700, span 3900,
DL 7.91, Wu 16.36, Mu 31.1 kNm/m, Ast 506 mm²/m → **T12 @ 200**, distribution
**T8 @ 225** (223 ≥ 216 mm²/m), τv 0.21, L/d 25.3 vs allowable 33.3.

The landing beam, not the flight, governs once torsion is included: at
230 × 230 columns only the wall-bearing option (A) clears — see
`docs/worked_example.md`.

## Layout

```
src/staircase/   is456, geometry, common, design, landing, masonry,
                 columns, interaction, ends, compare, report, cli,
                 draw, pdf
excel/           build_workbook.py, StairEngine.bas (VBA mirror)
tools/           sweep.py
tests/           benchmark + comparison tests
docs/            worked example and limits
web/             live browser calculator (engine ported to JS)
```

## Standing order — where inputs and outputs live

**Every design run goes in `Projects/<YYYY-MM-DD>/<case-name>/` with inputs
and outputs strictly separated:**

```
Projects/
└── 2026-12-26/
    └── stair-01/
        ├── inputs/
        │   └── design.json      # the exact Input fields used
        └── outputs/
            ├── computation_sheet.md  # step-by-step hand-calc style sheet
            ├── calc/             # CS-01..CS-19 sheets + index.txt
            ├── report.txt       # check table + all CS sheets appended
            ├── result.json      # full engine result
            ├── report.pdf       # A3 calc + computation + drawing sheets
            └── sheets/          # SK-01..05 DXF drawings (--drawings)
```

Run a case (creates the folders if missing, copies your JSON into
`inputs/`):

```bash
python tools/run_case.py --date 2026-12-26 --case stair-01 \
    --inputs path/to/design.json --compare --drawings
```

- `design.json` is a flat dict of `Input` field names
  (`waist`, `method`, `beam_depth`, `column_bar`, ...); unknown keys warn
  and are ignored, missing keys use defaults.
- Exit code: `0` = PASS / option recommended, `1` = FAIL / none.
- `--compare` writes all four arrangements to `result.json`;
  `--drawings` adds DXF sheets + PDF to `outputs/`.
- First demo case: `Projects/2026-12-26/stair-01/` (3300 mm floor,
  segmented, 300×600 beam, PASS).

**Folders are always kept, even when empty.** `inputs/`, `outputs/`,
`calc/`, `sheets/` and every project/case directory stay in place — never
delete an empty folder; it marks where the next run's artifacts belong.

**Session log:** `creat.md` at the repo root is the running session chat
log — it is updated at least every ~12 minutes while work is in progress
and records what was done, what is pending, and where outputs live.

## Tests

```bash
pytest -q    # benchmark reproduction, segmented, torsion, compare, sheet set
python tools/check_sheets.py --pdf   # gate: all 18 sheets, both support cases
```
