# Stage 2 measurement and source transforms

The S1 measurement path reads retained sources, `.ilean` ranges/references, and compiled module data.
It does not invoke Lake, import a project environment for elaboration, edit a
project, or apply a transform. Only the standalone reader is compiled, against
its matching installed Lean toolchain. `vendor/` contains byte-exact copies of
`Normalize.lean` and the independent alpha checker; provenance is in the report.

Python 3.13 is required. From this worktree, use a fresh output directory:

```sh
export STAGE2_RUN_ROOT="$HOME/stage2-runs/measure-reproduction"
mkdir -p "$STAGE2_RUN_ROOT"
python3.13 stage2/prepare.py
python3.13 stage2/aliases.py
python3.13 stage2/run.py build 4.34.1
python3.13 stage2/run.py build 4.35.0
python3.13 stage2/run.py nonvanishing
python3.13 stage2/run.py grh
for project in nonvanishing grh; do
  python3.13 stage2/run.py exec "analyze-$project" python3.13 stage2/analyze.py "$project"
  python3.13 stage2/run.py "$project" external "$STAGE2_RUN_ROOT/$project/external-request.json"
  python3.13 stage2/run.py "$project" alpha "$STAGE2_RUN_ROOT/$project/alpha-request.json"
  python3.13 stage2/run.py exec "finish-$project" python3.13 stage2/finish.py "$project"
done
python3.13 -m unittest stage2.test_measure
python3.13 stage2/run.py exec audit python3.13 stage2/audit.py
```

Paths to current links, frozen Stage 1 import databases and installed toolchains
are explicit in `prepare.py`, `analyze.py`, and `run.py`. Reproduce the pinned
results in `docs/history/STAGE2-MEASURE.md`, rather than a newer current link. `audit.py`
exports evidence to the dated repository directory; use a separate worktree for
a reproduction so that published evidence is preserved.

The controller admits work only above 28 GB free, stops at 27 GB (a reserve above
the 15 GB hard floor), limits aggregate RSS to 36 GiB, serializes jobs with a lock,
and writes receipts. Full reads are checkpointed in small module batches. Keep
raw outputs and receipts. Neither output resumption nor the measurement itself
runs project rebuilds. Normalization has the vendored 100,000-expanded-node and
1,024-depth limits; failures are reported, not treated as distinct statements.

See the report for metric definitions, scope gaps and the distinction between
header/proof budgets and validated net savings. `finish.py` independently checks
50 randomly selected duplicate clusters, or all clusters when fewer exist, and
runs a different-constant negative control for each.

## S2 folding and wrappers

`folding.py` makes exact UTF-8 byte plans against a frozen S1 source inventory.
It accepts a fully applied single-use source lemma only when source binders and
compiled binders agree. The current implementation requires the same source
module and logical namespace, with no intervening lexical/instance boundary.
Partial or context-dependent applications, statement uses, targets, retained
attributes and unsupported implicit expressions are held. Identical caller
locals are reused; renamed parameters use hygienic aliases and fresh captures.
An inferred use can use a term-level typed `have`, without changing the caller's
signature. These conservative limits are reported, not counted as savings.

`wrappers.py` requires both a Normalize statement match and independent raw
alpha equality before proposing an identical-statement alias.
Computational definitions must additionally have a monomorphic identity eta body,
with matching binder names and structurally alpha-equal types. The native reader
certifies these conditions against frozen compiled artifacts before expanding
only planned aliases in non-target caller types. Implicit/instance binder
annotations and ordered universe parameters remain exact. Targets retain the
unchanged statement gate. Every rewritten
reference must resolve to the intended callee in the rebuilt `.ilean` data.
Wrapper chains, overlapping edits and unmapped compiled users are held.
Wrapper batches are ordered by the import fan-out of all edited source modules,
including referrers, before disk/time splitting.

`transaction.py` clones a retained **built** workspace with APFS `cp -c`; it never
builds the baseline. Each candidate must pass all of:

1. Exact full-package source manifest against the frozen byte plan.
2. Incremental closure build and exact planned source inventory; compiler helpers
   are recorded under the existing generated-inventory audit policy.
3. Exact compiled type and ordered universe parameters for every modified caller.
4. The unchanged target kernel replay, axiom audit and exact statement gate.

Admission includes affected artifact writes, setup state and finalization space,
above a 15 GB floor plus an 11 GB shutdown reserve. The outer supervisor stops at
27 GB free or 36 GiB aggregate RSS. Two Lean threads and one shared heavy-job lock
apply. A finished unpublished candidate's private workspace (including private dependency
clones) is erased only after compiler quiescence and a reference audit of protected
links and setup state. Records and cache children move outside the workspace;
shared dependency/helper caches remain protected. Symlink targets are never erased. A gate-passing result has a publication receipt and is
never cleaned by this path. Host free space is recorded around every cleanup.

The December 5 controllers are explicitly pinned to their local run root.
`launch.py` freezes `STAGE2_DEADLINE_UTC` (timezone required), defaulting to eight
hours from launch and refusing a longer window. They are **not** a generic command
to run on newer results.
For a reproduction, use a fresh run root, the report's exact input pins, a fresh
deadline, and the same two pinned toolchains. Freeze source/compiled bindings,
run `prepare_folds`, obtain application metadata with `read_calls`, and run
`select_folds` before launching a pilot. `launch.py` freezes controller sources
and reader binaries into each job's runtime before starting its supervisor.
`pilot.py` keeps its original 100-command cohort through typed retries/restores;
`batches.py` admits scaling only after positive measured savings and fewer than
20% ultimately restored pilot commands after all fallback forms. Compiler retries
are reported separately. Scaling also requires positive net savings and measured
compiler rebuild time per newly accepted fold within twice the pilot median.
`costs.py` allocates each shared rebuild wall time proportionally to logged
built/failed module durations, then among finally accepted folds whose import
fan-out reaches each module. Unlogged work and modules caused only by restored
folds are shared across active finally accepted folds. All compiler time,
including retries and failed attempts, is charged. Scaling gets a compiler-time
budget from that limit and withholds publication if final restores or costs
exceed the guards. Restarted scaling controllers also charge all earlier scaling
build receipts; a failed controller cannot reset that allowance. Failed batch builds are bisected, with their build
output cleaned before the next attempt. Full raw plans, logs and gate receipts
remain under the run root; the report links the compact repository evidence.

Setup writes initially use the whole-package fallback budget. `setup_budget.py`
can refine that after authenticating every setup's bytes and import-artifact
paths: it reserves the measured payload, every positive path-prefix expansion,
and 32 KiB per setup. Unsupported plugins/dynlibs or path formats refuse this
refinement. The 25% rebuilt-artifact margin, floor and shutdown reserve remain.
A published completed build with no setup writes outside its affected set can
calibrate subsequent warm builds to the affected-set estimate.

Compiler failures may be repaired **inside one ongoing attempt**, after proving
its compilers stopped. Every round freezes its source plan, inventory allowance
and diagnostics. Only changed files are rewritten, including exact restoration
of commands that fail or save no tokens. A failed typed form is restored; an
already published transform cannot be altered by repair. The attempt's complete
gate applies to the final byte plan. Once the attempt finishes unpublished, its
build workspace is cleaned before a new attempt starts. This keeps at most one
active build workspace while retaining incremental compilation during repair.

Portable native controls are also included in both pinned compiler CI jobs,
without adding runner jobs or raising the 22-minute workflow timeout total:

```sh
STAGE2_TEST_NATIVE=1 python3.13 -m unittest -v stage2.test_native
```

Select the matching pinned Lean on `PATH`. This compiles only the standalone
reader and Init-only fixtures, then runs fresh stock kernel replay. It checks
binder/instance annotations, alpha-renamed binders, universe order, planned
computational alias expansion and body/binder/universe rejection, and the four
rendered-fold cases, including a multi-line `let` statement in an inferred local
`have`. Typed fallbacks dedent the raw statement before stripping whitespace and
give multi-line annotations their own parenthesized layout block. Fixture sources
and receipts remain in the printed scratch
directory. Mac runs keep the 15 GB floor; only the existing disposable Linux CI
profile uses its separately declared 8 GB floor. The live project controllers
always use the production Mac floor and 36 GiB limit.

The continuation groups scaling folds by module, low fan-out first. Nonvanishing
batches contain 100–200 folds. GRH may submit its complete smaller remainder
(164 eligible plans minus its frozen 100-command pilot leaves 64); it does not
fragment that remainder to evade admission. The scheduler rebalances larger
cohorts and tries module-boundary prefixes within the project's batch bounds.
Bisection below those bounds requires an actual compiler failure. Scaling labels
must start `scale-` to preserve cumulative cost accounting.
After wrapper publication, `refresh.py` verifies unchanged full source commands,
unique proof references in the published `.ilean` data, and current native
application metadata before extending the cumulative frozen S1 byte plan.

`time-plan.json` reserves the entire transaction before copying: 600 s for copy,
180 s for source materialization, the rebuild budget, 600 s for inventory/caller
audit, 1,500 s for the Nonvanishing gate (1,900 s for GRH), and 180 s for publication.
The rebuild phase cannot borrow the final audit/gate/publication window. Safety,
RSS and individual phase caps remain mandatory; no partial gate publishes.
Pilot admission can shorten the 4,200-second build cap to the remaining window.
It keeps every other phase reserve, with a minimum build window of 4.5 seconds
per affected module (at least 120 seconds); an insufficient window is refused
before copying. This lets a retained GRH pilot use a shorter build budget without
spending its kernel/export reserve.
After preparation finishes, a pilot may use its unspent copy/source allowance
up to the original 4,200-second build cap. `effective-build-time-plan.json`
records that recalculation: the full inventory, kernel and publication tail,
plus ten seconds for accounting, remains reserved. The global deadline does not
move. Scaling retains its separate cumulative compiler-cost cap.

Pilot accounting distinguishes commands omitted from a resource-sized attempt
from commands ultimately restored after fallback. A published subset keeps the
other commands resource-held and cannot admit scaling until the frozen cohort
is fully resolved. Legacy timing receipts use the external location view without
changing their stored bytes.

On the retained local pins, once the measured disk admission passes, a new label
can be launched as follows (set a deadline no more than eight hours away):

```sh
export STAGE2_DEADLINE_UTC="2026-12-06T03:04:00Z"
STAGE2_DRIVER=stage2.batches python3.13 -m stage2.launch nonvanishing scale-continue-1205 fold
```

This continuation's measured requirements and per-erase free-space readings are
in [the continuation evidence](../docs/evidence/stage2-continuation-2026-12-05/README.md).
The 34 remaining wrappers require a separate `wrapper` launch after folding, with
the same deadline and admission checks. The historical GRH internal-workspace
admission was about 40 GB. Active external runs instead reserve their measured
candidate/export writes above the 60 GB shared-container floor and shutdown
reserve, while separately protecting internal free space.

## External work volume

Set these variables only after the verified copy has been placed on the external
volume. Use the actual volume UUID recorded by `diskutil info`, and one fixed
deadline no more than eight hours away for the continuation:

```sh
export STAGE1_EXTERNAL_VOLUME=${RUN_VOLUME}
export STAGE1_EXTERNAL_UUID=D0DCBEDE-E931-47B9-8A61-95E5E535EC06
export STAGE1_EXTERNAL_FAILURE_MARKER=${RUN_VOLUME}/proof-reducer/stage1-migration-20261206/drive-failure-marker.json
export STAGE2_STAGE1_ROOT=${RUN_VOLUME}/stage1-runs
export STAGE2_RUN_ROOT=${RUN_VOLUME}/stage2-runs/fold-s2-1205
export STAGE2_MEASURE_ROOT=${RUN_VOLUME}/stage2-runs/measure-1205
export STAGE2_DEADLINE_UTC=2026-12-07T02:39:34Z
STAGE2_DRIVER=stage2.canary python3.13 -B -m stage2.launch nonvanishing disk-canary-1206
```

The canary repeats the two published aliases from the 92-fold result. It checks
build, source inventory, caller contexts, rewritten bindings, kernel replay,
axioms and exact statements, then compares source hashes, audits and compiled
parts with the internal publication. It retains its records and erases its own
unpublished candidate after comparison. It does not publish savings or switch
paths. A failed canary leaves the internal trees in place.

The external policy requires ownership enabled, the expected mounted UUID and
device, 60 GB free on its shared container, and 15 GB free internally. Admission
adds an 11 GB shutdown reserve and estimated future writes. The supervisor stops
before exhausting that reserve, enforces 36 GiB aggregate RSS, and treats a drive
failure marker as a failure. `launch` uses caffeinate and directs temporary files,
Python bytecode and runtime copies to the drive. A missing or replaced mount is
an error; the tool never falls back to an internal directory. Immutable receipts
keep their original bytes; an explicit path view selects copied inputs without
changing statement or axiom strings.

After the approved `~/stage1-runs` symlink points at this drive, Stage 2 selects
these external data roots and enables the pinned volume guard by default. This
selection inspects the link itself, so a disconnected drive fails admission
instead of selecting the preserved internal Stage 2 tree. The original Stage 2
tree remains intact for comparison; it is not used as an automatic fallback.

External supervisor receipts include `minimum_internal_free` (bytes), sampled by
its existing volume guard at each poll as well as `minimum_free` for the shared
external container. Older receipts without that field require the separately
labelled host samples; absence is not a zero or an inferred minimum.

New folds are limited to lemma/theorem callers. Computational callers need a
separate value-preservation certificate: unchanged declaration types and a
kernel-valid weak target do not rule out a copied global being captured by a
caller local. The native capture control checks a choice expression whose value changes while
both caller and target types remain equal, then checks that the planner holds it. The two data callers in the earlier
Nonvanishing publication were reviewed separately; their copied arguments are
proofs of unchanged propositions, with no conflicting binding found. Their
published payload is retained. The capture screen and review live in the drive
continuation evidence; the screen is not a general equivalence proof.

Stage 2 tools look for Lean toolchains under `$PROOF_REDUCER_TOOLCHAINS` (default `~/proof-reducer/work`), in `lean-<version>-darwin_aarch64` folders.
