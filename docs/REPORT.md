# Proof-reducer: target-directed Lean project reduction

## Abstract

Proof-reducer copies a pinned Lean project, identifies source outside selected targets' compiled and source-reference dependencies, proposes deletions, and accepts only candidates that pass build, stock kernel replay, axiom audit and exact target-statement comparison. It emits a project or patches. It does not rewrite proofs or establish a globally minimal program. Results are target-specific, not whole-library API-preservation claims.

## Method

A module pass extracts the target import closure. A declaration pass maps compiled records to source commands using `.ilean` ranges, retains conservative command classes, and computes a surviving-source-reference fixpoint. Sweep and reference-A batches rebuild with bisect/restore. Mapped compiler-generated families are recorded separately; authored and unknown inventory changes must match the plan exactly. Root-package source counts exclude dependencies. Module extraction and within-closure pruning have different denominators. [METHOD](METHOD.md) and [GATE](GATE.md) define these steps and tiers.

## Results

Nonvanishing (R001) extracted 2,924 files from 189,309 and removed a further 26.9% of closure tokens. Readable GRH (R002) removed 0.45%. Fresh AI-generated zeta23 (R003) removed 10.69%; DeepMind symbolic security (R004) removed 0% after generic packaging fixes. The human-written Batteries target (R005) removed 9.19%. Savings on newly tested AI-written code matched the human control in scale, so these observations do not establish an AI-specific phenomenon. Large additional reductions in dependency-heavy proofs need proof rewriting, which this command does not perform. Experimental folding results R008–R009 are separate from the CLI.

The original RH archive's source-constant module analysis found an 8.35% token upper bound (R006), not a verified deletion set. A005 removed 71 modules, 4,534 lines and 74,838 tokens at rebuilt-kernel tier (R007); unchanged-module replay remains incomplete. Larger canaries failed on source/elaboration dependencies absent from a constant-reference closure. The old 13.53% projection is superseded and is not a saving.

[COMPARISON](COMPARISON.md) measures leaner and `#show_unused` on the same retained unpruned target closures. Leaner reported 522 zeta23 and 63 Batteries findings; its unmodified deletion outputs failed to build on both inputs. `#show_unused` found 162 Batteries warnings, including all 13 names accepted by this tool, and zero in the zeta23 root wrapper file. Its file-local warning analysis is not a whole-library minimizer. This comparison covers two inputs and does not establish a general tool ranking.

Current-main outreach is reported separately: [SardMoreira](outreach/sardmoreira.md) and [riemann-hypothesis](outreach/riemann-hypothesis.md). Diagnostic candidates, time-admission withdrawals and failed baselines are not counted as accepted removals. A short-budget SardMoreira run accepted no deletions because no deletion rebuild was admitted. Its corrective default-budget run (R010) completed unattended: 68 commands, 576 lines and 7,237 tokens removed (16.68% of original-package tokens), exported as two directory patches with both final project and fully patched input at kernel tier. Fifty rebuilds were used; 39 of the sweep's 46 withdrawn proposals were later accepted by the reference fixpoint. The RH cache hook could not find the supported Python interpreter despite the CLI using Python 3.13; automatic source fallback exhausted the selected budget. A generic launcher fix and child-process regression address interpreter propagation; they do not retroactively pass the corpus.

## Limits

Source metadata omits some namespace, notation and elaboration dependencies. Independent mapping samples can disagree for conservatively retained or unmapped records; a passed safety criterion is not complete agreement. Build and proof gates decide acceptance. Instances, attributes, syntax, initialization and unknown commands constrain savings. An unchanged target type does not preserve every non-target client's API.

Runtime depends on cache availability, import contexts and rebuild fan-out; static token estimates are not performance forecasts. Development validation required disclosed operator interventions, so it did not achieve zero-intervention execution on every corpus. Compiler support is pinned, with separate fixtures for release candidates. Full independent Comparator assurance is claimed only for a passing compatible run, not all kernel results. Evidence bundles contain sanitized receipts and hashes rather than the large compiled archives; reproduction requires the pinned projects and dependencies.
