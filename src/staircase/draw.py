"""Sheet production. Each drawing is its own DXF at a stated scale.

Requires the `drawings` extra: pip install -e ".[drawings]".
Line diagrams only — no bar marks, laps or bending schedules.
"""
from __future__ import annotations

import math
from pathlib import Path

import ezdxf

LAYERS = {"OUTLINE": 7, "HIDDEN": 8, "REBAR": 1, "TEXT": 3, "DIM": 4,
          "HATCH": 9, "CENTER": 6}


def _doc(denom: float):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, colour in LAYERS.items():
        doc.layers.add(name, color=colour)
    st = doc.dimstyles.duplicate_entry("EZDXF", f"D{denom:g}")
    st.dxf.dimlfac = denom
    st.dxf.dimtxt = 2.5
    st.dxf.dimasz = 2.0
    return doc


def _title(msp, sheet: str, title: str, scale: str, denom: float):
    msp.add_lwpolyline([(10, 10), (410, 10), (410, 287), (10, 287)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    msp.add_text(f"{sheet}  {title}", height=5,
                 dxfattribs={"layer": "TEXT"}).set_placement((12, 280))
    msp.add_text(f"SCALE {scale}   ALL DIMS mm   IS 456:2000   NOT FOR CONSTRUCTION",
                 height=2.5, dxfattribs={"layer": "TEXT"}).set_placement((12, 274))


def _bar(msp, x: float, y: float, dia: float, denom: float, vertical=False):
    r = dia / 2 / denom
    msp.add_circle((x, y), r, dxfattribs={"layer": "REBAR"})
    if vertical:
        msp.add_line((x - r * 2, y), (x + r * 2, y), dxfattribs={"layer": "REBAR"})


def plan(res: dict, out: Path) -> Path:
    """GA plan 1:50."""
    d, denom = _doc(50), 50.0
    msp = d.modelspace()
    _title(msp, "SK-01", "GENERAL ARRANGEMENT - PLAN", "1:50", denom)
    g = res["geometry"]
    fw, land = 1200 / denom, res["input"]["landing_width"] / denom
    going = g["going"] / denom
    x0, y0 = 60, 120
    msp.add_lwpolyline([(x0, y0), (x0 + going, y0), (x0 + going, y0 + fw),
                        (x0, y0 + fw)], close=True, dxfattribs={"layer": "OUTLINE"})
    treads = g["treads_per_flight"]
    for i in range(1, treads + 1):
        x = x0 + i * (going / (treads + 1))
        msp.add_line((x, y0), (x, y0 + fw), dxfattribs={"layer": "HIDDEN"})
    msp.add_lwpolyline([(x0 + going, y0), (x0 + going + land, y0),
                        (x0 + going + land, y0 + fw), (x0 + going, y0 + fw)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    msp.add_line((x0 + going + land, y0 - 8), (x0 + going + land, y0 + fw + 8),
                 dxfattribs={"layer": "HIDDEN"})
    msp.add_text("FLIGHT UP", height=2.5, dxfattribs={"layer": "TEXT"}).set_placement((x0 + 4, y0 + fw / 2))
    msp.add_text("LANDING", height=2.5, dxfattribs={"layer": "TEXT"}).set_placement((x0 + going + 4, y0 + fw / 2))
    msp.add_linear_dim(base=(x0, y0 - 20), p1=(x0, y0), p2=(x0 + going, y0),
                       dimstyle=f"D{denom:g}", dxfattribs={"layer": "DIM"}).render()
    msp.add_linear_dim(base=(x0 + going, y0 - 34), p1=(x0 + going, y0),
                       p2=(x0 + going + land, y0), dimstyle=f"D{denom:g}",
                       dxfattribs={"layer": "DIM"}).render()
    msp.add_linear_dim(base=(x0 - 20, y0), p1=(x0, y0), p2=(x0, y0 + fw),
                       angle=90, dimstyle=f"D{denom:g}",
                       dxfattribs={"layer": "DIM"}).render()
    d.saveas(out)
    return out


def section(res: dict, out: Path) -> Path:
    """Section A-A through the flight, 1:20, with reinforcement."""
    d, denom = _doc(20), 20.0
    msp = d.modelspace()
    _title(msp, "SK-02", "SECTION A-A - FLIGHT", "1:20", denom)
    g, fx = res["geometry"], res["flexure"]
    waist = g["waist"] / denom
    riser = g["riser"] / denom
    tread = res["input"]["tread"] / denom
    x0, y0 = 40, 60
    pts = [(x0, y0)]
    for i in range(g["treads_per_flight"]):
        x = x0 + i * tread
        pts += [(x, y0 + (i + 1) * riser), (x + tread, y0 + (i + 1) * riser)]
    msp.add_lwpolyline(pts, dxfattribs={"layer": "OUTLINE"})
    slope = math.atan2(riser, tread)
    nx, ny = math.sin(slope) * waist, -math.cos(slope) * waist
    soffit = [(x + nx, y + ny) for x, y in pts]
    msp.add_lwpolyline(soffit, dxfattribs={"layer": "OUTLINE"})
    for i in range(0, len(pts), 2):
        msp.add_line(pts[i], soffit[i], dxfattribs={"layer": "OUTLINE"})
    span = g["span"] / denom
    msp.add_text(f"MAIN {fx['main']}", height=2.5,
                 dxfattribs={"layer": "REBAR"}).set_placement((x0 + 6, y0 + 4))
    msp.add_text(f"DIST {fx['distribution']}", height=2.5,
                 dxfattribs={"layer": "REBAR"}).set_placement((x0 + 6, y0 - 4))
    msp.add_line((x0, y0 + 2), (x0 + span * 0.8, y0 + 2), dxfattribs={"layer": "REBAR"})
    msp.add_linear_dim(base=(x0, y0 - 14), p1=(x0, y0), p2=(x0 + span * 0.8, y0),
                       dimstyle=f"D{denom:g}", dxfattribs={"layer": "DIM"}).render()
    msp.add_text(f"WAIST {g['waist']:.0f}  SPAN {g['span']:.0f}  R{g['riser']:.0f}xT{res['input']['tread']:.0f}",
                 height=3, dxfattribs={"layer": "TEXT"}).set_placement((12, 268))
    d.saveas(out)
    return out


def beam(res: dict, out: Path) -> Path:
    """Beam elevation and section, 1:20 / 1:10, with stirrup spacing."""
    bm = res.get("beam")
    d, denom = _doc(20), 20.0
    msp = d.modelspace()
    _title(msp, "SK-03", "LANDING BEAM - ELEVATION & SECTION", "1:20 / 1:10", denom)
    if not bm:
        msp.add_text("NO BEAM - LANDING ON WALL", height=4,
                     dxfattribs={"layer": "TEXT"}).set_placement((60, 150))
        d.saveas(out)
        return out
    L = bm["span"] / denom
    D, b = bm["depth"] / denom, bm["width"] / denom
    x0, y0 = 40, 190
    msp.add_lwpolyline([(x0, y0), (x0 + L, y0), (x0 + L, y0 + D), (x0, y0 + D)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    bars = int(bm["main"].split("-")[0])
    for i in range(bars):
        y = y0 + 3 + i * 2.5
        msp.add_line((x0 + 4, y), (x0 + L - 4, y), dxfattribs={"layer": "REBAR"})
    sv = float(bm["stirrups"].split("@")[1].split()[0])
    n = max(2, int(bm["span"] / sv))
    for i in range(n + 1):
        x = x0 + i * (L / n)
        msp.add_line((x, y0 + 1.5), (x, y0 + D - 1.5), dxfattribs={"layer": "REBAR"})
    msp.add_text(f"{bm['main']}  {bm['stirrups']}", height=2.5,
                 dxfattribs={"layer": "REBAR"}).set_placement((x0, y0 - 6))
    sx = x0 + L + 20
    msp.add_lwpolyline([(sx, y0), (sx + b, y0), (sx + b, y0 + D), (sx, y0 + D)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    for i in range(bars):
        _bar(msp, sx + 4 + i * (b - 8) / max(bars - 1, 1), y0 + 4, 16, denom, True)
    msp.add_text(f"Tu {bm['tu']:.0f} kNm", height=2.5,
                 dxfattribs={"layer": "TEXT"}).set_placement((sx, y0 + D + 4))
    d.saveas(out)
    return out


def column(res: dict, out: Path) -> Path:
    """Column section with biaxial moments, 1:10."""
    ends = res.get("ends") or []
    col = None
    for e in ends:
        if isinstance(e, dict) and e.get("kind") in ("column", "corner"):
            col = e.get("data")
            break
    if col is None and res.get("option_b"):
        for e in res["option_b"].get("ends", []):
            if e.get("kind") in ("column", "corner"):
                col = e.get("data")
                break
    d, denom = _doc(10), 10.0
    msp = d.modelspace()
    _title(msp, "SK-04", "COLUMN - SECTION & REINFORCEMENT", "1:10", denom)
    if not col or "size" not in col:
        msp.add_text("NO COLUMN", height=4, dxfattribs={"layer": "TEXT"}).set_placement((60, 150))
        d.saveas(out)
        return out
    w, h = [float(v) / denom for v in col["size"].split("x")]
    x0, y0 = 90, 110
    msp.add_lwpolyline([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    inset = 40 / denom
    msp.add_lwpolyline([(x0 + inset, y0 + inset), (x0 + w - inset, y0 + inset),
                        (x0 + w - inset, y0 + h - inset), (x0 + inset, y0 + h - inset)],
                       close=True, dxfattribs={"layer": "REBAR"})
    for dx, dy in [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]:
        _bar(msp, x0 + dx, y0 + dy, 20, denom)
    msp.add_text(f"{col['bars']}  {col['ties']}", height=2.5,
                 dxfattribs={"layer": "REBAR"}).set_placement((x0, y0 - 8))
    msp.add_text(f"Mu {col['mu_design']} kNm  Mu_cap {col['mu_capacity']} kNm  Pu {col['pu']} kN",
                 height=2.5, dxfattribs={"layer": "TEXT"}).set_placement((x0, y0 + h + 4))
    if col.get("biaxial"):
        msp.add_text(f"BIAXIAL {col['biaxial']}", height=3,
                     dxfattribs={"layer": "TEXT"}).set_placement((x0, y0 + h + 10))
    d.saveas(out)
    return out


def padstone(res: dict, out: Path) -> Path:
    """Padstone detail, 1:10."""
    d, denom = _doc(10), 10.0
    msp = d.modelspace()
    _title(msp, "SK-05", "PADSTONE DETAIL", "1:10", denom)
    pad = None
    for e in (res.get("ends") or []):
        if isinstance(e, dict):
            pad = (e.get("data") or {}).get("padstone")
            if pad:
                break
    if pad is None and res.get("option_b"):
        for e in res["option_b"].get("ends", []):
            pad = (e.get("data") or {}).get("padstone")
            if pad:
                break
    if not pad or not pad.get("required"):
        msp.add_text("PADSTONE NOT REQUIRED", height=4,
                     dxfattribs={"layer": "TEXT"}).set_placement((60, 150))
        d.saveas(out)
        return out
    lp, t = pad["length"] / denom, pad["thickness"] / denom
    x0, y0 = 80, 120
    msp.add_lwpolyline([(x0, y0), (x0 + lp, y0), (x0 + lp, y0 + t), (x0, y0 + t)],
                       close=True, dxfattribs={"layer": "OUTLINE"})
    for x in (x0, x0 + lp):
        msp.add_line((x, y0 + t), (x + (12 if x == x0 else -12), y0),
                     dxfattribs={"layer": "HIDDEN"})
    msp.add_text(f"{pad['length']:.0f} x {t * denom:.0f} M20", height=2.5,
                 dxfattribs={"layer": "TEXT"}).set_placement((x0, y0 - 8))
    d.saveas(out)
    return out


SHEETS = {"plan": plan, "section": section, "beam": beam,
          "column": column, "padstone": padstone}


def build(res: dict, outdir: Path) -> dict[str, Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    return {name: fn(res, outdir / f"SK-{i:02d}_{name}.dxf")
            for i, (name, fn) in enumerate(SHEETS.items(), start=1)}


def to_dwg(dxf: Path):
    """DXF -> DWG via ODA File Converter. Returns Path or None."""
    import shutil
    import subprocess
    exe = shutil.which("ODAFileConverter")
    if not exe:
        return None
    out = dxf.with_suffix(".dwg")
    subprocess.run([exe, str(dxf.parent), str(out.parent), "ACAD2018",
                    "DWG", "0", "1", dxf.name], check=True,
                   capture_output=True)
    return out if out.exists() else None
