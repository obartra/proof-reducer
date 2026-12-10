# GRH corrected run: hint restores

All 27 live B commands remain. Four single-command trials failed after atomic hint stripping; the others were withdrawn at the independent rebuild/gate bound. A failed batch is not an individual necessity proof.

| Trial | Commands | Result |
|---|---:|---|
| 2 | 4 | trial 0002: build-modules failed, see 1796270635979393000-build-modules.log |
| 3 | 2 | trial 0003: build-modules failed, see 1796270686877198000-build-modules.log |
| 4 | 1 | trial 0004: build-modules failed, see 1796270717839833000-build-modules.log |

`New.Data.volume_targetLattice` — error: src/New/Determinant/Twist/LongForms.lean:237:4: `simp` made no progress

| 5 | 1 | trial 0005: build-modules failed, see 1796270764491310000-build-modules.log |

`New.copyEmbedding_apply` — error: src/New/Derivatives/Sharpness/BoundAttained.lean:66:58: unsolved goals
error: src/New/Derivatives/Sharpness/BoundAttained.lean:109:94: unsolved goals
PermissionError: [Errno 1] Operation not permitted

| 6 | 2 | trial 0006: build-modules failed, see 1796270794806070000-build-modules.log |
| 7 | 1 | trial 0007: build-modules failed, see 1796270824894396000-build-modules.log |

`New.Selmer.relationMatrix_apply` — error: src/New/Congruences/Selmer/OneSystem.lean:221:73: unsolved goals
PermissionError: [Errno 1] Operation not permitted

| 8 | 1 | trial 0008: build-modules failed, see 1796270855198304000-build-modules.log |

`New.Selmer.characterModule_add_apply` — error: src/New/Congruences/Selmer/Mirror.lean:486:59: unsolved goals
error: src/New/Congruences/Selmer/Mirror.lean:608:20: unsolved goals
error: src/New/Congruences/Selmer/Mirror.lean:652:24: unsolved goals
PermissionError: [Errno 1] Operation not permitted

| 9 | 5 | trial 0009: reference candidate rebuild time budget exhausted |