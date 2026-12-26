"""Step-by-step computation sheets, in the style of the hand calc.

Every line shows the formula, the substituted numbers and the result, so the
output reads like the worked example in docs/worked_example.md.
"""
from __future__ import annotations

from . import is456 as C


def _f(v, nd: int = 2) -> str:
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    return f"{v:.{nd}f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _sec(lines: list[str], title: str):
    lines += ["", "=" * 70, title, "=" * 70]


def _row(lines: list[str], label: str, working: str, result):
    lines.append(f"  {label:<38} {working:<38} = {_f(result)}")


def _flight_block(res: dict, inp: dict, lines: list[str]):
    g, ld_, fx, sh, df = (res["geometry"], res["loads"], res["flexure"],
                          res["shear"], res["deflection"])
    L = g["span"] / 1000
    _sec(lines, "1. FLIGHT — GEOMETRY")
    _row(lines, "Risers (raw)", f"H/target = {inp['floor_height']:.0f}/"
         f"{inp['target_riser']:.0f}", round(inp["floor_height"] /
         inp["target_riser"]))
    _row(lines, "Risers (even)", "rounded up to even", g["risers"])
    _row(lines, "Riser", f"{inp['floor_height']:.0f}/{g['risers']}", g["riser"])
    _row(lines, "Treads / flight", f"{g['risers']}/2 - 1", g["treads_per_flight"])
    _row(lines, "Going", f"{g['treads_per_flight']} x {inp['tread']:.0f}",
         g["going"])
    _row(lines, "Span on plan", f"going + landing = {g['going']:.0f} + "
         f"{inp['landing_width']:.0f}", g["span"])
    _row(lines, "2R + T", f"2x{g['riser']:.0f} + {inp['tread']:.0f}",
         f"{2 * g['riser'] + inp['tread']:.0f}  (550-700)")
    _row(lines, "Slope factor", "sqrt(1 + (R/T)^2)", g["slope_factor"])

    _sec(lines, "2. WAIST SLAB")
    _row(lines, "Waist max = L/20", f"{g['span']:.0f}/20", g["span"] / 20)
    _row(lines, "Waist min = L/25", f"{g['span']:.0f}/25", g["span"] / 25)
    _row(lines, "Waist adopted", "input or span/22", g["waist"])

    _sec(lines, "3. LOADS (kN/m2 of plan)")
    w_waist = g["waist"] / 1000 * C.GAMMA_CONCRETE * g["slope_factor"]
    w_step = (g["riser"] / 2) / 1000 * C.GAMMA_CONCRETE
    _row(lines, "Waist self wt", f"{g['waist']}/1000 x 25 x "
         f"{g['slope_factor']}", w_waist)
    _row(lines, "Step self wt", f"({g['riser']:.0f}/2)/1000 x 25", w_step)
    _row(lines, "Finishes", "input", inp["finish"])
    _row(lines, "DL total", f"{w_waist:.2f} + {w_step:.2f} + "
         f"{inp['finish']}", ld_["dl"])
    _row(lines, "LL", "input", inp["ll"])
    _row(lines, "Wu = 1.5(DL+LL)", f"1.5 x ({ld_['dl']} + {inp['ll']})", ld_["wu"])

    _sec(lines, "4. BENDING MOMENT")
    if inp["method"] == "segmented":
        a, b = g["going"] / 1000, inp["landing_width"] / 1000
        w1 = 1.5 * (w_waist + w_step + inp["finish"] + inp["ll"])
        w2 = 1.5 * (g["waist"] / 1000 * C.GAMMA_CONCRETE + inp["finish"]
                    + inp["ll"])
        r1 = (w1 * a * (1 - a / (2 * L)) + w2 * b * (b / 2) / L)
        mu1 = r1 * a - w1 * a ** 2 / 2
        mu2 = (r1 * L - w1 * a * (L - a / 2) - w2 * b * (L - b / 2))
        _row(lines, "w1 (flight UDL)", "1.5 x (waist+step+fin+LL)", w1)
        _row(lines, "w2 (landing UDL)", "1.5 x (waist conc+fin+LL)", w2)
        _row(lines, "R1 at landing beam", "reaction formula / L", r1)
        _row(lines, "Mu @ distance a", "R1.a - w1.a^2/2", mu1)
        _row(lines, "Mu @ midspan", "R1.L - w1.a(L-a/2) - w2.b(L-b/2)", mu2)
        _row(lines, "Mu design = max", "governing section", fx["mu"])
    else:
        _row(lines, "Mu = Wu.L^2/8", f"{ld_['wu']} x {L}^2/8", fx["mu"])
    _row(lines, "Factored load Wu", "kN/m2", ld_["wu"])

    _sec(lines, "5. FLEXURE — MAIN STEEL (Annex G)")
    d = fx["d"]
    _row(lines, "Effective depth d", f"waist - cover - dia/2 = "
         f"{g['waist']} - {inp['cover']} - {inp['main_dia']}/2", d)
    R = (fx["mu"] * 1e6) / (inp["fck"] * 1000 * d * d)
    _row(lines, "R = Mu/fck.b.d^2", f"{fx['mu']}e6 / ({inp['fck']} x 1000 x "
         f"{d}^2)", R)
    _row(lines, "Mu,lim ratio", f"fy={inp['fy']}", C.mu_lim_ratio(inp["fy"]))
    if fx["ast_required"] is None:
        _row(lines, "Ast required", "R >= Mu,lim -> DOUBLY REINFORCED", "FAIL")
    else:
        _row(lines, "Ast required", "0.5 fck/fy (1-sqrt(1-4.6R)) b d",
             fx["ast_required"])
    _row(lines, "Ast min 0.12%", f"0.0012 x 1000 x {g['waist']}", fx["ast_min"])
    _row(lines, "Ast design", "max(req, min)", max(fx["ast_required"] or 0,
         fx["ast_min"]))
    _row(lines, "Steel provided", f"T{inp['main_dia']} @ spacing", fx["main"])
    _row(lines, "Distribution", f"0.12% min, T{inp['dist_dia']}",
         fx["distribution"])

    _sec(lines, "6. SHEAR")
    _row(lines, "Vu", "factored shear", sh["vu"])
    _row(lines, "tau_v", "Vu/(b.d)", sh["tv"])
    _row(lines, "pt", "100 Ast/(b.d)", None)
    _row(lines, "k (40.2.1.1)", f"d={d:.0f}", C.k_depth(d))
    _row(lines, "tau_c design", "Table 19 x k", sh["tau_c_design"])

    _sec(lines, "7. DEFLECTION & DEVELOPMENT")
    basic = C.BASIC_LD[inp["support"]]
    kt_avail = df["allowable"] / basic
    _row(lines, "L/d actual", f"span/d = {g['span']}/{d:.0f}", df["ld"])
    _row(lines, "Basic L/d", f"{inp['support']}", basic)
    _row(lines, "Kt available", "Fig.4 at pt", kt_avail)
    _row(lines, "L/d allowable", "basic x Kt", df["allowable"])
    _row(lines, "Kt required", "L/d / basic", df["kt_required"])
    _row(lines, "Development length Ld", "26.2.1", res["development_length"])


def _landing_block(res: dict, lines: list[str]):
    l = res.get("landing")
    if not l:
        return
    inp = res["input"]
    _sec(lines, "8. LANDING SLAB")
    _row(lines, "Span between beams", "flight width", l["span"])
    _row(lines, "Thickness", "input/default waist", l["thickness"])
    dl = l["thickness"] / 1000 * C.GAMMA_CONCRETE + inp["finish"]
    _row(lines, "DL", "thk/1000 x 25 + finishes", dl)
    _row(lines, "wu", "1.5(DL+LL)", l["wu"])
    L = l["span"] / 1000
    _row(lines, "Mu = wu.L^2/8", f"{l['wu']} x {L}^2/8", l["mu"])
    _row(lines, "d", "thk - cover - dia/2", l["d"])
    _row(lines, "Ast required", "Annex G", l["ast_required"])
    _row(lines, "Main steel", "spacing pick", l["main"])
    _row(lines, "Distribution", "0.12% min", l["distribution"])
    _row(lines, "tau_v vs k.tau_c", "40.2", f"{l['tv']} / {l['tau_c_design']}")


def _beam_block(res: dict, lines: list[str]):
    bm = res.get("beam")
    if not bm:
        return
    inp = res["input"]
    _sec(lines, "9. LANDING BEAM (segmented, incl. torsion 41.3)")
    _row(lines, "Clear/effective span", "22.2 input", bm["span"])
    _row(lines, "Section", "b x D", f"{bm['width']:.0f} x {bm['depth']:.0f}")
    _row(lines, "Self weight", "1.5 x b x D x 25", None)
    _row(lines, "wu", "R1 + w2.trib + sw + wall", bm["wu"])
    L = bm["span"] / 1000
    _row(lines, "Mu flex = wu.L^2/8", f"{bm['wu']} x {L}^2/8", bm["mu_flex"])
    _row(lines, "Vu", "wu.L/2", bm["vu"])
    _row(lines, "Eccentricity e", "(flight_w + b)/2000 if monolithic",
         bm["tu"] and round(bm["tu"] / (bm["vu"] * L / 2) * L / 2, 3) or 0)
    _row(lines, "Tu = R1.e.L/2", "41.3 torsion", bm["tu"])
    _row(lines, "Mt = Tu(1+D/b)/1.7", "41.3.2", bm["mt"])
    _row(lines, "Mu total", "flex + Mt", bm["mu_total"])
    _row(lines, "Ast required/provided", "Annex G / bar count",
         f"{bm['ast_required']} -> {bm['main']}")
    _row(lines, "Ve = Vu + 1.6Tu/b", "41.3.1", bm["ve"])
    _row(lines, "tau_ve vs tau_c,max", "N/mm2", f"{bm['tv']} / {bm['tau_c_max']}")
    _row(lines, "Stirrups", "sv by shear/min steel", bm["stirrups"])
    _row(lines, "Ld", "26.2.1", bm["ld"])
    _row(lines, "Anchorage provided", "bearing - cover + 8dia hook",
         bm["anchorage"])
    _row(lines, "Ld/3 required", "26.2.3.3", round(bm["ld"] / 3))
    _row(lines, "Bearing stress", "Vu/(b.wall_t) vs 0.45fck",
         f"{bm['bearing']} / {round(0.45 * inp['fck'], 2)}")


def _wall_block(res: dict, lines: list[str]):
    wb = res.get("wall_bearing")
    if not wb:
        return
    _sec(lines, "10. WALL BEARING (landing on wall)")
    _row(lines, "Bearing stress", "R1/(wall thickness)", wb["stress"])
    _row(lines, "Limit 0.45 fck", "34.4", wb["limit"])


def render_design(res: dict) -> str:
    inp = res["input"]
    lines = ["=" * 70,
             "RCC DOG-LEGGED STAIR — COMPUTATION SHEET",
             "IS 456:2000 (screening aid — verify against the code)",
             "=" * 70]
    _row(lines, "Method", "", inp["method"])
    _flight_block(res, inp, lines)
    _landing_block(res, lines)
    _beam_block(res, lines)
    _wall_block(res, lines)
    _sec(lines, "CHECKS SUMMARY")
    for c in res["checks"]:
        lines.append(f"  [{c['status']:<4}] {c['name']:<44} "
                     f"{_f(c['actual'])} / {_f(c['limit'])}  {c['clause']}")
    lines += ["", "END OF SHEET"]
    return "\n".join(lines)


def _compare_option(lines: list[str], key: str, label: str, o: dict):
    _sec(lines, f"OPTION {key} — {label}  [{o['verdict']}]")
    if o.get("landing"):
        l = o["landing"]
        _row(lines, "Landing slab", f"{l['thickness']:.0f} thk, Mu {l['mu']}",
             l["main"])
        _row(lines, "Landing tau_v / k.tau_c", "", f"{l['tv']} / "
             f"{l['tau_c_design']}")
    if o.get("wall_bearing"):
        wb = o["wall_bearing"]
        _row(lines, "Wall bearing / limit", "0.45 fck",
             f"{wb['stress']} / {wb['limit']}")
    if o.get("masonry"):
        m = o["masonry"]
        _row(lines, "Masonry stress / permissible", "IS 1905",
             f"{m['stress']} / {m['permissible']} ({m['utilisation'] * 100:.0f}%)")
    if o.get("beam"):
        bm = o["beam"]
        _row(lines, "Beam section", "b x D", f"{bm['width']:.0f}x{bm['depth']:.0f}")
        _row(lines, "Mu flex + Mt = total", "41.3", f"{bm['mu_flex']} + "
             f"{bm['mt']} = {bm['mu_total']}")
        _row(lines, "Tu / Ve / tau_ve", "41.3", f"{bm['tu']} / {bm['ve']} / "
             f"{bm['tv']} vs {bm['tau_c_max']}")
        _row(lines, "Reinforcement", "", f"{bm['main']} + {bm['stirrups']}")
        _row(lines, "Anchorage / Ld/3", "26.2.3.3", f"{bm['anchorage']} / "
             f"{round(bm['ld'] / 3)}")
        _row(lines, "Materials", "",
             f"{o['materials']['concrete_m3']} m3, "
             f"~{o['materials']['steel_kg']} kg")
    for e in o.get("ends", []):
        d = e["data"]
        if e["kind"] in ("column", "corner"):
            _row(lines, f"{e['kind'].upper()} {d['size']}",
                 f"Pu {d['pu']} kN, Mu {d['mu_design']} vs cap "
                 f"{d['mu_capacity']} kNm", d["bars"])
            if d.get("biaxial") is not None:
                _row(lines, "  biaxial ratio", "39.6", d["biaxial"])
        else:
            ps = d.get("padstone", {})
            _row(lines, "WALL END masonry", "IS 1905",
                 f"{d['masonry']['stress']} / {d['masonry']['permissible']}")
            if ps.get("required"):
                _row(lines, "  padstone", "45 deg dispersion",
                     f"{ps['length']:.0f} x {ps['thickness']:.0f} M20")


def render_compare(res: dict) -> str:
    lines = ["=" * 70,
             "RCC DOG-LEGGED STAIR — COMPUTATION SHEET (ALL OPTIONS)",
             "IS 456:2000 (screening aid — verify against the code)",
             "=" * 70]
    fl = res["flight"]
    _sec(lines, "SHARED FLIGHT (segmented)")
    _row(lines, "Mu", "kNm/m", fl["mu"])
    _row(lines, "Main / distribution", "", f"{fl['main']} / "
         f"{fl['distribution']}")
    _row(lines, "L/d vs allowable", "", f"{fl['ld']} / {fl['ld_allowable']}")
    _compare_option(lines, "A", "landing on wall", res["option_a"])
    _compare_option(lines, "B", "beam, column/column", res["option_b"])
    _compare_option(lines, "C", "beam, column/wall", res["option_c"])
    _compare_option(lines, "D", "beam, corner column/wall", res["option_d"])
    rec = res["recommendation"]
    _sec(lines, "RECOMMENDATION")
    lines.append(f"  Option {rec['option']} — {rec['reason']}")
    lines += ["", "END OF SHEET"]
    return "\n".join(lines)


def render(res: dict) -> str:
    return render_compare(res) if "option_a" in res else render_design(res)
