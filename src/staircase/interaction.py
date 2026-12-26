"""P-M interaction capacity for a rectangular section, symmetric steel."""
from __future__ import annotations


def _forces(xu: float, b: float, D: float, as_total: float, d_prime: float,
            fck: float, fy: int) -> tuple[float, float]:
    cc = 0.36 * fck * b * xu
    half = as_total / 2
    es = 0.0035 * (1 - d_prime / xu)
    et = 0.0035 * (1 - (D - d_prime) / xu)
    fs = min(0.87 * fy, 200000 * max(es, 0.0))
    ft = min(0.87 * fy, 200000 * max(-et, 0.0))
    p = cc + fs * half - ft * half
    arm_c = D / 2 - 0.42 * xu
    arm_s = D / 2 - d_prime
    return p, cc * arm_c + fs * half * arm_s + ft * half * arm_s


def capacity(b: float, D: float, as_total: float, d_prime: float, fck: float,
             fy: int, pu: float, iters: int = 50) -> tuple[float, bool]:
    """Max Mu (N.mm) at the given Pu (N). Second value True if Pu exceeds
    the pure axial capacity."""
    p_hi, _ = _forces(D, b, D, as_total, d_prime, fck, fy)
    if pu >= p_hi:
        return 0.0, True
    lo, hi = 1.0, D
    for _ in range(iters):
        mid = (lo + hi) / 2
        p, _ = _forces(mid, b, D, as_total, d_prime, fck, fy)
        if p < pu:
            lo = mid
        else:
            hi = mid
    _, m = _forces((lo + hi) / 2, b, D, as_total, d_prime, fck, fy)
    return m, False


def biaxial(b: float, D: float, as_total: float, d_prime: float, fck: float,
            fy: int, pu: float, mux: float, muy: float) -> dict:
    """39.6 interaction. Mux bends about x (depth D), Muy about y (depth b).
    pu/mux/muy in N / N.mm."""
    puz = 0.45 * fck * b * D + 0.75 * fy * as_total
    r = pu / puz if puz else 9.9
    an = 1.0 if r <= 0.2 else 2.0 if r >= 0.8 else 1.0 + (r - 0.2) / 0.6
    mux1, _ = capacity(b, D, as_total, d_prime, fck, fy, pu)
    muy1, _ = capacity(D, b, as_total, d_prime, fck, fy, pu)
    if mux1 <= 0 or muy1 <= 0:
        return {"ratio": 9e9, "puz": puz, "an": an, "mux1": mux1, "muy1": muy1}
    return {"ratio": (mux / mux1) ** an + (muy / muy1) ** an,
            "puz": puz, "an": round(an, 2), "mux1": mux1, "muy1": muy1}
