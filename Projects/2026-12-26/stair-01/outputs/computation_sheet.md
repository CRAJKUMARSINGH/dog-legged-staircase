======================================================================
RCC DOG-LEGGED STAIR — COMPUTATION SHEET (ALL OPTIONS)
IS 456:2000 (screening aid — verify against the code)
======================================================================

======================================================================
SHARED FLIGHT (segmented)
======================================================================
  Mu                                     kNm/m                                  = 33.44
  Main / distribution                                                           = T12 @ 225 c/c / T8 @ 200 c/c
  L/d vs allowable                                                              = 23.1 / 36.4

======================================================================
OPTION A — landing on wall  [PASS]
======================================================================
  Landing slab                           200 thk, Mu 4.22                       = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.064 / 0.348
  Wall bearing / limit                   0.45 fck                               = 0.163 / 11.25
  Masonry stress / permissible           IS 1905                                = 0.109 / 0.7 (16%)

======================================================================
OPTION B — beam, column/column  [PASS]
======================================================================
  Landing slab                           200 thk, Mu 4.22                       = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.064 / 0.348
  Beam section                           b x D                                  = 300x600
  Mu flex + Mt = total                   41.3                                   = 90.05 + 103.16 = 193.21
  Tu / Ve / tau_ve                       41.3                                   = 60.89 / 424.82 / 2.511 vs 3.1
  Reinforcement                                                                 = 5-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 338.0 / 259
  Materials                                                                     = 0.648 m3, ~68.0 kg
  COLUMN 300x300                         Pu 100.1 kN, Mu 33.83 vs cap 49.42 kNm = 4-T16
  COLUMN 300x300                         Pu 100.1 kN, Mu 33.83 vs cap 49.42 kNm = 4-T16

======================================================================
OPTION C — beam, column/wall  [FAIL]
======================================================================
  Landing slab                           200 thk, Mu 4.22                       = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.064 / 0.348
  Beam section                           b x D                                  = 300x600
  Mu flex + Mt = total                   41.3                                   = 90.05 + 103.16 = 193.21
  Tu / Ve / tau_ve                       41.3                                   = 60.89 / 424.82 / 2.511 vs 3.1
  Reinforcement                                                                 = 5-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 338.0 / 259
  Materials                                                                     = 0.648 m3, ~68.0 kg
  COLUMN 300x300                         Pu 100.1 kN, Mu 33.83 vs cap 49.42 kNm = 4-T16
  WALL END masonry                       IS 1905                                = 1.45 / 0.517
    padstone                             45 deg dispersion                      = 850 x 275 M20

======================================================================
OPTION D — beam, corner column/wall  [FAIL]
======================================================================
  Landing slab                           200 thk, Mu 4.22                       = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.064 / 0.348
  Beam section                           b x D                                  = 300x600
  Mu flex + Mt = total                   41.3                                   = 90.05 + 103.16 = 193.21
  Tu / Ve / tau_ve                       41.3                                   = 60.89 / 424.82 / 2.511 vs 3.1
  Reinforcement                                                                 = 5-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 338.0 / 259
  Materials                                                                     = 0.648 m3, ~68.0 kg
  CORNER 300x300                         Pu 100.1 kN, Mu 33.83 vs cap 49.42 kNm = 4-T16
    biaxial ratio                        39.6                                   = 1.37
  WALL END masonry                       IS 1905                                = 1.45 / 0.517
    padstone                             45 deg dispersion                      = 850 x 275 M20

======================================================================
RECOMMENDATION
======================================================================
  Option A — no beam, no torsion detail, least material

END OF SHEET