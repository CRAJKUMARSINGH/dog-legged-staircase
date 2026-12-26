"""Smoke tests for the optional drawings/PDF outputs."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from staircase.design import Input, design


def _res():
    return design(Input(waist=180.0, method="segmented", end_hook=True))


def test_dxf_sheets(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    from staircase.draw import build
    sheets = build(_res(), tmp_path / "sheets")
    assert len(sheets) == 5
    for p in sheets.values():
        assert p.exists() and p.stat().st_size > 1000
        doc = ezdxf.readfile(str(p))          # must re-open cleanly
        assert len(doc.modelspace()) > 0


def test_pdf_report(tmp_path):
    pytest.importorskip("ezdxf")
    pytest.importorskip("reportlab")
    pytest.importorskip("pypdf")
    from staircase.draw import build as build_drawings
    from staircase.pdf import build as build_pdf
    sheets = build_drawings(_res(), tmp_path / "sheets")
    out = build_pdf(_res(), sheets, tmp_path / "report.pdf", tmp_path / "tmp")
    assert out.exists() and out.stat().st_size > 5000


def test_workbook_builds(tmp_path, monkeypatch):
    openpyxl = pytest.importorskip("openpyxl")
    import subprocess
    r = subprocess.run(
        [sys.executable, "excel/build_workbook.py"],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    wb = openpyxl.load_workbook("excel/Stair_Design_IS456.xlsx")
    assert wb.sheetnames == ["Inputs", "Tables", "Calc", "Landing", "Beam", "Checks"]
