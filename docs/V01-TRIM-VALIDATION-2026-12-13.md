| Corpus / pin | Closure lines before → after | LeanLean tokens before → after | Saved tokens | Wall / peak RSS | Gate / state | Restores / operator interventions |
|---|---:|---:|---:|---|---|---|
| Anthropic zeta23 `6bb031d7` | 48,950 → **43,809** | 677,650 → **605,192** | 72,458 / **10.69%** | 9h06m30s elapsed; 8h24m successful resumed process / 17.95 GiB | **Final kernel passed** | 543 phase withdrawal entries; 59 initially proposed commands remain / 2 |
| Google DeepMind symbolic security `72cffaef` | 17,705 → 17,705 **last gated intermediate** | 205,365 → 205,365 **last gated intermediate** | 0 closure tokens accepted | 50m50s / 4.87 GiB | **Final emission failed; no output project** | 566 sweep +476 reference-A withdrawals / 0 |
| Batteries human control `66e46918` | 495 → **453** | 7,719 → **7,010** | 709 / **9.19%** | 27m49s elapsed; 2m16s successful process / 1.78 GiB | **Final kernel passed** | 18 sweep withdrawals; 13 still retained / 1 |

Terminal completion reporting:2026-12-10 12:58UTC. Implementation block:
00:13:16–08:13:16UTC. The requested filename follows the block label. The
already authorized serial corpus jobs continued within their original12-hour
budgets: zeta23 completed09:37:11UTC; DeepMind failed10:28:02UTC. The queue is
terminal with no active job. It was not restarted. Full records are preserved.

## Verdict

The approximately20% closure token reduction from openai/math did **not repeat
in the completed zeta23 run**, which removed10.69%. This is one additional
completed AI corpus, not a distributional estimate. The independent DeepMind
corpus failed packaging after accepting zero closure declaration removals; it
provides no final output and no evidence for a general20% saving. The human
control saved9.19% for one selected target, rather than zero. Whole-package
module cuts must not be compared with these closure declaration percentages.

The command is usable end to end on zeta23, Batteries and three compiler
fixtures, but zero operator intervention was not achieved during development:
zeta23 required two generic-tool maintenance restarts; Batteries required one
source-copier fix. No corpus proof or statement was hand-edited. DeepMind ran
without operator intervention and exposed an unresolved emission inventory
policy mismatch; this report does not treat its refusal as success. No new code
or retry was attempted during this completion-only reporting phase.

Zeta23's separate module pass removed133files /31,961lines /473,607tokens:
whole package323→190files,80,911→48,950comment-free lines,
1,151,257→677,650tokens (**41.14% of package tokens**). Its subsequent declaration
passes removed495source commands /5,141lines /72,458tokens /857net compiled
records. Final closure:190files /43,809lines /605,192tokens /5,305records. The
emitted default library adds one import-only file and one line with zero tokens:
whole output191files /43,810lines /605,192tokens. Every final mandatory gate
passed. Full stock replay and source-inventory generation were major costs;
no gate was weakened for speed or to meet the block deadline.

## Command delivered

```sh
python3 -m pip install .
proof-reducer trim /path/to/project --target MyNamespace.main_theorem --out /path/to/result
# Pinned URL worked example, also in README:
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target 'List.headD_eq_head?' --out /path/to/batteries-trimmed
```

Python3.11+ is required. From this checkout use `./proof-reducer`. Supported
compilers:4.33.0-rc2,4.33.0,4.33.1,4.34.1,4.35.0. Unsupported pins fail before
baseline copying/building. Compiler identity is checked against the pinned
upstream commit. The rc2 adapter is bound to
`d8b18978322de05a8f3dba51ef03cf5461676c17`; corpus statements were not changed.

The command resolves dependencies and Mathlib caches, builds the baseline's
target-module import closure, runs the existing module closure, sweep,
reference-A and generated-family audit passes, then emits a separate project.
Failed proposals use the existing bisect/restore logic. No Stage2 folding is
included. Emission preserves custom Lake configuration and adds a recorded
import-only default library; **bare `lake build`** is checked. Mandatory gates:
build, stock kernel replay, axiom audit and exact target statement diff. Planned
source inventories remain exact; generated changes are recorded. The printed
success tier is **kernel**, with no Comparator/full-tier claim.

`--out` is never the input. The input's internal regular-file symlinks are
materialized only inside the copy and recorded; escaping/directory symlinks are
rejected. Durable state is in `<out>.proof-reducer`: pass checkpoints, immutable
receipts, logs, reports and the provenance map. `--resume` checks input identity
and completed artifact hashes, continues the baseline build and retries an
incomplete pass without overwriting its evidence. Both the output project and
state contain `report.md` and `report.json` on completion. Reports include each
pass's closure/whole-package files, lines, tokens, records, time, RSS, restores,
gates and provenance paths. `--jobs`, `--memory-gib`, `--max-seconds` and
`--build-growth-bytes` override machine-derived defaults. Maximum RSS is36GiB.

Cold compiler downloads use official assets and SHA-256 verification. Validation
used preinstalled matching SDKs; the cold download path is not a completed
end-to-end corpus test. An installed-wheel smoke passed and a Git URL fetch
matched all300source-file SHA-256 values with the local Batteries input used
for its full gate. Those smokes are not a second full corpus run.

## Corpus selection and reproduction pins

| Candidate | Toolchain | Whole physical source | Selected source-import estimate | Authorship evidence / target / choice |
|---|---|---:|---:|---|
| [Anthropic formal-math zeta23](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23) | 4.33.0-rc2 | 326files /103,032lines | Solution:190modules /62,119lines | Required Claude corpus; all17headline targets in its default comparator.json |
| [Google DeepMind code-verification](https://github.com/google-deepmind/code-verification/tree/72cffaefbd014bdc9dea1765251eb851cf02914a) | 4.35.0 | 8,360files /6,081,332lines | Symbolic.Theorems.ModelSecurity:67modules /21,847lines | Selected independent lab/model: target `Proven.ForwardSecrecy.forward_secrecy`; moderate closure avoids binary-extraction roots |
| [AxiomMath HJO](https://github.com/AxiomMath/HJO/tree/6a58dfa6ab98bd35d841cb2cf8fd9081f62fad03) | 4.34.0-rc1 | 860files /308,118lines | Solution.Basic:857modules /307,988lines | Rejected unsupported pin; AI proof authorship not established by its pinned README; target `HJO.Challenge.thm_main` |
| [Batteries](https://github.com/leanprover-community/batteries/tree/66e469188fe07963e5cf666c7d4433f45b8131c5) | 4.35.0 | 271files /35,645lines | Batteries.Data.List.Basic:1module /1,118lines | Human control, target `List.headD_eq_head?`; source credits Leonardo de Moura,2016 |

DeepMind's [official paper §7](https://google-deepmind.github.io/code-verification/#7-alphaproof-code-in-practice)
attributes proofs entirely to Gemini4Carbon agents, with no human proof code;
specifications involved Gemini/Claude and human review. The pinned README alone
does not establish this authorship. Its vendored arm64-semantics tree is present
at the pin, not a missing submodule. Source-import/physical-line estimates above
include comments and differ from the measured compiled-closure/comment-free
counts in the results table. Inputs and selected local-dependency paths remain
unmodified. Zeta23 Mathlib pin:51e6992efd06126df61a496bebf8f49482a4e129.

## Gated pass details

| Corpus / pass | Closure files | Closure lines | Closure tokens | Compiled records | Commands accepted / rebuilds |
|---|---:|---:|---:|---:|---:|
| Zeta23 module pass | 190→190 | 48,950→48,950 | 677,650→677,650 | 6,162→6,162 | Whole-package cut above |
| Zeta23 sweep | 190→190 | 48,950→48,920 | 677,650→677,168 | 6,162→6,150 | 12 /48 |
| Zeta23 reference A + generated audit | 190→190 | 48,920→43,809 | 677,168→605,192 | 6,150→5,305 | 483 new /12 |
| Zeta23 emitted final closure | 190 | 43,809 | 605,192 | 5,305 | 495 total |
| DeepMind sweep | 67→67 | 17,705→17,705 | 205,365→205,365 | 5,650→5,650 | 0 /47 |
| DeepMind reference A + generated audit | 67→67 | 17,705→17,705 | 205,365→205,365 | 5,650→5,650 | 0 /47 |
| Batteries sweep | 1→1 | 495→474 | 7,719→7,366 | 613→594 | 6 /44 |
| Batteries reference A + generated audit | 1→1 | 474→453 | 7,366→7,010 | 594→568 | 5 /2 |
| Batteries emitted final closure | 1 | 453 | 7,010 | 568 | 11 total |

Batteries module removal, whole package:270→1files,20,548→495lines,
229,700→7,719tokens. Final output adds one import-only file and one line with
zero LeanLean tokens:2files /454lines /7,010tokens /568records. The18sweep
withdrawals include5later removed by reference A, leaving13retained commands.
Its source input and original README symlink were unchanged. No kernel or
statement failure occurred. Use actual final declaration counts (568), rather
than a legacy derived known-compilation counter affected by generated changes.

Zeta23's frozen cone contains3,489root records;2,673are outside. Conservative
classification proposed554commands /5,521lines /77,459tokens /980records,
an11.43% token **upper bound**, not savings. Its independent sample validation
passed:189/200exact matches; remaining cases are explicit conservative or
uncomparable mappings. Sweep retained542proposals after compilation/inventory
failures or the recovery cap. These are withdrawals, not542proved necessary
commands. Its final12-command candidate passed the unchanged full kernel gate,
axiom audit and exact17target statements. Phase wall times:

| Zeta23 completed phase | Seconds |
|---|---:|
| Baseline | 3,083.792 |
| Module closure | 3,106.628 |
| Closure-baseline promotion (no baseline rebuild) | 1.675 |
| Stream cone | 181.059 |
| Source inventories | 3,539.488 |
| Classification | 10.244 |
| Sweep | 8,659.143 |
| Source reference graph | 89.030 |
| Reference A + generated audit | 8,282.548 |
| Final default build, inventory and kernel gate | 3,281.296 |

The sweep's recovery stop was `rebuild count cap; final gate reserved`.
Repeated inventory mismatches can involve generated changes; the subsequent
reference-A/generated-audit pass completed with483additional commands accepted. Automatic failed proposal
recovery counts as tool behavior, not an operator intervention.

## Terminal results and packaging failure

Zeta23's final source-command plan contains495commands, including the12sweep
commands; reference A added483commands from its484-command cohort, with one
restored. Of542sweep withdrawals,483were subsequently removed and59remain.
The543report restore entries are phase events (542+1), not543distinct commands
proved necessary. Final generated-family audit recorded376disappearances and
14appearances,390events, including congr_simp, equation, match, proof and tactic
helper families. Every event remains in provenance. Source-command inventory
was exact; target axiom audit and all17exact statement comparisons passed.
The final output has its own default-build and stock-kernel replay receipts.
Its total elapsed32789.833seconds includes initial maintenance; successful
resumed process30239.352seconds. Both finished before the original12-hour cap.

DeepMind baseline and module-cut gates passed. Configured root package:
7,479→67files,4,809,582→17,705lines,63,035,047→205,365tokens; the target closure
was67modules /17,705lines /205,365tokens /5,650records. These are gated
intermediate measurements, not a final emitted output. Whole-package source
estimates in the selection table include files outside the configured package.
Sweep proposed566commands and accepted0after47rebuilds; reference A proposed
476and accepted0after47rebuilds. Both stopped recovery at their cap and retained
the previously gated module-cut workspace. Their1,042withdrawal events are not
an exhaustive proof of necessity. Phase times:baseline512.968s,module99.296s,
cone80.502s,sweep535.273s,reference A799.446s. The command stopped after3049.930s.

Final emission's bare build succeeded, then `check_inventory` rejected changes
in six modules: `Symbolic.Proofs.DyWP.CompStepWP`,
`Symbolic.Proofs.DyWP.ComposedWP`, and `Symbolic.Proofs.Swarm.COMPOSED.` modules
`CompPcsClosed`, `CompPresTRExp`, `CompSchedule`, `CompTermAlgebra`.
The before/after compiled indices contain the same5,650declarations. The exact
mismatch is12canonical-owner changes across those modules, involving four
helper names:

- `DY.Libsignal.TripleRatchet.logSkippedKeys.eq_def`
- `DY.Libsignal.TripleRatchet.lit.eq_1`
- `DY.Libsignal.PQXDH.pqxdhLabel.eq_1`
- `DY.Libsignal.PQXDH.bobHandshake._sparseCasesOn_1.else_eq`

Their canonical owner moves between `CompStepWP` and `ComposedWP`. The emission
stage uses the legacy exact per-module owner comparison, whereas the pruning
pass records generated-family changes. Adding the import-only output library
exposed that mismatch. The next fix should apply the same generated-helper
provenance policy during emission while preserving exact source-command
inventory, with a regression and a new authorized rerun. This is a packaging
finding, not a demonstrated kernel or statement failure: final fresh kernel,
axiom and statement gates were not reached after the inventory refusal. It is
not counted as an accepted project. No failure was bypassed or retried here.

The failed emitted candidate scratch was automatically cleaned by the tool;
receipts, both index arrays, configuration provenance and prior gated workspace
remain. Exact path:
`${RUN_VOLUME}/stage1-runs/v01-validation-1213/deepmind.proof-reducer/passes/emit-01/candidate`.
Its receipt records real external free302,987,018,240→302,987,579,392bytes,
a561,152-byte change, not an allocated-size estimate. No internal payload was
erased. No operator correction was made for DeepMind (interventions0).

## Findings, fixes and intervention accounting

| Finding | Generic fix | Corpus interventions |
|---|---|---:|
| Emitted Lake defaults could still name removed roots | Preserve custom config, add recorded import-only default library, bare default build plus fresh gate | zeta23:1controlled maintenance stop/resume |
| Batteries internal README file symlink rejected before building | Explicit opt-in internal-file materialization with target/hash provenance, escape/directory rejection; input unchanged | Batteries:1; zeta23:1additional queue maintenance stop/resume |
| Sorted JSON pass keys and cumulative legacy counts could mispresent pass deltas | Explicit pass ordering and immediate-input deltas in report formatter; regression fixture | Included in maintenance above; no extra report refresh |
| Ambient SDK selection or missing external mount could invoke wrong default/download or internal fallback | Early compiler preflight, resolve parent volume aliases, external Elan cache, pinned-subdir and local-dependency boundary | Source-only guard fixes;0extra corpus restarts |

Development fixtures also fixed disk identity lookup at the mount, cone-only
empty source plans, evidence filename collisions and external subprocess cwd.
They predate corpus jobs. Total interventions: **zeta23=2, Batteries=1,
DeepMind=0**. No corpus proof or statement was manually edited. No baseline,
published result, current link or cache was erased. All records are retained.

## Resources and safety

| Host free bytes | Before (00:15 sample) | After terminal queue (12:58 sample) |
|---|---:|---:|
| Internal | 129,732,526,080 | 128,036,552,704 |
| ProofReducer external | 334,499,323,904 | 303,092,584,448 |

Minimum sampled internal free:128,036,552,704bytes at terminal reporting.
Minimum external receipt sample:302,987,018,240bytes. Peak observed owned RSS:
19,268,698,112bytes (17.95GiB), zeta23; DeepMind5,231,804,416bytes (4.87GiB).
No floor or RSS breach is recorded. The supervisor uses15GB internal
and60GB external hard floors, plus11GB stop reserves and per-step admitted write
estimates. Each validation command has30GiB RSS cap (hard rule36GiB), three
Lean threads, and its original cumulative12-hour budget, including maintenance.
All workspaces, temp files, caches, logs and scratch are on ProofReducer; SDKs
may be read from retained internal installations. External UUID/ownership checks
prevent disconnected-drive fallback into internal storage. A global heavy lock
serializes corpus/native work. Jobs are caffeinated with durable status files.

RH archive launchd is unloaded and disabled; every replay/B control is stopped.
All RH checkpoints and receipts remain. [RH status and exact resume commands](STAGE1-RH-ARCHIVE-STATUS.md).
RH is not scheduled to restart. No internal erase, hosted CI, merge, public
package/release publication or paid service occurred. PR21 is a draft on PR20.

## Local checks

The [local CI skill](${HOME}/.codex/skills/ci/SKILL.md) was applied.
249pure tests:242passed,7native opt-in skips (2.373s). Frozen runtime-v03
ce54eb8 native end-to-end:11tests per pin passed—4.33.0-rc2 Lean config69.890s;
4.35.0 Lean config72.374s;4.34.1 TOML56.744s. Fixtures cover unrelated modules,
retained source gates, bare output build, safe source symlinks, unchanged input,
resume and rejection of tampered output. Latest intake-only guards are covered
by pure tests and selected-input validation; they do not change the frozen
corpus runtime or its gates. Linux/Comparator full-tier matrix was not run;
these are kernel-tier claims only. Hosted workflows remain manual and unrun.

```sh
TMPDIR=${RUN_VOLUME}/stage1-runs/v01-validation-1213/tmp \
/opt/homebrew/bin/python3.13 -B -m unittest -v \
  stage1.fixture.PlannerFixtures stage1.test_mechanics stage1.test_sweep \
  stage1.test_references stage1.test_reference_explain stage1.test_export_capture \
  stage1.test_expected_inventory stage1.test_archive stage1.test_archive_modules \
  stage1.test_archive_cut stage1.test_archive_tiers stage1.test_archive_service \
  stage1.test_archive_source_refs stage1.test_archive_namespaces \
  stage1.test_archive_build_pool stage1.test_archive_profile stage1.test_release_export \
  stage2.test_measure stage2.test_folding stage2.test_costs stage2.test_scheduling \
  stage2.test_external stage1.test_v01.PackagingTests
```

Native command (VERSION=4.33.0-rc2,4.35.0,4.34.1; LEAN_CONFIG=1,1,0;
COMPILER points to the matching retained official SDK):

```sh
PATH="$COMPILER/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
LEAN_SYSROOT="$COMPILER" \
TMPDIR=${RUN_VOLUME}/stage1-runs/v01-validation-1213/tmp \
PROOF_REDUCER_TEST_NATIVE=1 PROOF_REDUCER_TEST_LEAN_CONFIG="$LEAN_CONFIG" \
STAGE1_FIXTURE_PIN="leanprover/lean4:v$VERSION" \
PROOF_REDUCER_HEAVY_LOCK=${RUN_VOLUME}/stage2-runs/fold-s2-1205/heavy.lock \
/opt/homebrew/bin/python3.13 -B -m unittest -v stage1.test_v01
```

Installed-wheel smoke:entry point/help and bundled Native.lean/ReferenceSyntax.lean
passed in an isolated external environment. Wheel SHA256:
`83f6d8700852209994abf349c0abfe8e1c171dc59818b78563c124890886f014`.
Git URL acquisition matched300source hashes (separate acquisition smoke, not a
second full gate). Evidence and logs are hash-indexed in
[docs/evidence/v01-validation-2026-12-13](evidence/v01-validation-2026-12-13/SHA256.json).

## Status, stop and resume

```sh
R=${RUN_VOLUME}/stage1-runs/v01-validation-1213
PYTHONPATH="$R/runtime-v03" /opt/homebrew/bin/python3.13 -B -m stage1.v01_service --config "$R/queue-v03.json" status
PYTHONPATH="$R/runtime-v03" /opt/homebrew/bin/python3.13 -B -m stage1.v01_service --config "$R/queue-v03.json" stop
```

The queue is now terminal: Batteries and zeta23 exit0; DeepMind exit1. No
validation worker remains active. RH stays disabled/stopped. The completion
heartbeat is paused after this report. No retries, budget resets or experimental
runs were started after the implementation block. The paused service's status
files and all individual reports remain readable with the commands above.

For an interrupted command repeat its original input, targets and budgets plus
`--resume`. Exact pinned invocation arguments are saved in
`${RUN_VOLUME}/stage1-runs/v01-validation-1213/resume-commands.sh`.
Do not run them concurrently with the active queue or reset an expired budget.
A future authorized service restart must use the frozen runtime, the same queue
and external temp path; inspect and fix the recorded failure before any retry.
The failed DeepMind job is not authorized for an automatic restart. This detached launch survives a terminal:

```sh
R=${RUN_VOLUME}/stage1-runs/v01-validation-1213
export V01_RUN_ROOT="$R"
/opt/homebrew/bin/python3.13 -B - <<'PYRESUME'
import os, subprocess
from pathlib import Path
r=Path(os.environ['V01_RUN_ROOT'])
env=dict(os.environ,PYTHONPATH=str(r/'runtime-v03'),TMPDIR=str(r/'tmp'))
with (r/'logs/service-resume.log').open('ab') as log:
    subprocess.Popen(['/usr/bin/caffeinate','-ims','/opt/homebrew/bin/python3.13','-B',
        '-m','stage1.v01_service','--config',str(r/'queue-v03.json'),'run'],
        cwd=r,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
        start_new_session=True)
PYRESUME
```

Keep both each output project and its sibling state tree. Do not erase baselines,
caches, receipts, checkpoints or current/published results. The service does not
blindly restart failed jobs; failed diagnostic candidate scratch is the only
automatic cleanup allowance.


## Final-block follow-up

The original12generated-helper owner changes passed the exact policy used for
openai/math. Packaging was aligned without relaxing source-anchor or unknown
record exactness; regression and native fixtures passed. A single authorized
`trim --resume` rerun reused all verified phases and failed on a different
packaging issue: missing `ProofReducerTrimmed.olean` after Lake reported successful
bare and explicit builds. No output or gate success is claimed. Rerun102.199s;
original cumulative12-hour deadline retained. One new manual intervention (generic
fix/resume) is counted for DeepMind in this final block; the table above describes
the original run's zero interventions. [Full release findings](V01-RELEASE-2026-12-13.md).


## Final artifact-restoration rerun

DeepMind now completes at kernel tier after enabling Lake's artifact restoration
and checking all68emitted module artifacts before gating. Its67-module closure
remains17,705lines /205,365tokens /5,650records:0%declaration reduction.
The12generated-owner changes are recorded. Build, stock replay, axiom audit and
exact target statements pass. Successful resume148.283s; cumulative elapsed
19,778.656s includes idle time and previous failed attempts. Two generic-fix
resumes are counted as operator interventions across the release follow-ups;
source proofs and targets were unchanged. [Final release report](V01-RELEASE-FINAL-2026-12-13.md).
