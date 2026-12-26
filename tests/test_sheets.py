"""Every computation sheet must exist, in order, and carry its clause."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from staircase import sheets as sheet_mod
from staircase.compare import compare
from staircase.design import Input, design


def _res(**kw):
    return design(Input(waist=180.0, method="segmented", end_hook=True, **kw))


def test_all_sheets_present_and_numbered(tmp_path):
    res = _res()
    built = sheet_mod.build(res)
    assert [s.code for s in built] == list(sheet_mod.EXPECTED_CODES)
    written = sheet_mod.write(res, tmp_path / "calc")
    assert len(written) == 19
    for p in written.values():
        text = p.read_text()
        assert "IS 456:2000" in text
        assert "PURPOSE" in text
        assert len(text) > 200


def test_absent_element_prints_not_applicable():
    built = sheet_mod.build(design(Input(waist=180.0, method="segmented",
                                         landing_support="wall")))
    by_code = {s.code: s for s in built}
    assert by_code["CS-13"].verdict == "N/A"
    assert any("NOT APPLICABLE" in row[2] for row in by_code["CS-13"].lines)


def test_numbers_come_from_the_result():
    res = _res()
    by_code = {s.code: s for s in sheet_mod.build(res)}
    load_rows = dict((r[0], r[2]) for r in by_code["CS-05"].lines)
    assert load_rows["Factored load"] == f"{res['loads']['wu']:.2f}"


def test_template_hash_is_stable_across_inputs():
    a = {s.code: sheet_mod.template_hash(s) for s in sheet_mod.build(_res())}
    b = {s.code: sheet_mod.template_hash(s)
         for s in sheet_mod.build(design(Input(waist=220.0, method="segmented")))}
    assert a["CS-07"] == b["CS-07"]


def test_template_hash_catches_a_lost_row():
    sheets = sheet_mod.build(_res())
    before = sheet_mod.template_hash(sheets[6])
    sheets[6].lines.pop()
    assert sheet_mod.template_hash(sheets[6]) != before


def test_compare_register_covers_all_four_options():
    res = _res()
    cmp_inp = Input(waist=180.0, method="segmented", end_hook=True)
    reg = sheet_mod.build(res, compare(cmp_inp))[-1]
    for label in sheet_mod.OPTION_LABELS.values():
        assert any(row[0].startswith(f"Option {label}") for row in reg.lines)
    assert any(row[0] == "RECOMMENDATION" for row in reg.lines)
    assert reg.verdict in ("PASS", "FAIL")


def test_padstone_sheet_reports_required_or_na():
    built = sheet_mod.build(_res())
    pad = next(s for s in built if s.code == "CS-18")
    assert pad.verdict in ("PASS", "WARN", "FAIL", "N/A")
    if pad.verdict != "N/A":
        labels = [r[0] for r in pad.lines]
        assert "Bearing stress under padstone" in labels
        assert "Thickness for 2:1 spread" in labels


def test_register_is_last_and_numbered_19():
    codes = [s.code for s in sheet_mod.build(_res())]
    assert codes[-1] == "CS-19"
    assert codes.index("CS-18") == len(codes) - 2


def test_hash_file_is_tamper_evident(tmp_path):
    import hashlib
    import json
    import subprocess

    h = tmp_path / "h.json"
    r = subprocess.run([sys.executable, "tools/check_sheets.py",
                        "--hashes", str(h), "--update-hashes", "--version", "1"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    h.write_text(h.read_text().replace('"CS-01": "', '"CS-01": "deadbeef'))
    r = subprocess.run([sys.executable, "tools/check_sheets.py", "--hashes", str(h)],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert "sha256 does not match" in r.stdout
    r = subprocess.run([sys.executable, "tools/check_sheets.py", "--hashes", str(h),
                        "--update-hashes", "--version", "1"],
                       capture_output=True, text=True)
    assert "--version 1 must exceed recorded 1" in r.stdout


def test_padstone_defect_flags_unsized():
    res = _res()
    res["ends"] = [{"kind": "wall", "data": {"padstone": {"required": True}}}]
    assert sheet_mod.padstone_defect(res) == "padstone required but not sized"


def test_padstone_defect_clean_when_not_required():
    res = _res()
    res["ends"] = [{"kind": "wall",
                    "data": {"padstone": {"required": False, "length": 0}}}]
    assert sheet_mod.padstone_defect(res) is None


def test_padstone_defect_catches_pass_over_a_padstone_fail():
    res = _res()
    res["ends"] = [{"kind": "wall", "data": {
        "padstone": {"required": True, "length": 300, "thickness": 75}}}]
    res["checks"].append({"name": "Padstone bearing", "actual": 1, "limit": 0.5,
                          "status": "FAIL", "clause": "34.4"})
    res["ok"] = False
    res["verdict"] = "PASS"
    assert "reads PASS" in sheet_mod.padstone_defect(res)


def test_padstone_state_reports_a_defect():
    res = design(Input(waist=180.0, method="segmented", ll=5.0,
                       landing_support="wall", wall_thickness=100.0,
                       masonry_unit=5.0, mortar="M1"))
    state = sheet_mod.padstone_state(res)
    assert state["defect"]
    row = state["options"]["single"][0]
    assert row["required"] and row["length"]


def test_padstone_state_clean_when_not_required():
    res = design(Input(waist=180.0, method="segmented", landing_support="wall"))
    state = sheet_mod.padstone_state(res)
    assert state["defect"] is None
    assert state["options"]["single"][0]["required"] is False


def test_cover_carries_the_defect_banner(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("pypdf")
    from pypdf import PdfReader
    from staircase.pdf import _text_pages

    thin = design(Input(waist=180.0, method="segmented", ll=5.0,
                        landing_support="wall", wall_thickness=100.0,
                        masonry_unit=5.0, mortar="M1"))
    out = tmp_path / "calc.pdf"
    _text_pages(thin, out)
    assert "PADSTONE DEFECT" in (PdfReader(str(out)).pages[0].extract_text() or "")


def test_thin_wall_case_exits_2(tmp_path):
    import json
    import subprocess

    case = tmp_path / "c"
    (case / "inputs").mkdir(parents=True)
    (case / "inputs" / "design.json").write_text(json.dumps({
        "waist": 180, "method": "segmented", "ll": 5.0,
        "landing_support": "wall", "wall_thickness": 100,
        "masonry_unit": 5.0, "mortar": "M1"}))
    r = subprocess.run([sys.executable, "tools/run_case.py", "--date", "2026-12-26",
                        "--case", "pad", "--inputs", str(case / "inputs/design.json")],
                       capture_output=True, text=True)
    assert r.returncode == 2, (r.stdout, r.stderr)
    assert "padstone:" in r.stdout
    result = json.loads((Path("Projects/2026-12-26/pad/outputs/result.json")).read_text())
    assert result["padstone"]["defect"]
    assert result["padstone"]["options"]["single"][0]["length"] > 0
    report = Path("Projects/2026-12-26/pad/outputs/report.txt").read_text()
    assert "PADSTONE DEFECT" in report
    assert "x" in report.split("PADSTONE DEFECT")[1]     # the size is carried


def test_report_omits_the_block_when_clean(tmp_path, monkeypatch):
    import json
    import subprocess

    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    case = tmp_path / "clean"
    case.mkdir()
    (case / "design.json").write_text(json.dumps({
        "waist": 180, "method": "segmented", "landing_support": "wall"}))
    subprocess.run([sys.executable, "tools/run_case.py", "--date", "2026-12-26",
                    "--case", "clean-ci", "--inputs", str(case / "design.json")],
                   capture_output=True, text=True)
    report = Path("Projects/2026-12-26/clean-ci/outputs/report.txt").read_text()
    assert "PADSTONE DEFECT" not in report


def test_strict_collapses_the_defect_to_one(tmp_path, monkeypatch):
    import json
    import subprocess

    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    case = tmp_path / "strict"
    case.mkdir()
    (case / "design.json").write_text(json.dumps({
        "waist": 180, "method": "segmented", "ll": 5.0,
        "landing_support": "wall", "wall_thickness": 100,
        "masonry_unit": 5.0, "mortar": "M1"}))
    r = subprocess.run([sys.executable, "tools/run_case.py", "--date", "2026-12-26",
                        "--case", "strict-ci", "--inputs", str(case / "design.json"),
                        "--strict"], capture_output=True, text=True)
    assert r.returncode == 1, (r.stdout, r.stderr)
    assert "padstone:" in r.stdout


def test_report_carries_the_exit_code_legend(tmp_path, monkeypatch):
    import json
    import subprocess

    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    case = tmp_path / "legend"
    case.mkdir()
    (case / "design.json").write_text(json.dumps({
        "waist": 180, "method": "segmented", "landing_support": "wall"}))
    subprocess.run([sys.executable, "tools/run_case.py", "--date", "2026-12-26",
                    "--case", "legend-ci", "--inputs", str(case / "design.json")],
                   capture_output=True, text=True)
    report = Path("Projects/2026-12-26/legend-ci/outputs/report.txt").read_text()
    for line in ("EXIT CODES", "  0  pass", "  2  padstone defect", "--strict"):
        assert line in report, line


def test_compare_options_carry_a_padstone_field():
    res = _res()
    cmp = compare(Input(waist=180.0, method="segmented", end_hook=True))
    for key in sheet_mod.OPTION_LABELS:
        assert "padstone" in cmp[key], key


def test_required_padstone_forces_option_fail():
    cmp = compare(Input(waist=180.0, method="segmented", ll=5.0,
                        landing_support="wall", wall_thickness=100.0,
                        masonry_unit=5.0, mortar="M1"))
    for key in sheet_mod.OPTION_LABELS:
        o = cmp[key]
        pad = o.get("padstone") or {}
        if pad.get("required"):
            assert pad.get("length"), key
            if any(f.startswith("padstone:") for f in o["fails"]):
                assert o["verdict"] == "FAIL", key


def test_register_names_every_check():
    res = design(Input(waist=180.0, method="segmented", ll=5.0,
                       landing_support="wall", wall_thickness=100.0,
                       masonry_unit=5.0, mortar="M1"))
    reg = sheet_mod.build(res)[-1]
    for c in res["checks"]:
        assert any(r[0].startswith(c["name"][:56]) for r in reg.lines), c["name"]


def test_thin_wall_needs_a_padstone():
    res = design(Input(waist=180.0, method="segmented", ll=5.0,
                       landing_support="wall", wall_thickness=100.0,
                       masonry_unit=5.0, mortar="M1"))
    pad = next(s for s in sheet_mod.build(res) if s.code == "CS-18")
    assert pad.verdict != "N/A"
    assert any(r[0] == "Thickness for 2:1 spread" for r in pad.lines)
