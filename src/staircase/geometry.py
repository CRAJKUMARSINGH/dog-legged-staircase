"""Riser/tread/going/waist geometry for a dog-legged flight."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Geometry:
    risers_total: int
    riser: float
    tread: float
    risers_per_flight: int
    treads_per_flight: int
    going: float
    landing: float
    span: float
    waist: float
    slope_factor: float
    two_r_plus_t: float
    waist_min: float
    waist_max: float


def build(height: float, target_riser: float, tread: float, landing: float,
          waist: float | None) -> Geometry:
    risers = max(2, round(height / target_riser))
    if risers % 2:                       # dog-legged flights must match
        risers += 1
    riser = height / risers
    per_flight = risers // 2
    treads = per_flight - 1              # last riser lands on the landing
    going = treads * tread
    span = going + landing
    waist_min, waist_max = span / 25, span / 20
    if waist is None:                    # span/22, rounded up to 5 mm
        waist = math.ceil(span / 22 / 5) * 5
    return Geometry(risers, riser, tread, per_flight, treads, going, landing,
                    span,
                    waist, math.sqrt(1 + (riser / tread) ** 2),
                    2 * riser + tread, waist_min, waist_max)
