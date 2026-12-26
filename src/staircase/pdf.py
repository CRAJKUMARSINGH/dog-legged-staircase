"""A3 PDF: calculation sheets, then the drawings.

Requires the `drawings` extra: pip install -e ".[drawings]".
"""
from __future__ import annotations

from pathlib import Path

import ezdxf
from ezdxf.addons.drawing import matplotlib as mpl_backend
from pypdf import PdfWriter
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

PAGE = landscape(A3)


def _text_pages(res: dict, path: Path, sheet_text: str | None = None):
    c = canvas.Canvas(str(path), pagesize=PAGE)
    W, H = PAGE

    def head(t):
        c.setFont("Helvetica-Bold", 16)
        c.drawString(15 * mm, H - 18 * mm, t)
        c.setFont("Helvetica", 8)
        c.drawString(15 * mm, H - 24 * mm,
                     "IS 456:2000 · screening aid · verify against the code")

    def footer_page():
        c.showPage()

    head("RCC STAIR - DESIGN REPORT")
    y = H - 34 * mm
    c.setFont("Helvetica", 9)
    for k, v in res.get("input", {}).items():
        c.drawString(15 * mm, y, f"{k}: {v}")
        y -= 5 * mm
        if y < 20 * mm:
            footer_page()
            y = H - 20 * mm

    if sheet_text:
        footer_page()
        head("COMPUTATION SHEET")
        y = H - 34 * mm
        c.setFont("Courier", 7.5)
        for line in sheet_text.splitlines():
            c.drawString(12 * mm, y, line[:118])
            y -= 4 * mm
            if y < 15 * mm:
                footer_page()
                head("COMPUTATION SHEET (cont.)")
                y = H - 34 * mm

    footer_page()
    head("CHECKS")
    y = H - 34 * mm
    checks = res.get("checks", [])
    for chk in checks:
        c.setFont("Helvetica", 9)
        c.drawString(15 * mm, y, f"{chk['status']:<5} {chk['name']}")
        c.drawRightString(W - 15 * mm, y,
                          f"{chk['actual']} / {chk['limit']}  {chk['clause']}")
        y -= 5.2 * mm
        if y < 20 * mm:
            footer_page()
            head("CHECKS (cont.)")
            y = H - 34 * mm
    c.save()


def _render_dxf(dxf: Path, out: Path):
    doc = ezdxf.readfile(str(dxf))
    mpl_backend.qsave(doc.modelspace(), str(out), bg="#FFFFFF",
                      size_inches=(16.54, 11.69), dpi=200)


def build(res: dict, dxfs: dict[str, Path], out: Path, tmp: Path,
          sheet_text: str | None = None) -> Path:
    tmp.mkdir(parents=True, exist_ok=True)
    text_pdf = tmp / "calc.pdf"
    _text_pages(res, text_pdf, sheet_text)
    pages = [text_pdf]
    for dxf in dxfs.values():
        p = tmp / (dxf.stem + ".pdf")
        _render_dxf(dxf, p)
        pages.append(p)
    writer = PdfWriter()
    for p in pages:
        writer.append(str(p))
    with open(out, "wb") as fh:
        writer.write(fh)
    return out
