# PR G work log, 2026-12-04

Started 16:57 UTC from PR 11 at `2cc2bd2220f3ef75a89f702c3b5fe8d428cc3c58`,
isolated branch `codex/stage1-generated-audit`. No merges. Nonvanishing only;
GRH is retained. No baseline rebuild or cone extraction. $0, 15 GB hard floor,
36 GiB aggregate RSS hard limit, four Lean threads for the project run. Existing
11 GB shutdown reserve and 27 GB supervisor stop retained. Only failed root build
scratch may be cleaned; setup files, caches, logs, receipts and evidence protected.

The new opt-in policy preserves source/unknown inventory exactly and records
compiler-generated churn, including helpers of retained definitions. A read-only
replay of the previous 1088-command compiled candidate passes this inventory
policy (not a kernel validation or a published result). The retained-definition
native fixture passed on Lean 4.34.1 in 41.162 s, with a helper disappearance and
owner change recorded; injecting an unplanned theorem failed inventory. All 96
pure checks pass. The unchanged registered hosted workflow has a total timeout
budget of 22 runner minutes; compiler jobs are serial. Local project builds wait
for hosted compiler fixtures to finish. Run control lives in
`${HOME}/stage1-runs/generated-g-1204` and uses a new eight-hour deadline.

17:14 UTC: host free fell to about 28.84 GB due to unrelated activity. Warm clone requirement 29,560,505,344 B now exceeds free; no project copy/build started while hosted compiler fixtures run. Full 3089 cohort requirement 43,610,669,919 B with 1.5 GB finalization headroom. Resource question sent asynchronously; continue validation and recheck actual admission. No guards changed or protected erases.

PR G 2026-12-04 18:19:45 CET: retained-tiny-audit-434 reference prune active; free 28686094336 B, peak owned RSS 20529152 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR G 2026-12-04 18:26:04 CET: nonvanishing-generated-A1 reference prune active; free 28547166208 B, peak owned RSS 18989056 B. Internal admission checks and shutdown reserve enabled. No baseline build.

17:28–17:36 UTC: A1 completed metadata validation and refused the warm copy:
28297789440B free <=29560505344B required, strict shortfall 1262715905 B.
No candidate copy, no rebuild, no new project kernel gate;0 accepted commands,
lines, tokens, records. Independent source reconstruction/baseline manifest and
new-policy inventory collector passed. Current aliases unchanged. Driver wall
117.218 s, peak 3298344960 B, minimum 28292497408 B, no signals. Four threads configured.
The baseline-to-current provenance records 885 historical helper disappearances;
new-pass generated events: 0. CI 1008+8+9=1025 s;21 rounded runner minutes,
configured 26-minute maximum. All checks passed. The CLI publication/resume fixture
passed after allocating a fresh evidence directory;82.543 s, peak 1933344768 B,
minimum 28602015744 B. Its first nohup supervisor left a partial receipt while the
child completed the failing harness assertion; the signal sender is unknown.
The replacement launcher creates a separate session and completed its receipt.
No project job was restarted from an unknown signal.

An admission watcher may launch one A2 run when free >30060505344B and no other
compiler is active; current host free is about 27.65 GB. It reserves final gate
and report time inside the new eight-hour block. No erases; all setup/cache/log/
receipt/provenance/evidence files retained. The final summary tables currently
describe completed A1; update them if A2 runs. PR 12 remains draft while the
Nonvanishing rerun is resource-refused.

2026-12-04 17:57:15 UTC: admission watch waiting; host free 27845734400B; observed watch minimum 27612696576B. No new erases or baseline/cone builds. Conditional one A2 run remains guarded by disk, wall and 36 GiB RSS limits.

PR G 2026-12-04 18:58:11 CET: nonvanishing-generated-A2 reference prune active; free 52428611584 B, peak owned RSS 19464192 B. Internal admission checks and shutdown reserve enabled. No baseline build.

## 2026-12-04T18:03:48.085541+00:00 — A2 admitted after user cleanup

User confirmed recovery work. Watch launched one Nonvanishing A2 from the retained built workspace; startup free 52395393024 B. No baseline/cone rebuild. All 3,089 proposed commands fit the initial disk forecast (43,610,669,919 B required). Four Lean threads; 36 GiB aggregate RSS hard limit; 15 GB hard floor, 11 GB shutdown reserve and 27 GB outer stop unchanged. No erases by this block. Runtime commit 1a5fec6ef8b554487a5689e2b33c090c5444887b. Current free 52021923840 B. No GRH run.

## 2026-12-04T18:29:36.861495+00:00 — controlled step-budget correction

{"at": 1796408976.860978, "build_elapsed_seconds": 1757.1427178382874, "completed_modules": 426, "hard_limits_unchanged": true, "new_rebuild_seconds": 18000, "old_rebuild_seconds": 7200, "reason": "controlled scheduling stop: observed build throughput predicts the 7200-second step cap would expire before all affected modules complete; retry within the unchanged eight-hour block with a larger per-step budget", "recipient_controller_pid": 34597, "sender_pid": 87239, "signal": 15, "source_changes": false, "unknown_signal": false}
The stop is ours, not an unexplained signal or compiler/kernel rejection. Preserve all setup/cache/log/receipt/provenance/evidence files. Retry only after owned compiler children have stopped.

PR G 2026-12-04 19:30:41 CET: nonvanishing-generated-A3 reference prune active; free 49897922560 B, peak owned RSS 18972672 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR G 2026-12-04 20:30:41 CET: nonvanishing-generated-A3 reference prune active; free 40432480256 B, peak owned RSS 16231268352 B. Internal admission checks and shutdown reserve enabled. No baseline build.

## 2026-12-04T20:26:20.803052+00:00 — dependency-anchor inventory gap

{"accepted_commands": 0, "at": "2026-12-04T20:26:20.803052+00:00", "bisection_refused": "trial 0002: refused build-closure: 36,728,356,864 free <= 42,110,669,919 required (hard floor + shutdown reserve + step growth)", "full_build_passed": true, "inventory_gap": "trial 0001: candidate source/unknown inventory differs from plan: {'OAI.NumberTheory.DirichletL.Arithmetic.EisensteinIdeals': {'missing': [\"('Ideal', 'associatesMulEquivIsPrincipal', 'congr_simp')\"], 'extra': [], 'changed': []}, 'OAI.NumberTheory.DirichletL.Eisenstein.SourceMellinInversion': {'missing': [], 'extra': [\"('Complex', 'VerticalIntegrable', 'eq_1')\"], 'changed': []}, 'OAI.NumberTheory.DirichletL.GaussSum.ChineseRemainder': {'missing': [\"('ZMod', 'chineseRemainder', 'eq_1')\"], 'extra': [], 'changed': []}, 'OAI.NumberTheory.DirichletL.Hecke.FiniteEulerFactors': {'missing': [\"('NumberField', 'classNumber', 'congr_simp')\"], 'extra': [], 'changed': []}, 'OAI.NumberTheory.DirichletL.Mellin.ReflectedKernel': {'missing': [\"('Complex', 'VerticalIntegrable', 'eq_1')\"], 'extra': [], 'changed': []}}", "kernel_gate_reached": false, "minimum_free": 34105978880, "peak_rss": 16349315072, "source_policy_remains_exact": true, "wall": 6293.658506155014}
Repair: hash-bind cached dependency source/.ilean/.olean anchors; retain exact source and unknown inventory. Retry will reuse the exact stopped private path, hash-check setup state unchanged and size missing non-setup payload from the verified input. No baseline/cone rebuild; no setup deletion. Native fixture and pure CI required before retry.

PR G 2026-12-04 21:44:17 CET: nonvanishing-generated-A4 reference prune active; free 35503177728 B, peak owned RSS 18956288 B. Internal admission checks and shutdown reserve enabled. No baseline build.

## 2026-12-04T20:44:34.697311+00:00 — A4 admitted, same private path

Runtime c612359; CI 47420391876 passed 98 pure checks (8 s/1 rounded runner minute; total 22 rounded, 28 configured max). Native dependency-helper fixture passed; same-path fixture passed 113.746 s including fresh replay/publication reload and negative stale-path setup refusal. Earlier harness-only attempts exposed a missing evidence directory and too-small fixture gate budget; all receipts preserved. Offline policy v2 accepts the full A3 compiled receipt: 2854 cumulative helper disappearances, 368 appearances, 30 owner changes; not yet new accepted removals or a kernel certificate.

The outer failed-candidate cleanup had removed source/config payload while keeping setup/cache/records. Restored 30,819,994 B source/config from the retained verified input, then reconstructed the exact full 3089-command plan. Baseline unchanged; all 2924 setup hashes unchanged. Warm retry forecast 2424352574 B (verified-input non-setup payload/source +25% and metadata); no new clone. A4 uses A3/A/candidate, four threads, 15 GB floor, 11 GB shutdown reserve, 27 GB outer stop, 36 GiB RSS. Current aliases unchanged until full kernel gate and independent validation.

## 2026-12-04T21:32:29.474641+00:00 — approved failed PR F workspace cleanup

{"approved_erases": [{"authority": "Latest explicit user instruction: erase the two failed PR F build workspaces, keep records; current/baseline/published workspaces prohibited.", "ended_at": 1796419934.5101, "erased_files": 2924, "erased_logical_bytes": 11404836952, "free_after": 55155924992, "free_before": 46530453504, "host_free_change_bytes": 8625471488, "kept_cache_trees": ["${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-recovery2/A/candidate/.lake/packages", "${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-recovery2/A/candidate/.lake/config"], "kept_records": 133, "kept_trace_files": 2924, "manifest": "${HOME}/stage1-runs/generated-g-1204/cleanup-2026-12-04-approved-f/nonvanishing-expected-A-recovery2-manifest.json", "measurement_note": "Observed host delta while other authorized jobs continue; APFS shared blocks and concurrent writes mean logical bytes do not equal recovered space.", "name": "nonvanishing-expected-A-recovery2", "started_at": 1796419932.839801, "status": "complete", "workspace": "${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-recovery2/A/candidate"}, {"authority": "Latest explicit user instruction: erase the two failed PR F build workspaces, keep records; current/baseline/published workspaces prohibited.", "ended_at": 1796419925.9670851, "erased_files": 2924, "erased_logical_bytes": 11369475905, "free_after": 46538956800, "free_before": 36691468288, "host_free_change_bytes": 9847488512, "kept_cache_trees": ["${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-resume1/A/candidate/.lake/packages", "${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-resume1/A/candidate/.lake/config"], "kept_records": 629, "kept_trace_files": 2924, "manifest": "${HOME}/stage1-runs/generated-g-1204/cleanup-2026-12-04-approved-f/nonvanishing-expected-A-resume1-manifest.json", "measurement_note": "Observed host delta while other authorized jobs continue; APFS shared blocks and concurrent writes mean logical bytes do not equal recovered space.", "name": "nonvanishing-expected-A-resume1", "started_at": 1796419924.9409122, "status": "complete", "workspace": "${HOME}/stage1-runs/expected-f-1204/nonvanishing-expected-A-resume1/A/candidate"}], "at": "2026-12-04T21:32:29.474641+00:00", "free_now": 55142232064, "grh_current": "${HOME}/stage1-runs/reference-1202/grh-final-prune/A/verified-A/candidate", "kept_A3": {"reason": "Active A4 same-path rebuild, not a finished unused workspace", "references": ["${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A4-spec.json", "${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A4-job.json", "${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A4/A/clone.json", "${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A3/A/active-retry-receipt.json"], "workspace": "${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A3/A/candidate"}, "nonvanishing_current": "${HOME}/stage1-runs/relax-e-1203/nonvanishing-refined-recovery/A/candidate", "setup_scan": {"active_setup_files": 2924, "failed_references": 0, "retained_result_roots": 50, "retained_setup_bytes": 112768577678, "retained_setup_files": 25921}, "standing_rule": "After an unpublished attempt finishes, erase its build workspace before starting another attempt, preserving all records and caches. Never erase published/baseline/current-linked or actively reused workspaces."}

PR G 2026-12-04 22:44:18 CET: nonvanishing-generated-A4 reference prune active; free 53011054592 B, peak owned RSS 15222554624 B. Internal admission checks and shutdown reserve enabled. No baseline build.

## 2026-12-04T22:36:19.709764+00:00 — A4 resource premise failed, A3 cleaned, A5 standard retry

A4 complete full build passed; raw setup hashes changed, so reuse forecast rejected before inventory/kernel. Controlled SIGTERM sender receipt A4-controlled-setup-stop.json. Failed payload auto-cleaned; no removals accepted. A4 stopped, no current setup/result/link names A3; latest conditional authorization applied to A3 generated build files, preserving records/traces/caches: 51,632,705,536→62,792,552,448 B, +11,159,846,912 B host. New A5 uses standard clone with full setup footprint, 17 GB ceiling, runtime c612359. Prior successful build 6084.928 s, index 42.194 s, kernel 618.138 s, audit 30.061 s, noopbuild 16.606 s. A5 final build 60 s, gate 900 s, inventory 240 s; reporting tail 300 s replaces 1200 s to fit unchanged absolute eight-hour deadline. RSS 36 GiB and free 15 GB floor/11 GB reserve/27 GB stop unchanged.

PR G 2026-12-04 23:36:19 CET: nonvanishing-generated-A5 reference prune active; free 62956462080 B, peak owned RSS 19873792 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR G 2026-12-05 00:36:20 CET: nonvanishing-generated-A5 reference prune active; free 57604247552 B, peak owned RSS 15214231552 B. Internal admission checks and shutdown reserve enabled. No baseline build.

## 2026-12-05T00:29:14.691932+00:00 — final A5 publication and independent validation

{"accepted_commands": 3089, "after": {"declarations": 44402, "files": 2924, "leanlean_tokens": 4268818, "lines": 338757}, "before": {"declarations": 49092, "files": 2924, "leanlean_tokens": 5187470, "lines": 399029}, "ci_configured_max_minutes": 28, "ci_rounded_runner_minutes": 22, "current": "${HOME}/stage1-runs/generated-g-1204/nonvanishing-generated-A5/A/candidate", "free_now": 52335153152, "fresh_kernel_seconds": 513.342477291997, "gate_passed": true, "independent_validation": true, "minimum_free_bytes": 51722838016, "native_435_passed": true, "new_generated_events": {"appearance": 368, "disappearance": 1969, "owner_change": 30}, "new_generated_family_events": {"congr_simp": 489, "equation": 683, "match": 20, "mk": 13, "proof": 351, "simp": 811}, "no_kernel_or_statement_failure": true, "retained_source_helper_events": 1017, "tool_peak_rss_bytes": 16664264704, "wall_seconds": 6473.0493064170005}
