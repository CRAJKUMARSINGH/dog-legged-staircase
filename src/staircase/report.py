"""Text/JSON reporting. Prints the check table grouped by element and
returns exit code 1 on any FAIL."""
from __future__ import annotations

import json
from dataclasses import asdict


def _fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:.3f}".rstrip("0").rstrip(".")
    return str(v)


def print_design(r: dict) -> None:
    g, fx, sh, df = r["geometry"], r["flexure"], r["shear"], r["deflection"]
    print("=" * 64)
    print("RCC DOG-LEGGED STAIR FLIGHT — IS 456:2000 (screening aid)")
    print("=" * 64)
    print(f"Geometry : {g['risers']} risers, R{g['riser']} x T{r['input']['tread']:.0f}, "
          f"{g['treads_per_flight']} treads/flight, going {g['going']:.0f}, "
          f"span {g['span']:.0f}, waist {g['waist']:.0f}")
    ld = r["loads"]
    print(f"Loads    : DL {_fmt(ld['dl'])} + LL {_fmt(ld['ll'])} -> "
          f"Wu {_fmt(ld['wu'])} kN/m2")
    print(f"Flexure  : Mu {_fmt(fx['mu'])} kNm/m, d {_fmt(fx['d'])}, "
          f"Ast req {_fmt(fx['ast_required'])} mm2/m -> {fx['main']}, "
          f"{fx['distribution']}")
    print(f"Shear    : Vu {_fmt(sh['vu'])} kN/m, tau_v {_fmt(sh['tv'])} vs "
          f"k.tau_c {_fmt(sh['tau_c_design'])} N/mm2")
    print(f"Defl.    : L/d {_fmt(df['ld'])} vs allowable {_fmt(df['allowable'])} "
          f"(Kt required {_fmt(df['kt_required'])})")
    if r.get("landing"):
        l = r["landing"]
        print(f"Landing  : {l['thickness']:.0f} thk over {l['span']:.0f}, "
              f"Mu {_fmt(l['mu'])} kNm/m, {l['main']}, {l['distribution']}, "
              f"tau_v {_fmt(l['tv'])}")
    if r.get("beam"):
        b = r["beam"]
        print(f"Beam     : {b['width']:.0f}x{b['depth']:.0f}, span {b['span']:.0f}, "
              f"wu {_fmt(b['wu'])} kN/m")
        print(f"          Mu flex {_fmt(b['mu_flex'])} + Mt {_fmt(b['mt'])} "
              f"= {_fmt(b['mu_total'])} kNm, Tu {_fmt(b['tu'])} kNm, "
              f"Ve {_fmt(b['ve'])} kN")
        print(f"          tau_ve {_fmt(b['tv'])} vs tau_c,max {_fmt(b['tau_c_max'])}, "
              f"bearing {_fmt(b['bearing'])}, anchorage {_fmt(b['anchorage'])} "
              f"vs Ld/3 {_fmt(b['ld'] / 3)}")
        print(f"          {b['main']} + {b['stirrups']}")
    if r.get("wall_bearing"):
        wb = r["wall_bearing"]
        print(f"Wall     : bearing {_fmt(wb['stress'])} vs {_fmt(wb['limit'])} N/mm2")

    print("-" * 64)
    print(f"{'CHECK':<44} {'ACTUAL':>10} {'LIMIT':>10}  STATUS")
    for c in r["checks"]:
        print(f"{c['name']:<44} {_fmt(c['actual']):>10} {_fmt(c['limit']):>10}  "
              f"{c['status']:<5} {c['clause']}")
    print("-" * 64)
    print("OVERALL:", "FAIL" if any(c["status"] == "FAIL" for c in r["checks"])
          else "PASS")
    print("\nScreening aid only — verify against IS 456:2000 before use.")


def print_compare(r: dict) -> None:
    print("=" * 64)
    print("LANDING ARRANGEMENTS — SIDE BY SIDE")
    print("=" * 64)
    fl = r["flight"]
    print(f"Flight (shared): Mu {_fmt(fl['mu'])} kNm/m, {fl['main']}, "
          f"{fl['distribution']}, L/d {_fmt(fl['ld'])} vs {_fmt(fl['ld_allowable'])}")
    for key, label in [("option_a", "A — landing on wall"),
                       ("option_b", "B — beam, column/column"),
                       ("option_c", "C — beam, column/wall"),
                       ("option_d", "D — beam, corner column/wall")]:
        o = r[key]
        print(f"\n{label}: {o['verdict']}")
        if o["fails"]:
            print("  fails: " + ", ".join(o["fails"][:4]))
        if o.get("masonry"):
            m = o["masonry"]
            print(f"  masonry: stress {_fmt(m['stress'])} vs perm "
                  f"{_fmt(m['permissible'])} (util {m['utilisation'] * 100:.0f}%)")
        if o.get("wall_bearing"):
            wb = o["wall_bearing"]
            print(f"  wall bearing: {_fmt(wb['stress'])} vs {_fmt(wb['limit'])} N/mm2")
        if o.get("beam"):
            b = o["beam"]
            print(f"  beam: {b['width']:.0f}x{b['depth']:.0f}, Mu {_fmt(b['mu_total'])}, "
                  f"Tu {_fmt(b['tu'])}, tau_ve {_fmt(b['tv'])} vs {_fmt(b['tau_c_max'])}")
            print(f"  materials: {o['materials']['concrete_m3']} m3 concrete, "
                  f"~{o['materials']['steel_kg']} kg steel")
        for e in o["ends"]:
            d = e["data"]
            if e["kind"] in ("column", "corner"):
                print(f"  {e['kind']} {d['size']}: Pu {_fmt(d['pu'])} kN, "
                      f"Mu {_fmt(d['mu_design'])} vs cap {_fmt(d['mu_capacity'])} kNm, "
                      f"{d['bars']}, {d['ties']}"
                      + (f", biaxial {d['biaxial']}" if d.get("biaxial") else ""))
            else:
                ps = d.get("padstone", {})
                print(f"  wall end: masonry {_fmt(d['masonry']['stress'])} vs "
                      f"{_fmt(d['masonry']['permissible'])}, padstone "
                      f"{ps.get('length', 0):.0f}x{ps.get('thickness', 0):.0f}")
    rec = r["recommendation"]
    print("\n" + "-" * 64)
    print(f"RECOMMENDATION: {rec['option']} — {rec['reason']}")
    print("Screening aid only — verify against the codes before use.")


def to_json(r: dict) -> str:
    return json.dumps(r, indent=2, default=str)
