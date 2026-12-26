"""Per-end beam support. Wall ends get masonry + padstone, column ends get a
column under axial plus the unbalanced moment from single-flight loading."""
from __future__ import annotations

from dataclasses import dataclass

from .columns import ColumnInput, design_column
from .masonry import bearing, padstone
from .common import Check, status


@dataclass
class EndResult:
    kind: str
    data: dict
    checks: list[Check]


def check_end(kind: str, load_kn: float, mu_knm: float, inp,
              corner: bool = False, mu_y_knm: float = 0.0) -> EndResult:
    """kind: 'column' or 'wall'. load_kn is the beam end reaction (kN);
    mu_knm the unbalanced moment from one flight loaded (kN.m)."""
    if kind == "column":
        data, checks = design_column(ColumnInput(
            width=inp.column_width, depth=inp.column_depth,
            height=inp.column_height, fck=inp.fck, fy=inp.fy,
            pu=load_kn, mu=mu_knm, mu_y=mu_y_knm, corner=corner,
            bar_dia=inp.column_bar))
        return EndResult("corner" if corner else "column", data, checks)

    mas, checks = bearing(load_kn, inp.wall_thickness, inp.masonry_unit,
                          inp.mortar, length_mm=inp.beam_width)
    pad, p_checks = padstone(load_kn, inp.beam_width, inp.wall_thickness,
                             inp.masonry_unit, inp.mortar, inp.fck)
    return EndResult("wall", {"masonry": mas, "padstone": pad},
                     checks + p_checks)
