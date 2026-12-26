"""Shared helpers so design and landing modules don't import each other."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Check:
    name: str
    actual: float | str
    limit: float | str
    status: str
    clause: str = ""
    sheet: str = ""          # which CS sheet carries this check


# Longest prefix first: the first rule that matches wins.
SHEET_RULES: tuple[tuple[str, str], ...] = (
    ("2R+T", "CS-02"),
    ("Riser within", "CS-02"),
    ("Tread within", "CS-02"),
    ("Waist >=", "CS-04"),
    ("Flight singly reinforced", "CS-06"),
    ("Flight Ast provided", "CS-07"),
    ("Flight main spacing", "CS-07"),
    ("Flight distribution", "CS-08"),
    ("Flight dist spacing", "CS-08"),
    ("Flight tau_v", "CS-09"),
    ("Flight L/d", "CS-10"),
    ("Ld/3", "CS-11"),
    ("Landing", "CS-12"),
    ("Beam singly reinforced", "CS-13"),
    ("Beam Ast within", "CS-13"),
    ("Anchorage at support", "CS-13"),
    ("Torsion reinforcement", "CS-14"),
    ("Beam tau_ve", "CS-15"),
    ("Beam stirrup", "CS-15"),
    ("Beam bearing stress", "CS-16"),
    ("Wall bearing", "CS-16"),
    ("Wall thickness", "CS-16"),
    ("Masonry", "CS-16"),
    ("Padstone", "CS-18"),
    ("padstone", "CS-18"),
    ("Column", "CS-17"),
    ("Slenderness", "CS-17"),
    ("Ties", "CS-17"),
    ("Asc", "CS-17"),
    ("Biaxial", "CS-17"),
    ("Corner column", "CS-17"),
    ("Pu", "CS-17"),
)

STAMP_FALLBACK = "CS-19"


def sheet_for(name: str) -> str:
    for prefix, code in SHEET_RULES:
        if name.startswith(prefix):
            return code
    return STAMP_FALLBACK


def stamp(checks):
    """Assign the owning sheet to each check. Accepts Check objects or dicts."""
    for c in checks:
        code = sheet_for(c.name if isinstance(c, Check) else c.get("name", ""))
        if isinstance(c, Check):
            c.sheet = code
        else:
            c["sheet"] = code
    return checks


def status(ok: bool, warn: bool = False) -> str:
    return "FAIL" if not ok else ("WARN" if warn else "PASS")


def pick_spacing(ast_req: float, dia: int, s_max: float) -> tuple[float, float]:
    """Largest 25 mm multiple giving Ast >= req, capped at s_max.
    Returns (spacing_mm, Ast_provided_mm2_per_m)."""
    ab = math.pi * dia ** 2 / 4
    if ast_req <= 0:
        return min(s_max, 300), 0.0
    s = min(math.floor((ab * 1000 / ast_req) / 25) * 25, s_max)
    while s >= 75 and ab * 1000 / s < ast_req:
        s -= 25
    return max(s, 0), (ab * 1000 / s if s else 0.0)
