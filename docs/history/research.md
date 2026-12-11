# proof-reducer: research notes (2026-11-25)

Companion to plan.md (v3). Open questions from the plan and the eng review are listed by phase, each with what was found, what it means for the plan, and its sources. "Unverified" means only one source was found or the claim is from memory.

---

## Headline findings (these change the plan)

1. **Multi-file compression benchmarks already exist.** LeanLean (ETH SRI) has 64 real Lean repositories, up to 174k lines each. An agent gets 12 h, 8 CPUs and 64 GiB per repo, the result must pass Comparator, and the score is the % reduction in Lean tokens. A newer round, LeanLean October, adds 32 repos, including a band over 1M tokens. MathCompressionBench scores kernel proof-term node count. Both answer the eng review's "no multi-file benchmark" concern, and both come with verification tooling and published scores to compare against.
2. **Most measured compression so far is deletion, not abstraction.** On LeanLean October, deleting live declarations accounts for most of every model's score: about 41 to 51 points of a 43 to 50% net. "Added declarations" is a net cost for every model. The one large abstraction win was Opus 5.5 defining about 10,600 macro notations for 14 points, which the authors flag as not clever. Takeaway: dead-code and dependency elimination is the cheap big win, and real abstraction mining is still largely unsolved. That's good news for our differentiator, but it confirms it's the risky part.
3. **The RH archive is available, reproducible, and full of dead code.**
   - Source: 14 parts at alpo.ge, plus GitHub mirrors that this workspace can clone.
   - Size: 175,187 files, 17,374,215 lines.
   - Pins: Lean v4.33.1, Mathlib 0df444a3.
   - Dependency cone: the RH theorem uses about 69% of the archive's theorems (1.09M of 1.59M). About 495k theorems are unused.
   - The community is already cleaning it up. One PR pruned 181 unused declarations in one directory. A replay fork bundled files down to 47,881 modules (−67.9% files) and is porting to Lean 4.36.
   - The target is moving, so pin to the original hash and treat community forks as baselines.
4. **The proof's validity is contested.** A PhilArchive paper (Nielsen) argues the formal proof is vacuous: a geometry predicate defined as True, and "extraction lemmas" that are never called. Lean FRO / Mathlib statements and several independent builds confirm that the formal statement checks, using only the standard axioms. That is a different question from whether the formal statement captures the math. For us, dead-code and dependency-cone analysis doubles as an audit tool. Stay neutral; don't adjudicate.

---

## Phase 0: foundation and risk check

### Q: Can we get the archive, and what does it take to build?
- Archive: lean.tar.gz, 239,275,554 bytes, SHA-256 9631b4f0…49c7fc. 14 parts from alpo.ge, and mirrors on GitHub, e.g. CocoSgt/riemann-hypothesis-lean (about 234 MB packed, 1.3 GB checked out), tamnd/riemann-lean, Deicyde/riemann-hypothesis.
- Toolchain: Lean v4.33.1, Mathlib 0df444a360eaa60ab8c11dca51a86af692955474. `autoImplicit = false`, global maxHeartbeats 4,000,000, and `maxHeartbeats 0` in 4 files.
- Measured builds:
  - 13.4 h on 32 cores, 128 GB RAM, 150 GB disk, 183,893 jobs (leecrossley).
  - 401 min on 94 cores, 377 GB RAM (Nondual-Observer).
  - About 20 h projected on 256 cores at about 140 jobs/min (Hertaspace). This disagrees with the other two; the other two are more consistent with each other.
- Kernel replay: 2.70M declarations in 57 min on 28 threads. Single-threaded `leanchecker --fresh Main`: about 10 h 17 min.
- lean4export: 89 min, 61.6 GB export.
- Cache: the community mirror's project cache is 4.94 GB, and it needs about 100 GB of disk.
- **Implication:** one full build costs about 400 to 800 core-hours. Phase 0 can never rebuild the whole archive per change. The commit tier must be incremental per module, as the reviewer said, and Phase 4 needs shared, prebuilt .olean caches.

### Q: What does the archive look like (for the extractor and the repetition slice)?
- Layout:

  | Directory | Files | Lines | Avg lines/file |
  |---|---|---|---|
  | Development/ | 141,928 | 12.2M | ≈86 |
  | Formalism/ | 18,254 | 3.2M | |
  | GroundTheory/ | 8,507 | 1.1M | |
  | ReciprocityTheory/ | 3,845 | 563K | |

  Plus smaller libraries. Overall about 99 lines/file.
- Structure: an 8-theorem trunk with large branches (54k, 56k, 52k and 89k declarations). Longest import chain: 203 modules.
- Declarations: 1,468,419 in the full export, 1,246,110 of them theorems. Index-based estimates put 256k to 292k declarations outside the RH closure. The module-level cone puts about 27.5k of 175k modules outside, though another analysis says every file is in Main's import closure (file-level reachable, declaration-level dead).
- Static census: no sorry, admit, axiom or native_decide. 124 `decide +kernel` sites in 34 files. 22 files define custom macro/elab/syntax. One file copies declarations under new names via `addDecl`. The community refers to repeated "clump member" preambles.
- Not yet published by anyone: tactic frequency, file-size distribution, repetition statistics. **Our repetition slice would be new data.**
- **Implications:**
  - First move on the archive: declaration-level dead-code elimination using the existing dependency-cone scripts (leecrossley's cut.sh takes about 10 min). Cheap, large and well understood.
  - Second: preamble/boilerplate dedup and file bundling (community forks show this is mechanical).
  - Only then: the repetition slice for real abstraction mining.

### Q: Which oracle tooling? (inner tier)
- **leanprover-community/repl.** Reuses environments by id, pickles envs and proof states to disk (`pickleTo`, `unpickleEnvFrom`, `unpickleProofStateFrom`; stored as diffs against imports, memory-mapped). File mode with `"allTactics": true` returns each tactic with its position, goals and proof state. Tactic mode can't yet splice a finished proof back over the original sorry.
- **Kimina Lean Server.** A pool of pre-started REPL workers plus an LRU import cache, behind a REST API. Measured about 0.16 to 0.18 s mean per proof with 64 workers on small competition proofs. In AXLE's test it had 0.75 s median latency at concurrency 8 on one r7a.2xlarge, vs 5.1 s for plain Lean.
- **Pantograph.** Extracts before/after goal states, supports have/let/conv/calc, can resume sorry drafts, reads and adds environment symbols, extracts tactic data. Best fit for the extractor and for goal-aware moves.
- **LeanInteract.** A Python wrapper over the REPL that backports features. Its README listed support only up to v4.32.0-rc1. **Unverified for v4.33.1. Check before relying on it.**
- **Implication:** build the inner tier on Kimina or our own REPL pool. Use Pantograph or the REPL's allTactics for extraction. Don't hand-roll worker management.

### Q: Commit-tier verification and the axiom audit?
- **lean4checker:** replays a module's environment through the kernel; `--fresh` replays from an empty environment (single-threaded, slow).
- **Comparator** (Lean FRO): sandboxed judge. Checks the statements match a trusted Challenge file, permitted axioms only, and kernel acceptance, optionally plus the independent nanoda kernel. `lake comparator` requires Lean ≥ 4.35, so the community runs judging on 4.36 while the project builds on 4.33.1.
- **Implication:** the commit tier ends in Comparator with a Challenge.lean holding the 5 protected statements, which is exactly how LeanLean scores. Plan for a two-toolchain setup (build on 4.33.1, judge on ≥4.35), or port to 4.36 like the community forks.

### Q: Baselines: is AXLE usable?
- AXLE is a free hosted service (API key, Python SDK/CLI/MCP), with no stated server license. It doesn't support multi-file projects generally: each environment has a fixed import header. Custom projects must be pre-registered. No tactic-state manipulation.
- Its `simplify_theorems` removes linter-flagged unused tactics and unreferenced haves, iterates to a fixpoint, and rolls back on error. The individual passes aren't documented.
- **Implication:** confirms the reviewer. Get a one-off reference number on single-file benchmarks only. Not usable on the archive.

### Q: Which linters are free deletion candidates?
- Mathlib `linter.unusedTactic`, Batteries `unusedHavesSuffices`, core `linter.unusedVariables`, `linter.unusedSimpArgs`.
- Known false positives: unusedSimpArgs misses simproc uses, unusedHavesSuffices has reported bugs, and unused `obtain` isn't detected.
- **Implication:** treat linter output as candidates and always gate through the oracle, never trust it directly. Linter-only reduction is small: about 9% on miniF2F and 7% on PutnamBench in ProofOptimizer.

### Q: Which benchmark first?
- Single-proof: ProofOptimizer's sets are Goedel-Prover-V2-32B outputs, 194 miniF2F (mean length 334) and 75 PutnamBench (mean 1468), checked on Mathlib 4.19.0. **No code/data release was found in the paper.** We might have to regenerate them.
- Lean Refactor Arena: 60 problems (ArkLib, CSLib, LeanPool, PhysLib, Strata, PutnamBench), scored on length (L), heartbeats (H) and cross-toolchain compatibility (Z). One published entry (code at github.com/bobbercheng/lean-refactor-closed, unverified) scored 86.3, top was 92.6. Its model-free CPU stages, 28 to 30 named rewrite ops, are a ready-made move catalogue.
- Multi-file: LeanLean (64 repos; code at eth-sri/lean-lean) and LeanLean October (32 repos), plus MathCompressionBench (proof-term node count, `./check` tooling).
- **Implication: change the Phase 0 benchmark to LeanLean** (multi-file, scored like our target, published model scores, Comparator-verified). Keep one single-proof set (Refactor Arena, which is available) for fast inner-loop iteration. Use MathCompressionBench's node count as our "elaborated term size" metric instead of building our own.

### Q: Compute projection
- From the numbers above: a full archive build is about 400 to 800 core-hours. Inner-tier checks on competition proofs are about 0.2 to 1 s. Archive declarations will be slower, since they need archive imports in the env.
- A rough Phase 4 estimate: 1.47M declarations × N attempts × t seconds. At N=20 and t=1 s that's about 8,200 core-hours of inner-tier checks before commit builds. Feasible on rented cloud but not small. **Measure t on real archive declarations in Phase 0;** that's the number that decides Phase 4.

---

## Phase 1: minimal symbolic search

### Q: What move set, and what's known to work?
- ProofOptimizer: linter alone about 9%. Iterative LLM shortening reached 87.9% on miniF2F and 57.2% on PutnamBench, at large GPU cost (about 3,000 H100-hours per IMO problem).
- Refactor Arena entry: the most productive CPU ops were `projpath` (destructuring to projection paths), `lexsurf` (leading-dot constructors, dropped type ascriptions) and harvesting model-found closers. Most ops contributed little. Knowledge only helped when encoded as executed, gated passes. Prompts used 2.1% of suggested lemmas.
- Lean Refactor: 9,237 refactoring strategies mined from 200K long/short proof pairs, each annotated with compile-cost change and toolchain compatibility.
- **Implication:** the Phase 1 moves are deletion, ddmin, automation swap, plus the cheap surface ops from the Arena entry (projection paths, dot constructors, dropping ascriptions). Treat Lean Refactor's strategy bank as a Phase 3 resource if it's released (no release link found).

### Q: Scorer and Goodhart risk (evidence)
- Shorter proofs can be much slower: ProofOptimizer saw 0.9 s → 10.8 s and 4.9 s → 74.6 s when `interval_cases`, `simp_all` or `nlinarith` replaced faster methods. Optimizing heartbeats instead of length gave more speedups for slightly less shortening.
- Lean Refactor: length and compile time are only weakly correlated, and length-only retrieval roughly doubled compile time on miniF2F.
- The Refactor Arena entry's gate: same statement, forbidden-construct filter, compiles on at least as many toolchains, no sorry plus an axiom audit, and a win in a paired back-to-back measurement. Reruns weren't reproducible: 52 problems changed between runs with the means differing by 0.007.
- **Implication:** the reviewer's scorer changes are backed by evidence. Adopt the Arena gate nearly verbatim. Use paired measurements for heartbeats. Expect run-to-run noise and use multiple seeds for comparisons.

---

## Phase 2: abstraction mining

### Q: Does prior art show lemma extraction works?
- REFACTOR (ICLR 2024, Metamath): a neural model extracted 19.6% of the human-used theorems on unseen proofs. 16 new theorems extracted from the Metamath library were used on average 733.5 times and shortened proofs. Code: github.com/jinpz/refactor. Metamath has a single inference rule, so it's much simpler than Lean.
- babble (POPL 2023): library learning with e-graphs plus anti-unification, which finds abstractions modulo equations (e.g. commutativity) that purely syntactic methods miss.
- Stitch (from memory, unverified here): fast top-down library learning over lambda-calculus programs. It would need tactic ASTs translated to s-expressions.
- Tactic-library discovery for Rocq (arXiv 2503.24036), compared against Peano's anti-unification baseline.
- "How Far Apart Are Two Proofs?" (arXiv 2611.31811): proposes anti-unification of abstracted proof terms to detect the same method across theorems. Lean 4/Mathlib replication on 19 proofs.
- LeanLean October: extracted declarations were net-negative for every model. Abstraction is where agents currently fail.
- **Implication:** the method exists in simpler settings (Metamath, programs). In Lean at repo scale it's open, which is both the opportunity and the risk the reviewer flagged. Start with syntactic anti-unification over normalized tactic subtrees and repeated have statements. Add e-graph equivalence (babble-style) only if syntactic mining plateaus.

### Q: Readability / "nameable" evaluation
- No readability study in ProofOptimizer or Lean Refactor. Lean Refactor uses fewer dependencies as a proxy (reduced in 42 to 67% of cases).
- **Implication:** we'd need a small preference set ourselves. Nobody has published one, which is an open contribution.

---

## Phase 3: tuning and models
- The Refactor Arena entry: rules built from specific problems overfit, and a heartbeat module tuned on warm-up raised warm-up scores but not held-out ones. Small effects need paired tests.
- OpenEvolve (open-source AlphaEvolve): you mark code blocks to evolve and supply an evaluator returning metrics. It supports Claude Code CLI as a backend.
- **Implication:** confirms the reviewer. Use Optuna/config search on held-out data with paired, multi-seed evaluation. OpenEvolve only with a large held-out set.

## Phase 4: archive scale
- The community is already doing the easy compression: a dead-declaration-pruning PR (181 declarations in one directory), and bundling to 47,881 modules (−67.9% files) on a 4.36 port.
- The independent verification repos give scripts for build, dependency cone, kernel replay and Comparator.
- **Implication:** Phase 4 should build on the community fork, not the raw archive, or report results against both. Our unique contribution is abstraction mining plus measured, verified compression numbers, not dead-code removal.

---

## Remaining unknowns (to measure, not research)
1. Inner-tier check latency on real archive declarations (needs archive oleans).
2. Repetition statistics in the archive (the repetition slice). Nobody has published these.
3. Whether LeanInteract/Kimina/Pantograph work on Lean v4.33.1 (or 4.36 if we follow the community port).
4. Whether ProofOptimizer's evaluation sets are obtainable (if not, use the Refactor Arena set).
5. Whether the Lean Refactor strategy bank will be released.

## Sources
- Archive and builds: github.com/CocoSgt/riemann-hypothesis-lean · github.com/leecrossley/riemann-lean-account · github.com/vincitamore/riemann-lean-account · github.com/Hertaspace/alpoge-rh-lean-verification · github.com/Nondual-Observer/rh-lean-reproduction · math.mit.edu/~drew/grh/ · github.com/tamnd/riemann-lean · github.com/nasqret/riemann-rev · github.com/leanprover-community/riemann-hypothesis (and PR #3283) · github.com/rohanarun/alpoge-rh-replay · github.com/jimjamzola/RH-Alpoge-Reconstruction · philarchive.org/archive/NIEIOT-2v13
- Tooling: github.com/leanprover-community/repl · arxiv.org/abs/2410.16429 (Pantograph) · arxiv.org/abs/2504.21230 (Kimina) · github.com/augustepoiroux/LeanInteract · github.com/leanprover/lean4checker · reservoir.lean-lang.org/@leanprover/Comparator · arxiv.org/pdf/2606.26442 (AXLE)
- Prior art and benchmarks: arxiv.org/abs/2510.15700 (ProofOptimizer) · arxiv.org/abs/2605.22885 (ImProver 2) · arxiv.org/abs/2605.20244 (Lean Refactor) · arxiv.org/pdf/2611.13011 (Refactor Arena entry) · leanleanbench.com · github.com/eth-sri/lean-lean · matharena.ai/leanlean_october/ · github.com/MathCompressionBench/mcb · arxiv.org/abs/2402.17032 (REFACTOR) · arxiv.org/pdf/2212.04596 (babble) · arxiv.org/pdf/2611.31811 · arxiv.org/pdf/2503.24036
