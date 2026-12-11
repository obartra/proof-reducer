# Method

The unit of reduction is a source command, not an arbitrary compiled constant. A declaration can generate equation lemmas, match helpers and copied compiler families; deleting just one compiled name does not necessarily correspond to a valid source edit.

The command copies a pinned input, resolves Lake dependencies, tries available caches and builds a baseline. It streams compiled module data to compute the target's proof-owner cone. The normal module pass retains the target's import closure and removes root-package modules outside it. Dependency packages are excluded from reported source counts. Emission adds an import-only default library; that synthetic file is reported separately from source savings.

Within the closure, compiled records are mapped to source commands using `.ilean` declaration ranges and source inventories. The sweep proposes eligible out-of-cone commands with all their generated constants outside the protected cone. Instances, syntax, attributes, scoped commands, initialization and unmapped commands are conservatively retained. Source references from surviving commands are added transitively to reach a fixpoint. References from other deletable commands do not alone make a command necessary. Mapped generated-family references do not protect an otherwise eligible authored command; their changes are recorded separately.

A proposed deletion is accepted only after build and mandatory proof gates. Failed batches are bisected and culprits restored. A failed source build is not a kernel unsoundness finding, and a time-admission withdrawal is not proof of necessity. The source plan remains exact for authored anchors and unknown records. Mapped non-source generated appearances, disappearances and ownership changes are audit events.

Review mode retains the full root-package module layout. `report` stops with a diagnostic list; `trim --emit-patches` applies the existing declaration passes, exports per-directory diffs against the input commit, then reapplies the complete series in a private copy and gates it. A keep file seeds additional protected declarations and dependencies. The input is never edited. See [gate policy](GATE.md) for the assurance boundary.

Source-constant reference data is incomplete for elaboration: namespace-only `open` commands, notation and tactic behavior may depend on imports without recorded constant uses. The RH archive canary demonstrated this. Reference closure is an upper bound on eligibility, not a substitute for rebuilding. A target-statement check does not promise that all non-target API clients still compile.

Lines exclude blank lines and comments. LeanLean tokens use the repository counter consistently before and after a pass. Compiled records may include repeated copies of a constant in module environments; their count differs from source commands. Whole-package extraction and within-closure declaration savings have separate denominators. Measurements and historical experimental Stage 2 folding are in [RESULTS](RESULTS.md); folding is not part of this command.

## Bounded disk use

`--cache-dir` selects a stable shared cache root. Its subdirectories bind the
exact compiler pin, compiler commit, OS and architecture. Mathlib/Lake downloads
are content addressed; native readers also include their source hash. Mutable
project and dependency build workspaces stay isolated. On APFS, an exact
verified baseline can seed the next workspace by copy-on-write clone; its
identity, gate and compiled root-artifact hashes are checked first. The new
workspace still runs the complete baseline build and every kernel gate. No
writable build tree is shared between runs. Existing caches are not erased or
moved automatically. Use the same cache root for successive runs and outputs.

`--max-run-bytes` defaults to 100,000,000,000 bytes. The limit measures the maximum
observed decline in real filesystem free space from the original starting sample,
including shared-cache writes, APFS metadata and other writers on that volume.
It does not sum cloned folder sizes and is not an exclusive ownership estimate.
Other writers may therefore make a run stop early. Admissions reserve the next
step's estimated writes and the shutdown reserve; the live supervisor stops
before the limit. The starting sample and high-water mark survive `--resume`.
The existing absolute free-space floors and RSS limit remain mandatory.
`report.json` records the cap, samples, accounting rule and cache locations.

The baseline phase has its own cumulative six-hour limit (`--baseline-seconds`,
which may only reduce that limit), within the overall command budget. An
interruption does not reset the baseline clock.

Finished scratch is preserved by default. Each terminal run writes
`finished-scratch.json`, listing unpublished candidate build payload and every
protected result link. `--erase-finished-scratch` explicitly opts into deleting
that unreferenced build payload after the command finishes. It retains source,
setup state, traces, dependency caches, logs, receipts, provenance and evidence;
a surviving setup reference blocks cleanup. Free space is sampled before and
after an authorized cleanup, so shared APFS blocks are not reported as a gain.

On macOS, `--memory-gib` currently bounds owned resident memory, not anonymous
committed memory. A checker can remain below its RSS limit while macOS pages
its heap to internal swap. External TMPDIR/cache placement does not redirect
that swap. The internal free-space guard still applies. The
[cleanup audit](history/ERASE-2026-12-11.md#internal-writes) measured this on
the community-RH stock replay.
