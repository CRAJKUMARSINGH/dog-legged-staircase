"""Core design engine: flight (equivalent UDL or segmented), landing slab,
landing beam or wall bearing."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict

from . import is456 as C
from .common import Check, status, pick_spacing, stamp
from .geometry import build as build_geometry
from .landing import (BeamInput, LandingSlabInput,
                      design_landing_beam, design_landing_slab)


@dataclass
class Input:
    # flight
    floor_height: float = 3000.0
    target_riser: float = 150.0
    tread: float = 300.0
    landing_width: float = 1200.0
    flight_width: float = 1200.0
    waist: float | None = None
    fck: float = 20.0
    fy: int = 500
    ll: float = C.LL_RESIDENTIAL_STAIR
    finish: float = 1.0
    cover: float = 20.0
    main_dia: int = 12
    dist_dia: int = 8
    support: str = "simply_supported"
    method: str = "equivalent_udl"        # or "segmented"
    # landing
    landing_thickness: float | None = None
    landing_support: str = "beam"         # "beam" or "wall"
    wall_thickness: float = 230.0
    wall_load: float = 0.0
    # landing beam
    beam_span: float = 3230.0             # effective span, 22.2
    beam_width: float = 300.0
    beam_depth: float = 550.0
    beam_main_dia: int = 16
    stirrup_dia: int = 8
    monolithic: bool = True
    end_hook: bool = False
    # masonry / column (used by compare)
    masonry_unit: float = 7.5
    mortar: str = "M2"
    column_width: float = 230.0
    column_depth: float = 230.0
    column_height: float = 3000.0
    column_bar: int = 12


def _status(ok: bool, warn: bool = False) -> str:
    return status(ok, warn)


def design(inp: Input) -> dict:
    g = build_geometry(inp.floor_height, inp.target_riser, inp.tread,
                       inp.landing_width, inp.waist)
    L = g.span / 1000.0

    # ---- loads (per m2 of plan) ----
    w_waist = g.waist / 1000 * C.GAMMA_CONCRETE * g.slope_factor
    w_step = (g.riser / 2) / 1000 * C.GAMMA_CONCRETE
    dl = w_waist + w_step + inp.finish
    ll = inp.ll
    wu = C.LOAD_FACTOR * (dl + ll)

    landing = beam = wall_bearing = None
    r1 = None
    checks: list[Check] = []

    if inp.method == "segmented":
        a, b = g.going / 1000, g.landing / 1000
        w1 = C.LOAD_FACTOR * (w_waist + w_step + inp.finish + ll)
        w2 = C.LOAD_FACTOR * (g.waist / 1000 * C.GAMMA_CONCRETE + inp.finish + ll)
        r1 = w1 * a * (1 - a / (2 * L)) + w2 * b * (b / 2) / L
        mu = max(r1 * a - w1 * a ** 2 / 2,
                 r1 * L - w1 * a * (L - a / 2) - w2 * b * (L - b / 2))
        vu = r1

        landing, l_checks = design_landing_slab(LandingSlabInput(
            span=inp.flight_width,
            thickness=inp.landing_thickness or g.waist,
            fck=inp.fck, fy=inp.fy, ll=ll, finish=inp.finish,
            cover=inp.cover, main_dia=max(8, inp.main_dia - 2),
            dist_dia=inp.dist_dia))
        checks.extend(l_checks)

        if inp.landing_support == "beam":
            beam, b_checks = design_landing_beam(BeamInput(
                span=inp.beam_span, width=inp.beam_width, depth=inp.beam_depth,
                fck=inp.fck, fy=inp.fy, flight_reaction=r1, landing_wu=w2,
                landing_trib=inp.landing_width / 2000, wall_load=inp.wall_load,
                cover=inp.cover, main_dia=inp.beam_main_dia,
                stirrup_dia=inp.stirrup_dia, flight_width=inp.flight_width,
                bearing_len=inp.wall_thickness, monolithic=inp.monolithic,
                end_hook=inp.end_hook))
            checks.extend(b_checks)
        else:
            wb = r1 * 1000 / (1000 * inp.wall_thickness)
            wall_bearing = {"stress": round(wb, 3),
                            "limit": round(C.BEARING_LIMIT * inp.fck, 2)}
            ld = C.development_length(inp.main_dia, inp.fy, inp.fck)
            checks.append(Check("Wall bearing stress <= 0.45 fck",
                                round(wb, 2), wall_bearing["limit"],
                                _status(wb <= C.BEARING_LIMIT * inp.fck), "34.4"))
            checks.append(Check("Wall thickness >= 200", inp.wall_thickness, "200",
                                _status(inp.wall_thickness >= 200)))
            checks.append(Check("Ld/3 <= wall thickness",
                                round(ld / 3, 0), inp.wall_thickness,
                                "WARN", "26.2.3.3"))
    else:
        mu = wu * L ** 2 / 8
        vu = wu * L / 2

    mu_nmm = mu * 1e6

    d = g.waist - inp.cover - inp.main_dia / 2
    ast_req, r_ratio = C.ast_from_moment(mu_nmm, 1000, d, inp.fck, inp.fy)
    ast_min = C.MIN_PT_HYSD * 1000 * g.waist
    ast_design = max(ast_req or 0.0, ast_min)
    s_max_main = min(3 * d, 300)
    s_main, ast_prov = pick_spacing(ast_design, inp.main_dia, s_max_main)

    dist_req = C.MIN_PT_HYSD * 1000 * g.waist
    s_max_dist = min(5 * d, 450)
    s_dist, dist_prov = pick_spacing(dist_req, inp.dist_dia, s_max_dist)

    pt = 100 * ast_prov / (1000 * d) if d > 0 else 0.0
    tv = vu * 1000 / (1000 * d) if d > 0 else 9e9
    tc = C.tau_c(pt, inp.fck) * C.k_depth(g.waist)
    ld_actual = g.span / d if d > 0 else 9e9
    ld_allow = C.BASIC_LD[inp.support] * C.kt(pt)

    flight_checks = [
        Check("2R+T within 550-700 mm", round(g.two_r_plus_t, 1), "550-700",
              _status(550 <= g.two_r_plus_t <= 700)),
        Check("Riser within 150-190 mm", round(g.riser, 1), "150-190",
              _status(150 <= g.riser <= 190)),
        Check("Tread within 250-300 mm", round(g.tread, 1), "250-300",
              _status(250 <= g.tread <= 300)),
        Check("Waist >= span/25", round(g.waist, 1), round(g.waist_min, 1),
              _status(g.waist >= g.waist_min, g.waist < g.waist_max)),
        Check("Flight singly reinforced", round(r_ratio, 4),
              round(C.mu_lim_ratio(inp.fy), 4), _status(ast_req is not None)),
        Check("Flight Ast provided >= required", round(ast_prov, 0),
              round(ast_design, 0), _status(ast_prov >= ast_design)),
        Check("Flight main spacing <= min(3d,300)", s_main, round(s_max_main, 0),
              _status(s_main <= s_max_main), "26.3.3"),
        Check("Flight distribution >= 0.12%", round(dist_prov, 0), round(dist_req, 0),
              _status(dist_prov >= dist_req), "26.5.2.1"),
        Check("Flight dist spacing <= min(5d,450)", s_dist, round(s_max_dist, 0),
              _status(s_dist <= s_max_dist), "26.3.3"),
        Check("Flight tau_v <= k.tau_c", round(tv, 3), round(tc, 3),
              _status(tv <= tc), "40.2"),
        Check("Flight L/d <= basic.Kt", round(ld_actual, 1), round(ld_allow, 1),
              _status(ld_actual <= ld_allow, ld_actual > 0.95 * ld_allow), "23.2.1"),
    ]
    checks = stamp(flight_checks + checks)

    return {
        "ok": all(c.status != "FAIL" for c in checks),
        "input": asdict(inp),
        "geometry": {"risers": g.risers_total, "riser": round(g.riser, 1),
                     "treads_per_flight": g.treads_per_flight,
                     "going": round(g.going, 0), "span": round(g.span, 0),
                     "waist": g.waist, "slope_factor": round(g.slope_factor, 4)},
        "loads": {"dl": round(dl, 2), "ll": ll, "wu": round(wu, 2)},
        "flight_reaction": round(r1, 2) if r1 else None,
        "flexure": {"mu": round(mu, 2), "d": round(d, 1),
                    "ast_required": round(ast_req, 0) if ast_req else None,
                    "ast_min": round(ast_min, 0),
                    "main": f"T{inp.main_dia} @ {s_main:.0f} c/c",
                    "distribution": f"T{inp.dist_dia} @ {s_dist:.0f} c/c"},
        "shear": {"vu": round(vu, 2), "tv": round(tv, 3), "tau_c_design": round(tc, 3)},
        "deflection": {"ld": round(ld_actual, 1), "allowable": round(ld_allow, 1),
                       "kt_required": round(ld_actual / C.BASIC_LD[inp.support], 2)},
        "development_length": round(C.development_length(inp.main_dia, inp.fy, inp.fck), 0),
        "landing": landing,
        "beam": beam,
        "wall_bearing": wall_bearing,
        "checks": [asdict(c) for c in checks],
    }
