======================================================================
RCC DOG-LEGGED STAIR — COMPUTATION SHEET
IS 456:2000 (screening aid — verify against the code)
======================================================================
  Method                                                                        = segmented

======================================================================
1. FLIGHT — GEOMETRY
======================================================================
  Risers (raw)                           H/target = 3000/150                    = 20
  Risers (even)                          rounded up to even                     = 20
  Riser                                  3000/20                                = 150
  Treads / flight                        20/2 - 1                               = 9
  Going                                  9 x 300                                = 2700
  Span on plan                           going + landing = 2700 + 1200          = 3900
  2R + T                                 2x150 + 300                            = 600  (550-700)
  Slope factor                           sqrt(1 + (R/T)^2)                      = 1.12

======================================================================
2. WAIST SLAB
======================================================================
  Waist max = L/20                       3900/20                                = 195
  Waist min = L/25                       3900/25                                = 156
  Waist adopted                          input or span/22                       = 180

======================================================================
3. LOADS (kN/m2 of plan)
======================================================================
  Waist self wt                          180/1000 x 25 x 1.118                  = 5.03
  Step self wt                           (150/2)/1000 x 25                      = 1.88
  Finishes                               input                                  = 1
  DL total                               5.03 + 1.88 + 1.0                      = 7.91
  LL                                     input                                  = 5
  Wu = 1.5(DL+LL)                        1.5 x (7.91 + 5.0)                     = 19.36

======================================================================
4. BENDING MOMENT
======================================================================
  w1 (flight UDL)                        1.5 x (waist+step+fin+LL)              = 19.36
  w2 (landing UDL)                       1.5 x (waist conc+fin+LL)              = 15.75
  R1 at landing beam                     reaction formula / L                   = 37.08
  Mu @ distance a                        R1.a - w1.a^2/2                        = 29.56
  Mu @ midspan                           R1.L - w1.a(L-a/2) - w2.b(L-b/2)       = -51.03
  Mu design = max                        governing section                      = 29.56
  Factored load Wu                       kN/m2                                  = 19.36

======================================================================
5. FLEXURE — MAIN STEEL (Annex G)
======================================================================
  Effective depth d                      waist - cover - dia/2 = 180 - 20.0 - 12/2 = 154
  R = Mu/fck.b.d^2                       29.56e6 / (20.0 x 1000 x 154.0^2)      = 0.06
  Mu,lim ratio                           fy=500                                 = 0.13
  Ast required                           0.5 fck/fy (1-sqrt(1-4.6R)) b d        = 479
  Ast min 0.12%                          0.0012 x 1000 x 180                    = 216
  Ast design                             max(req, min)                          = 479
  Steel provided                         T12 @ spacing                          = T12 @ 225 c/c
  Distribution                           0.12% min, T8                          = T8 @ 225 c/c

======================================================================
6. SHEAR
======================================================================
  Vu                                     factored shear                         = 37.08
  tau_v                                  Vu/(b.d)                               = 0.24
  pt                                     100 Ast/(b.d)                          = -
  k (40.2.1.1)                           d=154                                  = 1.29
  tau_c design                           Table 19 x k                           = 0.49

======================================================================
7. DEFLECTION & DEVELOPMENT
======================================================================
  L/d actual                             span/d = 3900.0/154                    = 25.3
  Basic L/d                              simply_supported                       = 20
  Kt available                           Fig.4 at pt                            = 1.74
  L/d allowable                          basic x Kt                             = 34.9
  Kt required                            L/d / basic                            = 1.27
  Development length Ld                  26.2.1                                 = 680

======================================================================
8. LANDING SLAB
======================================================================
  Span between beams                     flight width                           = 1200
  Thickness                              input/default waist                    = 180
  DL                                     thk/1000 x 25 + finishes               = 5.5
  wu                                     1.5(DL+LL)                             = 15.75
  Mu = wu.L^2/8                          15.75 x 1.2^2/8                        = 2.83
  d                                      thk - cover - dia/2                    = 155
  Ast required                           Annex G                                = 42
  Main steel                             spacing pick                           = T10 @ 300 c/c
  Distribution                           0.12% min                              = T8 @ 225 c/c
  tau_v vs k.tau_c                       40.2                                   = 0.061 / 0.366

======================================================================
10. WALL BEARING (landing on wall)
======================================================================
  Bearing stress                         R1/(wall thickness)                    = 0.37
  Limit 0.45 fck                         34.4                                   = 9

======================================================================
CHECKS SUMMARY
======================================================================
  [PASS] 2R+T within 550-700 mm                       600 / 550-700  
  [PASS] Riser within 150-190 mm                      150 / 150-190  
  [PASS] Tread within 250-300 mm                      300 / 250-300  
  [WARN] Waist >= span/25                             180 / 156  
  [PASS] Flight singly reinforced                     0.06 / 0.13  
  [PASS] Flight Ast provided >= required              503 / 479  
  [PASS] Flight main spacing <= min(3d,300)           225 / 300  26.3.3
  [PASS] Flight distribution >= 0.12%                 223 / 216  26.5.2.1
  [PASS] Flight dist spacing <= min(5d,450)           225 / 450  26.3.3
  [PASS] Flight tau_v <= k.tau_c                      0.24 / 0.49  40.2
  [PASS] Flight L/d <= basic.Kt                       25.3 / 34.9  23.2.1
  [PASS] Landing thickness >= span/25                 180 / 48  
  [PASS] Landing singly reinforced                    0.01 / 0.13  
  [PASS] Landing Ast provided >= required             262 / 216  
  [PASS] Landing main spacing <= min(3d,300)          300 / 300  26.3.3
  [PASS] Landing distribution >= 0.12%                223 / 216  26.5.2.1
  [PASS] Landing tau_v <= k.tau_c                     0.06 / 0.37  40.2
  [PASS] Wall bearing stress <= 0.45 fck              0.37 / 9  34.4
  [FAIL] Wall thickness >= 200                        100 / 200  
  [WARN] Ld/3 <= wall thickness                       227 / 100  26.2.3.3

END OF SHEET