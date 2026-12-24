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

The patch removed 10,874 numbered, generated-looking lemmas across 61 files. None of the six results uses them. It left 283 other declarations for review. The closure went from 15,206,059 to 14,201,815 tokens and from 1,806,034 to 1,707,354 counted lines. Blank lines do not count.

Across the selected package, tokens fell from 15,207,028 to 14,202,784 and counted lines from 1,806,858 to 1,708,178. This excludes other LeanPool projects.

## Verification

The original, the reduced project and a clean copy with the patches applied passed kernel checks. Each also passed fresh replay for all three target modules, nine checks in total. The submission theorem’s replay covered 3,161 modules.

## Reproduce the cleanup

This command requires the development revision below. It does not work with v0.5.1. The `keep.txt` file protects the entry point and declarations in mutual blocks from deletion. Use proof-reducer revision `5d088f5bb8900ff2a490ecccb4ef018907960535` and Lean 4.36.0. Set `SDK` to the Lean installation directory. Start in an empty directory. Only local paths have been replaced in the command. The sparse checkout excludes the challenge stub.

```sh
git clone --no-checkout https://github.com/leanpool/lean-pool.git lean-pool
git -C lean-pool sparse-checkout set --no-cone '/*' '!/LeanPool/*' '/LeanPool/NFWeakPartition.lean' '/LeanPool/NFWeakPartition/' '!/LeanPool/NFWeakPartition/Challenge.lean'
git -C lean-pool checkout --detach 29f0f1ef24a2f179d87623622d46b81804752e74
cat > keep.txt <<'KEEP'
main
NFChoice.DefinitionLeaves.AlphaTransport.AlphaClass.holds_iff
NFChoice.DefinitionLeaves.AlphaTransport.AlphaClass.reflOfFresh
NFChoice.DefinitionLeaves.AlphaTransport.AlphaClass.reflOfReflOn
NFChoice.DefinitionLeaves.AlphaTransport.AlphaWff.holds_iff
NFChoice.DefinitionLeaves.AlphaTransport.AlphaWff.reflOfFresh
NFChoice.DefinitionLeaves.AlphaTransport.AlphaWff.reflOfReflOn
NFChoice.DirectNominalPrf.Nominal.TAlphaClass.reflOfFresh
NFChoice.DirectNominalPrf.Nominal.TAlphaWff.reflOfFresh
NFChoice.DirectNominalPrf.Nominal.Totalization.lowerClassPredOption_some_totalize
NFChoice.DirectNominalPrf.Nominal.Totalization.lowerWffOption_some_totalize
NFChoice.SemanticCore.Class.mem_vars_of_mem_fv
NFChoice.SemanticCore.Wff.mem_vars_of_mem_fv
KEEP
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
