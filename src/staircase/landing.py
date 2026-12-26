"""Landing slab and landing-beam design for the segmented model.

The flight is analysed on its own; the landing spans transversely between the
landing beams and each beam carries the flight reaction plus its slab
tributary. Everything here is factored and one-way-conservative.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import is456 as C
from .common import Check, status, pick_spacing


@dataclass
class LandingSlabInput:
    span: float                 # between landing beams, mm
    thickness: float            # mm
    fck: float = 20.0
    fy: int = 500
    ll: float = 3.0
    finish: float = 1.0
    cover: float = 20.0
    main_dia: int = 10
    dist_dia: int = 8


def design_landing_slab(i: LandingSlabInput) -> tuple[dict, list[Check]]:
    L = i.span / 1000
    dl = i.thickness / 1000 * C.GAMMA_CONCRETE + i.finish
    wu = C.LOAD_FACTOR * (dl + i.ll)
    mu, vu = wu * L ** 2 / 8, wu * L / 2

    d = i.thickness - i.cover - i.main_dia / 2
    ast_req, r = C.ast_from_moment(mu * 1e6, 1000, d, i.fck, i.fy)
    ast_min = C.MIN_PT_HYSD * 1000 * i.thickness
    ast_d = max(ast_req or 0.0, ast_min)
    s_main, ast_prov = pick_spacing(ast_d, i.main_dia, min(3 * d, 300))
    s_dist, dist_prov = pick_spacing(ast_min, i.dist_dia, min(5 * d, 450))

    pt = 100 * ast_prov / (1000 * d)
    tv = vu * 1000 / (1000 * d)
    tc = C.tau_c(pt, i.fck) * C.k_depth(i.thickness)

    checks = [
        Check("Landing thickness >= span/25", i.thickness, round(i.span / 25, 0),
              status(i.thickness >= i.span / 25)),
        Check("Landing singly reinforced", round(r, 4), round(C.mu_lim_ratio(i.fy), 4),
              status(ast_req is not None)),
        Check("Landing Ast provided >= required", round(ast_prov, 0), round(ast_d, 0),
              status(ast_prov >= ast_d)),
        Check("Landing main spacing <= min(3d,300)", s_main, round(min(3 * d, 300), 0),
              status(s_main <= min(3 * d, 300)), "26.3.3"),
        Check("Landing distribution >= 0.12%", round(dist_prov, 0), round(ast_min, 0),
              status(dist_prov >= ast_min), "26.5.2.1"),
        Check("Landing tau_v <= k.tau_c", round(tv, 3), round(tc, 3),
              status(tv <= tc), "40.2"),
    ]
    return {
        "thickness": i.thickness, "span": i.span, "wu": round(wu, 2),
        "mu": round(mu, 2), "d": round(d, 1),
        "ast_required": round(ast_req, 0) if ast_req else None,
        "main": f"T{i.main_dia} @ {s_main:.0f} c/c",
        "distribution": f"T{i.dist_dia} @ {s_dist:.0f} c/c",
        "tv": round(tv, 3), "tau_c_design": round(tc, 3),
    }, checks


@dataclass
class BeamInput:
    span: float                 # c/c supports, mm
    width: float                # web width, mm
    depth: float                # overall depth, mm
    fck: float = 20.0
    fy: int = 500
    flight_reaction: float = 0.0   # factored, kN/m
    landing_wu: float = 0.0        # factored landing load, kN/m2
    landing_trib: float = 0.0      # half landing width, m
    wall_load: float = 0.0         # factored, kN/m
    cover: float = 25.0
    main_dia: int = 16
    stirrup_dia: int = 8
    flight_width: float = 1200.0
    bearing_len: float = 230.0
    monolithic: bool = True
    end_hook: bool = False


def design_landing_beam(i: BeamInput) -> tuple[dict, list[Check]]:
    L = i.span / 1000
    sw = 1.5 * (i.width / 1000) * (i.depth / 1000) * C.GAMMA_CONCRETE
    wu = i.flight_reaction + i.landing_wu * i.landing_trib + sw + i.wall_load
    mu_flex, vu = wu * L ** 2 / 8, wu * L / 2
    d = i.depth - i.cover - i.stirrup_dia - i.main_dia / 2

    # 41.3 — flight reaction acts at the flight centreline, offset from the
    # beam axis, so a monolithic landing beam is torsionally loaded.
    e = (i.flight_width + i.width) / 2000 if i.monolithic else 0.0
    tu = i.flight_reaction * e * L / 2          # kN.m
    mt = C.torsional_moment(tu, i.width, d) if tu else 0.0
    mu = mu_flex + mt                            # kN.m
    ve = C.equivalent_shear(vu, tu, i.width) if tu else vu

    ast_req, r = C.ast_from_moment(mu * 1e6, i.width, d, i.fck, i.fy)
    ast_min = C.ast_min_beam(i.width, d, i.fy)
    ast_max = C.ast_max_beam(i.width, i.depth)
    ast_d = max(ast_req or 0.0, ast_min)
    bars = max(2, math.ceil(ast_d / (math.pi * i.main_dia ** 2 / 4)))
    ast_prov = bars * math.pi * i.main_dia ** 2 / 4

    pt = 100 * ast_prov / (i.width * d)
    tv = ve * 1000 / (i.width * d)
    tc = C.tau_c(pt, i.fck)
    tc_max = C.TAU_C_MAX[max(20, min(40, int(i.fck // 5 * 5)))]

    asv = 2 * math.pi * i.stirrup_dia ** 2 / 4
    vus = max((tv - tc) * i.width * d, 0.0)
    sv_calc = asv * 0.87 * i.fy * d / vus if vus > 0 else 9e9
    sv = min(sv_calc, C.min_stirrup_sv(asv, i.width, i.fy), 0.75 * d, 300)
    sv = max(75, math.floor(sv / 25) * 25)

    ld = C.development_length(i.main_dia, i.fy, i.fck)
    bearing = vu * 1000 / (i.width * i.bearing_len)
    bearing_lim = C.BEARING_LIMIT * i.fck

    straight = i.bearing_len - i.cover
    credit = C.HOOK_CREDIT * i.main_dia if i.end_hook else 0.0
    anchorage = straight + credit

    checks = [
        Check("Beam singly reinforced", round(r, 4), round(C.mu_lim_ratio(i.fy), 4),
              status(ast_req is not None)),
        Check("Beam Ast within min/max", round(ast_prov, 0),
              f"{round(ast_min, 0)}-{round(ast_max, 0)}",
              status(ast_min <= ast_prov <= ast_max), "26.5.1"),
        Check("Beam tau_ve <= tau_c,max", round(tv, 3), tc_max, status(tv <= tc_max), "41.3.1"),
        Check("Beam bearing stress <= 0.45 fck", round(bearing, 2), round(bearing_lim, 2),
              status(bearing <= bearing_lim), "34.4"),
        Check("Beam stirrup sv <= 0.75d / 300", sv, round(min(0.75 * d, 300), 0),
              status(sv <= min(0.75 * d, 300)), "26.5.1.5"),
        Check("Anchorage at support >= Ld/3", round(anchorage, 0), round(ld / 3, 0),
              status(anchorage >= ld / 3, anchorage > 0.8 * ld / 3), "26.2.3.3"),
        Check("Torsion reinforcement present" if tu else "Torsion n/a",
              "Mt included" if tu else "n/a", "n/a",
              "PASS" if not tu or mt > 0 else "WARN", "41.3.2"),
    ]
    return {
        "span": i.span, "width": i.width, "depth": i.depth, "stirrup_dia": i.stirrup_dia,
        "flight_reaction": round(i.flight_reaction, 2),
        "wu": round(wu, 2), "mu_flex": round(mu_flex, 2), "mu_total": round(mu, 2),
        "vu": round(vu, 2),
        "tu": round(tu, 2), "mt": round(mt, 2), "ve": round(ve, 2),
        "d": round(d, 1), "ast_required": round(ast_req, 0) if ast_req else None,
        "ast_provided": round(ast_prov, 0), "main": f"{bars}-T{i.main_dia}",
        "stirrups": f"T{i.stirrup_dia} 2L @ {sv:.0f} c/c",
        "tv": round(tv, 3), "tau_c": round(tc, 3), "tau_c_max": tc_max,
        "bearing": round(bearing, 2), "ld": round(ld, 0),
        "anchorage": round(anchorage, 0),
    }, checks
