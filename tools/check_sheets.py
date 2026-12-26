"""Gate: the full computation sheet set must be emitted, in order, with content.

Runs two cases (beam landing, wall landing), asserts every sheet exists and
carries its purpose and clause, asserts the wall case marks the beam sheets
NOT APPLICABLE, checks the compare register covers all four options and that
verdicts agree with the fails lists, gates sheet templates against
tests/sheet_hashes.json (+ sha-locked .meta.json manifest), and optionally
checks the PDF page count.

    python tools/check_sheets.py
    python tools/check_sheets.py --pdf --outdir /tmp/calc
    python tools/check_sheets.py --update-hashes --version 2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from staircase import sheets as sheet_mod
from staircase.compare import compare
from staircase.design import Input, design

EXPECTED = list(sheet_mod.EXPECTED_CODES)
SNIPPETS = ("PURPOSE:", "IS 456:2000")
NA_CODES = ("CS-13", "CS-14", "CS-15")
HASH_SKIP = frozenset()          # CS-19 is hashed structurally now
HASH_META_SUFFIX = ".meta.json"


def _hash_of(s):
    return (sheet_mod.register_hash(s) if s.code == "CS-19"
            else sheet_mod.template_hash(s))


def _hash_check(built, label, expected, fails):
    got = {s.code: _hash_of(s) for s in built}
    want = expected.get(label, {})
    for code, h in got.items():
        if code not in want:
            fails.append(f"{label}: {code} has no recorded hash")
        elif want[code] != h:
            fails.append(f"{label}: {code} template changed "
                         f"({want[code]} -> {h})")
    for code in want:
        if code not in got:
            fails.append(f"{label}: {code} recorded but not emitted")


def _check(res: dict, outdir: Path, fails: list[str], label: str,
           expected: dict, collect: dict, compare: dict | None = None) -> None:
    built = sheet_mod.build(res, compare)
    codes = [s.code for s in built]
    if codes != EXPECTED:
        fails.append(f"{label}: sheet order {codes} != {EXPECTED}")
    written = sheet_mod.write(res, outdir)
    if sorted(written) != EXPECTED:
        fails.append(f"{label}: wrote {sorted(written)}")
    for code, path in written.items():
        text = path.read_text()
        for snip in SNIPPETS:
            if snip not in text:
                fails.append(f"{label}: {code} missing {snip!r}")
        if len(text) < 200:
            fails.append(f"{label}: {code} suspiciously short")
    index = outdir / "index.txt"
    if not index.exists() or index.stat().st_size < 2000:
        fails.append(f"{label}: index.txt missing or short")
    register = next(s for s in built if s.code == "CS-19")
    if compare is None:
        checks = res.get("checks", [])
        if len(register.lines) != len(checks) + 1:
            fails.append(f"{label}: register has {len(register.lines)} rows "
                         f"for {len(checks)} checks")
    collect[label] = {s.code: _hash_of(s) for s in built}
    if expected:
        _hash_check(built, label, expected, fails)


def _verdict_invariants(cmp: dict, fails: list[str]) -> None:
    order = ["option_a", "option_b", "option_c", "option_d"]
    rec = (cmp.get("recommendation") or {}).get("option")
    if rec not in ("A", "B", "C", "D", "none"):
        fails.append(f"recommendation {rec!r} is not A-D/none")
    verdicts = []
    for key in order:
        o = cmp.get(key) or {}
        v, f = o.get("verdict"), (o.get("fails") or [])
        verdicts.append(v)
        if v not in ("PASS", "FAIL"):
            fails.append(f"{key}: verdict {v!r} is not PASS/FAIL")
        if v == "FAIL" and not f:
            fails.append(f"{key}: FAIL with an empty fails list")
        if v == "PASS" and f:
            fails.append(f"{key}: PASS with {len(f)} recorded failures")
    first_pass = next((k[7].upper() for k, v in zip(order, verdicts)
                       if v == "PASS"), "none")
    if rec != first_pass:
        fails.append(f"recommendation {rec!r} != first passing option "
                     f"{first_pass!r}")


def _load_hashes(path: Path, fails: list[str]) -> dict:
    meta_p = path.with_suffix(HASH_META_SUFFIX)
    if not path.exists() or not meta_p.exists():
        return {}
    raw = path.read_bytes()
    try:
        meta = json.loads(meta_p.read_text())
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        fails.append(f"hash files are not valid JSON: {exc}")
        return {}
    if hashlib.sha256(raw).hexdigest() != meta.get("sha256"):
        fails.append(f"{path.name}: sha256 does not match {meta_p.name} - "
                     f"hand edited, regenerate with --update-hashes")
    if data.get("version") != meta.get("version"):
        fails.append(f"version mismatch: {path.name} v{data.get('version')} vs "
                     f"{meta_p.name} v{meta.get('version')}")
    want = list(EXPECTED)
    if meta.get("codes") != want:
        fails.append("recorded sheet list differs from the expected set - "
                     "regenerate with --update-hashes --version N")
    return data.get("cases", {})


def _write_hashes(path: Path, collect: dict, version: int) -> None:
    prev = {}
    if path.exists():
        try:
            prev = json.loads(path.read_text()).get("cases", {})
        except json.JSONDecodeError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": version, "cases": collect},
                               indent=2, sort_keys=True) + "\n")
    path.with_suffix(HASH_META_SUFFIX).write_text(json.dumps(
        {"version": version,
         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
         "codes": list(EXPECTED)},
        indent=2, sort_keys=True) + "\n")
    for case, codes in collect.items():
        old = prev.get(case, {})
        for code, h in codes.items():
            if code not in old:
                print(f"  + {case}/{code} new")
            elif old[code] != h:
                print(f"  ~ {case}/{code} template changed")
        for code in old:
            if code not in codes:
                print(f"  - {case}/{code} removed")


def _check_compare(outdir: Path, fails: list[str], expected: dict,
                   collect: dict) -> None:
    inp = Input(waist=180.0, method="segmented", ll=5.0,
                landing_support="wall", wall_thickness=100.0,
                masonry_unit=5.0, mortar="M1")       # thin wall: padstones required
    base_res = design(inp)
    cmp = compare(inp)

    _check(base_res, outdir, fails, "compare", expected, collect, compare=cmp)

    for key in sheet_mod.OPTION_LABELS:
        opt = cmp.get(key) or {}
        if "result" not in opt:
            fails.append(f"{key}: no result payload for a per-option tree")
            continue
        written = sheet_mod.write(opt["result"], outdir / f"option-{key[7].upper()}",
                                  compare=cmp)
        if tuple(sorted(written)) != sheet_mod.EXPECTED_CODES:
            fails.append(f"{key}: option tree incomplete {sorted(written)}")

    reg = sheet_mod.build(base_res, cmp)[-1]
    for key in sheet_mod.OPTION_LABELS:
        if not any(row[0].startswith(f"Option {sheet_mod.OPTION_LABELS[key]}")
                   for row in reg.lines):
            fails.append(f"compare register: no row for {key}")
    if reg.verdict not in ("PASS", "FAIL"):
        fails.append(f"compare register: bad verdict {reg.verdict}")
    if not any(r[0] == "RECOMMENDATION" for r in reg.lines):
        fails.append("compare register: recommendation row missing")
    _verdict_invariants(cmp, fails)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", type=Path)
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--hashes", type=Path,
                    default=ROOT / "tests" / "sheet_hashes.json")
    ap.add_argument("--update-hashes", action="store_true",
                    help="rewrite the recorded template hashes")
    ap.add_argument("--version", type=int,
                    help="hash manifest version (default: previous + 1)")
    args = ap.parse_args()

    base = args.outdir or Path(tempfile.mkdtemp(prefix="calc-sheets-"))
    fails: list[str] = []
    expected = {} if args.update_hashes else _load_hashes(args.hashes, fails)
    collect: dict = {}

    beam = design(Input(waist=180.0, method="segmented", end_hook=True))
    _check(beam, base / "beam", fails, "beam", expected, collect)

    wall = design(Input(waist=180.0, method="segmented", landing_support="wall"))
    _check(wall, base / "wall", fails, "wall", expected, collect)
    wall_sheets = {s.code: s for s in sheet_mod.build(wall)}
    for code in NA_CODES:
        if wall_sheets[code].verdict != "N/A":
            fails.append(f"wall case: {code} should be NOT APPLICABLE")

    _check_compare(base / "compare", fails, expected, collect)

    if args.pdf:
        try:
            from pypdf import PdfReader

            from staircase.draw import build as build_drawings
            from staircase.pdf import build as build_pdf
        except ImportError as exc:
            fails.append(f"pdf extras missing: {exc}")
        else:
            out = base / "beam"
            sheets = build_drawings(beam, out / "sheets")
            pdf = build_pdf(beam, sheets, out / "report.pdf", out / "tmp")
            pages = len(PdfReader(str(pdf)).pages)
            want = 1 + len(EXPECTED) + len(sheets)
            if pages < want:
                fails.append(f"pdf has {pages} pages, expected >= {want}")

    meta_p = args.hashes.with_suffix(HASH_META_SUFFIX)
    if args.update_hashes or not meta_p.exists():
        prev_v = 0
        if meta_p.exists():
            prev_v = json.loads(meta_p.read_text()).get("version", 0)
        version = args.version if args.version is not None else prev_v + 1
        if version <= prev_v:
            fails.append(f"--version {version} must exceed recorded {prev_v}")
        _write_hashes(args.hashes, collect, version)
        print(f"recorded hashes v{version} -> {args.hashes} (+ .meta.json)")
        if not args.update_hashes:
            print("bootstrapped: commit both files, then re-run to gate")
            return 2

    if fails:
        print("FAIL")
        for f in fails:
            print("  -", f)
        return 1
    print(f"OK  {len(EXPECTED)} sheets x 2 cases, outdir {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
