# Worked example — RCC dog-legged stair, IS 456:2000

Source: LinkedIn post by Alin Joe — *"Design one RCC stair flight by hand:
from a 3.0 m floor height to 12 mm bars @ 200 (IS 456:2000)."*

## Benchmark (equivalent UDL)

Inputs: floor height 3000 mm, target riser 150, tread 300, landing and flight
width 1200, waist 180, M20, Fe500, LL 3.0 kN/m², finishes 1.0, cover 20,
T12 main / T8 distribution @ 200.

| Quantity | Hand calc (post) | Engine |
|---|---|---|
| Risers / treads per flight | 20 / 9 | 20 / 9 |
| Going / span | 2700 / 3900 | 2700 / 3900 |
| DL / Wu | 7.91 / 16.36 kN/m² | 7.91 / 16.36 |
| Mu | 31.1 kNm/m | 31.1 |
| Ast required | 506 mm²/m | 506 |
| Main steel | T12 @ 200 (565) | T12 @ 200 |
| τv | 0.21 N/mm² | 0.21 |
| Kt required | 1.27 | 1.27 |

Two places where the engine's own arithmetic differs from the post's headline:

- **Distribution steel.** 0.12 % of b·waist = 216 mm²/m. The largest 25 mm
  spacing step that still provides ≥ 216 is **T8 @ 225** (223 mm²/m), not
  @ 200. Both satisfy the clause; the post rounded to a preferred spacing.
- **Deflection is not actually borderline.** pt = 565/(1000·154) = 0.37 %,
  so Fig. 4 gives Kt ≈ 1.67 and allowable L/d ≈ 33.3 vs actual 25.3 — a
  comfortable pass, not the "borderline" the post claimed. The claim only
  holds if Kt is read at a much higher steel percentage. `kt_required`
  (L/d ÷ basic) is 1.27 either way.

## Segmented method (landing analysed separately)

`--method segmented` removes the slope factor from the landing and computes
the real support reaction:

- Flight Mu drops **31.1 → 24.7 kNm/m** (−21 %); Ast 506 → 394 mm²/m,
  T12 @ 275.
- Landing slab 180 thick over 1200: Mu 2.3 kNm/m, T10 @ 300, passes.
- Landing beam (300 × 550, effective span 3230 per 22.2):
  - wu ≈ 45 kN/m, Mu flex 58.8 + Mt 60.4 = **119.2 kNm**
  - Tu 37.8 kNm → **torsion governs**, Ve 274.6 kN → τve 1.78 vs τc,max 2.80
  - 3-T16 + T8 2L @ 100; anchorage needs the 90° hooks (338 ≥ 302).

## Four landing arrangements (`--compare`)

| | A — wall | B — col/col | C — col/wall | D — corner/wall |
|---|---|---|---|---|
| Verdict @ defaults | **PASS** | FAIL | FAIL | FAIL |
| Governing | — | column Mu 25.2 > 20.5, l/D 13 > 12 | same + wall padstone | + biaxial 2.46 |
| Extra material | none | 0.53 m³, ~40 kg | same + padstone | + corner steel |

At 230 × 230 columns only **A** clears: Pu 72.8 kN is fine axially, but the
unbalanced moment R1·L/4 = 25.2 kNm exceeds the interaction capacity
(~20.5 kNm) and l/D = 13 exceeds the 12 limit for the 39.3 check.
At 300 × 300 with T16/T20 the column options clear; D needs T20 for
biaxial ≤ 1.0.

## Honest limits

- Screening aid only: no crack width, vibration, fire, seismic, bar marks,
  laps or bending schedules.
- `FB`/`Kp` in `masonry.py` are approximations of IS 1905 Tables 8/9 —
  confirm against the code.
- `design_column` is cl. 39.3/39.6 for short braced columns; biaxial is
  uniaxial-per-axis (valid for square columns only) and αn sits at the 1.0
  floor for typical stair loads, so biaxial is a straight sum.
- Both column-end moments assume one flight loaded, other not
  (R1·L/4) — conservative but crude; recompute for real flight reactions.
- The workbook mirrors the engine; where they disagree the Python engine wins.
- DXF sheets are line diagrams; DWG export needs ODA File Converter.
