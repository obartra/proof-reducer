# Stage 1 trimmer

```sh
python3 -m stage1 trim --project PROJECT --targets Thm.One,Thm.Two --out OUTPUT
python3 -m stage1 trim --project PROJECT --targets PROJECT/comparator.json --out OUTPUT --cache
```

Run on macOS or Linux with Python 3.11+. The default adapter uses official Lean 4.35.0
release identified by commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`.
The project must be trusted local build input. Its Lake and Lean configuration
can execute code while building. `--cache` runs the documented Mathlib cache
command. `--build-on-cache-failure` allows a source build if that command
fails. `--toolchain-check` writes a standalone version receipt.
For projects that document a patched dependency setup, use `--lake-update`
to run Lake's update hooks inside the copy. Use `--expect-package NAME=REV`
to verify an exact resolved package pin before building.

- **Kernel tier.** A full build, stock `leanchecker --silent --from-export`
  over the bundled `leanexport` output for the target proof closure, independent
  axiom audit and exact rendered statement comparison.
- **Full tier.** The kernel tier plus a passing stock `lake comparator` on
  the frozen challenge and solution exports. This needs Linux with working
  Bubblewrap. Run Stage 1 inside the Linux fixture image on macOS.
- `--tier auto` tries Comparator where available and reports the reason for
  kernel-only publication on unsupported hosts. `--tier kernel` explicitly
  selects the native tier. `--comparator-reason` records the reason when opting
  out. A Comparator rejection rolls back the pruned result to the verified
  baseline. The report distinguishes rejection from a capability or RSS limit.
- `--nanoda /path/to/nanoda_bin` optionally replays the same export with a
  compatible Nanoda binary and records its SHA-256. A Comparator challenge can
  also request an independent kernel through its own retained configuration.

The first verified copy lives in `work/`. A sibling candidate receives the
edits. Only the path linked by `result` is the published output. A gate failure
before baseline completion leaves the evidence and no `result`. A failed
search after the baseline produces a baseline result with the failure reason.
Use `--baseline-only` to publish the verified unpruned copy without planning
or attempting a candidate rebuild.
The source copy excludes Git metadata and generated Lake artifacts. On macOS
both copies request APFS clones with `cp -c`, with normal copying off APFS.
The work and candidate live on the internal Data volume. After populating
dependencies, the runner clears the write bits of the baseline's Lake package
tree and makes the candidate use that same tree. Build output for the root
package remains workspace-local. Packages that require writes after sealing
can cause candidate fallback. The production disk floor is 15 GB. An input tree
with symlinks or an escaping local dependency is rejected. Delete nothing from
the original, the retained baseline, or the run's evidence.

The adapter resolves Lake configuration to TOML and inventories discoverable
root-package libraries and executable roots. It builds defaults and surviving
explicit modules. Dependencies are used for import and elaboration but
excluded from deletion, size totals and source provenance. A configured
challenge stays immutable. The gate uses the exact version's bundled exporter
and Comparator against a frozen trusted export, then records the independent
axiom audit and exact rendered type comparison. Input names without a
Comparator config use the baseline theorem export as the trusted challenge.
`--scope-module MODULE` restricts the initial build to that module's Lake import
closure. Before declaration pruning, the module pass removes every discovered
root-package source module outside the target owners' import closure. This cut
uses the import graph and needs no declaration cone or source elaboration.
Unrelated importers do not protect an otherwise unused module. Each proposed
module cut receives the unchanged build, stock replay, axiom and statement gate.
Unrelated default library targets are excluded from the affected-module build.
The immutable challenge stays in the trusted baseline; the 4.34 standalone
Comparator receives a temporary challenge source copy during comparison only.

`size.json.scopes` reports `closure` (root-package sources in the target import
closure) and `whole_package`, each with `before`, `after_module_pass`,
`after_declaration_pass` and separate reductions for both passes. Files, lines
and LeanLean tokens include unbuilt source. Declaration totals are `null` when
unbuilt modules have no compiled inventory; `known_compiled_declarations` and
`modules_without_compiled_inventory` make that gap explicit. Modules and known
declarations removed in the first pass have provenance status `outside-closure`.

Only exact command spans with complete compiled ownership agreement are
eligible. The plan retains instance, syntax, scoped and initialization
commands, decorated declarations, attribute and export references, and all
unrecognized syntax. Surviving modules protect their entire import closure.
Whole-file removals are held separately on disk. Bisection groups edits by
module, then by command. The final selection receives the full gate again.
The compiled declaration inventory must agree with the planned removals before
publication. Generated names that change unexpectedly cause baseline fallback.

Each phase writes `checkpoint.json`. Each subprocess retains a receipt and
log. SIGTERM requests shutdown of the current process group with a 45-second
grace period. An interrupted subprocess restarts at its boundary. A retry
uses a new output directory. On APFS, `--seed-baseline PREVIOUS_OUTPUT`
clones the retained Lake state of an identical input and target set before
revalidating the baseline. Use a seed from an earlier trusted Stage 1 attempt.
The runner samples aggregate RSS and free space and stops at the configured
bounds. An 11 GB shutdown reserve on macOS (512 MiB on Linux) is held above the
hard 15 GB production floor. Each copy, build and proof export must also
reserve its recorded growth budget before it can start. It cannot measure unsampled resource spikes or
prevent unrelated processes from consuming the host's free space.

`--resume-verified PREVIOUS_OUTPUT` reuses a completed, unpruned, verified
baseline after checking its source manifest, toolchain, native-helper and
counter hashes and trusted exports. It preserves the previous workspace and
receipts; every new candidate receives the full selected gate. Candidate copies
include the retained root `.lake/build`, so Lake rebuilds edited modules and
their dependents. On APFS the runner uses recursive `cp -c` rather than one
copy process per file. Clone volume deltas and per-trial allocated sizes are
recorded separately; APFS sharing and concurrent host writes limit what volume
deltas say about physical allocation.

Each phase has a separate configurable budget: `--baseline-seconds`,
`--module-seconds`, `--cone-seconds`, `--plan-seconds`, `--inspect-seconds`,
`--rebuild-seconds`, `--gate-seconds` and `--search-seconds`. Nested budgets
cannot exceed their enclosing phase or the overall `--max-seconds` limit.
Incomplete source inventories propose no edits. A failed declaration pass
falls back to the already verified module cut when available.
`--reuse-cone-from PREVIOUS_OUTPUT` can resume after indexing without repeating
it. This requires `--resume-verified`, an identical source identity and compiler,
the same native helper/counter and mode, a completed hash-checked cone, and no
module cut in the indexing run. Promote an accepted module cut to a verified
baseline before indexing it for reuse. Every edited candidate still receives
the unchanged build and validity gate.
For a bounded pilot, `--max-declaration-modules N` limits source inventories to
N modules with potential deletions, starting nearest the protected target
modules in the import graph. Other modules are retained and labeled in the plan.
Reserve enough `--search-seconds` for a complete kernel replay after rebuilds;
its nested limit also bounds every candidate gate.
`--cleanup-failed-candidates` removes only this run's unpublished failed or
superseded candidate scratch. It preserves baselines, dependency caches,
receipts, logs, provenance and evidence, and writes a cleanup receipt.

## Verification and GRH

Native fixture command:

```sh
python3 -m unittest -v stage1.fixture
```

The shared fixture covers same-file dead theorems, whole and emptied modules,
notation, macros, scoped syntax, local and global simp, implicit instance
search, variables, private declarations, generated auxiliary families and
bisect-and-restore. A separate failing baseline must stop without publishing.
The fixture asserts exact declaration and module dispositions. On macOS ARM 64,
the five-test Lean 4.35.0 tier took 39.25 s. The trim took 37.52 s and the
failed-baseline case took 1.72 s. The native helper typechecked in 1.52 s and
the bundled Nanoda replayed the trimmed fixture export in 0.19 s. The trim
went from 3 to 2 modules, 65 to 25 declarations and 261 to 173 LeanLean tokens.
The stock kernel replay and exact statement checks passed.

The baseline and candidate reported 340 KiB and 288 KiB allocated through
`du`. APFS free-space samples around the candidate clone differed by 0 to
92 KiB over two runs. Those are host-wide point samples and exclude later
copy-on-write rebuilds. Gate and decision evidence occupied 620 KiB.

Run the full tier on Linux, including inside Docker Desktop on macOS:

```sh
docker build --file stage1/Dockerfile --tag proof-reducer-stage1:lean-4.35.0 .
docker run --memory 36g \
  --mount "type=bind,source=$PWD,target=/src,readonly" \
  proof-reducer-stage1:lean-4.35.0
```

The image uses a pinned Debian manifest and package snapshot and verifies the
official Lean archive hash. The archive supplies both Comparator and the export
program. The fixture asserts a full-tier receipt, so Docker hosts that block
Bubblewrap namespaces fail the full test instead of silently reporting success.

`grh-readable.json` retains the early Mac kernel proposal and historical disk
projection. Rebind its paths and resource assumptions before reuse. The
December 1 work block has explicit user authorization for both retained-project
kernel trims at $0, with a 15 GB free-space floor, 36 GiB aggregate job RSS and
no allocated-size cap. Current approvals, retained paths and measured results
are in the work log and
handoff. Large-project GRH Comparator runs remain
excluded because upstream calls for about 64 GB and Linux; the small full-tier
CI fixtures are separate. See the [upstream instructions](https://github.com/lsernau/grh-lean/blob/72fead1/grh/README.md).

## Generated-family relaxation

Generated-family relaxation is opt-in on a retained reference run:
`reference-prune --finish-class-a --only-class A --relax-generated-family`.
It removes only the three conditional generated-realization edge kinds from the
frozen syntactic graph. All source references and retention anchors remain.
The first cohort excludes previously withdrawn A commands; use
`--retry-retained-a` for that separate cohort, after accepting any new result.
`--classify-only` validates the retained inputs and writes the new classes and
the indexed ledger of dropped edges without copying or building a candidate.
The ledger distinguishes the all-live A/B/C partition from the source-closed
cohort available while all other commands survive. Lines and tokens use the
original immutable command spans. Already removed commands are excluded.

Use `--proposal-ids FILE` to bind a smaller cohort to a frozen graph. Its JSON
contains `schema: 1`, `frozen_reference_sha256` (the SHA-256 of
`references.json.gz`) and unique integer `command_ids`. Excluded commands remain
surviving source anchors. The selection file is hash-bound through publication;
it cannot widen source eligibility. A repeated, identical batch with a recorded
successful build and exact inventory failure can reuse that rejection during
bisection. Successful results and incomplete trials are never cached; publication
always requires a fresh complete gate.

The optional `--retry-lexical --proposal-ids FILE` probes only the named cohort's
unresolved lexical edges. Resolved source references and every other retention
rule remain. Use it separately from `--retry-retained-a`; the gate restores a
failed proposal. Its ledger records each discarded edge and the explicit IDs.

The generated copies assigned to a deleted source command are included in its
existing compiled-key removal plan. No generated name, module occurrence or
canonical owner is exempt from the unchanged inventory check, frozen cone or
complete kernel gate. A failed trial preserves its source plan, exact inventory
differences or compiler diagnostics; group-level failures do not establish
individual necessity. A command with a cone-owned generated helper remains
ineligible. Bisection starts only after an actual failed candidate.

## Expected generated inventory

Add `--expected-generated-inventory` to the retained reference command to use a
finite expected-helper allowance. Add `--all-relaxed-a` to consider the complete
canonical A fixpoint, including previously retained A commands, as one cohort.
Both flags require `--relax-generated-family --finish-class-a --only-class A`.

Before each build, the runner records the exact baseline helper keys and module
occurrences belonging to deleted source declarations. Recognized congruence,
equation, match/proof and auxiliary suffixes must have a unique mapped deleted
source ancestor; separately authored commands and cone-owned families cannot
become optional helpers. Candidate output is never matched against a wildcard.
An existing listed copy may disappear, and its canonical owner may move to an
existing surviving copy. New keys, new occurrences, inconsistent owners and all
changes outside the finite allowance fail. Unknown families remain exact-plan
only. This policy does not excuse a retained definition's helper merely because
one of its caller proofs was deleted.

Every trial binds the allowance written before building, the fresh compiled
inventory and the check receipt. Published plans use `expected-generated-v1`;
resuming one recomputes its allowance from the original frozen source mapping
and rechecks the recorded actual inventory. Provenance records actual removed
copies and owner changes; size totals count the actual compiled records.
Read-only cone accounting also loads and verifies this actual inventory instead
of assuming that every generated key named by the source plan disappeared.
Build-only checkpoints remain unpublished. Stock kernel replay, the axiom audit
and exact target statement/owner comparison are unchanged and mandatory.

## Stream a dependency cone

For a retained large project, `--closure-copy --isolate-packages` omits all
outside-closure root-package modules before copying source. It APFS-clones the
warm `.lake/build` unchanged, including `*.setup.json`, and gives the candidate
its own dependency clone. Neither retained sources nor retained build-state
permissions are changed. Dangling dependency links are omitted from the new
copy, and live links that escape the dependency tree are rejected.

`--minimum-free-bytes` can raise the default 15 GB production floor. Set
`STAGE1_MIN_FREE_BYTES=15000000000` to apply the raised floor to fixtures and
all nested drivers as well. The Mac runner stops with a further 11 GB reserve; Linux holds 512 MiB.
Directory allocation counts APFS clone blocks repeatedly; use the recorded
volume-free-space deltas to assess physical disk use. The December 1 work block
has a 15 GB volume-free-space floor and no allocated-size cap.
File, line and token totals count each physical source path once when Lake
exposes it through multiple library module names. Compiled declaration counts
and provenance retain their module identities.

The default `--cone auto` selects stream mode above 256 root-package modules
in the target import closure; configure that count with `--stream-threshold`.
Small projects and fixtures retain import mode. Override with `--cone import`
or `--cone stream`. Stream mode reads compiled module-data parts in bounded Lean
subprocesses and stores owners and edges in SQLite. The index commits each
completed module and checkpoints the frontier in batches. The selected
cone mode changes dependency traversal. The validity audit and source
mapping still load their usual compiled environments.
Set `STAGE1_STREAM_CACHE` to an internal cache directory to reuse the
compiled reader keyed by Lean commit, platform and helper source hash.
Reader batches are gzipped and SQLite edges compressed by default; set
`STAGE1_STREAM_COMPACT=0` to disable compression. The process writes compressed
batch files directly, and cone and ownership results use the same schema.
The streaming receipt separates compilation, reader subprocesses, SQLite
ingestion, frontier traversal and final serialization. Bounded bulk inserts
and frontier reads reduce Python/SQLite round trips without changing the
canonical ownership rule or module/chunk checkpoint boundaries.

The compiled streaming reader now uses the measured 256-module / 384-MiB input
bounds, with Python request batches of 256. On the retained GRH index this
reduced launches from 98 to 49 and steady index time from 416.113 to 269.446
seconds (35.25%), with 1.99 GiB peak child RSS. `reader.py` derives exactly the
two changed constants from the original native helper; its source hash is the
compiled-reader cache key and appears in `stream-reader-identity.json`. The
audit/parser helper stays byte-identical, so verified baseline and cone reuse
does not require a new baseline build or a relaxed identity check. CI compares
streamed and imported declaration keys and owners on both supported Lean pins.

## Account for retained declarations and opt in to probes

Use the retained unpruned closure baseline, its completed stream cone, and the
published accepted run. This command reads existing source and evidence only:

```sh
python3 -m stage1.audit --retained CLOSED_BASELINE --cone-run INDEX_RUN \
  --published ACCEPTED_RUN --inventory-from ACCEPTED_RUN --out AUDIT_OUTPUT
```

`summary.json` partitions outside-cone root-package declaration records by the
actual planner's first blocking reason. It includes ten examples per bucket
(all available if fewer), separate unique-name counts, and the dependency-wide
cone total. `declarations.json.gz` contains every classified record. An
uninspected module is labeled with its planning limit, not guessed to be an
instance or decorated declaration. Module-level ownership failures precede
syntax checks, so zero in a later syntax bucket does not mean that syntax is
absent. The whole-module import rule preserves imported files, including empty
files; it does not prevent deleting declaration spans inside them.

If kept outside-cone records exceed 1% of the closure, an explicit experimental
probe can try commands the conservative plan retained:

```sh
python3 -m stage1 probe --resume-verified CLOSED_BASELINE \
  --accepted-run ACCEPTED_RUN --reuse-cone-from INDEX_RUN \
  --inventory-from INVENTORIED_RUN --targets TARGETS_OR_CONFIG --out PROBE_OUTPUT \
  --max-seconds 18000 --rebuild-seconds 1200 --gate-seconds 2700 \
  --max-probes-per-bucket 4 --max-trials 32 --minimum-free-bytes 15000000000 \
  --max-affected-modules 64 --inspect-modules 16 --plan-seconds 1200
```

For scoped Nonvanishing add `--scope-module OAI.NumberTheory.DirichletL.Nonvanishing
--fresh-kernel-replay`. No baseline build occurs. Successful existing command
inventories require the identical source, compiler and helper identity.
The probe can inspect up to 16 additional modules, ordered by the transitive
count of local rebuild dependents and capped at 64 affected modules. This
avoids target-distance ties through large import hubs. Only inventoried command
spans can be probed; this is a bounded experiment, not an exhaustive source sweep.
A uniquely owned compiled family may be mapped
to its command through its longest named ancestor when re-elaboration renamed
generated auxiliaries. Ambiguous/orphan/overlapping spans and shared owners
remain ineligible. A family containing any cone key cannot be deleted.

Probes run bucket by bucket, instances last, bisecting module and command
batches on failure. This initial probe mode supports retained kernel-tier
results; it rejects a full-tier input rather than downgrading its gate. Full
Comparator validation remains available in the ordinary trim path. Every
accepted probe bucket passes the unchanged build, stock kernel replay,
axiom/statement checks and exact compiled-inventory check.
A new warm APFS candidate is cloned from the last
verified output for each bucket; failed later trials never replace it. The
runner reserves a full gate before starting another bucket and records skipped
work, restorations, accepted counts per bucket, RSS and volume free space.
Only failed candidate scratch is cleaned, preserving setup state and evidence.
The default probe floor is 15 GB, with the additional shutdown reserve;
an explicit floor cannot be below `STAGE1_MIN_FREE_BYTES` (15 GB in production).
The tiny hosted Linux fixture explicitly uses that 8 GB test floor because a
standard runner has about 11 GB free after installing Lean. The retained-project
commands and local test environment keep the required 15 GB floor.
The wall limit cannot exceed 7.5 hours. Existing published removals are fixed
inputs and are reported separately from newly accepted probe removals.
After interruption, use the completed fallback run as `--accepted-run` and
`--inventory-from`, keep the original closed baseline and frozen cone, and add
`--inspect-modules 0 --buckets other,instance` to retry only those remaining
buckets. The selected buckets still follow the fixed order with instances last.

The separate `STAGE1_TEST_STREAM=1 python3 -m unittest -v stage1.fixture.StreamFixture`
tier checks exact declaration keys and module owners on the shared fixture.
The failing-baseline control has no accepted compiled cone to compare.

Render the result's provenance as standalone HTML with
`python3 -m stage1.provenance_html OUTPUT/provenance.json report.html`.

## Full compiled-range sweep (opt-in)

`classify` reads the retained compiled declaration inventory, frozen cone and
`.ilean` declaration ranges. It does not elaborate project source or rebuild a
baseline. It groups nested ranges, includes contiguous `... in` command
wrappers, converts LSP UTF-16 coordinates to UTF-8 byte offsets, and maps
generated helpers to a unique source ancestor. Imported equation/simp helpers
use their defining command, rather than foreign-file coordinates copied into
the module realizing the helper. Missing or ambiguous bindings stay unmapped.

```sh
python3 -m stage1 classify --resume-verified CLOSED_BASELINE \
  --accepted-run ACCEPTED_RUN --reuse-cone-from FROZEN_CONE_RUN \
  --inventory-from CACHED_INVENTORY_RUN --inventory-from ACCEPTED_RUN \
  --targets TARGETS_OR_CONFIG --out CLASSIFICATION \
  --minimum-free-bytes 15000000000

python3 -m stage1 sweep --resume-verified CLOSED_BASELINE \
  --accepted-run ACCEPTED_RUN --reuse-cone-from FROZEN_CONE_RUN \
  --classification CLASSIFICATION --targets TARGETS_OR_CONFIG --out SWEEP \
  --max-seconds 10800 --max-rebuilds 128 --rebuild-seconds 1800 \
  --final-rebuild-seconds 1800 --gate-seconds 2700 \
  --minimum-free-bytes 15000000000
```

For Nonvanishing, add `--scope-module OAI.NumberTheory.DirichletL.Nonvanishing
--fresh-kernel-replay` to both commands. A scoped build must cover every
retained root-package module. Use the original closed baseline/cone, together
with the latest verified accepted result; do not create a new baseline.

The five classification buckets are deletable ordinary source commands,
helpers of in-cone commands, instances, syntax/attributes/scoped/initialization,
and unmapped records. A command is proposed only if every mapped generated
constant is outside the cone. Decorated commands, out-of-declaration references,
wrappers, instances (including `deriving` families) and unknown syntax are
retained by the initial sweep. `summary.json` gives exact source lines and
LeanLean tokens for the proposed cut: an upper bound under this mapping and
retention policy, not a verified result or an upper bound on unmapped source.

A seeded random 200 records are compared with cached elaborated inventories;
an additional up-to-200 outside-cone sample is checked. Small cached pilots
may contain fewer than 200 outside-cone records; the report states that
population and checks every available record. Report exact agreements and
differences. Imported helper realizations and deliberately unmapped syntax can
disagree with old same-file coordinate inventories. A mismatching proposed
local-source deletion blocks the sweep. The classification is recomputed and
its artifact hashes checked before edits.

The sweep APFS-clones one warm verified candidate, including Lake build state,
then deletes **all** proposed commands at once. If that fails, it bisects
module groups in reverse import order (importing leaves first), then commands.
It finishes coarse module-group recovery before returning to command-level
failures, so one difficult file cannot consume the whole cap first. Commands
inside failed files are tried from later source positions toward earlier ones.
Each rebuild and failure is logged. Recovery subsets receive the exact compiled
inventory check; only a final combined build, exact statement/owner/axiom audit
and unchanged complete kernel replay permit publication. Time/rebuild bounds
reserve the final rebuild, up to 600 s for inventory, the kernel gate and 120 s for
reporting; unfinished subsets remain unpublished. A failed or
interrupted candidate falls back to the previous independent verified result.

`build_capture.py` stops remaining independent Lake work after a definite fatal
compiler error and returns failure. Successful builds run to completion. It
forwards external signals to its owned child group, reaps it, and propagates
the signal rather than treating it as a deletion culprit. Unrequested signals
stop automatic bisection/dispatch; the verified fallback and signal receipt
remain. The build-control source hash is included in the run's versions. A permission
denial during post-exit group cleanup is ignored only after the process table
confirms no living group member; live or unknown groups remain an error.

`--instances` adds an optional separate final phase, cloned from the verified
ordinary result and using the same restoration/gate rules. It requires remaining
time, rebuilds and disk. `--instances-only` starts just that optional phase from
an already verified accepted input, without repeating the ordinary search.
Regenerate classification against that exact input first. It cannot be combined
with `--instances` or checkpoint finalization. The same rebuild, inventory,
restore and full kernel gate apply. Full-sweep plans use `compiled_family_coverage: global-key`
so removed generated records in importing modules are counted without inventing
source spans there. Resume those outputs with `sweep`, not the legacy bounded
`probe`. Gate code and `Native.lean` are unchanged. Only this run's unpublished
failed-candidate scratch is auto-cleaned; receipts, logs, setup state, retained
inputs, published candidates and caches are preserved.

After a stop whose cause is understood, `--finalize-checkpoint-from STOPPED_RUN`
can finalize only its saved ordinary `accepted_build_only` subset. Keep the same
original retained baseline, accepted input, classification and frozen cone.
The previous run must be complete, its identities must match, and every saved
edit must exactly match a classified proposal. The subset receives a new warm
clone, rebuild, exact inventory and complete kernel gate; a checkpoint is never
reused as proof evidence. Use `--max-rebuilds 1` and reserve enough time for the
full gate. This mode cannot start an instance search. It does not automatically
restart a signaled run, and a failed finalization retains the verified input.

The default free-space floor is 15 GB; explicit lower configured test floors
are reserved for tiny hosted fixtures, as in probe mode. The retained-project
commands above request that floor. After a recorded post-stop host-wide floor
breach, the December 2 continuation added a 26 GB stop threshold to allow an
11 GB shutdown reserve. Other processes can still consume host free space.
See [the measured run report](../docs/history/STAGE1-SWEEP-2026-12-02.md) and
[project evidence](../docs/evidence/sweep-2026-12-02) for details.

## Later adapters

Lean 4.34.0-rc2 is supported for `report` and kernel-tier `trim` on the
development branch after v0.6.0. The compiler commit is
`6a10ac8c22beadecabdbb0919c2b50214762f91d`. Stock replay checks selected
root modules. Scoped runs can request fresh replay of their imports.
The standalone Comparator for Lean 4.34.1 cannot be used with this pin.

The Lean 4.34.1 adapter uses stock module replay and keeps standalone
Comparator on the Linux CI path. For a scoped build,
`--fresh-kernel-replay` asks the stock checker to replay the solution module
and its imported constants into an empty kernel environment. The exact
upstream pins, compatibility observations, and Nonvanishing preflight are in
[the Lean 4.34.1 handoff](../docs/history/STAGE1-LEAN434.md).

Lean 4.33.1 is pinned to `819816b2e0a3bf405af45ae5c7af2491d8f5bee6`.
Its adapter uses the same stock module replay, axiom audit and exact statement
comparison as 4.34.1; scoped fresh replay is supported. It refuses full tier:
the standalone Comparator repository lists a 4.33.0 tag and no 4.33.1 tag.
`STAGE1_TEST_ARCHIVE_NATIVE=1 python3 -m unittest -v
stage 1.test_archive.ArchiveNativeFixtures` exercises a module cut and checks
that statement changes and extra axioms are rejected.

`python3 -m stage1.archive` supplies resumable `copy`, `verify`, `reader`,
`imports`, and `measure` operations for the original archive. It requires
`STAGE1_EXTERNAL_VOLUME` and `STAGE1_EXTERNAL_UUID`; both the internal 15 GB
and external 60 GB floors retain the 11 GB shutdown reserve. Copy checkpoints
contain per-file SHA-256 values; verification compares them with the retained
cache and original-source receipts. `ArchiveReader.lean` opens individual
compiled files in batches of at most 256 modules / 384 MiB and records only
imports and compiled-record counts. It never imports `Main`. Its output is
measurement data, not kernel evidence. The source metric is the unchanged
LeanLean counter; closure numbers cover root-package sources only.

See [the archive run report](../docs/history/STAGE1-RH-ARCHIVE-2026-12-07.md) for pins,
resource measurements, checkpoints and the exact resume command.

`python3 -m stage1.archive_cone` adds a checkpointed declaration-dependency
measurement over the frozen compiled import graph. The scheduled reader uses
the same dependency/family loop and canonical-owner resolver as the trimmer,
with per-module commits and a disk-backed target frontier. The report separates
import closure from modules owning reachable declarations; the latter does not
authorize deleting imports or source commands. No original `Main` environment
is imported by either measurement.

`python3 -m stage1.archive_kernel` checkpoints calls to the pinned stock
`LeanChecker.replayFromImports` function in dependency order. Completed markers
must be an ordered prefix of the requested batch, and module hashes must match
the retained baseline receipt. This is partial kernel evidence; its status
never claims a complete gate. Build freshness, target axiom audits and exact
statement comparison remain mandatory.
New chunks write flushed marker sidecars outside #eval’s captured output stream;
completed prefixes survive a controlled stop. Sources, ordinary output and
markers remain separate hash-bound evidence. Old completed receipts retain
their original known script format.
The archive driver checks both calendar and monotonic deadlines, so a wake or
forward clock change cannot extend the block. The archive report records the
reboot recovery audit and the frozen resume script.

## Archive import-module pass (checkpointed)

`python3 -m stage 1.archive_modules --project CACHE --baseline-run MEASUREMENT_RUN
--out CLASSIFICATION` classifies the frozen outside-owner set without elaboration.
A excludes direct non-aggregator in-cone importers; B includes them. An executable
A fixpoint also retains dependencies of surviving source modules. Only strict
pure aggregators may have import lines edited. Removing an import bridge splices
its surviving dependency frontier into its callers, preserving every other
reachable module. Registration flags are lexical warnings; gates remain required.

`python3 -m stage1.archive_cut OPERATION` checkpoints `plan`, `emit`, `build`,
`source-check`, `replay`, `audit` and `coverage`. Supply `--baseline-run`,
`--source`, `--project`, `--classification`, `--cohort`, `--toolchain`, and `--out`.
Project and records must be separate, guarded external paths disjoint from inputs.
`emit` APFS-clones the verified built cache and records every planned deletion and
header edit. `build` compiles only affected modules with exact package/library
options and a minimal ModuleSetup, avoiding a transitive Lake setup forest.
`--seconds` bounds the operation; `--step-seconds` independently bounds each
module build and each target audit (default 1,200 s, range 60–7,200 s). Archive
cut jobs stop at 32 GiB RSS to retain headroom below the 36 GiB production limit.

`source-check` rejects any unplanned source/config/link change against the verified
copy manifest. Archive audit processes use a SHA-bound copy of the native
helper with `leakEnv := true`, the stock process-lifetime import policy, to avoid
repeated environment-sharing walks during interpreted extension initialization.
All axiom/statement code remains identical; the native fixture compares outputs
and still rejects a forbidden axiom. `replay` uses pinned stock LeanChecker on rebuilt modules; `audit`
keeps stock axiom collection and exact elaborated target statements. `coverage`
requires matching compiled hashes and valid stock replay receipts for unchanged
proof-owner-cone modules, plus fresh receipts for every rebuilt module. Removed
modules need no receipts. These operations remain component checkpoints.
`python3 -m stage1.archive_tiers` publishes completed rebuilt checks with the
explicit `rebuilt-kernel` label while baseline coverage is pending, then upgrades
to accepted `kernel` only when required coverage is complete with zero mismatches.
`python3 -m stage1.archive_parallel` runs checkpointed, aggregate-memory-guarded
workers; setting control `workers` to zero drains and releases the heavy lock.
The archive-specific [gate specification](../docs/history/STAGE1-ARCHIVE-GATE.md) defines
the required set, provenance and automatic upgrade. Other project gates do not
change.
Do not treat emitted source or a successful rebuild as a retained verified result.
See [the module-pass report](../docs/history/STAGE1-RH-ARCHIVE-2026-12-08.md) for exact
commands, measured versus projected counts, budgets and resume state.

## Reference-aware pruning (opt-in, stacked on the full sweep)

`reference-classify` reads the original sweep classification and immutable
`.ilean` files. It neither elaborates source nor rebuilds a baseline. The original
415 GRH / 6,571 Nonvanishing proposals remain the accounting universe; commands
already removed by the sweep are marked separately. A greatest fixpoint finds
commands with no surviving consumers (A). Surviving references exclusively in
recognized tactic hints produce B; term, attribute, ambiguous lexical and other
consumers produce C. A lexical safety scan supplements elaboration references,
so an unrecorded identifier in syntax cannot silently prove absence. Lexical
homonyms are possible references, not claimed resolved constant uses.

```sh
python3 -m stage1 reference-classify --resume-verified CLOSED_BASELINE \
  --accepted-run SWEEP_RESULT --reuse-cone-from FROZEN_CONE \
  --original-classification ORIGINAL_SWEEP_CLASSIFICATION \
  --sweep-run PREVIOUS_SWEEP --targets TARGETS_OR_CONFIG --out REFERENCE_GRAPH

python3 -m stage1 reference-prune --resume-verified CLOSED_BASELINE \
  --accepted-run SWEEP_RESULT --reuse-cone-from FROZEN_CONE \
  --references REFERENCE_GRAPH --targets TARGETS_OR_CONFIG --out REFERENCE_RESULT \
  --max-seconds 12600 --max-rebuilds 48 --rebuild-seconds 3600 \
  --final-rebuild-seconds 1800 --gate-seconds 2700
```

`--reuse-phase-workspace` preserves an immutable full-gate A copy and keeps the
private build path for B. This avoids rewriting large path-dependent Lake setup
files for a second candidate path. `--working-candidate STOPPED_RUN/A/candidate`
can resume a completed stopped run's private partial build, only when its entire
source manifest exactly matches the all-A plan and it is neither a baseline nor
a published result. Its artifacts supply no proof trust: the complete ordinary
build, inventory and fresh kernel gate still run. `--inventory-seconds`,
`--class-a-seconds`, `--build-growth-bytes` and `--hint-build-growth-bytes` bound
or admit the individual steps using measured project costs.

`--clone-identical-exports` creates a new copy-on-write export file and verifies
every byte of fresh exporter stdout against its final file. Only differing
blocks are written; the unchanged stock checker then checks that complete file.
It never substitutes cached output for running the exporter, replaces prior
evidence or erases a duplicate afterwards. A SHA-bound capture receipt records
the actual exporter command, fresh length/hash and changed block bytes. Linux
fixtures exercise the same verifier with an ordinary seed copy.

For Nonvanishing, add `--scope-module OAI.NumberTheory.DirichletL.Nonvanishing
--fresh-kernel-replay` to both commands. Multiple `--sweep-run` inputs can supply
prior failure evidence. A generated-helper barrier is admitted only when an
exact-inventory passing control differs by precisely one deletion from a failed
trial that changes surviving `congr_simp` realization. This is contextual
conservative retention, not a claim that every failed batch member is necessary.

The classifier also records potential source creators of frozen generated
families: a lazy equation/congruence helper can be realized in a caller's module
rather than in its definition's source command. The creator dependency is
conditional on that owning command surviving. Known inventory-unstable module
groups are retained conservatively, without claiming every member necessary.
These compiled-environment constraints are named C/other in the evidence. The
parser covers actual compiled reference consumers, with explicit term, hint,
attribute and named other positions; unresolved lexical bindings remain possible
references, not resolved uses.

When an A command is restored, its transitive source/generation dependencies are
restored too. A non-closed bisection proposal is rejected from the frozen graph
without a rebuild; inventory module partitions propagate that closure before
trying another complete gate.

A is attempted all at once with the unchanged compiled inventory, target/axiom
audit and full stock kernel replay. Failure alone enables module/command
bisection. B uses importing-leaf module groups (at most 64 modules per batch,
configurable with `--batch-modules`). Every B trial removes a declaration and
its referring hint entries atomically and receives the same full gate. A failing
hint is restored with its declaration. Each passing B selection is preserved in an immutable warm copy before another
trial mutates the working candidate. The last accepted combined selection
already has a full gate; build-only checkpoints are never published.
Class A uses at most 60% of the run budget by default (`--class-a-seconds`
overrides it), so a failed isolation search leaves a separate budget for B.

For a verified reference result with class A commands withdrawn for space or
time, opt in to source-closed, footprint-bounded batches:

```sh
python3 -m stage1 reference-prune --resume-verified CLOSED_BASELINE \
  --accepted-run VERIFIED_REFERENCE_RESULT --reuse-cone-from FROZEN_CONE \
  --references FROZEN_REFERENCE_GRAPH --targets TARGETS_OR_CONFIG \
  --out NEW_RESULT --only-class A --finish-class-a \
  --build-growth-bytes 4000000000 --a-affected-module-limit 640 \
  --reuse-phase-workspace --max-seconds 12600 --max-rebuilds 48 \
  --rebuild-seconds 3600 --final-rebuild-seconds 3600 --gate-seconds 1500
```

The example limits describe the measured Nonvanishing continuation, not universal
project defaults. Supply the scope/replay flags above for that project. The
accepted input must be an independently verified descendant of the graph's exact
original source plan. Its changes must be exact mapped deletions, with the same
baseline, cone and retained hint plan. The frozen graph is checked against its
original ancestor; it is not silently regenerated against the descendant.

This mode uses one private warm candidate. It selects source-closed module groups
in importing-leaf order, accounting for generated-family dependencies and any
previously restored caller. Each batch budgets the affected modules' existing
root artifacts and source, plus 25%, 64 KiB per module and 64 MiB metadata.
Missing initial artifact measurements prevent admission. The available allowance
also preserves the hard free floor, shutdown reserve and a 1.5 GB finalization
margin. `--a-finalization-growth-bytes` can configure that additional margin
from measured gate/control output. It does not lower the hard floor, shutdown
reserve or any copy/build/export admission budget. The Nonvanishing continuation
uses 512 MiB against 46.3 MB of prior control/evidence files and a stock scoped
kernel replay with no large proof export. Other projects keep the default unless
their own measurements justify a change.
APFS allocated sizes are not a volume cap or a claimed space saving.
`class-a-batches.json` records estimates, selected command IDs, affected modules
and actual host free-space observations.

After a completed run built successfully but failed exact inventory, optional
`--restore-inventory-from FAILED_RUN` retains all attempted commands in the
unstable module groups, then closes their source dependencies. The failed run
must have the same baseline, reference graph and unchanged verified input plan.
Its hashed diagnostics are recorded in `inventory-recovery.json`; no unverified
source or compiled artifact is reused. Group retention does not establish
individual necessity. The retry still requires the unchanged complete gate.

Each batch requires a build and exact inventory. Failure alone starts bisection;
changed/new root build artifacts from that failed private trial are cleaned
immediately, with per-file and host-free-space receipts. Setup state, traces,
logs, caches, unchanged artifacts and all published/retained inputs stay.
Intermediate checkpoints are explicitly build-only. Only the final combined
rebuild and unchanged complete kernel gate permit publication. A stopped or
failed final gate leaves the previous verified result in place. A fresh run may
continue a completed verified descendant using a newly justified footprint
limit, without a baseline build.

Read-only class C analysis is separate from pruning:

```sh
python3 -m stage1.reference_explain --project PROJECT \
  --baseline CLOSED_BASELINE --references FROZEN_REFERENCE_GRAPH \
  --accepted-run VERIFIED_REFERENCE_RESULT --out NEW_EXPLANATION
```

This validates baseline and accepted source bytes, the accepted gate receipt and
the original compiled reference hashes. Every canonical C command is listed,
including an explicit historical row if already absent. Surviving referrers have
names, source ranges and retention reasons; edge indices resolve against the
SHA-bound frozen reference graph. Resolved uses, lexical possibilities and
conditional generated-family dependencies remain distinct. The top 20 ranking
counts distinct directly supported C source lines, not exclusive necessity.

One-rule relaxation makes that rule's non-cone source referrers eligible and then
checks their own callers to a fixpoint. It does not simply assume all those
referrers vanish. Guard-policy rows remove only the named conservative edges;
cone constants remain mandatory. The additional anchor-vanish column is an
explicit optimistic upper bound. Still-withdrawn A commands stay fixed except in
their named relaxation row. The proof-hint row assumes every authorized B hint
removal succeeds, separately from actual proof failures and restores.
All relaxation counts are hypothetical graph
results: they authorize no edits and establish no proof validity. The output
must be new and disjoint from inputs. No elaboration, rebuild or cone recomputation
runs in this analysis.

Recognized lists include `simp`, `simp only`, `simp_all`, `dsimp`,
`linarith`/`nlinarith`, `positivity`, `polyrith`, `rw`/`erw`/`simp_rw`,
`norm_num`, `field_simp`, and parenthesized `aesop (add ...)` rule clauses.
Whole compound hint entries are removed, preserving the bytes of surviving
entries. Empty optional lists collapse to the tactic; required lists and `only`
keep `[]`. The separate pinned Lean parser confirms tactic syntax and excludes declaration
signatures; it never elaborates project source. Statements and non-hint terms
are never edited. Unknown argument
grammars (including non-list `omega`/`decide` options), syntax quotations and
nested overlapping hint containers are retained. Source spelling alone does not
establish that a local function named `simp` is a tactic.

`hint-provenance.json` records every accepted edit's file, line, immutable byte
range, before/after, removed entries and source hash. `reference-results.json`
contains classes, exact closure counts before/after each pass, rebuild attempts,
wall time, sampled peak RSS and minimum free space. `plan.json` stores a replayable
hint plan; retained-plan loading validates its recognized hint boundaries again.
Use reference mode to continue a result containing hint edits; the older sweep
explicitly refuses those plans. A proof-valid hint edit can still fail the strict
inventory gate if it changes generated auxiliaries; that candidate is restored.

Disk admission checks internal-volume free space before **every copy, build and
export**. It refuses when free space is not greater than hard floor + shutdown
reserve + the step's growth budget. Normal copies budget logical bytes; APFS
clones budget metadata, rather than double-counting shared allocation. The live
supervisor stops if the actual floor plus reserve is reached. Host-volume deltas
are not an extra allocation cap; they include unrelated writers. No copy fallback can use the cheaper clone budget. The
regression uses the actual previous low sample, **9,255,538,688 bytes**, and proves
that no next copy/build/export child starts and no candidate directory is created.
The additional Mac reserve accounts for the observed post-stop swap growth;
unrelated host processes can still consume space outside Stage 1's control.

After a completed all-A space refusal that left the accepted plan unchanged,
an optional fallback can try a smaller source-closed importing-leaf prefix:

```sh
# Add to the same reference-prune inputs, using a new --out:
--space-fallback-from /path/to/completed-space-refusal \
--build-growth-bytes 6000000000 \
--fallback-module-limit 384 --fallback-affected-module-limit 1200
```

The tool verifies the refusal's baseline, frozen graph, complete checkpoint and
unchanged declaration/hint plan; it rejects an interrupted run. It estimates
rewrites from affected root build artifacts and edited source bytes, adds 25%
and metadata allowances, and closes removals over surviving source callers.
This is a prospective growth allowance, not an allocated-size cap. The chosen
prefix and every withdrawal are recorded; all accepted source still passes the
same complete gate. B also rechecks non-hint references from actual survivors:
if A was restored or limited by resources, its surviving callers cannot silently
be treated as deleted when deciding which B names are safe to probe.

Only the disposable Linux CI fixture opts into `STAGE1_DISPOSABLE_FIXTURE=1`,
with its established 8 GB test floor and small fixture growth budgets. That
profile cannot lower the production floor on macOS; retained reference commands
default to 15 GB. Tests inject disk samples rather than filling the real volume.

### Final generated inventory audit (PR G)

`reference-prune --finish-class-a --only-class A --relax-generated-family
--all-relaxed-a --audit-generated-inventory` uses the frozen source-command map.
Source declarations (including source-authored generated-looking names) and
unknown records must match the edit plan exactly. Non-anchor compiler families
mapped to their source commands, and recognized generated descendants of source
anchors, may appear, disappear or change canonical owner. This includes helpers
of retained definitions and module-private match/proof copies. Each event, its
module, name, source command, family and before/after ownership is stored in the
hash-bound inventory receipt and `provenance.json`. Unknown families remain exact.
Every candidate still requires a build, fresh kernel replay, axiom audit and exact
target statement comparison. The earlier finite `--expected-generated-inventory`
policy remains available and old publications are validated under their original
policy. Resuming a generated-audit publication requires the same opt-in.

For generated copies of definitions in dependency packages, provide
`--generated-dependency-artifacts cached-anchors.json`. The JSON is a list of
records with `module`, `source`, `ilean` and `olean` paths. For example:

```json
[{"module":"Dependency.Definitions","source":"/cache/Dependency/Definitions.lean",
  "ilean":"/cache/.lake/build/lib/lean/Dependency/Definitions.ilean",
  "olean":"/cache/.lake/build/lib/lean/Dependency/Definitions.olean"}]
```

The v2 policy freezes all three artifact hashes before the build and verifies
them again when checking and reloading the publication. It accepts a cached
source anchor only when the `.ilean` selection spells that declaration's name
in the source. Copied parent ranges do not turn generated helpers into authored
source commands. Root source anchors retain priority. Dependency helpers carry
their source name and the hash-bound dependency module evidence; they have no
root-package command ID. The v1 policy remains reproducible without this input.

Finish mode can reuse `--working-candidate /stopped/run/A/candidate` after a
completed, unpublished attempt. Its baseline identity, frozen references and
every source byte must match the new all-A plan. Missing or partially restored
source/config payload must first be reconstructed from the retained input and
the exact frozen plan; a missing source tree is refused. No cached proof is
trusted. The retry still rebuilds and runs the full kernel gate.

A same-path retry freezes every root `.setup.json` hash. Its write forecast
uses the retained verified input as a complete size basis for missing payload,
excludes setup bytes only because their contents and paths remain unchanged,
and includes 25% plus metadata headroom. It checks every setup hash before and
after each build; a change rejects the candidate and the forecast assumption.
A clone whose setup paths still point at its origin fails this check. No setup
file is erased. The 15 GB floor, shutdown reserve and 36 GiB RSS limit remain.

The same-path setup discount is experimental. The Nonvanishing A4 rebuild
completed but changed setup byte hashes, so this guard rejected it before
inventory and kernel replay. The final A5 run uses the standard APFS clone
forecast, including setup writes. Use the standard forecast when setup stability
has not been established; a passing small fixture does not establish it for a
large workspace. The hard floor and outer shutdown guard apply in either mode.

## Public CI

The public workflow runs five independent jobs: pure checks, kernel fixtures on
Lean 4.35.0, 4.34.1 and 4.33.0-rc2, and the full tier. Each job has a 60-minute
limit. The full-tier job checks the 4.35.0 stock Comparator and the pinned
4.34.1 standalone Comparator with a separate trusted challenge. A kernel job's
failure does not skip another compiler's results.

Official toolchain archives are cached by OS, architecture, compiler version
and SHA-256; their checksum is verified on every restore before extraction.
Mathlib downloads and compiled stream readers have a separate cache keyed by
compiler, dependency manifests and reader source. The tiny fixtures do not
require Mathlib, so its download cache can remain empty. Full SDK trees and
fixture workspaces are not cached. These jobs use standard public Ubuntu
runners; private development CI remains disabled.
