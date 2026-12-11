# Proof-reducer: target-directed Lean project reduction

## Abstract

Proof-reducer copies a pinned Lean project, identifies source outside selected targets' compiled and source-reference dependencies, proposes deletions, and accepts only candidates that pass build, stock kernel replay, axiom audit and exact target-statement comparison. It emits a project or patches. It does not rewrite proofs or establish a globally minimal program. Results are target-specific, not whole-library API-preservation claims.

## Method

A module pass extracts the target import closure. A declaration pass maps compiled records to source commands using `.ilean` ranges, retains conservative command classes, and computes a surviving-source-reference fixpoint. Sweep and reference-A batches rebuild with bisect/restore. Mapped compiler-generated families are recorded separately; authored and unknown inventory changes must match the plan exactly. Root-package source counts exclude dependencies. Module extraction and within-closure pruning have different denominators. [METHOD](METHOD.md) and [GATE](GATE.md) define these steps and tiers.

## Results

Nonvanishing (R001) extracted 2,924 files from 189,309 and removed a further 26.9% of closure tokens. Readable GRH (R002) removed 0.45%. Fresh AI-generated zeta23 (R003) removed 10.69%; DeepMind symbolic security (R004) removed 0% after generic packaging fixes. The human-written Batteries target (R005) removed 9.19%. Savings on newly tested AI-written code matched the human control in scale, so these observations do not establish an AI-specific phenomenon. Large additional reductions in dependency-heavy proofs need proof rewriting, which this command does not perform. Experimental folding results R008–R009 are separate from the CLI.

The current v0.3 experiments are separate from the released results. Precision
is accepted source commands divided by the commands proposed by the same
frozen analysis. A failed gate, a restore and an untested budget withdrawal are
distinct outcomes. No untested proposal is counted as a proved false positive.

| Experimental corpus | Closure tokens saved | Precision: accepted / candidates | Recall test status |
| --- | ---: | ---: | --- |
| Batteries | 940 / 7,719 (12.18%) | 13 / 13 commands | 2 of 58 leaner-only names already covered by the new gated result; remaining tests pending |
| SardMoreira | 5,070 / 40,239 (12.60%) | 69 / 69 commands | Outside the requested disagreement test |
| zeta23 | 72,914 / 677,650 (10.76%) | 502 / 502 commands | 6 of 63 leaner-only names already covered by the new gated result; remaining tests pending |

The [frozen recall pool](evidence/v03-leaner-only-recall-pool.json) comes from
the original comparison, preserving its 63 zeta23 and 58 Batteries names. Each
name will be tested individually or in a dependency-safe source-command group
against the same mandatory gates, including names retained by conservative
rules. Group membership and any additional generated family will be explicit.
An unmapped case is untested, not a failed gate. General causes will receive a
regression and a rerun. The resulting recall estimate is limited to this tested
disagreement pool; it cannot establish complete project-wide recall. Coverage
of the old published path and the final implementation will be reported
separately, without mixing command and constant-name denominators.

Matched timing measurements are pending; current merged retained-baseline
trials are not paired comparisons against the historical original runs.

| Corpus | Condition | Original `--slow` | Experimental `--merged` | Included work |
| --- | --- | --- | --- | --- |
| SardMoreira | Cold | Pending | Pending | Empty dedicated caches; dependency fetch, baseline build and every gate |
| SardMoreira | Warm | Running | Pending | Same verified baseline and byte-identical cache seeds; baseline build/replay excluded |
| zeta23 | Cold | Pending | Pending | Empty dedicated caches; dependency fetch, baseline build and every gate |
| zeta23 | Warm | Pending | Pending | Same verified baseline and byte-identical cache seeds; baseline build/replay excluded |

Both paths use the same source pin, targets, patch mode, parallelism and memory
limit. SDK installation is excluded from both. Cache setup and verification are
reported separately; OS file-cache state is uncontrolled. Analysis-only
`report --fast` requires compiled input and is timed separately. No speedup
multiple is claimed before the paired cold and warm tables are measured.


Analysis-only `report --fast` measurements are complete. Cold here means an empty
analysis cache on an already compiled input, not a fresh project build. Both
conditions read the same source and compiled artifacts. No source rebuild,
baseline verification or candidate gate ran in these four commands.

| Corpus | Cold analysis cache | Warm analysis cache | Candidates | Accepted by published path | Accepted by merged v3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SardMoreira | 201.061 s | 106.534 s | 69 commands | 68 / 69 | 69 / 69 |
| zeta23 | 400.074 s | 317.436 s | 502 commands | 495 / 502 | 502 / 502 |

Times are outer command wall times; cache preparation is excluded. Acceptance
is exact source-command-span overlap with independently kernel-gated deletion
sets, not a gate performed by `--fast`. All cold/warm candidate spans match.
A candidate absent from the published result is not thereby proved necessary.
The merged result accepts those additional commands. These finite samples do
not establish recall; the separate leaner-only gate tests remain pending.

[Timing and precision receipts](evidence/v03-fast-report-timings-2050.json).

The original RH archive's source-constant module analysis found an 8.35% token upper bound (R006), not a verified deletion set. A005 removed 71 modules, 4,534 lines and 74,838 tokens at rebuilt-kernel tier (R007); unchanged-module replay remains incomplete. Larger canaries failed on source/elaboration dependencies absent from a constant-reference closure. The old 13.53% projection is superseded and is not a saving.

[COMPARISON](COMPARISON.md) measures leaner and `#show_unused` on the same retained unpruned target closures. Leaner reported 522 zeta23 and 63 Batteries findings; its unmodified deletion outputs failed to build on both inputs. `#show_unused` found 162 Batteries warnings, including all 13 names accepted by this tool, and zero in the zeta23 root wrapper file. Its file-local warning analysis is not a whole-library minimizer. This comparison covers two inputs and does not establish a general tool ranking.

Current-main outreach is reported separately: [SardMoreira](outreach/sardmoreira.md) and [riemann-hypothesis](outreach/riemann-hypothesis.md). Diagnostic candidates, time-admission withdrawals and failed baselines are not counted as accepted removals. A short-budget SardMoreira run accepted no deletions because no deletion rebuild was admitted. Its corrective default-budget run (R010) completed unattended: 68 commands, 576 lines and 7,237 tokens removed (16.68% of original-package tokens), exported as two directory patches with both final project and fully patched input at kernel tier. Fifty rebuilds were used; 39 of the sweep's 46 withdrawn proposals were later accepted by the reference fixpoint. The RH cache hook could not find the supported Python interpreter despite the CLI using Python 3.13; automatic source fallback exhausted the selected budget. A generic launcher fix and child-process regression address interpreter propagation; they do not retroactively pass the corpus.

## Limits

Source metadata omits some namespace, notation and elaboration dependencies. Independent mapping samples can disagree for conservatively retained or unmapped records; a passed safety criterion is not complete agreement. Build and proof gates decide acceptance. Instances, attributes, syntax, initialization and unknown commands constrain savings. An unchanged target type does not preserve every non-target client's API.

Runtime depends on cache availability, import contexts and rebuild fan-out; static token estimates are not performance forecasts. Development validation required disclosed operator interventions, so it did not achieve zero-intervention execution on every corpus. Compiler support is pinned, with separate fixtures for release candidates. Full independent Comparator assurance is claimed only for a passing compatible run, not all kernel results. Evidence bundles contain sanitized receipts and hashes rather than the large compiled archives; reproduction requires the pinned projects and dependencies.
