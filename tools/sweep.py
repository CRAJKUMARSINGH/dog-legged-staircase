"""Smallest landing beam that clears torsion at the given clear span.

    python tools/sweep.py --clear 3000
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from staircase import is456 as C
from staircase.design import Input, design

SECTIONS = [(230, 450), (250, 500), (300, 550), (300, 650), (350, 600), (400, 750)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clear", type=float, default=3000,
                    help="beam clear span, mm")
    ap.add_argument("--waist", type=float, default=180)
    a = ap.parse_args()
    print(f"{'b x D':>10} {'Mu':>7} {'Mu,lim':>7} {'tau_ve':>7} {'anch':>6}  verdict")
    for b, D in SECTIONS:
        r = design(Input(waist=a.waist, method="segmented",
                         landing_support="beam", end_hook=True,
                         beam_span=a.clear + 230, beam_width=b, beam_depth=D))
        bm = r["beam"]
        fails = [c["name"] for c in r["checks"]
                 if c["status"] == "FAIL" and "Beam" in c["name"]]
        print(f"{b:>4} x {D:<4} {bm['mu_total']:>7.1f} "
              f"{C.mu_lim_ratio(500) * 20 * b * bm['d'] ** 2 / 1e6:>7.1f} "
              f"{bm['tv']:>7.2f} {bm['anchorage']:>6.0f}  "
              f"{'OK' if not fails else ', '.join(fails)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
