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
