# Nonvanishing: accepted kernel-tier result

Revision `3344da59991ed94f9ba711217b29c1d760badfa6`, Lean 4.34.1. Root-package metrics only; dependency libraries/build state are excluded from source-size totals. Lines are nonblank after Lean comment removal. Tokens use the unchanged pinned LeanLean counter.

| Scope | Stage | Files | Lines | Compiled declarations | LeanLean tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| Closure | Before | 2,924 | 441,096 | 52,554 | 5,842,590 |
| Closure | After module pass | 2,924 | 441,096 | 52,554 | 5,842,590 |
| Closure | After declaration pass | 2,924 | 441,085 | 52,552 | 5,842,447 |
| Whole package | Before | 189,309 | 27,659,537 | Unknown (52,554 known) | 437,103,926 |
| Whole package | After module pass | 2,924 | 441,096 | 52,554 | 5,842,590 |
| Whole package | After declaration pass | 2,924 | 441,085 | 52,552 | 5,842,447 |

Module pass: removed **186,385 physical source files**, or 186,642 Lake module names;257 aliases explain the difference. All 2,924 closure modules remained. Unbuilt outside modules have no exact declaration count; their provenance is `outside-closure`.

Declaration pass: **52,552 kept / 2 removed / 0 restored**, removing11 lines and143 tokens. All eight selected source inventories completed;2,721 closure modules had potential deletions, so this is a bounded pilot. The accepted result is `${HOME}/stage1-runs/nonvanishing-current`.

| Check or measurement | Result |
| --- | --- |
| Exact protected statement | PASS |
| Axiom audit | PASS |
| Fresh stock kernel replay, module pass | PASS;1,355.643 s |
| Fresh stock kernel replay, declaration pass | PASS;728.030 s |
| Post-build declaration inventory | PASS |
| Accepted module pass wall time |1,648.088 s |
| Module-pass peak RSS | 5,909,315,584 bytes (5.50 GiB) |
| Module candidate allocation after gate | 23,675,678,720 bytes |
| Module-pass peak observed volume decrease | 15,161,159,680 bytes |
| Module-pass minimum free | 28,241,219,584 bytes |
| Declaration queue wall (actual start/end) |1405.626 s |
| Declaration run receipt wall time |1393.818 s |
| Peak declaration-run RSS |7,400,046,592 bytes (6.89 GiB) |
| Warm affected build /gate repeat |64.020 s /27.911 s |
| Completed stream index |8,596 modules;124,195 keys/owners |
| Stream reader /SQLite /frontier /serialization |957.951 s /39.154 s /16.919 s /0.754 s |
| Candidate peak allocated bytes |23,677,562,880 |
| Clone observed volume decrease |692,117,504 bytes |
| Run peak observed volume decrease |1,081,061,376 bytes |
| Minimum internal free in declaration run |62,302,396,416 bytes |

APFS allocated sizes count shared extents repeatedly. Volume decreases include unrelated host activity and do not isolate this job’s physical allocation. The module-pass source replacement was accepted before the separately approved old full workspace was retired; all nested receipt/log/evidence paths were preserved first.

Gate, size, promotion and retirement JSON receipts are retained beside this report; full command logs and provenance remain in the run tree. Large-project validation selected the kernel tier. Full Comparator fixtures passed separately on CI for both compiler versions.

## Extended search

A later search completed 24 inventories and found two extra proposals, but neither was accepted: one left source references and failed compilation, the other hit its 900-second dependent rebuild limit. The remaining candidate's source manifest exactly matched the already verified result, so the duplicate rebuild was stopped at the tool checkpoint. Its fallback restored all four proposals relative to the closed baseline; the canonical two-declaration result remains unchanged. Extension wall time was 2,062.898 seconds, peak RSS 8.85 GiB, and minimum free space 49,878,134,784 bytes. See `nonvanishing-extended-summary.json` and the complete work-block report for exact disk and cleanup receipts. This broader search is still bounded, not exhaustive.
