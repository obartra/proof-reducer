# Results

How much smaller real projects get, and what it costs in time and memory.

## Code removed

### [Four exponentials](https://github.com/openai/math/tree/25d68c071b4859f800ddbe07a3d51f37830104d2)

One theorem from a very large library · `split, then trim`

85.6%   

885,399 → 127,507 lines

4,808 → 690 files · Took 3 h 20 min and 20.6 GiB of memory · v0.8.1 · [Details](https://github.com/obartra/proof-reducer/blob/main/docs/SPLIT.md)

### [MarkoffModP](https://github.com/LeanPool/lean-pool/tree/29f0f1ef24a2f179d87623622d46b81804752e74)

14 theorems · `trim`

24.2%   

144,466 → 109,577 lines

Took 3 h and 12.2 GiB of memory · v0.7.0 · [Details](https://github.com/obartra/proof-reducer/blob/main/docs/MARKOFFMODP.md)

### [zeta23](https://github.com/anthropics/formal-math/tree/6bb031d7ecd6f25331359cd20e5d4333f389da9b/zeta23)

50 theorems, including every result the project lists · `trim`

15.4%   

80,911 → 68,418 lines

323 → 319 files · Took 5 h 47 min and 30.9 GiB of memory · v0.7.0 · [Details](https://github.com/obartra/proof-reducer/blob/main/docs/ZETA23.md)

### [NFWeakPartition](https://github.com/LeanPool/lean-pool/tree/29f0f1ef24a2f179d87623622d46b81804752e74)

Six theorems, removing only generated families of lemmas · `trim --emit-patches`

5.5%   

1,806,858 → 1,708,178 lines

v0.6.0 · [Details](https://obartra.github.io/proof-reducer/v/0.10.0/benchmarks/nfweakpartition/)

## How to read this

Every result passed all of the [checks](https://obartra.github.io/proof-reducer/v/0.10.0/verification/checks/), and its theorems have the same statements as before. Lines don’t include blank lines, comments or dependencies such as Mathlib.

How much you save depends on the project. A tidy one has little to remove. In a project by AxiomMath, `trim` removed [only 12 of 5,051 lines](https://github.com/obartra/proof-reducer/blob/main/docs/AXIOMMATH.md).

Times are from one Mac that was also doing other work, so treat them as a rough guide.
