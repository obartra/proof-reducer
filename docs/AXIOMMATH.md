# AxiomMath · Ramanujan tau · extract

The four-target extract saved **240 tokens (0.30%) and 12 counted lines (0.24%)** in the target closure. The reduced project retained all four results in the [project configuration](https://github.com/AxiomMath/ramanujan-tau-misses-primes/blob/58669f754852dbd4b7afa061b0272bd93ecf35b4/comparator.json) — `reduction_lemma`, `abc_bound_E2`, `abc_bound_E4` and `main_theorem`.

| Scope | Measure | Original | Reduced | Saved |
|---|---|---:|---:|---:|
| Target closure | LeanLean tokens | 80,421 | 80,181 | 240 |
| Target closure | Counted lines | 5,051 | 5,039 | 12 |
| Target closure | Compiled declarations | 687 | 684 | 3 |
| Whole package | LeanLean tokens | 81,566 | 81,326 | 240 |
| Whole package | Counted lines | 5,120 | 5,109 | 11 |
| Whole package | Compiled declarations | 727 | 724 | 3 |

The extract removed three lemmas from [solution.lean](https://github.com/AxiomMath/ramanujan-tau-misses-primes/blob/58669f754852dbd4b7afa061b0272bd93ecf35b4/RamanujanTauMissesPrimes/solution.lean) — `radical_E4_bound`, `E2Helpers.E2XBoundHelpers.denom_pos` and `E2Helpers.E2XBoundHelpers.cleared_ineq`. No file was removed. The closure still occupies one file. The package grew from two files to three because the reduced project adds a one-line import in `ProofReducerTrimmed.lean`. Counted lines exclude comments and blank lines.

## Verification

The kernel gate passed. All four statement types matched exactly. The root definition identity and inventory checks passed. The axiom audit found only `propext`, `Classical.choice` and `Quot.sound`. Comparator was unavailable for this pin.

Both projects also passed separate stock fresh replays on Lean 4.34.0-rc2. The four targets share a single module. Its compiled dependency closure contained the same 10,583 modules on both sides. The counts below come from compiled inventories. They exclude 3,725 partial and 716 unsafe declarations on each side.

| Single observation | Eligible declarations | Wall time | Peak RSS | Exit |
|---|---:|---:|---:|---:|
| Original | 771,245 | 970.16 s | 10.68 GiB | 0 |
| Reduced project | 771,242 | 970.83 s | 10.68 GiB | 0 |

The [measurement record](evidence/axiommath-extract.json) includes the replay markers, counts and receipt hashes.

## Reproduction

From a checkout of proof-reducer at `5aa46cfe7409b92d3301a37fe6feeda241a83816`, set `LEAN_SDK` to the absolute path of the Lean 4.34.0-rc2 installation. Use fresh input, output and cache directories.

```sh
git clone https://github.com/AxiomMath/ramanujan-tau-misses-primes.git ./input
git -C ./input checkout --detach 58669f754852dbd4b7afa061b0272bd93ecf35b4
python3 -m stage1.v01 trim ./input --out ./reduced --merged --profile extract \
  --timings --jobs 1 --memory-gib 36 --toolchain-dir "$LEAN_SDK" \
  --max-seconds 7200 --baseline-seconds 7200 --max-run-bytes 100000000000 \
  --build-growth-bytes 16000000000 --cache-dir ./isolated-cache \
  --target reduction_lemma --target abc_bound_E2 --target abc_bound_E4 --target main_theorem
(cd ./reduced.proof-reducer/passes/baseline-01/result && lake env leanchecker -v --fresh RamanujanTauMissesPrimes.solution)
(cd ./reduced && lake env leanchecker -v --fresh RamanujanTauMissesPrimes.solution)
```

Both logs should contain `replaying RamanujanTauMissesPrimes.solution with --fresh` and both commands must exit successfully.
