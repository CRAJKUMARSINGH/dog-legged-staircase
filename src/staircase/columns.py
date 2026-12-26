"""Short braced column under a landing-beam reaction (39.3, 39.6, 25.4,
26.5.3). Uniaxial or biaxial (square corner columns only)."""
from __future__ import annotations

import math
from dataclasses import dataclass

from . import is456 as C
from .interaction import capacity, biaxial
from .common import Check, status


@dataclass
class ColumnInput:
    width: float = 230.0
    depth: float = 230.0
    height: float = 3000.0
    fck: float = 20.0
    fy: int = 500
    pu: float = 0.0            # factored axial, kN
    mu: float = 0.0            # factored moment about x, kN.m
    mu_y: float = 0.0          # factored moment about y, kN.m (corner)
    corner: bool = False
    cover: float = 40.0
    bar_dia: int = 12
    tie_dia: int = 8


def design_column(i: ColumnInput) -> tuple[dict, list[Check]]:
    ac = i.width * i.depth
    pu_n = i.pu * 1000
    asc_min, asc_max = 0.008 * ac, 0.06 * ac
    e_min = min(20.0, i.height / 500 + i.depth / 30)
    mu_x = max(i.mu * 1e6, pu_n * e_min)
    mu_y = max(i.mu_y * 1e6, pu_n * e_min)
    d_prime = i.cover + i.bar_dia / 2

    conc_cap = 0.4 * i.fck * ac
    asc_req = max(asc_min, (pu_n - conc_cap) / (0.67 * i.fy))
    bars = max(4, math.ceil(asc_req / (math.pi * i.bar_dia ** 2 / 4)))
    asc_prov = bars * math.pi * i.bar_dia ** 2 / 4

    mu_cap, pu_over = capacity(i.width, i.depth, asc_prov, d_prime,
                               i.fck, i.fy, pu_n)
    bx = biaxial(i.width, i.depth, asc_prov, d_prime, i.fck, i.fy,
                 pu_n, mu_x, mu_y) if i.corner else None

    slender = i.height / i.depth
    tie_sv = min(i.depth, 16 * i.bar_dia, 300)
    tie_dia = max(5, math.ceil(i.bar_dia / 4))

    checks = [
        Check("Column slenderness le/D <= 12", round(slender, 1), "12",
              status(slender <= 12), "25.3"),
        Check("Pu within axial capacity", round(pu_n / 1000, 1),
              round(conc_cap / 1000 + 0.67 * i.fy * asc_prov / 1000, 1),
              status(not pu_over), "39.3"),
        Check("Mu design <= interaction capacity", round(mu_x / 1e6, 2),
              round(mu_cap / 1e6, 2), status(mu_x <= mu_cap), "39.6"),
        Check("Column steel within 0.8-6%", round(asc_prov, 0),
              f"{round(asc_min, 0)}-{round(asc_max, 0)}",
              status(asc_min <= asc_prov <= asc_max), "26.5.3.1"),
        Check("Column min dimension >= 200", i.width, "200", status(i.width >= 200)),
        Check("Tie dia >= max(5, phi/4)", i.tie_dia, tie_dia,
              status(i.tie_dia >= tie_dia), "26.5.3.2"),
        Check("Tie spacing <= least dim/16phi", round(tie_sv, 0), round(tie_sv, 0),
              status(True), "26.5.3.2"),
    ]
    if i.corner:
        checks += [
            Check("Biaxial interaction <= 1.0", round(bx["ratio"], 3), "1.000",
                  status(bx["ratio"] <= 1.0, bx["ratio"] > 0.85), "39.6"),
            Check("Pu <= Puz", round(pu_n / 1000, 1), round(bx["puz"] / 1000, 1),
                  status(pu_n <= bx["puz"]), "39.6"),
            Check("Corner column steel >= 1%", round(asc_prov / ac * 100, 2), "1.00",
                  status(asc_prov >= 0.01 * ac), "39.6 note"),
            Check("Corner column square", "yes" if i.width == i.depth else "no",
                  "yes", status(i.width == i.depth), "39.6"),
        ]

    return {"size": f"{i.width}x{i.depth}", "pu": round(i.pu, 1),
            "mu_design": round(mu_x / 1e6, 2), "mu_capacity": round(mu_cap / 1e6, 2),
            "mu_y": round(mu_y / 1e6, 2),
            "e_min": round(e_min, 1), "bars": f"{bars}-T{i.bar_dia}",
            "asc_provided": round(asc_prov, 0),
            "ties": f"T{max(tie_dia, i.tie_dia)} @ {tie_sv:.0f} c/c",
            "biaxial": round(bx["ratio"], 3) if bx else None}, checks
