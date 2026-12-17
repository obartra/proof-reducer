# Changelog

## 0.5.0 (2026-12-17)

Support parser-checked contextual declarations. See the [three corpus results](docs/releases/v0.5.0.md).

## 0.4.1 (2026-12-17)

Fast reports use root-package analysis. Trim avoids duplicate failed builds and shares dependency loading within each definition audit. See the [release notes](docs/releases/v0.4.1.md).

## 0.4.0 (2026-12-16)

Added opt-in root-package analysis for `report --fast --root-analysis`. It reads existing compiled inputs. The default planner and verification requirements stayed unchanged. Fresh kernel checks reproduced the accepted edits on Batteries, SardMoreira and zeta23, including the complete SardMoreira patch series.

See the [release notes](docs/releases/v0.4.0.md) for timing conditions and limits.

## 0.3.1 — 2026-12-15

Parser-certified compiler attributes no longer blanket-protect unused definitions. Batteries accepts 46 commands; SardMoreira 69 and zeta23 502 pass the same implementation, including Sard patches. Scoped miss-set recall is 28/28 Batteries names and 0/47 Zeta names; protections and context-dependent failures are explicit. Cold timing remains incomplete.

See [release notes](docs/releases/v0.3.1.md) and [recall evidence](docs/RECALL.md).

## 0.3.0 — 2026-12-15

- Make merged trimming the default, retaining `--slow`; keep `report --fast` analysis-only.
- Protect root target-dependent data and computational helpers by exact identity; use kernel-certified proof irrelevance for propositions. Pinned dependency bodies remain outside the hash boundary, with stock replay and complete axiom checks mandatory.
- Keep independent challenge and solution audit environments separate and supply frozen trusted challenge sources to every standalone comparison.
- Bound measured replay concurrency by the explicit worker request and idle cap without raising memory limits.
- Accept Batteries 13 and SardMoreira 69 command removals, including both Sard patches. Mark Zeta23 resource-incomplete, and recall/cold measurements partial.
- Add source-command categories, report-only internal filtering and public API proposals. Leave SQLite batching off by default; no end-to-end benefit was established.

See [release notes](docs/releases/v0.3.0.md) for scopes, limits and validation.

## Earlier unreleased work included in 0.3.0

- Share compiler-isolated download and native-reader caches and COW-clone exact
  verified baselines while rerunning all baseline gates.
- Enforce resumable volume-growth and cumulative six-hour baseline limits.
- Preserve finished scratch by default; record an exact cleanup proposal.
- Expand disk accounting and provide the SardMoreira maintainer summary.

## 0.2.0 — 2026-12-11

- Add read-only `report`, gated per-directory `--emit-patches`, and `--keep` protection.
- Support Lean 4.36.0 and 4.37.0-rc1 through the shared compiler interface and `.ilean` wire-format reader; certify each in a separate kernel CI job.
- Avoid repeated whole-root imports for a full-package baseline; preserve every build and proof gate.
- Propagate the CLI's supported Python interpreter to project cache hooks.
- Measure leaner and `#show_unused` on zeta23 and Batteries, and record current-main outreach, including failed runs.
- Add permanent result IDs, release evidence bundles, citation and contributor guidance. Separate user documentation from historical work records.

## 0.1.1

- Repair number/word spacing in documentation.
- Split public CI into pure checks, compiler-specific kernel jobs and full tier, with toolchain and Mathlib caching.

## 0.1.0

- Package the existing Stage 1 passes as unattended, checkpointed `trim` with kernel gates and per-pass reports.
- Publish Nonvanishing, GRH, zeta23, DeepMind and Batteries measurements; retain the RH archive's weaker rebuilt-kernel distinction.
