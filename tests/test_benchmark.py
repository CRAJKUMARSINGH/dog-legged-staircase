import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from staircase.compare import compare
from staircase.design import Input, design


def test_reproduces_posted_hand_calc():
    r = design(Input(waist=180.0))
    assert r["geometry"]["risers"] == 20
    assert r["geometry"]["treads_per_flight"] == 9
    assert r["geometry"]["going"] == 2700
    assert r["geometry"]["span"] == 3900
    assert round(r["loads"]["dl"], 2) == 7.91
    assert round(r["loads"]["wu"], 2) == 16.36
    assert round(r["flexure"]["mu"], 1) == 31.1
    assert r["flexure"]["d"] == 154
    assert round(r["flexure"]["ast_required"]) == 506
    assert r["flexure"]["main"] == "T12 @ 200 c/c"
    # 0.12% of b.waist = 216 mm2/m; T8@225 provides 223 (largest 25mm step)
    assert r["flexure"]["distribution"] == "T8 @ 225 c/c"
    assert round(r["shear"]["tv"], 2) == 0.21
    assert r["deflection"]["kt_required"] == 1.27
    # pt = 0.37% -> Kt ~1.67 (Fig.4) -> allowable L/d ~33, not borderline.
    # The source post's "borderline" claim does not survive the code's own
    # interpolation; see docs/worked_example.md.
    assert r["deflection"]["allowable"] == 33.3


def test_segmented_moment_is_lower_than_equivalent_udl():
    eq = design(Input(waist=180.0))
    seg = design(Input(waist=180.0, method="segmented"))
    assert seg["flexure"]["mu"] < 0.85 * eq["flexure"]["mu"]


def test_monolithic_beam_torsion_governs():
    r = design(Input(waist=180.0, method="segmented", landing_support="beam",
                     beam_width=230, beam_depth=450, beam_span=4000))
    assert r["beam"]["tu"] > 0
    assert any(c["clause"] == "41.3.1" and c["status"] == "FAIL"
               for c in r["checks"])


def test_end_hook_anchorage_passes_at_230_bearing():
    r = design(Input(waist=180.0, method="segmented", landing_support="beam",
                     beam_width=300, beam_depth=550, end_hook=True))
    anch = [c for c in r["checks"] if c["name"].startswith("Anchorage")]
    # 338 >= 302 clears; WARN flag means marginal (< 25% over Ld/3)
    assert anch and anch[0]["status"] in {"PASS", "WARN"}


def test_compare_returns_all_options():
    r = compare(Input(waist=180.0))
    for k in ("option_a", "option_b", "option_c", "option_d"):
        assert r[k]["verdict"] in {"PASS", "FAIL"}
    assert r["option_a"]["beam"] is None
    assert r["option_b"]["beam"]["tu"] > 0
    assert r["recommendation"]["option"] in {"A", "B", "C", "D", "none"}


def test_thin_wall_removes_option_a():
    r = compare(Input(waist=180.0, wall_thickness=115.0))
    assert r["option_a"]["verdict"] == "FAIL"
    assert any("Wall thickness" in f for f in r["option_a"]["fails"])


def test_weak_masonry_warns_on_option_a():
    # 5 N/mm2 brick + M3 mortar at 115 mm wall: utilisation ~86% -> WARN
    r = compare(Input(waist=180.0, masonry_unit=5.0, mortar="M3",
                      wall_thickness=115.0))
    assert r["option_a"]["masonry"]["utilisation"] > 0.8


def test_beam_end_needs_padstone():
    r = compare(Input(waist=180.0))
    pads = [e["data"].get("padstone") for e in r["option_b"]["ends"]
            if e["kind"] == "wall"]
    col_ends = [e for e in r["option_b"]["ends"] if e["kind"] == "column"]
    # option B is column/column; check option C's wall end instead
    wall_ends = [e for e in r["option_c"]["ends"] if e["kind"] == "wall"]
    assert wall_ends and wall_ends[0]["data"]["padstone"]["required"] is True


def test_column_min_steel_at_low_axial():
    r = compare(Input(waist=180.0))
    cols = [e["data"] for e in r["option_b"]["ends"] if e["kind"] == "column"]
    assert cols and cols[0]["bars"].startswith("4-")


def test_column_governs_by_interaction_not_axial():
    r = compare(Input(waist=180.0))
    names = [c["name"] for c in r["checks"]]
    assert any(n.startswith("B/") and "interaction capacity" in n
               for n in names)


def test_corner_column_fails_biaxial_at_300_16():
    r = compare(Input(waist=180.0, column_width=300, column_depth=300,
                      column_bar=16))
    row = [c for c in r["checks"]
           if c["name"].startswith("D/corner") and "Biaxial" in c["name"]]
    assert row and row[0]["status"] == "FAIL"


def test_corner_column_passes_biaxial_at_300_20():
    r = compare(Input(waist=180.0, column_width=300, column_depth=300,
                      column_bar=20))
    row = [c for c in r["checks"]
           if c["name"].startswith("D/corner") and "Biaxial" in c["name"]]
    assert row and row[0]["status"] == "PASS"
