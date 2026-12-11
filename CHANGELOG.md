# Changelog

## Unreleased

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
