"""Computation sheets — one numbered sheet per design step.

Order mirrors the hand calc: basis, geometry, span, waist, loads, moment,
main steel, distribution steel, shear, deflection, anchorage, then the
element sheets (landing slab, beam flexure/torsion/shear, masonry bearing,
column) and a closing check register.

Every row carries the item, the formula, the substitution, the result, the
unit and the clause, so a checker can follow the arithmetic by hand.

Sheets are always emitted, even when an element is not present: an absent
element prints NOT APPLICABLE rather than vanishing from the set.
"""
from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import is456 as C
from .masonry import bearing as _mas_bearing, padstone as _mas_padstone

CODE = "IS 456:2000"
DISCLAIMER = "Screening aid — verify against IS 456:2000 before use."


def _f(v, dp: int = 1) -> str:
    try:
        return f"{float(v):.{dp}f}"
    except (TypeError, ValueError):
        return str(v)


def _slug(text: str) -> str:
    out = "".join(ch.lower() if ch.isalnum() else "-" for ch in text)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")[:40]


@dataclass
class Sheet:
    code: str
    title: str
    element: str
    clause: str
    purpose: str
    lines: list[tuple[str, str, str, str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    verdict: str = "PASS"

    def row(self, item, expr="", value="", unit="", ref=""):
        self.lines.append((item, expr, value, unit, ref))
        return self

    def na(self, why: str):
        self.verdict = "N/A"
        self.row("Status", why, "NOT APPLICABLE", "-", "-")
        return self


def _verdict(res, *keys) -> str:
    out = "PASS"
    for c in res.get("checks", []):
        name = str(c.get("name", "")).lower()
        if any(k in name for k in keys):
            if c.get("status") == "FAIL":
                return "FAIL"
            if c.get("status") == "WARN":
                out = "WARN"
    return out


def _shape(text) -> str:
    """Strip digits so a hash survives different inputs."""
    return re.sub(r"\d+(?:\.\d+)?", "#", str(text))


def template_hash(s: Sheet) -> str:
    """Hash of the sheet's structure: code, title, clause, row labels and refs."""
    h = hashlib.sha256()
    for part in (s.code, s.title, s.element, s.clause):
        h.update(_shape(part).encode())
        h.update(b"\x1f")
    for item, expr, _val, unit, ref in s.lines:
        for part in (item, expr, unit, ref):
            h.update(_shape(part).encode())
            h.update(b"\x1f")
    return h.hexdigest()[:16]


_REGISTER_FIXED = {"PADSTONE", "OPTIONS — SIDE BY SIDE", "RECOMMENDATION",
                   "OVERALL"}


def register_hash(s: Sheet) -> str:
    """Stable hash of the register's fixed rows and option labels.

    Check names and values vary run to run, so only the structural rows are
    hashed: a dropped option or a lost RECOMMENDATION row still trips the gate.
    """
    h = hashlib.sha256()
    for part in (s.code, s.title, s.element, s.clause):
        h.update(_shape(part).encode())
        h.update(b"\x1f")
    for item, expr, _val, unit, ref in s.lines:
        if not (item in _REGISTER_FIXED or item.startswith("Option ")):
            continue
        for part in (item, expr, unit, ref):
            h.update(_shape(part).encode())
            h.update(b"\x1f")
    return h.hexdigest()[:16]


EXPECTED_CODES = tuple(f"CS-{i:02d}" for i in range(1, 20))

OPTION_LABELS = {
    "option_a": "A - landing bears on the wall",
    "option_b": "B - beam, column at both ends",
    "option_c": "C - beam, column one end / wall other",
    "option_d": "D - corner column, two perpendicular flights",
}


def _ends(res) -> list:
    if res.get("ends"):
        return res["ends"]
    for k in ("option_b", "option_c", "option_d"):
        if res.get(k) and res[k].get("ends"):
            return res[k]["ends"]
    return []


def _dia_spacing(text: str) -> tuple[int, float]:
    """'T12 @ 200 c/c' -> (12, 200.0)."""
    try:
        dia = int("".join(ch for ch in text.split("@")[0] if ch.isdigit()))
        sp = float("".join(ch for ch in text.split("@")[1].split()[0]
                           if ch.isdigit() or ch == "."))
        return dia, sp
    except (IndexError, ValueError):
        return 0, 0.0


# ---------------------------------------------------------------- CS-01..11
def _basis(res) -> Sheet:
    i = res["input"]
    s = Sheet("CS-01", "DESIGN BASIS AND MATERIALS", "General",
              "5, 6, 22.1, Table 18, Table 22",
              "Fix the code basis, materials and factors before any arithmetic.")
    s.row("Code", "limit state of collapse", CODE, "-", "5")
    s.row("Concrete grade", "fck", _f(i["fck"], 0), "N/mm2", "6.1")
    s.row("Steel grade", "fy", _f(i["fy"], 0), "N/mm2", "5.6, Table 22")
    s.row("Partial safety factor", "gamma_f, DL+LL", _f(C.LOAD_FACTOR, 1), "-", "Table 18")
    s.row("Concrete unit weight", "gamma_c", _f(C.GAMMA_CONCRETE, 0), "kN/m3", "IS 875-1")
    s.row("Live load", "stair, residential", _f(i["ll"], 1), "kN/m2", "IS 875-2 T1")
    s.row("Minimum tension steel", "HYSD", _f(C.MIN_PT_HYSD * 100, 2), "%", "26.5.2.1")
    s.row("Nominal cover", "slab, mild", _f(i["cover"], 0), "mm", "26.4.1")
    s.row("Analysis method", "flight", i["method"], "-", "33.1")
    s.row("Support condition", "flight", i["support"], "-", "22.2")
    s.notes += [
        ("Flight designed for the equivalent UDL on plan."
         if i["method"] == "equivalent_udl"
         else "Flight analysed as two segments with the landing."),
        "Landing supported on " + ("a beam" if i["landing_support"] == "beam"
                                   else "a masonry wall") + ".",
        "Simply supported single span; no continuity, no redistribution.",
        "Fire, seismic, vibration and crack width are outside this set.",
    ]
    return s


def _geometry(res) -> Sheet:
    g, i = res["geometry"], res["input"]
    s = Sheet("CS-02", "STAIR GEOMETRY", "Flight", "33.1, 33.2, 33.3",
              "Fix riser and tread from the floor height, then test the comfort rule.")
    s.row("Floor to floor", "H", _f(i["floor_height"], 0), "mm", "input")
    s.row("Target riser", "R", _f(i["target_riser"], 0), "mm", "33.1")
    s.row("Risers required", "H / R", str(g["risers"]), "no.", "-")
    s.row("Risers per flight", "risers / 2", str(g["risers"] // 2), "no.", "dog-legged")
    s.row("Going", "treads x T", _f(g["going"], 0), "mm", "-")
    s.row("Comfort rule", "2R + T", _f(2 * g["riser"] + i["tread"], 0), "mm", "550-700")
    s.row("Tread", "T", _f(i["tread"], 0), "mm", "250-300")
    s.notes.append("Count risers to the finished floor level; screed adds 20-40 mm.")
    s.verdict = _verdict(res, "2r+t", "riser", "tread")
    return s


def _span(res) -> Sheet:
    g = res["geometry"]
    s = Sheet("CS-03", "EFFECTIVE SPAN", "Flight", "22.2",
              "Effective span is c/c of supports, not clear span.")
    s.row("Going (clear)", "Lg", _f(g["going"], 0), "mm", "CS-02")
    s.row("Landing width", "Lw", _f(res["input"]["landing_width"], 0), "mm", "input")
    s.row("Bearing allowance", "each end", "115", "mm", "22.2(a)")
    s.row("Effective span", "Lg + Lw + bearings", _f(g["span"], 0), "mm", "22.2")
    s.notes.append("Span measured on plan; waist slab is sloped.")
    return s


def _waist(res) -> Sheet:
    g = res["geometry"]
    sp = g["span"]
    s = Sheet("CS-04", "WAIST DEPTH", "Flight", "23.2.1",
              "Waist governs stiffness; trial between span/25 and span/20.")
    s.row("Span", "L", _f(sp, 0), "mm", "CS-03")
    s.row("Minimum trial", "L / 25", _f(sp / 25, 0), "mm", "-")
    s.row("Upper trial", "L / 20", _f(sp / 20, 0), "mm", "-")
    s.row("Waist adopted", "t", _f(g["waist"], 0), "mm", "input/adopted")
    s.row("Depth check", "t >= L/25", f"{_f(g['waist'], 0)} >= {_f(sp / 25, 0)}", "-", "-")
    s.verdict = _verdict(res, "waist")
    return s


def _loads(res) -> Sheet:
    g, i = res["geometry"], res["input"]
    sf = g["slope_factor"]
    w_waist = g["waist"] / 1000 * C.GAMMA_CONCRETE * sf
    w_step = (g["riser"] / 2) / 1000 * C.GAMMA_CONCRETE
    dl = w_waist + w_step + i["finish"]
    wu = C.LOAD_FACTOR * (dl + i["ll"])
    s = Sheet("CS-05", "LOADS ON PLAN", "Flight", "22.1, Table 18",
              "Characteristic loads per m2 of plan, then factored.")
    s.row("Waist slab", f"{_f(g['waist'] / 1000, 3)} x 25 x {_f(sf, 3)}",
          _f(w_waist, 2), "kN/m2", "22.1")
    s.row("Steps", f"{_f(g['riser'] / 2 / 1000, 3)} x 25", _f(w_step, 2), "kN/m2", "22.1")
    s.row("Finishes", "screed + plaster", _f(i["finish"], 2), "kN/m2", "-")
    s.row("Dead load", "sum", _f(dl, 2), "kN/m2", "-")
    s.row("Live load", "IS 875-2", _f(i["ll"], 2), "kN/m2", "-")
    s.row("Factored load", f"1.5 x ({_f(dl, 2)} + {_f(i['ll'], 2)})", _f(wu, 2),
          "kN/m2", "Table 18")
    s.notes.append(f"Slope factor sec(theta) = {_f(sf, 4)}.")
    return s


def _moment(res) -> Sheet:
    g, fx, ld = res["geometry"], res["flexure"], res["loads"]
    L = g["span"] / 1000
    s = Sheet("CS-06", "BENDING MOMENT", "Flight", "22.5.1, Annex G",
              "Maximum sagging moment for the governing load case.")
    if res["input"]["method"] == "segmented":
        r1 = res.get("flight_reaction") or 0.0
        s.row("Load case", "flight + landing, two segments", "-", "-", "22.5.1")
        s.row("Reaction", "R1 from segment equilibrium", _f(r1, 2), "kN/m", "-")
        s.row("Moment", "max(R1.x - wx^2/2)", _f(fx["mu"], 2), "kNm/m", "-")
    else:
        s.row("Span", "L", _f(L, 3), "m", "CS-03")
        s.row("Factored load", "wu", _f(ld["wu"], 2), "kN/m2", "CS-05")
        s.row("Moment", f"{_f(ld['wu'], 2)} x {_f(L, 3)}^2 / 8", _f(fx["mu"], 2),
              "kNm/m", "22.5.1")
    s.row("Design moment", "Mu", _f(fx["mu"], 2), "kNm/m", "-")
    return s


def _main_steel(res) -> Sheet:
    fx, i = res["flexure"], res["input"]
    d = fx["d"]
    r = fx["mu"] * 1e6 / (i["fck"] * 1000 * d * d) if d > 0 else 9e9
    dia, sp = _dia_spacing(fx["main"])
    ast_prov = math.pi * dia ** 2 / 4 * 1000 / sp if sp else 0.0
    s = Sheet("CS-07", "MAIN STEEL — FLIGHT", "Flight", "26.5.2.1, Annex G",
              "Singly reinforced section; steel from Annex G, spacing from 26.3.3.")
    s.row("Effective depth", f"t - cover - dia/2", _f(d, 0), "mm", "26.4.1")
    s.row("Mu / (fck b d^2)", "r", _f(r, 4), "-", "Annex G")
    s.row("Limiting r", "0.36 k (1 - 0.42 k)", _f(C.mu_lim_ratio(i["fy"]), 4), "-", "Annex G")
    if fx["ast_required"] is None:
        s.row("Ast required", "section over-balanced", "DOUBLY REINF.", "mm2/m", "Annex G")
    else:
        s.row("Ast required", "Annex G", _f(fx["ast_required"], 0), "mm2/m", "Annex G")
    s.row("Ast minimum", "0.12% b t", _f(fx["ast_min"], 0), "mm2/m", "26.5.2.1")
    s.row("Ast adopted", "max(req, min)", _f(max(fx["ast_required"] or 0.0, fx["ast_min"]), 0),
          "mm2/m", "-")
    s.row("Bar and spacing", "adopted", fx["main"], "-", "26.3.3")
    s.row("Ast provided", "ab x 1000 / s", _f(ast_prov, 0), "mm2/m", "-")
    s.row("Spacing limit", "min(3d, 300)", _f(min(3 * d, 300), 0), "mm", "26.3.3")
    s.verdict = _verdict(res, "singly", "ast provided", "main spacing")
    return s


def _dist_steel(res) -> Sheet:
    fx, g = res["flexure"], res["geometry"]
    req = C.MIN_PT_HYSD * 1000 * g["waist"]
    dia, sp = _dia_spacing(fx["distribution"])
    prov = math.pi * dia ** 2 / 4 * 1000 / sp if sp else 0.0
    s = Sheet("CS-08", "DISTRIBUTION STEEL", "Flight", "26.5.2.1, 26.3.3",
              "Shrinkage and temperature steel across the flight.")
    s.row("Requirement",
          f"0.12% b t = 0.0012 x 1000 x {_f(g['waist'], 0)}",
          _f(req, 0), "mm2/m", "26.5.2.1")
    s.row("Bar and spacing", "adopted", fx["distribution"], "-", "26.3.3")
    s.row("Steel provided", "ab x 1000 / s", _f(prov, 0), "mm2/m", "-")
    s.row("Spacing limit", "min(5d, 450)", _f(min(5 * fx["d"], 450), 0), "mm", "26.3.3")
    s.verdict = _verdict(res, "distribution", "dist spacing")
    return s


def _shear(res) -> Sheet:
    sh, g, fx, i = res["shear"], res["geometry"], res["flexure"], res["input"]
    d = fx["d"]
    dia, sp = _dia_spacing(fx["main"])
    ast = math.pi * dia ** 2 / 4 * 1000 / sp if sp else 0.0
    pt = 100 * ast / (1000 * d) if d > 0 else 0.0
    tc = C.tau_c(pt, i["fck"])
    k = C.k_depth(g["waist"])
    s = Sheet("CS-09", "SHEAR", "Flight", "40.1, 40.2, Table 19",
              "Shear stress against the concrete capacity, enhanced for shallow depth.")
    s.row("Shear force", "Vu = wu L / 2", _f(sh["vu"], 2), "kN/m", "22.6.1")
    s.row("Nominal stress", "tau_v = Vu / (b d)", _f(sh["tv"], 3), "N/mm2", "40.1")
    s.row("Steel percentage", "100 Ast / (b d)", _f(pt, 3), "%", "-")
    s.row("Concrete capacity", "tau_c, Table 19", _f(tc, 3), "N/mm2", "Table 19")
    s.row("Depth factor", "k, 40.2.1.1", _f(k, 2), "-", "40.2.1.1")
    s.row("Design capacity", "k x tau_c", _f(tc * k, 3), "N/mm2", "40.2")
    s.row("Comparison", "tau_v vs k.tau_c", f"{_f(sh['tv'], 3)} <= {_f(tc * k, 3)}",
          "-", "-")
    s.verdict = _verdict(res, "tau_v")
    return s


def _deflection(res) -> Sheet:
    df, g, i = res["deflection"], res["geometry"], res["input"]
    basic = C.BASIC_LD[i["support"]]
    s = Sheet("CS-10", "DEFLECTION", "Flight", "23.2.1, Fig. 4",
              "Span/depth ratio against the basic value times the modification factor.")
    s.row("Span", "L", _f(g["span"], 0), "mm", "CS-03")
    s.row("Effective depth", "d", _f(res["flexure"]["d"], 0), "mm", "CS-07")
    s.row("Actual ratio", "L / d", _f(df["ld"], 1), "-", "23.2.1")
    s.row("Basic ratio", i["support"], _f(basic, 1), "-", "23.2.1")
    s.row("Kt required", "actual / basic", _f(df["kt_required"], 2), "-", "-")
    s.row("Kt available", "Fig. 4 at pt", _f(df["allowable"] / basic, 2), "-", "Fig. 4")
    s.row("Allowable ratio", "basic x Kt", _f(df["allowable"], 1), "-", "-")
    s.verdict = _verdict(res, "l/d")
    return s


def _development(res) -> Sheet:
    ld = res.get("development_length") or 0.0
    i = res["input"]
    s = Sheet("CS-11", "DEVELOPMENT LENGTH", "Flight", "26.2.1, 26.2.3.3",
              "Anchorage of the main bars beyond the face of support.")
    s.row("Bond stress", "tau_bd, plain x 1.6", "-", "N/mm2", "26.2.1.1")
    s.row("Development length", "Ld = phi x 0.87 fy / (4 tau_bd)", _f(ld, 0), "mm", "26.2.1")
    s.row("Anchorage required", "Ld / 3", _f(ld / 3, 0), "mm", "26.2.3.3")
    s.row("Available", "wall thickness / bearing", _f(i["wall_thickness"], 0), "mm", "input")
    s.notes.append("Add a 90 degree bend where the available bearing is short.")
    s.verdict = _verdict(res, "ld/3")
    return s


# ---------------------------------------------------------------- CS-12..17
def _landing(res) -> Sheet:
    s = Sheet("CS-12", "LANDING SLAB", "Landing", "33.1, 22.5.1",
              "Landing designed as a slab spanning between the landing supports.")
    l = res.get("landing")
    if not l:
        return s.na("landing slab not designed in this run")
    s.row("Thickness", "t", _f(l["thickness"], 0), "mm", "adopted")
    s.row("Span", "L", _f(l["span"], 0), "mm", "input")
    s.row("Moment", "wu L^2 / 8", _f(l["mu"], 2), "kNm/m", "22.5.1")
    s.row("Main steel", "Annex G", l["main"], "-", "-")
    s.row("Distribution", "0.12%", l["distribution"], "-", "26.5.2.1")
    s.row("Shear stress", "tau_v", _f(l["tv"], 3), "N/mm2", "40.1")
    s.verdict = _verdict(res, "landing")
    return s


def _beam_flex(res) -> Sheet:
    s = Sheet("CS-13", "LANDING BEAM — FLEXURE", "Beam", "22.5.1, Annex G",
              "Sagging and hogging steel for the beam carrying the landing.")
    b = res.get("beam")
    if not b:
        return s.na("landing on wall, no beam")
    s.row("Section", "b x D", f"{_f(b['width'], 0)} x {_f(b['depth'], 0)}", "mm", "input")
    s.row("Span", "L", _f(b["span"], 0), "mm", "22.2")
    s.row("Load", "wu", _f(b["wu"], 2), "kN/m", "CS-05")
    s.row("Flexural moment", "wu L^2 / 8", _f(b["mu_flex"], 2), "kNm", "22.5.1")
    s.row("Torsional moment", "Mt, 41.3.2", _f(b["mt"], 2), "kNm", "41.3.2")
    s.row("Total design moment", "Mu + Mt", _f(b["mu_total"], 2), "kNm", "-")
    s.row("Reinforcement", "adopted", b["main"], "-", "-")
    s.verdict = _verdict(res, "beam")
    return s


def _beam_torsion(res) -> Sheet:
    s = Sheet("CS-14", "LANDING BEAM — TORSION", "Beam", "41.3.1, 41.3.2",
              "Torsion from the flight reaction, converted to an equivalent moment.")
    b = res.get("beam")
    if not b:
        return s.na("landing on wall, no beam")
    s.row("Torsional moment", "Tu", _f(b["tu"], 2), "kNm", "41.3")
    s.row("Mt for steel", "Tu (1 + D/b) / 1.7", _f(b["mt"], 2), "kNm", "41.3.2")
    s.row("Equivalent shear", "Ve = Vu + 1.6 Tu / b", _f(b["ve"], 2), "kN", "41.3.1")
    s.row("Shear stress", "tau_ve = Ve / (b d)", _f(b["tv"], 3), "N/mm2", "41.3.1")
    s.row("Upper limit", "tau_c,max, Table 20", _f(b["tau_c_max"], 2), "N/mm2", "Table 20")
    s.row("Comparison", "tau_ve vs tau_c,max", f"{_f(b['tv'], 3)} <= {_f(b['tau_c_max'], 2)}",
          "-", "-")
    s.verdict = _verdict(res, "torsion", "tau_ve")
    return s


def _beam_shear(res) -> Sheet:
    s = Sheet("CS-15", "LANDING BEAM — SHEAR AND STIRRUPS", "Beam", "26.5.1.6, 40.4",
              "Stirrups for the equivalent shear, with minimum steel satisfied.")
    b = res.get("beam")
    if not b:
        return s.na("landing on wall, no beam")
    s.row("Equivalent shear", "Ve", _f(b["ve"], 2), "kN", "41.3.1")
    s.row("Stirrups", "adopted", b["stirrups"], "-", "26.5.1.6")
    s.row("Bearing stress", "at support", _f(b["bearing"], 3), "N/mm2", "34.4")
    s.row("Anchorage", "available", _f(b["anchorage"], 0), "mm", "26.2.3.3")
    s.row("Anchorage required", "Ld / 3", _f(b["ld"] / 3, 0), "mm", "26.2.3.3")
    s.verdict = _verdict(res, "bearing", "anchorage", "stirrup")
    return s


def _masonry(res) -> Sheet:
    s = Sheet("CS-16", "MASONRY BEARING AND PADSTONE", "Support", "34.4, IS 1905",
              "Bearing under the landing end, with a padstone where masonry is overstressed.")
    wb = res.get("wall_bearing")
    m = res.get("masonry")
    if m is None:
        m, _ = _wall_support(res)
    if wb:
        s.row("Bearing stress", "R / (t x 1000)", _f(wb["stress"], 3), "N/mm2", "34.4")
        s.row("Permissible", "0.45 fck", _f(wb["limit"], 2), "N/mm2", "34.4")
        s.row("Comparison", "stress vs permissible",
              f"{_f(wb['stress'], 3)} <= {_f(wb['limit'], 2)}", "-", "-")
    if m:
        s.row("Masonry stress", "under padstone", _f(m["stress"], 3), "N/mm2", "IS 1905")
        s.row("Permissible", "unit x mortar factor", _f(m["permissible"], 3), "N/mm2", "-")
        s.row("Utilisation", "stress / permissible", _f(m["utilisation"] * 100, 0), "%", "-")
    for e in _ends(res):
        pad = (e.get("data") or {}).get("padstone")
        if pad:
            s.row("Padstone", "length x thickness",
                  f"{_f(pad.get('length', 0), 0)} x {_f(pad.get('thickness', 0), 0)}",
                  "mm", "-")
    if not wb and not m:
        return s.na("no masonry support in this run")
    s.verdict = _verdict(res, "wall bearing", "masonry", "padstone")
    return s


def _column(res) -> Sheet:
    s = Sheet("CS-17", "COLUMN — AXIAL AND BIAXIAL", "Column",
              "25.3, 25.4, 26.5.3, 39.3, 39.6",
              "Column at the landing corner: e_min, axial capacity, steel, "
              "ties and biaxial interaction.")
    col = None
    for e in _ends(res):
        if e.get("kind") in ("column", "corner"):
            col = e.get("data")
            break
    if not col or "size" not in col:
        return s.na("no column at this landing")
    i = res["input"]
    b, d = (float(v) for v in col["size"].split("x"))
    ac = b * d
    fy = i["fy"]
    dprime = 40 + i["column_bar"] / 2
    conc = 0.4 * i["fck"] * ac / 1000
    asc_req = max(0.008 * ac, (col["pu"] * 1000 - conc * 1000) / (0.67 * fy))
    s.row("Section b x D", "adopted", f"{b:.0f} x {d:.0f}", "mm", "input")
    s.row("Concrete area Ac", "b x D", _f(ac, 0), "mm2", "-")
    s.row("Cover to bar centre", "cover + phi/2", _f(dprime, 0), "mm", "26.4.1")
    s.row("Minimum eccentricity", "min(20, le/500 + D/30)", _f(col["e_min"], 1),
          "mm", "25.4")
    s.row("Axial load Pu", "factored", _f(col["pu"], 1), "kN", "-")
    s.row("Design moment Mux", "max(Mu, Pu.e_min)", _f(col["mu_design"], 1),
          "kNm", "25.4")
    s.row("Design moment Muy", "about y, corner", _f(col["mu_y"], 1), "kNm", "-")
    s.row("Concrete capacity", "0.4 fck Ac", _f(conc, 1), "kN", "39.3")
    s.row("Asc required", "max(0.8%, (Pu - 0.4fckAc)/0.67fy)", _f(asc_req, 0),
          "mm2", "39.3")
    s.row("Longitudinal steel", "adopted", col["bars"], "-", "26.5.3.1")
    s.row("Asc provided", "bars x ab", _f(col["asc_provided"], 0), "mm2", "-")
    s.row("Steel percentage", "100 Asc / Ac", _f(100 * col["asc_provided"] / ac, 2),
          "%", "26.5.3.1")
    s.row("Moment capacity", "interaction, 39.6", _f(col["mu_capacity"], 1),
          "kNm", "39.6")
    s.row("Slenderness le/D", "height / D", _f(i["column_height"] / d, 1), "-", "25.3")
    s.row("Ties", "adopted", col["ties"], "-", "26.5.3.2")
    s.row("Tie spacing limit", "min(D, 16 phi, 300)",
          _f(min(d, 16 * i["column_bar"], 300), 0), "mm", "26.5.3.2")
    if col.get("biaxial") is not None:
        s.row("Biaxial ratio", "Mux/Mux1 + Muy/Muy1", _f(col["biaxial"], 3),
              "-", "39.6")
    s.notes.append("Mu,cap is from the engine interaction routine; the workbook "
                   "reads it back from result.json rather than recomputing it.")
    s.verdict = _verdict(res, "column", "biaxial", "pu ", "pu <=")
    return s


def _wall_support(res):
    """Masonry bearing + padstone for a wall landing.

    design() only runs the concrete wall_bearing check; the masonry bearing
    and padstone sizing live in compare/ends. Derive them here the same way
    compare._option_a (bearing) and ends.check_end (padstone) do, so CS-16
    and CS-18 carry real numbers for a plain design() run too.
    """
    i = res.get("input") or {}
    if i.get("landing_support") != "wall":
        return None, None
    r1 = res.get("flight_reaction")
    if not r1:
        return None, None
    mas, _ = _mas_bearing(r1, i["wall_thickness"], i["masonry_unit"],
                          i["mortar"], length_mm=i["flight_width"])
    load_kn = r1 * i["flight_width"] / 1000
    pad, _ = _mas_padstone(load_kn, i["flight_width"], i["wall_thickness"],
                           i["masonry_unit"], i["mortar"], i["fck"])
    return mas, pad


def _padstone(res) -> Sheet:
    s = Sheet("CS-18", "PADSTONE", "Support", "34.4, 22.2",
              "Concrete padstone under the landing end where masonry bearing "
              "is short, spread at 2:1.")
    pad = None
    for e in _ends(res):
        p = (e.get("data") or {}).get("padstone")
        if p:
            pad = p
            break
    if pad is None:
        _, pad = _wall_support(res)
    if not pad:
        return s.na("no padstone in this run")
    if not pad.get("required"):
        return s.na("masonry bearing adequate, padstone not required")
    i = res["input"]
    r1 = res.get("flight_reaction") or 0.0
    limit = C.BEARING_LIMIT * i["fck"]
    length = float(pad.get("length", 0.0))
    thick = float(pad.get("thickness", 0.0))
    proj = max(0.0, (length - i["wall_thickness"]) / 2)
    stress = r1 * 1000 / (length * i["flight_width"]) if length else 0.0
    req = r1 * 1000 / (limit * i["flight_width"]) if limit else 0.0
    s.row("Landing reaction", "R1", _f(r1, 2), "kN/m", "CS-06")
    s.row("Wall thickness", "t_w", _f(i["wall_thickness"], 0), "mm", "input")
    s.row("Bearing limit", "0.45 fck", _f(limit, 2), "N/mm2", "34.4")
    s.row("Length required", "R1 / (limit x width)", _f(req, 0), "mm", "-")
    s.row("Length adopted", "rounded up to 25", _f(length, 0), "mm", "-")
    s.row("Projection each side", "(L - t_w) / 2", _f(proj, 0), "mm", "-")
    s.row("Thickness for 2:1 spread", ">= projection", _f(proj, 0), "mm", "-")
    s.row("Thickness adopted", "rounded up to 25", _f(thick, 0), "mm", "-")
    s.row("Bearing stress under padstone", "R1 / (L x width)", _f(stress, 3),
          "N/mm2", "34.4")
    s.row("Comparison", "stress vs limit", f"{_f(stress, 3)} <= {_f(limit, 2)}",
          "-", "-")
    s.notes.append("Padstone spreads at 2:1; masonry beneath is checked on CS-16.")
    s.verdict = _verdict(res, "padstone")
    return s


def _register(res, overall: bool = True) -> Sheet:
    s = Sheet("CS-19", "CHECK REGISTER", "Summary", "-",
              "Every check raised by the run, with actual, limit and verdict.")
    for c in res.get("checks", []):
        label = f"{c.get('sheet', '')}  {str(c.get('name', ''))[:48]}".strip()
        s.row(label, "", _f(c.get("actual"), 2), "",
              f"{c.get('limit')} {c.get('clause', '')}".strip())
    if "recommendation" in res:
        pads = [(k, (res.get(k) or {}).get("padstone") or {})
                for k in OPTION_LABELS]
        need = [(k, p) for k, p in pads if p.get("required")]
        s.row("PADSTONE", "per option, L x T" if need else "not required anywhere",
              ", ".join(f"{k[7].upper()} "
                        f"{p.get('length', 0):.0f}x{p.get('thickness', 0):.0f}"
                        for k, p in need) or "-", "mm", "34.4")
        s.row("", "", "", "", "")
        s.row("OPTIONS — SIDE BY SIDE", "verdict and governing failures",
              "", "", "-")
        for key, label in OPTION_LABELS.items():
            o = res.get(key) or {}
            s.row(f"Option {label}", "verdict", o.get("verdict", "-"), "-", "-")
            for f in (o.get("fails") or [])[:4]:
                s.row(f"    fail: {f}"[:56], "", "", "", "-")
            pad = o.get("padstone")
            if pad:
                s.row("    padstone", "L x T" if pad.get("required")
                      else "not required",
                      f"{pad.get('length', 0):.0f} x {pad.get('thickness', 0):.0f}",
                      "mm", "34.4")
            mats = o.get("materials") or {}
            s.row("    materials", "concrete m3 / steel kg",
                  f"{mats.get('concrete_m3', 0.0)} / {mats.get('steel_kg', 0.0)}",
                  "-", "-")
        rec = res.get("recommendation") or {}
        s.row("RECOMMENDATION", rec.get("reason", ""), rec.get("option", "-"),
              "-", "-")
        s.verdict = "PASS" if rec.get("option") not in (None, "none") else "FAIL"
    else:
        fails = any(c.get("status") == "FAIL" for c in res.get("checks", []))
        s.row("OVERALL", "", "FAIL" if fails else "PASS", "", "-")
        s.verdict = "FAIL" if fails else "PASS"
    return s


BUILDERS = (_basis, _geometry, _span, _waist, _loads, _moment, _main_steel,
            _dist_steel, _shear, _deflection, _development, _landing,
            _beam_flex, _beam_torsion, _beam_shear, _masonry, _column,
            _padstone, _register)


def build(res: dict, compare: dict | None = None) -> list[Sheet]:
    """Element sheets from a design() result; the register from `compare`
    when a side-by-side run is supplied."""
    out = [fn(res) for fn in BUILDERS]
    if compare is not None:
        out[-1] = _register(compare, overall=False)
    return out


# ---------------------------------------------------------------- renderers
def render_text(sheets: list[Sheet]) -> str:
    out = [DISCLAIMER, ""]
    for s in sheets:
        out += ["=" * 100,
                f"{s.code}  {s.title}  [{s.element}]  ref {s.clause}  {s.verdict}",
                "-" * 100,
                f"PURPOSE: {s.purpose}", "",
                f"{'ITEM':<28}{'EXPRESSION':<36}{'VALUE':>12} {'UNIT':<8}REF"]
        for item, expr, val, unit, ref in s.lines:
            out.append(f"{item[:28]:<28}{expr[:36]:<36}{val:>12} {unit[:8]:<8}{ref}")
        if s.notes:
            out.append("")
            out += [f"NOTE: {n}" for n in s.notes]
        out.append("")
    return "\n".join(out)


def write(res: dict, outdir: Path, compare: dict | None = None) -> dict[str, Path]:
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    built = build(res, compare)
    if tuple(s.code for s in built) != EXPECTED_CODES:
        raise RuntimeError(f"sheet set {[s.code for s in built]} "
                           f"!= {list(EXPECTED_CODES)}")
    tmp = outdir / ".tmp"
    tmp.mkdir(exist_ok=True)
    for s in built:
        (tmp / f"{s.code}_{_slug(s.title)}.txt").write_text(render_text([s]))
    (tmp / "index.txt").write_text(render_text(built))
    for p in tmp.iterdir():
        p.replace(outdir / p.name)
    tmp.rmdir()
    return {s.code: outdir / f"{s.code}_{_slug(s.title)}.txt" for s in built}


def padstone_defect(res: dict) -> str | None:
    """Reason when a required padstone is unsized, or its check failed
    while the option still reads PASS."""
    opts = [res]
    if "recommendation" in res:
        opts = [res.get(k) or {} for k in OPTION_LABELS]
    for o in opts:
        pads = []
        if o.get("padstone"):
            pads.append(o["padstone"])
        for e in (o.get("ends") or []):
            data = e.get("data") if isinstance(e, dict) else getattr(e, "data", None)
            if data and data.get("padstone"):
                pads.append(data["padstone"])
        if not pads and o is res:
            _, p = _wall_support(res)
            if p:
                pads.append(p)
        for p in pads:
            if p.get("required") and not p.get("length"):
                return "padstone required but not sized"
            if p.get("required") and (
                    p.get("length", 0) > 600
                    or (p.get("masonry_stress") or 0) > (p.get("permissible") or 9e9)):
                return "padstone check failed: length > 600 or masonry overstressed"
        fails = o.get("fails")
        if fails is None:
            fails = [str(c.get("name", "")) for c in o.get("checks", [])
                     if c.get("status") == "FAIL"]
        verdict = o.get("verdict")
        if verdict is None and "ok" in o:
            verdict = "PASS" if o["ok"] else "FAIL"
        if verdict == "PASS" and any(
                str(f).lower().startswith("padstone") for f in fails):
            return "padstone check failed but the option reads PASS"
    return None


def padstone_state(res: dict) -> dict:
    """Padstone summary for result.json, alongside `padstone_defect`."""
    opts = [("single", res)]
    if "recommendation" in res:
        opts = [(k[7].upper(), res.get(k) or {}) for k in OPTION_LABELS]
    out = {"defect": padstone_defect(res), "options": {}}
    for name, o in opts:
        pads = []
        if o.get("padstone"):
            pads.append(o["padstone"])
        for e in (o.get("ends") or []):
            data = e.get("data") if isinstance(e, dict) else getattr(e, "data", None)
            if data and data.get("padstone"):
                pads.append(data["padstone"])
        if not pads and name == "single":
            _, p = _wall_support(res)
            if p:
                pads.append(p)
        mas = o.get("masonry")
        if mas is None and name == "single":
            mas, _ = _wall_support(res)
        mas = mas or {}
        out["options"][name] = [
            {"required": bool(p.get("required")),
             "length": p.get("length"), "thickness": p.get("thickness"),
             "stress": mas.get("stress"), "permissible": mas.get("permissible")}
            for p in pads] or [{"required": False}]
    return out


def draw_cover(c, res: dict, W, H, mm, defect: str | None = None) -> None:
    c.setFont("Helvetica-Bold", 20)
    c.drawString(15 * mm, H - 26 * mm, "RCC DOG-LEGGED STAIR - COMPUTATION SHEETS")
    c.setFont("Helvetica", 9)
    c.drawString(15 * mm, H - 33 * mm, f"{CODE} . {DISCLAIMER}")
    y = H - 46 * mm
    if defect:
        c.setFillColorRGB(0.72, 0.11, 0.11)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(15 * mm, H - 40 * mm, f"PADSTONE DEFECT - {defect}")
        c.setFillColorRGB(0, 0, 0)
        y -= 6 * mm
    c.setFont("Helvetica", 8.5)
    for k, v in res.get("input", {}).items():
        c.drawString(15 * mm, y, f"{k}: {v}")
        y -= 4.6 * mm
        if y < 20 * mm:
            c.showPage()
            y = H - 20 * mm


def draw_sheet(c, s: Sheet, W, H, mm) -> None:
    c.setFont("Helvetica-Bold", 14)
    c.drawString(15 * mm, H - 16 * mm, f"{s.code}  {s.title}")
    c.setFont("Helvetica", 8)
    c.drawString(15 * mm, H - 21 * mm,
                 f"{CODE} . element {s.element} . clause {s.clause} . {DISCLAIMER}")
    c.setFont("Helvetica-Oblique", 8.5)
    c.drawString(15 * mm, H - 28 * mm, s.purpose[:150])
    y = H - 36 * mm
    c.setFont("Helvetica-Bold", 8)
    c.drawString(15 * mm, y, "ITEM")
    c.drawString(70 * mm, y, "EXPRESSION")
    c.drawRightString(250 * mm, y, "VALUE")
    c.drawString(255 * mm, y, "UNIT")
    c.drawString(275 * mm, y, "REF")
    y -= 2 * mm
    c.line(15 * mm, y, W - 15 * mm, y)
    y -= 5 * mm
    for item, expr, val, unit, ref in s.lines:
        c.setFont("Helvetica", 8.5)
        c.drawString(15 * mm, y, item[:44])
        c.drawString(70 * mm, y, expr[:62])
        c.setFont("Helvetica-Bold", 8.5)
        c.drawRightString(250 * mm, y, val)
        c.setFont("Helvetica", 8.5)
        c.drawString(255 * mm, y, unit)
        c.drawString(275 * mm, y, ref)
        y -= 5.4 * mm
        if y < 22 * mm:
            c.showPage()
            y = H - 22 * mm
    if s.notes:
        y -= 2 * mm
        for n in s.notes:
            c.setFont("Helvetica-Oblique", 8)
            c.drawString(15 * mm, y, "NOTE: " + n[:150])
            y -= 4.6 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(W - 15 * mm, 12 * mm, f"VERDICT {s.verdict}")


def draw_register(c, res: dict, W, H, mm) -> None:
    c.setFont("Helvetica-Bold", 14)
    c.drawString(15 * mm, H - 16 * mm, "CHECK REGISTER")
    c.setFont("Helvetica", 8)
    c.drawString(15 * mm, H - 21 * mm, f"{CODE} . {DISCLAIMER}")
    y = H - 32 * mm
    for chk in res.get("checks", []):
        c.setFont("Helvetica", 9)
        c.drawString(15 * mm, y, f"{chk['status']:<5} {chk['name']}")
        c.drawRightString(W - 15 * mm, y,
                          f"{chk['actual']} / {chk['limit']}  {chk['clause']}")
        y -= 5.2 * mm
        if y < 20 * mm:
            c.showPage()
            c.setFont("Helvetica-Bold", 12)
            c.drawString(15 * mm, H - 16 * mm, "CHECK REGISTER (cont.)")
            y = H - 26 * mm
    y -= 4 * mm
    if "recommendation" in res:
        for key, label in OPTION_LABELS.items():
            o = res.get(key) or {}
            c.setFont("Helvetica", 9)
            c.drawString(15 * mm, y, f"Option {label}: {o.get('verdict', '-')}")
            for f in (o.get("fails") or [])[:3]:
                y -= 4.6 * mm
                c.drawString(20 * mm, y, f"fail: {f}")
            y -= 5.2 * mm
        rec = res.get("recommendation") or {}
        c.setFont("Helvetica-Bold", 11)
        c.drawString(15 * mm, y, f"RECOMMENDATION: {rec.get('option', '-')} — "
                                 f"{rec.get('reason', '')}"[:140])
    else:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(15 * mm, y,
                     "OVERALL: " + ("FAIL" if any(c2["status"] == "FAIL"
                                                  for c2 in res.get("checks", []))
                                    else "PASS"))
