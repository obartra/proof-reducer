# S2 continuation, 2026-12-05

No new project copy, build, gate or publication was admitted. Published measurements remain 92 Nonvanishing folds plus two wrappers: 81 lines, 6,113 tokens and 96 net compiled records removed. GRH remains zero accepted.

## Workspace cleanup

Handled 28 finished unpublished attempts: 25 workspaces erased, 3 already absent. All records and cache children were moved into each attempt’s `preserved-workspace-records` before payload deletion. Shared helper/Mathlib caches outside these candidates, both published S2 results, baselines and current links were retained. No symlink target was traversed.

The protected-reference audit scanned 9,709 setup files (39,904,438,153 bytes) and 31 symlinks, with zero references into the failed S2 workspaces. Compiler quiescence and finished/unpublished state were checked. Full gzip JSONL erase manifests remain under `${HOME}/stage2-runs/continue-s2-1205`; their SHA-256 bindings are included here.

Host values are bytes, not APFS allocated folder sizes. Other jobs remained running; before/after differences include their writes and swap. The net host delta is not an isolated measurement of physical blocks freed by unlinking clones.

| Project / attempt | Host free before | Host free after | Net host change |
| --- | ---: | ---: | ---: |
| nonvanishing/pilot-0001 | 24,827,863,040 | 24,884,723,712 | +56,860,672 |
| nonvanishing/pilot-0002 | 24,884,715,520 | 24,584,536,064 | -300,179,456 |
| nonvanishing/pilot-0003 | 24,584,531,968 | 24,895,467,520 | +310,935,552 |
| nonvanishing/pilot-0004 | 24,895,463,424 | 24,700,284,928 | -195,178,496 |
| nonvanishing/pilot-0005 | 24,700,280,832 | 23,942,254,592 | -758,026,240 |
| nonvanishing/pilot-0006 | 23,942,250,496 | 22,143,488,000 | -1,798,762,496 |
| nonvanishing/pilot-0006-retry-1 | 22,143,479,808 | 20,904,005,632 | -1,239,474,176 |
| nonvanishing/pilot-0006-retry-2 | 20,904,001,536 | 18,876,588,032 | -2,027,413,504 |
| nonvanishing/pilot-0006-retry-3 | 18,876,583,936 | 18,935,115,776 | +58,531,840 |
| nonvanishing/pilot-0006-retry-4 | 18,935,111,680 | 18,991,857,664 | +56,745,984 |
| nonvanishing/pilot-0006-retry-5 | 18,991,853,568 | 18,891,485,184 | -100,368,384 |
| nonvanishing/pilot-0006-retry-6 | 18,891,476,992 | 18,910,191,616 | +18,714,624 |
| nonvanishing/pilot-0007 | 18,910,179,328 | 18,962,116,608 | +51,937,280 |
| nonvanishing/pilot-0007-retry-1 | 18,962,112,512 | 19,005,714,432 | +43,601,920 |
| nonvanishing/pilot-0007-retry-2 | 19,005,710,336 | 19,051,876,352 | +46,166,016 |
| nonvanishing/pilot-0007-retry-3 | 19,051,872,256 | 18,972,192,768 | -79,679,488 |
| nonvanishing/pilot-0007-retry-4 | 18,972,258,304 | 19,005,378,560 | +33,120,256 |
| nonvanishing/pilot-0007-retry-5 | 19,005,374,464 | 19,051,163,648 | +45,789,184 |
| nonvanishing/pilot-0007-retry-6 | 19,051,159,552 | 19,102,785,536 | +51,625,984 |
| nonvanishing/pilot-0007-retry-7 (already absent) | 19,102,781,440 | 19,102,781,440 | +0 |
| nonvanishing/pilot-0008 | 19,102,781,440 | 19,181,043,712 | +78,262,272 |
| nonvanishing/pilot-0008-retry-1 | 19,181,056,000 | 19,618,136,064 | +437,080,064 |
| nonvanishing/pilot-0008-retry-2 | 19,618,127,872 | 19,456,626,688 | -161,501,184 |
| nonvanishing/scale-0002-001 (already absent) | 19,456,622,592 | 19,456,622,592 | +0 |
| nonvanishing/scale-0003-001 | 19,456,622,592 | 18,618,933,248 | -837,689,344 |
| nonvanishing/wrappers-0001-001 | 18,618,929,152 | 18,675,920,896 | +56,991,744 |
| grh/pilot-0001 (already absent) | 18,675,920,896 | 18,675,920,896 | +0 |
| grh/pilot-0002 | 18,675,920,896 | 18,551,271,424 | -124,649,472 |

## Fold and wrapper admission

The current published source manifest and `.ilean` references were re-read without elaboration. Of 1,353 proposals remaining after the frozen pilot/restore/overlap filters, one has another published edit inside its source command and is held. The other 1,352 form seven module-grouped batches. Current native application metadata must still be refreshed before a build; these are resource plans, not accepted transformations. The stopped 50-fold batch’s learned fallback forms and four final restores (9455, 13014, 13016, 16143) are retained as diagnostics, not accepted results. Its 1,628.7215296 compiler seconds remain charged against scaling.

| Batch | Commands | Source modules | Affected modules | Predicted tokens | Required host free bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 159 | 109 | 1043 | 17063 | 33,470,323,204 |
| 2 | 199 | 127 | 1613 | 15307 | 36,527,254,462 |
| 3 | 200 | 114 | 2274 | 14985 | 40,006,673,870 |
| 4 | 200 | 91 | 2623 | 12296 | 41,853,076,647 |
| 5 | 198 | 52 | 2655 | 8729 | 42,119,735,422 |
| 6 | 197 | 66 | 2767 | 9471 | 42,768,762,506 |
| 7 | 199 | 67 | 2853 | 11239 | 43,276,881,552 |

The lowest admitted-size prefix is 100 folds / 896 affected modules: 32,670,071,826 bytes required versus 19,042,353,152 observed, short 13,627,718,674. All 34 remaining wrappers fail individual admission; the smallest needs 30,787,736,248 versus 19,042,353,152, short 11,745,383,096. These include the unchanged 15 GB floor, 11 GB shutdown reserve, affected artifact estimates and finalization space. Warm clone admission alone needs 29,560,505,344 bytes. GRH’s saved 91-command pilot needs 40,284,553,474 bytes and was not started.

## Controller changes and validation

Scaling batches now contain 100–200 folds, with low fan-out module groups first and the final batch rebalanced. Resource admission may choose a 100–200 prefix; only a compiler failure permits bisection into smaller batches. Current source/reference and native call metadata are refreshed after wrapper publication. Published plans are protected from repair. Labels must start `scale-` so every later build receipt remains in cumulative cost accounting.

Whole-transaction time admission reserves copy 600 s, source materialization 180 s, source/inventory/caller audit 600 s, kernel/axiom/statement gate 1,500 s (GRH 1,900 s), and publication 180 s, in addition to the complete rebuild budget. The build deadline is capped before the full remaining audit/gate/publication reserve. A launch freezes an explicit timezone-aware deadline within eight hours. Resource/RSS and per-phase limits may still stop a run; an incomplete gate never publishes.

The scaling limit remains 51.2564633 compiler seconds per new accepted fold, twice the 25.6282317 s pilot median. Retried forms and ultimately restored folds are separate. Publication requires fewer than 20% final restores and positive token savings; resource-held commands are excluded from the resolved-fold denominator. Finished unpublished workspaces must be completely removed before another attempt.

All 25 focused Stage 2 Python checks pass, including eight new scheduling/cleanup/current-reference tests. The full local planner command ran 127 tests: 120 passed and seven existing checks hit production disk admission (five assertion failures and two errors), not transformation failures. The 15 GB floor and 11 GB reserve were not lowered. No new native compiler fixtures or project builds were started locally. Historical native controls on both pins remain in the prior S2 evidence.

Closing audit: both S1 snapshots and 3,727 compiled source-module bindings match; both current links and the published S2 gate/source-plan receipts are unchanged. Evidence hashes are in `file-bindings.json`. Full raw local receipts remain in the paths named by this directory.

Hosted planner-only validation passed [all 127 tests](https://github.com/obartra/proof-reducer/actions/runs/47560200093) at `39bbb3b26c50beb0eb365500b14e084fd878b98b`. The planner ran for nine seconds with a two-minute cap; both compiler jobs were skipped. The confirmed free quota was used. This does not claim a new project gate or full-tier compiler run.
