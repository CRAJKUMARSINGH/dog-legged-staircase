======================================================================
RCC DOG-LEGGED STAIR — COMPUTATION SHEET (ALL OPTIONS)
IS 456:2000 (screening aid — verify against the code)
======================================================================

======================================================================
SHARED FLIGHT (segmented)
======================================================================
  Mu                                     kNm/m                                  = 29.05
  Main / distribution                                                           = T12 @ 250 c/c / T8 @ 200 c/c
  L/d vs allowable                                                              = 25.6 / 37.0

======================================================================
OPTION A — landing on wall  [PASS]
======================================================================
  Landing slab                           200 thk, Mu 3.8                        = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.061 / 0.356
  Wall bearing / limit                   0.45 fck                               = 0.154 / 13.5
  Masonry stress / permissible           IS 1905                                = 0.103 / 0.7 (15%)

======================================================================
OPTION B — beam, column/column  [PASS]
======================================================================
  Landing slab                           200 thk, Mu 3.8                        = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.061 / 0.356
  Beam section                           b x D                                  = 300x650
  Mu flex + Mt = total                   41.3                                   = 73.54 + 96.23 = 169.77
  Tu / Ve / tau_ve                       41.3                                   = 54.29 / 376.05 / 2.075 vs 3.5
  Reinforcement                                                                 = 4-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 328.0 / 242
  Materials                                                                     = 0.663 m3, ~58.3 kg
  COLUMN 300x450                         Pu 86.5 kN, Mu 30.16 vs cap 112.46 kNm = 6-T16
  COLUMN 300x450                         Pu 86.5 kN, Mu 30.16 vs cap 112.46 kNm = 6-T16

======================================================================
OPTION C — beam, column/wall  [FAIL]
======================================================================
  Landing slab                           200 thk, Mu 3.8                        = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.061 / 0.356
  Beam section                           b x D                                  = 300x650
  Mu flex + Mt = total                   41.3                                   = 73.54 + 96.23 = 169.77
  Tu / Ve / tau_ve                       41.3                                   = 54.29 / 376.05 / 2.075 vs 3.5
  Reinforcement                                                                 = 4-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 328.0 / 242
  Materials                                                                     = 0.663 m3, ~58.3 kg
  COLUMN 300x450                         Pu 86.5 kN, Mu 30.16 vs cap 112.46 kNm = 6-T16
  WALL END masonry                       IS 1905                                = 1.254 / 0.517
    padstone                             45 deg dispersion                      = 750 x 225 M20

======================================================================
OPTION D — beam, corner column/wall  [FAIL]
======================================================================
  Landing slab                           200 thk, Mu 3.8                        = T10 @ 300 c/c
  Landing tau_v / k.tau_c                                                       = 0.061 / 0.356
  Beam section                           b x D                                  = 300x650
  Mu flex + Mt = total                   41.3                                   = 73.54 + 96.23 = 169.77
  Tu / Ve / tau_ve                       41.3                                   = 54.29 / 376.05 / 2.075 vs 3.5
  Reinforcement                                                                 = 4-T16 + T8 2L @ 75 c/c
  Anchorage / Ld/3                       26.2.3.3                               = 328.0 / 242
  Materials                                                                     = 0.663 m3, ~58.3 kg
  CORNER 300x450                         Pu 86.5 kN, Mu 30.16 vs cap 112.46 kNm = 6-T16
    biaxial ratio                        39.6                                   = 0.7
  WALL END masonry                       IS 1905                                = 1.254 / 0.517
    padstone                             45 deg dispersion                      = 750 x 225 M20

======================================================================
RECOMMENDATION
======================================================================
  Option A — no beam, no torsion detail, least material

END OF SHEET