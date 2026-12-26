"""A3 PDF: cover, computation sheets, check register, then the drawings.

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

from . import sheets as sheet_mod

PAGE = landscape(A3)


def _text_pages(res: dict, path: Path, compare: dict | None = None):
    c = canvas.Canvas(str(path), pagesize=PAGE)
    W, H = PAGE
    sheet_mod.draw_cover(c, res, W, H, mm,
                         sheet_mod.padstone_defect(compare or res))
    for s in sheet_mod.build(res, compare):
        c.showPage()
        sheet_mod.draw_sheet(c, s, W, H, mm)
    c.showPage()
    sheet_mod.draw_register(c, compare or res, W, H, mm)
    c.save()


def _render_dxf(dxf: Path, out: Path):
    doc = ezdxf.readfile(str(dxf))
    mpl_backend.qsave(doc.modelspace(), str(out), bg="#FFFFFF",
                      size_inches=(16.54, 11.69), dpi=200)


def build(res: dict, dxfs: dict[str, Path], out: Path, tmp: Path,
          compare: dict | None = None) -> Path:
    tmp.mkdir(parents=True, exist_ok=True)
    text_pdf = tmp / "calc.pdf"
    _text_pages(res, text_pdf, compare)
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
