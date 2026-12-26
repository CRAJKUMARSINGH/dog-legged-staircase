"""IS 456:2000 constants, tables and interpolators. Design aids only."""
from __future__ import annotations

import math

GAMMA_CONCRETE = 25.0     # kN/m3
LOAD_FACTOR = 1.5         # Table 18, DL+LL
MIN_PT_HYSD = 0.0012      # 26.5.2.1
LL_RESIDENTIAL_STAIR = 3.0   # IS 875 (Part 2), Table 1
LL_PUBLIC_STAIR = 5.0

BASIC_LD = {"simply_supported": 20.0, "continuous": 26.0, "cantilever": 7.0}
XU_MAX = {250: 0.53, 415: 0.48, 500: 0.46, 550: 0.44}
TAU_BD = {20: 1.2, 25: 1.4, 30: 1.5, 35: 1.7, 40: 1.9}
TAU_C_MAX = {20: 2.8, 25: 3.1, 30: 3.5, 35: 3.7, 40: 4.0}   # Table 20
BEARING_LIMIT = 0.45        # x fck, cl. 34.4
HOOK_CREDIT = 8.0           # x dia, 26.2.2.2 (one 90 deg bend)

_PT = [0.15, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50, 2.75, 3.00]
_FCK = [20, 25, 30, 35, 40]
_TAU_C = {
    20: [0.28, 0.36, 0.48, 0.56, 0.62, 0.67, 0.72, 0.75, 0.79, 0.81, 0.82, 0.82, 0.82],
    25: [0.29, 0.36, 0.49, 0.57, 0.64, 0.70, 0.74, 0.78, 0.82, 0.85, 0.88, 0.90, 0.92],
    30: [0.29, 0.37, 0.50, 0.59, 0.66, 0.71, 0.76, 0.80, 0.84, 0.88, 0.91, 0.94, 0.96],
    35: [0.29, 0.37, 0.50, 0.59, 0.67, 0.73, 0.78, 0.82, 0.86, 0.90, 0.93, 0.96, 0.99],
    40: [0.30, 0.38, 0.51, 0.60, 0.68, 0.74, 0.79, 0.84, 0.88, 0.92, 0.95, 0.98, 1.01],
}
# Fig. 4, tension-steel modification factor Kt
_KT_PT = [0.20, 0.40, 0.60, 0.80, 1.00, 1.25, 1.50, 1.75, 2.00, 2.50, 3.00]
_KT = [2.00, 1.60, 1.40, 1.25, 1.15, 1.05, 1.00, 0.95, 0.90, 0.85, 0.80]


def _interp(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            f = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + f * (ys[i] - ys[i - 1])
    return ys[-1]


def _fck_col(fck: float) -> int:
    """Conservative: floors fck to the lower tabulated column."""
    return max(20, min(40, int(fck // 5 * 5)))


def tau_c(pt: float, fck: float) -> float:
    """Table 19."""
    return _interp(pt, _PT, _TAU_C[_fck_col(fck)])


def k_depth(d: float) -> float:
    """40.2.1.1 — shear enhancement for shallow members."""
    if d <= 150:
        return 1.30
    if d >= 300:
        return 1.00
    return 1.30 - (d - 150) * (0.30 / 150)


def kt(pt: float) -> float:
    """Fig. 4 modification factor for tension steel."""
    return _interp(pt, _KT_PT, _KT)


def mu_lim_ratio(fy: int) -> float:
    """Mu,lim / (fck*b*d^2) for the fy class."""
    k = XU_MAX[fy]
    return 0.36 * k * (1 - 0.42 * k)


def ast_from_moment(mu_nmm: float, b: float, d: float, fck: float, fy: int):
    """Annex G. Returns (Ast, R) or (None, R) if doubly reinforced."""
    r = mu_nmm / (fck * b * d * d)
    if r >= mu_lim_ratio(fy):
        return None, r
    ast = 0.5 * (fck / fy) * (1 - math.sqrt(1 - 4.6 * r)) * b * d
    return ast, r


def development_length(dia: float, fy: int, fck: float) -> float:
    """26.2.1 — deformed bars in tension, plain tau_bd x 1.6."""
    tbd = TAU_BD[_fck_col(fck)] * 1.6
    return dia * 0.87 * fy / (4 * tbd)


def ast_min_beam(b: float, d: float, fy: int) -> float:
    """26.5.1.1."""
    return 0.85 * b * d / fy


def ast_max_beam(b: float, D: float) -> float:
    """26.5.1.2."""
    return 0.04 * b * D


def min_stirrup_sv(asv: float, b: float, fy: int) -> float:
    """26.5.1.6 — Asv/(b.sv) >= 0.4/(0.87 fy)."""
    return asv * 0.87 * fy / (0.4 * b)


def torsional_moment(tu: float, b: float, D: float) -> float:
    """41.3.2 — Mt equivalent to Tu for longitudinal steel. Same units as tu."""
    return tu * (1 + D / b) / 1.7


def equivalent_shear(vu: float, tu: float, b: float) -> float:
    """41.3.1 — Ve = Vu + 1.6 Tu/b.

    vu in kN, tu in kN.m, b in mm -> Ve in kN.
    """
    return vu + 1.6 * tu * 1e6 / b / 1000
