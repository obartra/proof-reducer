# Readable GRH: accepted kernel-tier result

Revision `72fead102f663d5c7a407964a13dc0cf9d977207`, Lean 4.35.0, five protected targets. Root-package source metrics only. Lines are nonblank after Lean comment removal; tokens use the unchanged pinned LeanLean counter.

| Scope | Stage | Files | Lines | Compiled declarations | LeanLean tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| Closure | Before | 803 | 299,902 | 64,741 | 4,512,645 |
| Closure | After module pass | 803 | 299,902 | 64,741 | 4,512,645 |
| Closure | After declaration pass | 803 | 299,902 | 64,741 | 4,512,645 |
| Whole package | Before | 804 | 299,913 | 64,746 | 4,512,680 |
| Whole package | After module pass | 803 | 299,902 | 64,741 | 4,512,645 |
| Whole package | After declaration pass | 803 | 299,902 | 64,741 | 4,512,645 |

Module pass: **803 modules kept / 1 outside-closure module removed / 0 restored**. The standalone Challenge accounts for five declarations, eleven lines and 35 tokens. Five target statements and their proof check remain unchanged.

Declaration pass: **64,741 declarations kept / 0 removed / 0 restored**. Ten source inventories completed; the eleventh setup was stopped conservatively by the ten-minute planning cap. Other potentially editable modules were retained (749 potential modules in total); this was a bounded real attempt, not an exhaustive declaration sweep. No safe deletion was proposed, so the accepted module gate was reused without repeating it on unchanged source.

| Check or measurement | Result |
| --- | --- |
| Exact five protected statements | PASS |
| Axiom audit | PASS |
| Independent stock kernel replay | PASS; 1,618.305 s |
| Fresh proof export | PASS; 301.047 s; 4,486,866,616 bytes |
| Post-build declaration inventory | PASS |
| Accepted module phase wall | 2178.773 s |
| Module peak RSS | 11,381,473,280 bytes (10.60 GiB) |
| Module workspace allocated after gate | 17,307,361,280 bytes |
| Module peak observed volume decrease | 7,866,818,560 bytes |
| Module minimum free | 54,098,534,400 bytes |
| Declaration receipt / actual queue wall | 1029.663 s / 1043.033 s |
| Declaration peak RSS | 8,396,619,776 bytes (7.82 GiB) |
| Declaration peak observed volume decrease | 584,085,504 bytes |
| Declaration minimum free | 54,161,199,104 bytes |
| Stream index | 11,779 modules; 219,982 keys/owners |
| Reader / SQLite / frontier / serialization | 337.360 s / 46.037 s / 34.772 s / 1.260 s |
| Stream peak subprocess RSS | 1,245,675,520 bytes |

The first job stopped only after its accepted module checkpoint to increase later candidate gates from 30 to 40 minutes, based on the measured proof-check time. The closed workspace was independently cloned and source/inventory validated; no gate predicate changed. The protected original retained GRH remained unchanged. `${HOME}/stage1-runs/grh-current` identifies the accepted result.

Allocated sizes count shared APFS blocks repeatedly. Observed volume decreases include concurrent host activity. Full command receipts, the intentionally incomplete last setup output, and all provenance remain in the run tree. The full Comparator CI fixtures are separate from these explicitly selected large-project kernel gates.
