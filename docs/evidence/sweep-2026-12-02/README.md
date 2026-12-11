# PR B full-sweep evidence

The two `*-classification/` directories contain the complete retained compiled
record/source-command mapping, artifact/source hashes, all five exclusive
bucket counts, ten examples per bucket and reproducible cached-inventory
samples. `classification.json.gz` includes every record, not just examples.
Source positions are UTF8 byte ranges converted from `.ilean` UTF16 positions.
The mapper reads retained compiled inventories and `.ilean`; no project-source
elaboration is used. Imported helpers can belong to a source command in a
module other than the module storing their compiled record.

Buckets follow conservative source-command precedence: an in-cone family first,
then attributes/wrappers, then source instances/deriving. Instance registrations
expressed as attributes stay in the attribute bucket. These are exclusive
retention reasons, not a census of the complete semantic instance registry.
Unmapped records are retained and excluded from the proposed upper bound.

`gate-invariance.json` checks the existing gate/index/replay methods, original
Native.lean, counter, core and runtime against the PR6 base. `SIGTERM.md` records
the old interruption investigation without claiming an unrecorded sender.

`results.json` and the `grh/` and `nonvanishing/` directories contain the latest independently validated
closure before/after sizes, exact plans/provenance, every rebuild outcome,
restoration reasons, gate receipts and source/inventory validation. Combined
Nonvanishing measurements include the interrupted initial attempt, explicit
checkpoint finalization, and any completed continuation. `nonvanishing-initial/`,
`nonvanishing-checkpoint/`, `nonvanishing-resumed/`, and the optional
`nonvanishing-instances/` preserve per-attempt
measurements. The latter exists only after the continuation is complete and
collected. `command-outcomes.json.gz` accounts for every original proposal,
merging per-attempt diagnostics and distinguishing accepted commands, failed
batches, unfinished isolation and bound withdrawals; its readable companion
gives named examples. `accepted-commands.md` lists all new verified removals
in plain text with baseline paths, spans and source anchors. A batch failure does not establish that every member is
individually necessary. Their raw
logs and large proof exports remain under `${HOME}/stage1-runs/sweep-1202`;
large exports are hash-referenced rather than copied into Git. The optional
`nonvanishing-resumed-classification/` contains the fresh mapping/sample against
the verified checkpoint input. The original classification remains the basis for
cumulative before/after accounting. `nonvanishing/ARTIFACT_ORIGINS.md`
identifies retained copies from earlier attempts; use each per-attempt directory
for its own trial numbering.

`disk-guard/` records the deliberate initial stop, observed post-stop floor breach,
user-enabled space recovery, and the continuation's larger shutdown reserve.
These known signals are separate from the earlier unknown task48 SIGTERM.
Each completed attempt has a `git-source-binding.json` tying every runtime file
to an exact Git version. GRH's one pre-commit sweep snapshot is included byte for
byte as `grh/runtime-sweep.py.txt`; all gate/helper files are unchanged.

`runtime_matches_current_source` describes the working tree at collection time.
Exact runtime hashes/Git bindings remain authoritative when a later control
option is added; a final source-comparison receipt records the final tree.

System/chat diagnostic snapshots and other jobs' data remain outside Git. `block-policy.json` records the original eight-hour deadline. Each `spec.json`
contains requested flags; its `job.json` records the actual arguments after the
driver clamps time to that deadline minus the finalization reserve. Use those
actual arguments to reproduce the recorded budget. Intermediate
build-valid checkpoints are never reported as accepted removals.

The main report is [STAGE1-SWEEP-2026-12-02.md](../../history/STAGE1-SWEEP-2026-12-02.md).

The seeded sample's `agrees` measure is command-range containment:
`new.start <= cached.start < cached.end <= new.end`. It allows an enclosing
atomic command to include wrappers/nested ranges; it does not test identical
byte boundaries. All sample coordinates remain available for inspection.
