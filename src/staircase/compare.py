"""All landing arrangements side by side. Same flight, different support:

A — landing bears on the wall (no beam, no torsion)
B — monolithic beam, column at both ends
C — monolithic beam, column one end / wall the other
D — C with the near column a corner column (two perpendicular flights)
"""
from __future__ import annotations

from dataclasses import asdict, replace

from .common import Check, stamp
from .design import Input, design
from .ends import check_end
from .masonry import bearing

STEEL_KG_M = {8: 0.395, 10: 0.617, 12: 0.888, 16: 1.578, 20: 2.466}

# option -> (end1, end2, corner)
BEAM_ENDS = {
    "b": ("column", "column", False),
    "c": ("column", "wall", False),
    "d": ("column", "wall", True),       # end1 is a corner column
}

REASONS = {
    "A": "no beam, no torsion detail, least material",
    "B": "both ends framed; heaviest",
    "C": "one column, one wall; needs padstone at wall end",
    "D": "corner column; biaxial, ~55% more column steel",
}


def _cdict(c) -> dict:
    return asdict(c) if isinstance(c, Check) else c


def _beam_materials(bm: dict, cover: float) -> dict:
    L = bm["span"] / 1000
    n_bars = int(bm["main"].split("-")[0])
    dia = int(bm["main"].split("T")[1])
    main_kg = n_bars * (L + 0.6) * STEEL_KG_M[dia]
    sdia = int(bm["stirrups"].split("T")[1].split()[0])
    sv = float(bm["stirrups"].split("@")[1].split()[0])
    n_st = int(L * 1000 / sv) + 1
    perim = 2 * (bm["width"] + bm["depth"] - 4 * cover) + 2 * 10 * sdia
    stir_kg = n_st * perim / 1000 * STEEL_KG_M[sdia]
    return {"concrete_m3": round(bm["width"] * bm["depth"] * bm["span"] / 1e9, 3),
            "steel_kg": round(main_kg + stir_kg, 1)}


def _padstone_of(r: dict) -> dict | None:
    """Padstone from the wall end or the masonry result, if one was raised."""
    for e in (r.get("ends") or []):
        data = e.get("data") if isinstance(e, dict) else getattr(e, "data", None)
        pad = (data or {}).get("padstone")
        if pad:
            return pad
    return (r.get("masonry") or {}).get("padstone")


def _padstone_fails(checks) -> list[str]:
    return [c.name for c in checks
            if "padstone" in c.name.lower() and c.status == "FAIL"]


def _option_a(inp: Input) -> dict:
    r = design(replace(inp, method="segmented", landing_support="wall",
                       monolithic=False))
    checks = [Check(c["name"], c["actual"], c["limit"], c["status"], c["clause"],
                    c.get("sheet", "")) for c in r["checks"]]
    if r.get("flight_reaction"):
        mas, m_checks = bearing(r["flight_reaction"], inp.wall_thickness,
                                inp.masonry_unit, inp.mortar,
                                length_mm=inp.flight_width)
        r["masonry"] = mas
        inner = stamp([Check(c.name, c.actual, c.limit, c.status, c.clause)
                       for c in m_checks])
        checks += [Check(f"A/{c.name}", c.actual, c.limit, c.status, c.clause,
                         c.sheet) for c in inner]
    fails = [c.name for c in checks if c.status == "FAIL"]
    pad = _padstone_of(r)
    for name in _padstone_fails(checks):
        fails.append(f"padstone: {name}")
    if pad and pad.get("required") and not pad.get("length"):
        fails.append("padstone: required but not sized")
    return {"verdict": "PASS" if not fails else "FAIL", "fails": fails,
            "landing": r["landing"], "wall_bearing": r.get("wall_bearing"),
            "masonry": r.get("masonry"), "padstone": pad, "beam": None,
            "result": r,
            "ends": [], "materials": {"concrete_m3": 0.0, "steel_kg": 0.0},
            "checks": checks}


def _option_beam(inp: Input, key: str) -> dict:
    e1_kind, e2_kind, corner = BEAM_ENDS[key]
    r = design(replace(inp, method="segmented", landing_support="beam",
                       monolithic=True))
    bm = r["beam"]
    # one flight loaded, the other not: unbalanced moment at each beam end.
    # R1 x L/4 — the flight reaction times a quarter span (kN.m per m run).
    mu_unbal = bm["flight_reaction"] * bm["span"] / 1000 / 4
    ends = [check_end(e1_kind, bm["vu"], mu_unbal, inp,
                      corner=corner, mu_y_knm=mu_unbal if corner else 0.0)]
    if e2_kind == "column":
        ends.append(check_end("column", bm["vu"], mu_unbal, inp))
    else:
        ends.append(check_end("wall", bm["vu"], mu_unbal, inp))
        ends[-1].checks.append(
            Check("Torsion released at wall end", "full Tu to column", "—",
                  "WARN", "41.3", "CS-14"))
    if corner:
        r["checks"].append({"name": "Corner column, two perpendicular flights",
                            "actual": "biaxial", "limit": "—",
                            "status": "WARN", "clause": "39.6",
                            "sheet": "CS-17"})

    prefix = key.upper()
    checks = [Check(f"{prefix}/{c['name']}", c["actual"], c["limit"],
                    c["status"], c["clause"], c.get("sheet", ""))
              for c in r["checks"]]
    for e in ends:
        inner = stamp([Check(c.name, c.actual, c.limit, c.status, c.clause)
                       for c in e.checks])
        checks += [Check(f"{prefix}/{e.kind}:{c.name}", c.actual, c.limit,
                         c.status, c.clause, c.sheet) for c in inner]
    fails = [c.name for c in checks if c.status == "FAIL"]
    pad = _padstone_of(r)
    for name in _padstone_fails(checks):
        fails.append(f"padstone: {name}")
    if pad and pad.get("required") and not pad.get("length"):
        fails.append("padstone: required but not sized")
    return {"verdict": "PASS" if not fails else "FAIL", "fails": fails,
            "landing": r["landing"], "wall_bearing": None,
            "beam": bm, "ends": ends, "padstone": pad, "result": r,
            "mu_unbalanced": round(mu_unbal, 2),
            "materials": _beam_materials(bm, inp.cover),
            "checks": checks}


def _serialise_option(o: dict) -> dict:
    out = dict(o)
    out["checks"] = [_cdict(c) for c in o["checks"]]
    out["ends"] = [{"kind": e.kind, "data": e.data,
                    "checks": [_cdict(c) for c in e.checks]}
                   for e in o["ends"]]
    return out


def compare(inp: Input) -> dict:
    flight = design(replace(inp, method="segmented",
                            landing_support="wall", monolithic=False))
    opts = {"a": _option_a(inp)}
    for k in ("b", "c", "d"):
        opts[k] = _option_beam(inp, k)

    rec, why = "none", "all options fail; resize before choosing"
    for k in ("a", "b", "c", "d"):
        if opts[k]["verdict"] == "PASS":
            rec = k.upper()
            why = REASONS[rec]
            break
    else:
        first = opts["a"]["fails"] or opts["b"]["fails"]
        why = "all fail; first failures: " + ", ".join(first[:3])

    all_checks = [_cdict(c) for k in ("a", "b", "c", "d")
                  for c in opts[k]["checks"]]

    out = {
        "input": asdict(inp),
        "flight": {"mu": flight["flexure"]["mu"],
                   "main": flight["flexure"]["main"],
                   "distribution": flight["flexure"]["distribution"],
                   "ld": flight["deflection"]["ld"],
                   "ld_allowable": flight["deflection"]["allowable"]},
        "option_a": _serialise_option(opts["a"]),
        "option_b": _serialise_option(opts["b"]),
        "option_c": _serialise_option(opts["c"]),
        "option_d": _serialise_option(opts["d"]),
        "recommendation": {"option": rec, "reason": why},
        "checks": all_checks,
    }
    from .sheets import padstone_state
    out["padstone"] = padstone_state(out)
    return out
