======================================================================
RCC DOG-LEGGED STAIR — COMPUTATION SHEET
IS 456:2000 (screening aid — verify against the code)
======================================================================
  Method                                                                        = segmented

======================================================================
1. FLIGHT — GEOMETRY
======================================================================
  Risers (raw)                           H/target = 3300/165                    = 20
  Risers (even)                          rounded up to even                     = 20
  Riser                                  3300/20                                = 165
  Treads / flight                        20/2 - 1                               = 9
  Going                                  9 x 280                                = 2520
  Span on plan                           going + landing = 2520 + 1500          = 4020
  2R + T                                 2x165 + 280                            = 610  (550-700)
  Slope factor                           sqrt(1 + (R/T)^2)                      = 1.16

======================================================================
2. WAIST SLAB
======================================================================
  Waist max = L/20                       4020/20                                = 201
  Waist min = L/25                       4020/25                                = 160.8
  Waist adopted                          input or span/22                       = 200

======================================================================
3. LOADS (kN/m2 of plan)
======================================================================
  Waist self wt                          200/1000 x 25 x 1.1607                 = 5.8
  Step self wt                           (165/2)/1000 x 25                      = 2.06
  Finishes                               input                                  = 1
  DL total                               5.80 + 2.06 + 1.0                      = 8.87
  LL                                     input                                  = 4
  Wu = 1.5(DL+LL)                        1.5 x (8.87 + 4.0)                     = 19.3

======================================================================
4. BENDING MOMENT
======================================================================
  w1 (flight UDL)                        1.5 x (waist+step+fin+LL)              = 19.3
  w2 (landing UDL)                       1.5 x (waist conc+fin+LL)              = 15
  R1 at landing beam                     reaction formula / L                   = 37.59
  Mu @ distance a                        R1.a - w1.a^2/2                        = 33.44
  Mu @ midspan                           R1.L - w1.a(L-a/2) - w2.b(L-b/2)       = -56.7
  Mu design = max                        governing section                      = 33.44
  Factored load Wu                       kN/m2                                  = 19.3

======================================================================
5. FLEXURE — MAIN STEEL (Annex G)
======================================================================
  Effective depth d                      waist - cover - dia/2 = 200 - 20 - 12/2 = 174
  R = Mu/fck.b.d^2                       33.44e6 / (25 x 1000 x 174.0^2)        = 0.04
  Mu,lim ratio                           fy=500                                 = 0.13
  Ast required                           0.5 fck/fy (1-sqrt(1-4.6R)) b d        = 467
  Ast min 0.12%                          0.0012 x 1000 x 200                    = 240
  Ast design                             max(req, min)                          = 467
  Steel provided                         T12 @ spacing                          = T12 @ 225 c/c
  Distribution                           0.12% min, T8                          = T8 @ 200 c/c

======================================================================
6. SHEAR
======================================================================
  Vu                                     factored shear                         = 37.59
  tau_v                                  Vu/(b.d)                               = 0.22
  pt                                     100 Ast/(b.d)                          = -
  k (40.2.1.1)                           d=174                                  = 1.25
  tau_c design                           Table 19 x k                           = 0.46

======================================================================
7. DEFLECTION & DEVELOPMENT
======================================================================
  L/d actual                             span/d = 4020/174                      = 23.1
  Basic L/d                              simply_supported                       = 20
  Kt available                           Fig.4 at pt                            = 1.82
  L/d allowable                          basic x Kt                             = 36.4
  Kt required                            L/d / basic                            = 1.16
  Development length Ld                  26.2.1                                 = 583

======================================================================
8. LANDING SLAB
======================================================================
  Span between beams                     flight width                           = 1500
  Thickness                              input/default waist                    = 200
  DL                                     thk/1000 x 25 + finishes               = 6
  wu                                     1.5(DL+LL)                             = 15
  Mu = wu.L^2/8                          15.0 x 1.5^2/8                         = 4.22
  d                                      thk - cover - dia/2                    = 175
  Ast required                           Annex G                                = 56
  Main steel                             spacing pick                           = T10 @ 300 c/c
  Distribution                           0.12% min                              = T8 @ 200 c/c
  tau_v vs k.tau_c                       40.2                                   = 0.064 / 0.348

======================================================================
9. LANDING BEAM (segmented, incl. torsion 41.3)
======================================================================
  Clear/effective span                   22.2 input                             = 3600
  Section                                b x D                                  = 300 x 600
  Self weight                            1.5 x b x D x 25                       = -
  wu                                     R1 + w2.trib + sw + wall               = 55.59
  Mu flex = wu.L^2/8                     55.59 x 3.6^2/8                        = 90.05
  Vu                                     wu.L/2                                 = 100.06
  Eccentricity e                         (flight_w + b)/2000 if monolithic      = 0.61
  Tu = R1.e.L/2                          41.3 torsion                           = 60.89
  Mt = Tu(1+D/b)/1.7                     41.3.2                                 = 103.16
  Mu total                               flex + Mt                              = 193.21
  Ast required/provided                  Annex G / bar count                    = 879.0 -> 5-T16
  Ve = Vu + 1.6Tu/b                      41.3.1                                 = 424.82
  tau_ve vs tau_c,max                    N/mm2                                  = 2.511 / 3.1
  Stirrups                               sv by shear/min steel                  = T8 2L @ 75 c/c
  Ld                                     26.2.1                                 = 777
  Anchorage provided                     bearing - cover + 8dia hook            = 338
  Ld/3 required                          26.2.3.3                               = 259
  Bearing stress                         Vu/(b.wall_t) vs 0.45fck               = 1.45 / 11.25

======================================================================
CHECKS SUMMARY
======================================================================
  [PASS] 2R+T within 550-700 mm                       610 / 550-700  
  [PASS] Riser within 150-190 mm                      165 / 150-190  
  [PASS] Tread within 250-300 mm                      280 / 250-300  
  [WARN] Waist >= span/25                             200 / 160.8  
  [PASS] Flight singly reinforced                     0.04 / 0.13  
  [PASS] Flight Ast provided >= required              503 / 467  
  [PASS] Flight main spacing <= min(3d,300)           225 / 300  26.3.3
  [PASS] Flight distribution >= 0.12%                 251 / 240  26.5.2.1
  [PASS] Flight dist spacing <= min(5d,450)           200 / 450  26.3.3
  [PASS] Flight tau_v <= k.tau_c                      0.22 / 0.46  40.2
  [PASS] Flight L/d <= basic.Kt                       23.1 / 36.4  23.2.1
  [PASS] Landing thickness >= span/25                 200 / 60  
  [PASS] Landing singly reinforced                    0.01 / 0.13  
  [PASS] Landing Ast provided >= required             262 / 240  
  [PASS] Landing main spacing <= min(3d,300)          300 / 300  26.3.3
  [PASS] Landing distribution >= 0.12%                251 / 240  26.5.2.1
  [PASS] Landing tau_v <= k.tau_c                     0.06 / 0.35  40.2
  [PASS] Beam singly reinforced                       0.08 / 0.13  
  [PASS] Beam Ast within min/max                      1005 / 288.0-7200.0  26.5.1
  [PASS] Beam tau_ve <= tau_c,max                     2.51 / 3.1  41.3.1
  [PASS] Beam bearing stress <= 0.45 fck              1.45 / 11.25  34.4
  [PASS] Beam stirrup sv <= 0.75d / 300               75 / 300  26.5.1.5
  [WARN] Anchorage at support >= Ld/3                 338 / 259  26.2.3.3
  [PASS] Torsion reinforcement present                Mt included / n/a  41.3.2

END OF SHEET