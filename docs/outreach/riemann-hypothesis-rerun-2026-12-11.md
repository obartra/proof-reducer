# Community RH current-main rerun, 2026-12-11

Input: `65de4a3902e669b4cdaa65fc850dbf37c25fe262`, resolved again at 09:50 UTC.
Lean 4.37.0-rc1; Mathlib `31ce06eaadf4a200c0e1407c5f10953cf606b8f8`.
Targets: `riemannHypothesis`, `riemannZeta_eq_zero_re`,
`LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`,
`LFunction_eq_zero_re_of_isPrimitive`.
Engine: `542f92fd729b8040a19e324cd2cb9e2b8873b84a` (PR #10), frozen separately.

No project edits were made manually. The launcher propagates Python 3.13 to
project cache hooks. The run fetches the pinned anonymous cache before edits.
README, AGENTS, GUIDE and CACHE instructions were read; their hashes are
preserved. Stage 1 deletion keeps mathematical proof steps and retained
elaboration commands. Upstream requests must remain one change per PR and
wait for maintainer acceptance; nothing was posted or claimed upstream.

## Outcome

| Stage | Result |
|---|---|
| Source build | passed |
| Target axiom audit | passed; only propext, Classical.choice, Quot.sound |
| Kernel export | passed; 4,857,497,734 bytes, 355.901 seconds |
| Stock kernel replay | stopped after 9,503.996 seconds; SIGTERM, exit -15 |
| Baseline kernel gate | incomplete; no tier passed |
| Declaration removals / patches | unavailable / 0; trim was not started |

At 13:35–13:36 UTC the controller's external-volume identity check,
`diskutil info -plist`, exceeded its ten-second timeout and stopped its
child. The same check failed while writing the final report/status, leaving
the service status stale at “running”. The terminal checkpoint says
“SIGTERM received”; the stock replay receipt records exit -15. At the
14:04 milestone the owned controller/build/checker processes were absent.
The volume identity check succeeded again during diagnosis. This proves a
guard timeout, not a USB disconnect. No retry or budget reset was performed.
The original six-hour limit had not elapsed. No corpus source was edited.

The source build and axiom audit succeeded, but this is **not** a verified
baseline or a kernel-tier result. No source-inventory comparison or patch
candidate was reached. The previous R011 launcher failure at ad8a6291 remains
a separate historical run. [Hashed receipts and terminal observation](riemann-hypothesis-rerun-2026-12-11.json).

The stock checker's anonymous heap also caused internal paging: a 13:22
VM-map measured 35.0 GiB footprint and 32.0 GiB swapped logical pages while
its resident memory was about 3.1 GiB. All project-file destinations were
external; OS paging was not redirected. This is a performance/resource
finding, not a proof rejection.

## Limits and reproduction

Each command has its original twelve-hour wall budget and a cumulative
six-hour baseline limit. Real volume-growth cap: 100,000,000,000 bytes,
including shared-cache writes and other writers. Three jobs, 30 GiB requested
RSS; the global 36 GiB hard limit and 15/60 GB floors plus reserves remain.
Report runs first; a failure stops the serial service without a trim retry.
No erase flag was used. All logs, receipts, workspaces and caches are retained.

```sh
proof-reducer report https://github.com/leanprover-community/riemann-hypothesis.git@65de4a3902e669b4cdaa65fc850dbf37c25fe262 \
  --target riemannHypothesis --target riemannZeta_eq_zero_re \
  --target LFunction_ne_zero_of_half_lt_re --target LFunction_eq_zero_re \
  --target LFunction_eq_zero_re_of_isPrimitive --out /work/rh-report \
  --cache-dir /work/shared-compiler-cache --max-run-bytes 100000000000 \
  --baseline-seconds 21600 --jobs 3 --memory-gib 30 \
  --build-growth-bytes 16000000000
```

If report succeeds, repeat with `trim`, another output, and
`--emit-patches /work/rh-patches`. Each patch applies independently to the pinned
input; only the complete series is covered by the patched-input gate.
