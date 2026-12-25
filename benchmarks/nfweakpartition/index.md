# NFWeakPartition

Cleanup removed 1,004,244 tokens (6.60%) and 98,680 counted lines (5.46%) from the six targets and their local imports.

## Six targets

`LeanPool.NFWeakPartition.Submission.problem_NF_proves_not_WPP`

`NFChoice.Foundation.NFStandard.NF_proves_not_WPP`

`NFChoice.Foundation.NFStandard.models_NF_iff_literalHailperinNF`

`NFChoice.Foundation.NFStandard.nf_literalHailperin_deductivelyEquivalent`

`NFChoice.Foundation.NFStandard.models_NF_iff_HailperinNF`

`NFChoice.Foundation.NFStandard.nf_hailperin_deductivelyEquivalent`

The submission theorem, the foundation result and four equivalences were all preserved.

## What changed

The patch removed 10,874 numbered, generated-looking lemmas across 61 files. None of the six results uses them. It left 307 other declarations for review. The closure went from 15,206,059 to 14,201,815 tokens and from 1,806,034 to 1,707,354 counted lines. Blank lines do not count.

Across the selected package, tokens fell from 15,207,028 to 14,202,784 and counted lines from 1,806,858 to 1,708,178. This excludes other LeanPool projects.

## Verification

The original, the reduced project and a clean copy with the patches applied passed kernel checks. Each also passed fresh replay for all three target modules, nine checks in total. The submission theorem’s replay covered 3,161 modules.

## Fresh replay

Each cell gives the number of modules, the declarations eligible for replay and the elapsed seconds for one successful stock leanchecker --fresh run. The three import closures overlap.

| Target module | Original | Reduced | Applied patches |
| --- | --- | --- | --- |
| Equivalence | 2,493 · 237,862 · 75.1 s | 2,493 · 237,862 · 73.8 s | 2,493 · 237,862 · 74.1 s |
| NotWPP | 3,159 · 344,211 · 89.1 s | 3,159 · 325,655 · 87.9 s | 3,159 · 325,655 · 87.8 s |
| Submission | 3,161 · 344,219 · 89.2 s | 3,161 · 325,663 · 87.8 s | 3,161 · 325,663 · 87.6 s |

## Single build observations

With one worker, compiled dependencies and no compiled project modules, `lake build LeanPool` took 1,458.1 seconds on the original and 1,264.2 seconds after applying the patches. Each build ran once.

## Reproduce the cleanup

Use proof-reducer v0.6.0 with Lean 4.36.0. The `keep.txt` file protects only the entry point `main`. Dropping all 12 manual entries for mutual blocks left the same 10,874 names, with none added or lost. Set `SDK` to the Lean installation directory. Start in an empty directory. Only local paths have been replaced in the command. The sparse checkout excludes the challenge stub.

```sh
git clone --no-checkout https://github.com/leanpool/lean-pool.git lean-pool
git -C lean-pool sparse-checkout set --no-cone '/*' '!/LeanPool/*' '/LeanPool/NFWeakPartition.lean' '/LeanPool/NFWeakPartition/' '!/LeanPool/NFWeakPartition/Challenge.lean'
git -C lean-pool checkout --detach 29f0f1ef24a2f179d87623622d46b81804752e74
printf '%s\n' main > keep.txt
proof-reducer trim ./lean-pool \
  --out ./reduced \
  --emit-patches ./patches \
  --max-seconds 14400 \
  --baseline-seconds 7200 \
  --max-run-bytes 100000000000 \
  --build-growth-bytes 16000000000 \
  --merged \
  --keep ./keep.txt \
  --timings \
  --profile cleanup \
  --jobs 1 \
  --memory-gib 24 \
  --toolchain-dir "$SDK" \
  --cache-dir ./cache \
  --target LeanPool.NFWeakPartition.Submission.problem_NF_proves_not_WPP \
  --target NFChoice.Foundation.NFStandard.NF_proves_not_WPP \
  --target NFChoice.Foundation.NFStandard.models_NF_iff_literalHailperinNF \
  --target NFChoice.Foundation.NFStandard.nf_literalHailperin_deductivelyEquivalent \
  --target NFChoice.Foundation.NFStandard.models_NF_iff_HailperinNF \
  --target NFChoice.Foundation.NFStandard.nf_hailperin_deductivelyEquivalent
```
