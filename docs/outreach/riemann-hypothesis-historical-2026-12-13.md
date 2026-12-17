# Community riemann-hypothesis — diagnostic preparation

Current `main` observed on 13 December 2026:
[`d2b019fd1a88c07003e3c33d0c2e890bf5d7190e`](https://github.com/leanprover-community/riemann-hypothesis/tree/d2b019fd1a88c07003e3c33d0c2e890bf5d7190e),
Lean 4.37.0-rc1. This is a fresh local experiment, not a resumption of the retired
archive or the earlier interrupted community run.

The repository's pinned README, AGENTS and GUIDE were reviewed. They prioritize
readability, visible mathematical steps, reuse of library results, and one change
per proposed PR. A declaration's absence from the five selected compiled target
cones would not establish that it should be removed from a readable library.
No curated task was claimed; no issue, message or PR was posted upstream.

The five targets are `riemannHypothesis`, `riemannZeta_eq_zero_re`,
`LFunction_ne_zero_of_half_lt_re`, `LFunction_eq_zero_re`, and
`LFunction_eq_zero_re_of_isPrimitive`. The fresh preparation follows the README's
cache-then-build order before running a diagnostic `report --fast --only internal`.
The report is restricted to explicit private source commands, retaining their
public callers and all source/compiled dependencies. Candidates remain unverified.

The current proof-reducer dependency-identity gate is blocked. No verified
removal count, internal-only patch series, application instructions for a new
patch, or release claim is available. No current diagnostic report was produced; candidate counts and file-level
removal reasons remain unavailable. Maintainers can retain named declarations with
`--keep names.txt` when the complete gate is available. Do not apply diagnostic
candidates as if they were a verified patch.

The fresh experiment is **blocked after two setup attempts**, rather than a
proof or neededness failure. The first README cache command downloaded and
verified artifacts but required a missing real `elan` executable. The environment
correction installed real elan on the external drive and linked the exact SDK;
the precheck had already registered it, so the second runner's repeated link
command exited with “already installed.” No second cache/build/report was run.
Original clocks, cache downloads and storage-budget origins were preserved.
No third attempt or upstream tool patch is planned in this phase.
[Exact failure evidence](../evidence/unattended-C4-community-RH-blocked-final.json).
