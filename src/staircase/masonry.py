"""IS 1905:1987 bearing on unreinforced masonry and padstone sizing.

Basic stresses are tabulated for brick units and mortar classes; Ka and Kp are
approximations of Tables 8 and 9 and must be confirmed against the code.
"""
from __future__ import annotations

import math

from .common import Check, status

# IS 1905 Table 8 — basic compressive stress, N/mm2 (approx.)
FB = {5.0: {"M1": 0.37, "M2": 0.35, "M3": 0.30},
      7.5: {"M1": 0.75, "M2": 0.70, "M3": 0.60},
      10.0: {"M1": 1.10, "M2": 1.00, "M3": 0.85},
      15.0: {"M1": 1.50, "M2": 1.40, "M3": 1.20}}
# Table 9 — stress concentration Kp, load at end of wall, a1/h
_KP_A = [0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5]
_KP_V = [0.44, 0.56, 0.67, 0.75, 0.83, 0.92, 1.00, 1.00]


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


def ka(area_mm2: float) -> float:
    """Table 9 — area factor, 1.0 at 0.2 m2 and above."""
    a = area_mm2 / 1e6
    if a >= 0.2:
        return 1.0
    if a <= 0.05:
        return 0.7
    return 0.7 + (a - 0.05) / 0.15 * 0.3


def permissible(unit: float, mortar: str, wall_t: float, bearing_len: float,
                load_at_end: bool = True) -> tuple[float, dict]:
    fb = FB[unit][mortar]
    kp = _interp(bearing_len / wall_t, _KP_A, _KP_V) if load_at_end else 1.0
    k_a = ka(bearing_len * wall_t)
    return fb * kp * k_a, {"fb": fb, "Kp": round(kp, 3), "Ka": round(k_a, 3)}


def bearing(load_kn_per_m: float, wall_t: float, unit: float, mortar: str,
            length_mm: float | None = None) -> tuple[dict, list[Check]]:
    """Distributed line load (flight) bearing along a wall."""
    length = length_mm or 1000.0
    stress = load_kn_per_m * 1000 / (length * wall_t)
    perm, factors = permissible(unit, mortar, wall_t, length)
    util = stress / perm
    checks = [
        Check("Masonry bearing <= permissible", round(stress, 3), round(perm, 3),
              status(stress <= perm, util > 0.8), "IS 1905 5.4"),
        Check("Masonry utilisation <= 100%", f"{util * 100:.0f}%", "100%",
              status(util <= 1.0, util > 0.8)),
    ]
    return {"stress": round(stress, 3), "permissible": round(perm, 3),
            "utilisation": round(util, 3), "factors": factors}, checks


def padstone(load_kn: float, beam_b: float, wall_t: float, unit: float,
             mortar: str, fck: float = 20.0) -> tuple[dict, list[Check]]:
    """Size a padstone by 45 deg dispersion until masonry bearing is satisfied."""
    perm, _ = permissible(unit, mortar, wall_t, beam_b)
    need_len = load_kn * 1000 / (perm * wall_t)
    t_pad = max(100.0, math.ceil((need_len - beam_b) / 2 / 25) * 25)
    lp = beam_b + 2 * t_pad
    stress = load_kn * 1000 / (lp * wall_t)
    pad_bearing = load_kn * 1000 / (beam_b * t_pad)
    checks = [
        Check("Padstone required" if stress > perm else "Padstone not required",
              "yes" if need_len > beam_b else "no", "no",
              "WARN" if need_len > beam_b else "PASS", "IS 1905 5.4.3"),
        Check("Masonry bearing on padstone <= permissible", round(stress, 3),
              round(perm, 3), status(stress <= perm), "IS 1905 5.4"),
        Check("Padstone bearing <= 0.45 fck", round(pad_bearing, 2),
              round(0.45 * fck, 2), status(pad_bearing <= 0.45 * fck), "34.4"),
        Check("Padstone length <= 600", round(lp, 0), "600", status(lp <= 600)),
    ]
    return {"required": need_len > beam_b, "length": round(lp, 0),
            "thickness": round(t_pad, 0), "masonry_stress": round(stress, 3),
            "permissible": round(perm, 3)}, checks
