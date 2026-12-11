# Riemann-hypothesis local review

Input: [leanprover-community/riemann-hypothesis](https://github.com/leanprover-community/riemann-hypothesis/tree/ad8a6291bfa0daef125ed7b088adfa11a0722a19), current main resolved on 2026-12-10.
Compiler: Lean 4.37.0-rc1 (release candidate). Mathlib: `31ce06eaadf4a200c0e1407c5f10953cf606b8f8`.
Targets: `riemannHypothesis`, `riemannZeta_eq_zero_re`, `LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, `LFunction_eq_zero_re_of_isPrimitive`.

The complete Git tree contains 815 Lean files, 306,702 nonblank non-comment lines and 4,393,328 LeanLean tokens, including challenge/cache support files outside the 807-file proof source tree. These are input inventory counts, not accepted savings.

README.md, AGENTS.md, GUIDE.md and CACHE.md were read. Relevant rules:

- Preserve visible mathematical steps; do not inline single-use lemmas or drop theorem conclusions or iff directions. This command uses Stage 1 deletion, without Stage 2 folding.
- Respect local/scoped instances, notation, simp sets and global elaboration settings. The conservative retention and unchanged build gate remain mandatory.
- Use the pinned cache before edits, including Mathlib, Tau Ceti and the project's anonymous artifact cache. Its identity checks require original Git HEAD and source/lockfile agreement. The command keeps a private Git context rather than writing to the input.
- Upstream requests should be one change per PR, follow Mathlib title conventions and avoid local “it builds”/comparator claims. Curated-task claiming and reviewer approval rules apply to upstream contributions. No task was claimed and nothing was posted upstream; our local gate receipts are for this tool's audit, not an upstream approval claim.

```sh
proof-reducer report https://github.com/leanprover-community/riemann-hypothesis.git@ad8a6291bfa0daef125ed7b088adfa11a0722a19 \
  --target riemannHypothesis --target riemannZeta_eq_zero_re \
  --target LFunction_ne_zero_of_half_lt_re --target LFunction_eq_zero_re \
  --target LFunction_eq_zero_re_of_isPrimitive --out /work/rh-report
proof-reducer trim https://github.com/leanprover-community/riemann-hypothesis.git@ad8a6291bfa0daef125ed7b088adfa11a0722a19 \
  --target riemannHypothesis --target riemannZeta_eq_zero_re \
  --target LFunction_ne_zero_of_half_lt_re --target LFunction_eq_zero_re \
  --target LFunction_eq_zero_re_of_isPrimitive --out /work/rh-trimmed \
  --emit-patches /work/rh-patches
```

Compiler certification passed on all five CI pins, including the two current-main pins. Run outcomes below distinguish diagnostic candidates from gated patches.

## Measured run

| Mode | Status | Command candidates | Final tier | Seconds |
|---|---|---:|---|---:|
| report | failed in baseline | unavailable | none | 4024.963 |
| trim | not started after failed baseline | unavailable | none | — |


## Current-main outcome

The report did not finish its baseline; no declaration count, patches or kernel-tier result is claimed. The cache hook failed in 3.132 seconds with `lake exe cache get needs Python 3.11 or newer on PATH`. The CLI itself was running under Python 3.13. Automatic source-build fallback ran for 3,750.969 seconds, then the command exhausted its remaining budget and stopped its owned build with SIGTERM. No candidate pruning began. [Failure receipts](riemann-hypothesis.failure.json).

This exposed launcher interpreter propagation, rather than a Lean 4.37 kernel rejection. A generic launcher fix gives build hooks `python3` and `python` aliases to the interpreter running the CLI, without editing the project. Its regression uses a deliberately failing ambient Python and the same isolated child-process probe as the cache hook. That fix does not convert this failed corpus run into a passed gate.

The original caller selected 4025 seconds from the remaining work window, rather than the normal 43,200-second default. This failed run does not establish that a default-budget invocation would fail. No corpus source was edited, no pruning started, and no trim/patch successor was started after that failure in this block. Both new compiler pins passed the separate fixture jobs; the corpus outcome is still unavailable.

## Rerun with the merged launcher

The 2026-12-11 current-main rerun built its baseline sources and passed the axiom audit, then stopped during stock kernel replay when the external-volume identity check timed out. No kernel-tier result or patches were produced. [Separate rerun report and receipts](riemann-hypothesis-rerun-2026-12-11.md).
