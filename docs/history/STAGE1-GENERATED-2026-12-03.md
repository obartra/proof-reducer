# Stage 1 PR E: generated-family relaxation

268 Nonvanishing commands removed, with the unchanged complete kernel gate and
independent source, inventory and replay-receipt validation. GRH had no edited
build: disk admission refused it. The old Nonvanishing A retry stopped at its
free-space guard. This report does not count either refusal as a proof failure
or a successful trim.

Branch: `dev/stage1-generated-relaxation`, stacked on PR #9
`ac9e202220c90fd72e2118f090ecb2b9cea60085`. Implementation pin:
`b8efcb9fe1de0888029aa1f9817efcd6a42d52ac`; first diagnostic pin:
`6c5fe42a15071df003888435c9c301b6aff7ce45`. Cost: $0. Merges: 0. Project
baseline builds: 0. Cone rebuilds: 0. One owned compiler job at a time.

## Rule and controls

`--relax-generated-family` drops only conditional potential/observed generated
realization and unresolved generated-inventory-group edges. Literal resolved
source references and all other retention rules remain. A command owning a
cone record stays ineligible. Its assigned generated copies are included in the
same global-key removal plan; no generated name, module occurrence or canonical
owner is exempted from the unchanged inventory gate.

`--proposal-ids` binds a subset to the frozen graph's SHA-256, preserves excluded
source consumers as anchors, and checks the selection file again before
publication. `--retry-retained-a` is a separate cohort. Optional
`--retry-lexical` drops only unresolved lexical edges for explicit IDs; resolved
source references remain. Every dropped edge retains its original index and
evidence. Exact failed inventory selections can reuse a rejection during
bisection; passes, incomplete builds and resource stops are never cached as
successful validation. Publication always requires a fresh full gate.

An independent scan of the accepted 268 found zero surviving non-exempt source
reference edges and zero cone-owned source commands.277 conditional potential-
realization edges were ignored. Accepted kinds: 192 theorems, 65 lemmas, 11 defs.
[Accepted-set policy audit](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/accepted-source-policy-audit.json).
Independent scans also found zero source-reference/cone-owner violations in all
3226 initial Nonvanishing and 177 GRH proposals. Those checks establish the
eligibility policy, not proof acceptance:
[classification audits](../evidence/generated-2026-12-03/classification-policy-audits.json).

The 15000000000-byte floor, 11000000000-byte Mac shutdown reserve and 36 GiB
owned RSS limit remain. The supervisor stops at 27000000000 free bytes and
refuses startup at or below 28000000000 bytes. Each copy, build and export has
its own admission check and budget. No allocated-size cap is used.

## Classification

Counts are source commands and their original immutable spans. Assigned records
include repeated compiled copies. Canonical and held-cohort partitions are not
additive. Both retained-input classifications revalidated the frozen graph;
Nonvanishing took 59.049 s and GRH 28.935 s, with no candidate or baseline build.

| Project / partition | Class | Commands | Lines | LeanLean tokens | Assigned records |
|---|---|---|---|---|---|
| Nonvanishing / all live | A | 3357 | 64107 | 979900 | 4756 |
| Nonvanishing / all live | B | 71 | 547 | 7703 | 142 |
| Nonvanishing / all live | C | 853 | 11628 | 182767 | 1896 |
| Nonvanishing / first cohort; old 87 held | A | 3226 | 61054 | 927595 | 4520 |
| Nonvanishing / first cohort; old 87 held | B | 79 | 636 | 9130 | 164 |
| Nonvanishing / first cohort; old 87 held | C | 889 | 12445 | 196420 | 1986 |
| GRH / all live | A | 177 | 1711 | 24874 | 333 |
| GRH / all live | B | 37 | 82 | 1352 | 37 |
| GRH / all live | C | 65 | 201 | 3133 | 68 |

Nonvanishing's 3226 new A commands comprise 3124 previous C and 102 previous B
commands. Another 44 canonical A commands depend on also removing held old A
commands; the first cohort retains those 87 as source anchors. The initial
3226-command cohort partitions as follows after the trials:

| Coverage | Commands / cases | Outcome |
|---|---|---|
| Nonvanishing new A accepted | 268 | complete kernel gate |
| Nonvanishing new A held | 622 | inventory/source-dependency groups; individual necessity unproved |
| Nonvanishing new A withdrawn | 17 | no remaining group fitted write bounds |
| Nonvanishing new A unselected | 2319 | outside tested 907-command scope |
| Nonvanishing old A selected | 22 | resource stop during 615-module rebuild; 0 accepted |
| Nonvanishing old A unselected | 65 | write bounds |
| GRH new A | 177 | admission refused before edited build; 0 accepted |
| Lexical cases | 211 | 208 A / 3 C; startup/copy admission refused; 0 accepted |

Immutable command-span disposition totals (not cumulative closure sizes):

| Nonvanishing disposition | Commands | Lines | Tokens | Assigned records |
|---|---:|---:|---:|---:|
| New A accepted |268|3835|61248|320|
| Inventory/source group held |622|10126|164505|834|
| Safe-recovery write withdrawal |17|183|2495|22|
| Outside tested scope |2319|46910|699347|3344|
| Old A selected; resource stop |22|1097|20982|28|
| Old A unselected |65|1050|16243|96|

[Exact disposition IDs and source spans](../evidence/generated-2026-12-03/nonvanishing/source-dispositions.json).

The accepted 268 contain 263 previous C and 5
previous B commands and modify 122 source modules.
No hint list was edited in this block. Current canonical eligible classes are
Nonvanishing 3089 A / 71 B / 853 C, and GRH 177 A / 37 B / 65 C. Nonvanishing still
has 87 old A commands. Current outside-cone records: 22319 Nonvanishing and 14567
GRH; detailed record buckets are in [the citable summary](STAGE1-RESULTS.md).

## Accepted results: closure scope

| Project / step | Files | Lines | LeanLean tokens | Compiled records |
|---|---|---|---|---|
| Nonvanishing / input | 2924 | 402864 | 5248718 | 49412 |
| Nonvanishing / generated relaxation | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing / old A retry fallback | 2924 | 399029 | 5187470 | 49092 |
| GRH / input and retained result | 803 | 298537 | 4492258 | 64528 |

Accepted generated-relaxation deltas: 268 commands, 3835 lines, 61248 tokens,
320 records, 0 files removed. The three edited batches contained 258,9 and 1
new commands, affecting 1580,823 and 125 modules respectively. Their exact
inventory checks passed. The fourth rebuild slot performed the warm rebuild
and unchanged full kernel gate. The source plan was independently reconstructed;
compiled inventory was rechecked, target types/axioms matched, and fresh stock
kernel replay receipts/log hashes were verified.

`nonvanishing-current` now points to
`${HOME}/stage1-runs/relax-e-1203/nonvanishing-refined-recovery/result`.
The prior PR D result remains. Promotion changed no payload: host free space was
30693773312 bytes before and after the atomic alias update. See the
[independent validation](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/independent-result-validation.json)
and [promotion receipt](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/promotion.json).
GRH's alias and prior result remain unchanged.

## Attempts and failures

The first Nonvanishing batch removed 907 commands in 297 source modules, with
1800 affected modules and 9898669697 forecast write bytes. All 1800 compiled;
exact inventory rejected 193 modules: 219 missing and 129 extra record occurrences.
The module-halving 420-command control also compiled 1800 modules, then failed
in 98 modules with 119 missing and 64 extra occurrences. No kernel replay was
reached for either rejected source state.

The completed diagnostic groups held 522 directly implicated commands and 95
source dependencies, leaving 290 for a new build from the retained input. All
1759 affected modules compiled; inventory found only two changed occurrences
of one helper. Holding the five edited commands in its original source module
left 285 source-closed proposals. Dynamic write bounds admitted 258, then 9,
then 1; all 268 passed the combined full gate. Seventeen did not fit. The 622
held commands are a conservative group result, not 622 individual necessity
proofs.

The old 87 A retry used the new 268-command result. It selected 22 commands /
615 affected modules, forecasting 3680522347 write bytes. The owned supervisor
PID 64510 sent SIGTERM at 26996674560 free bytes, with 10336550912 RSS bytes,
after 539 modules compiled without source errors. The candidate had no complete
build, inventory check or kernel replay. It published no further removals.
Its sender and resource cause are recorded; no unknown SIGTERM is inferred.

GRH's retained-input check completed, but its edited build was refused at
30559428608 free bytes. Floor+shutdown reserve+export/metadata margin alone
required 32300000000 bytes, before rebuild writes. Full 177-command planning
measured 89 edited / 707 affected modules and 9950445681 write bytes, requiring
42250445681 free bytes with those reserves. The retained 803-file kernel result
was independently reconstructed; no new GRH proof gate is claimed.

The optional lexical pass classified 208 A / 3 C among 211 cases. Its full
208-command forecast was 2864 affected modules / 15829784201 write bytes on the
prior input. A later current-result prefix forecast found 11 commands /
120 affected modules / 879669679 write bytes. Startup nevertheless refused at
27957239808 free bytes, below 28000000000; no candidate copy or build started.
[Exact admission receipt](../evidence/generated-2026-12-03/nonvanishing/lexical-admission/nonvanishing-lexical-small-admission-refusal.json). After free space recovered, the same
unchanged-guard retry passed startup but refused the candidate copy:
28287737856 free bytes versus 29560505344 required. Its APFS metadata estimate
was 3560505344 bytes (16 KiB/entry+64 MiB), separate from the sub-1 GB rebuild
forecast. It performed 0 copies/builds and retained the prior result; the
[independent fallback validation](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-lexical-small/independent-result-validation.json)
records that outcome. No lexical removal is claimed.

## Soundness findings and limits

Three completed rejected source states produced 533 inventory delta occurrences:
339 missing and 194 extra.104 occurrences used frozen-cone keys; 429 were outside
the cone. There are 325 occurrence/canonical-owner relocations, 179 disappeared
occurrences and 29 new/changed-owner occurrences. These are repeated module/key
occurrences, not 533 distinct global constants. A missing occurrence does not
establish that a constant vanished from the whole environment.

Examples:

* `centralRepeatedTerm.congr_simp` changes canonical owner from
  `PrimeRows.CentralExpansion` to `Detector.CentralRepeatedProduct` in
  `Detector.CentralRepeatedChoices`.
* `jointExtension.congr_simp` loses the recorded `Detector.GramMobiusLattice`
  occurrence/owner. Its definition in `Detector.GramJoint` survives. Frozen
  metadata links the deleted `jointExtension_divisor_lattice` theorem at line 26
  of `GramMobiusLattice` as a possible realizer. The helper key was in the cone.
* `InverseInitialDetectorSource.primeProfile.eq_1` changes canonical owner from
  `Inversion.InitialDetectorSource` to `Detector.DetectorMomentPrimeGeometry`.
  The definition survives. The deleted `physical_slot_norm_initial` theorem
  contains `simp [primeProfile,hz]` at line 87 and is a recorded possible realizer.
* The 290-command trial moves the outside-cone
  `ProbePhysical.lowCanonicalPrimeFamily.congr_simp` from `LowPrimeFamily` to
  `LowInverseEnergy`. Definition 7002 survives. Possible callers 7003–7007 are
  `lowCanonicalPrimeFamily_generator`, `..._pairwise`, `..._odd`, `..._product`
  and `lowCanonicalInverseRow_eq`. Those five commands are held in the next
  trial. This demonstrates a group recovery, not individual necessity.

Known congruence and equation families use reserved-name actions and
`realizeConst`: [congruence code](https://github.com/leanprover/lean4/blob/5045d0056413266e57c625dcd7c365b10e377c52/src/Lean/Meta/CongrTheorems.lean#L411),
[equation code](https://github.com/leanprover/lean4/blob/5045d0056413266e57c625dcd7c365b10e377c52/src/Lean/Meta/Eqns.lean#L185),
[realization implementation](https://github.com/leanprover/lean4/blob/5045d0056413266e57c625dcd7c365b10e377c52/src/Lean/Environment.lean#L2709).
The first surviving source request can affect where a helper is realized.
Compiled expression dependencies do not encode that elaboration event or its
ownership condition. Some helper keys were already in the cone; the missing
relationship was source-to-realization/ownership, not helper-key membership.
The outside-cone example instead exposes the gate's preservation of generated
families belonging to retained definitions. Private `_simp`/`_proof` changes
without a resolved caller remain unresolved module groups; the same individual
cause is not asserted for every delta.

Upstream compiler source files were fetched at the pinned commit and matched
installed source bytes exactly; [hash verification](../evidence/generated-2026-12-03/compiler-sources/verification.json).
[Complete two-trial ledger](../evidence/generated-2026-12-03/nonvanishing/completed-diagnostic-findings/nonvanishing-new-a-soundness-findings.json.gz)
and [one-helper recovery ledger](../evidence/generated-2026-12-03/nonvanishing/recovery-inventory-finding/nonvanishing-tested-recovery-soundness-findings.json.gz)
retain exact keys/modules, cone membership, source owners and possible removed
realizers. No invalid proof result was published and no inventory, target,
axiom or kernel check was weakened.

## Resources and cleanup

Wall seconds are per owned run, including input checks and reporting. RSS is the
maximum of the tool and outer samples; minimum free is their minimum. Bytes are
host free bytes, not summed APFS allocated sizes.

| Run | Rebuild slots | Wall seconds | Peak RSS bytes | Minimum free bytes | Free after bytes |
|---|---|---|---|---|---|
| nonvanishing-new-a | 2 | 6810.682 | 16895508480 | 34498854912 | 42060083200 |
| nonvanishing-tested-recovery | 1 | 4080.701 | 16122413056 | 34285780992 | 35209637888 |
| nonvanishing-refined-recovery | 4 | 4682.391 | 23470342144 | 29995851776 | 30610739200 |
| grh-new-a | 0 | 125.933 | 857079808 | 30559428608 | 30559002624 |
| nonvanishing-retained-a | 1 | 914.125 | 24530518016 | 26996674560 | 27236085760 |
| nonvanishing-lexical-small | 0 | 102.337 | 3933306880 | 28274806784 | 28274798592 |

Block initial host free: 38774743040 bytes. Minimum sampled across these runs:
26996674560 bytes. Peak owned RSS: 24530518016 bytes. Current snapshot: 28274135040 free
bytes. Snapshot UTC: 2026-12-04 03: 38: 52. Concurrent host writers and APFS sharing prevent exclusive attribution
of a host free-space change to a folder or erase.

Failed ordinary root artifact cleanup erased 10746 files in each diagnostic
trial and 10500 files in the 290-command trial. Observed host changes were
44389236736→45340733440 (+951496704),41113509888→42037923840 (+924413952),
and 34563833856→35485659136 (+921825280) bytes. Terminal scratch cleanup
receipts retain their own before/after values and preserve embedded setup,
trace, cache, log, receipt, provenance and evidence children.

The maintainer separately approved the exact 1800-file setup manifest
`52e3def3b60e489b9689a8582e6b9784e82f59c6c8efa5a5e88c1c2061a7ed69`.
After hash/inode/mtime and retained-input checks, those failed private files were
erased. Logical bytes: 6560891532. Host free: 40626585600→47191715840,
observed gain 6565130240 bytes. The 7456 root-build setup files in both baselines
and current results contained no reference to that failed candidate; an
additional dependency-cache audit also found none.
[Exact manifest, approval and erase journal](../evidence/generated-2026-12-03/approved-failed-setup-erase/result.json).

[Per-candidate copy observations](../evidence/generated-2026-12-03/candidate-copy-observations/summary.json)
record each admitted APFS method and host free before/after, rather than
allocated folder sizes. The successful Nonvanishing clones used 13 recursive
root clones plus 1 isolated package clone; GRH used 17+1. Copy admission uses
16 KiB per tree entry plus 64 MiB, not a cap on shared payload allocation. Host
copy deltas include concurrent free-space gains and cannot calibrate an
exclusive metadata bound from this block alone.

The separate 1759-file recovery setup list remains **not approved and not
erased**: 6788457516 logical bytes, manifest
`05fbf1ebccd8d28ec59712866d1b950d74cd069ff33cbc39d9b8c8d137790485`, at
`${HOME}/stage1-runs/relax-e-1203/recovery-e-failed-generated-setup-erase-proposal.json`.
The earlier exact approval is not reused. All retained baselines, prior/current
published results, unlisted setup state, Mathlib/helper caches, logs, receipts,
provenance and evidence remain. No allocation cap or unrelated-job action was
introduced.

## Validation and reproduction

84 pure checks passed. The Lean 4.34.1 kernel fixture passed in 77.823 s, including
bound subset selection, wrong-graph refusal before copy and a lexical shadowing
probe with a complete gate. The Lean 4.35.0 local fixture was refused before its
first build at 27929509888 free bytes versus 28000000000 required; it was not a
source failure. A second local 4.35 attempt reached its export admission,
then refused at 28274397184 bytes versus 31500000000 required by the default
export allowance. Both refusal logs are kept. Linux full-tier validation belongs to the hosted fixture workflow,
not asserted from Darwin. GitHub Actions currently returns an active workflow
through the local CLI. The planned single run has sequential 2+10+10 minute job
timeouts, within the 30 runner-minute block cap and the user's confirmed included
quota/$0 spending limit. Its final result is recorded in the PR checks.

All nine gate/helper files and the `check_inventory` AST match PR 9; the ledger
is in [gate invariance](../evidence/generated-2026-12-03/local-validation/gate-invariance.json).
Inputs: readable GRH `72fead102f663d5c7a407964a13dc0cf9d977207` / Lean `4.35.0`;
openai/math `3344da59991ed94f9ba711217b29c1d760badfa6` / Lean `4.34.1`. Exact graph,
mapping, cone, target configuration, source-plan, gate and runtime source hashes
are bound in [reproduction pins](../evidence/generated-2026-12-03/local-validation/reproduction-pins.json)
and each collected run's `spec.json`, `source-reference.json`, plan and validation.

Reproduce with a new disjoint output and the recorded limits:
`reference-prune --finish-class-a --only-class A --relax-generated-family`.
Use `--classify-only` to revalidate and classify without a candidate;
`--proposal-ids` for recorded source-closed subsets; `--restore-inventory-from`
for the hashed unchanged diagnostic recovery; `--retry-retained-a` for the old 87;
and `--retry-lexical --proposal-ids` for the optional lexical cohort. For a single-candidate replay of the accepted 268, use the
[bound268 IDs](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/nonvanishing-accepted-268-proposal-ids.json)
and [recipe](../evidence/generated-2026-12-03/nonvanishing/nonvanishing-refined-recovery/reproduce-accepted-268-spec.json)
from the retained PRD input, with two rebuild slots. That recipe was not executed
again in this block; the source state already passed the reported gate.
Admission still applies. Source and
build-only checkpoints are not published results. Only the complete gate can
advance a current alias.

Remaining decisions: the full GRH cohort needs 42250445681 free bytes on its
retained input. The pending exact setup exception may make room for a prefix;
its real gain is unmeasured until approved. The unselected Nonvanishing cohorts
need new current-input forecasts. No source command in a failed module group is
claimed individually necessary, and no unrun cohort is claimed validated.
