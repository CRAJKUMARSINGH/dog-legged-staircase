# Session log — dog-legged staircase package

Running log of work in this repo. Updated at least every ~12 minutes while
work is in progress (standing order, see README).

## 2026-12-26 — session entries

- Built the full IS 456:2000 dog-legged stair design package from
  `CODE JUNCTION/DRAFT.txt` (now `new 1.txt`): Python engine
  (`src/staircase/`), Excel workbook + VBA, DXF/PDF drawings, web
  calculator, tests, docs.
- Fixed draft-internal inconsistencies (kept formulas, corrected test
  expectations and Excel unit bugs — see commit b25ef8b notes).
- Added `tools/run_case.py` standing order: every run lands in
  `Projects/<date>/<case>/inputs|outputs`. Demo case stair-01 committed.
- Pushed repo to github.com/CRAJKUMARSINGH/dog-legged-staircase (main).
- Added `calcsheet.py` narrative computation sheet -> `computation_sheet.md`
  and PDF pages (commit de5bb3c).
- Applied CS-01..CS-18 sheet set (`sheets.py`): per-sheet .txt in
  `outputs/calc/`, index.txt, appended to report.txt, A3 PDF pages,
  `cli --calc`, `run_case` default-on with `--no-calc` skip,
  `tests/test_sheets.py`, `tools/check_sheets.py` gate.
- Applied workbook CS sheets + CI patch: `Sheet_Index` + CS-01..CS-18 tabs
  in `excel/Stair_Design_IS456.xlsx` (live formulas off Calc/Landing/Beam,
  verdicts off Checks), fixed 4 broken `IF(...)` conditionals in
  build_workbook.py, `test_outputs.py` sheet assertions,
  `.github/workflows/calc-sheets.yml`.
- Standing orders added: keep all folders even when empty; this file is
  the session chat log, updated ~every 12 min.

## Pending / notes

- Changes since de5bb3c are uncommitted (sheets.py, pdf.py rewrite,
  cli/run_case updates, workbook CS tabs, CI workflow, tests).
- DWG export needs ODA File Converter; VBA module untested in Excel.
- `.xlsx`, `*.dxf`, `*.pdf`, `sheets/` remain gitignored by design.
