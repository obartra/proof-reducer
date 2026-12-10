# proof-reducer: plan v5 (final, reconciled after second review)

## North star
Make **abstraction** (extracting reusable, human-meaningful lemmas across a large Lean codebase) measurable, searchable and eventually learnable. Deletion and per-proof shortening are mostly solved and are reused as baselines. Today, frontier agents lose tokens on the lemmas they add. Our goal is a system whose extracted lemmas pay for themselves, plus an explained dataset of those lemmas.

Ultimate corpus: the Alpöge/Claude RH archive (175,187 files, 17.4M lines, Lean v4.33.1, Mathlib 0df444a3).

## Changes from v4 (second review, all accepted unless noted)
1. The go/no-go now tests automated mining, after deletion, against a threshold set in advance. It no longer uses 5 hand-picked lemmas.
2. Abstraction gain is defined per lemma (call-site savings minus the lemma's own tokens), over a deletion-only baseline. Notation/macro compression is reported separately and doesn't count.
3. Phase 0 runs the go/no-go first with plain lake builds and the existing cone scripts. Infrastructure is built only if it passes. AXLE is cut. Timelines are re-estimated.
4. Toolchain: native toolchains plus Comparator for LeanLean. The archive stays on 4.33.1 with lean4checker, an axiom audit and a statement diff, plus Comparator on the 4.36 community port at milestones.
5. The archive decides go/no-go. LeanLean is the external scoreboard, split train/test by repo and frozen.
6. Layer 3 (plain-math statement, name, rationale) is still captured in Phase 2, because that context is the point of the dataset, but it's unvalidated there and only human spot-checked. Mechanical validation moves to before publication or training. (Partial accept: the reviewer suggested moving layer 3 entirely.)
7. The Move interface is a multi-file transaction from day one. The ledger schema is versioned, not frozen.
8. Phase 1 shrinks to deletion plus linter baselines. Phase 3 becomes a decision point, not a spec.
9. Added: licensing, storage, budget, reproducibility, publication.

## Principles
- Reuse before build. Existing tools sit behind one Move / Oracle / Scorer / Benchmark interface.
- Each phase shows a measured gain over the previous phase at an equal budget, on frozen held-out data, using paired, multi-seed comparisons.
- Stateless, content-addressed workers. Container images pinned per corpus.
- No model-written claim is published or trained on without a check.

## Scoring definitions (fixed before any experiment)
- **Size:** Lean syntax tokens, excluding comments, whitespace and imports (LeanLean's definition). Proof-term node count (MathCompressionBench's metric) and heartbeats are reported alongside.
- **Deletion baseline:** dependency-cone dead-code removal plus a linter/deletion fixpoint.
- **Per-lemma net gain:** tokens saved at all call sites minus the lemma's statement and proof tokens. Corpus abstraction gain is the sum over accepted lemmas, measured against the deletion baseline.
- **Notation rule:** macros, notations and syntax extensions are excluded from abstraction gain and reported as their own category.
- **Nameability:** share of the top-k lemmas (by net gain) where 2 raters independently agree on a name. The rater protocol is written before Phase 2 results are looked at.

## Ledger (versioned schema)
1. **What changed** (mechanical): a multi-file diff; move type; before/after spans and goal states; for abstractions, the template, its instances and their bindings.
2. **Why it's better** (measured): change in tokens, nodes and heartbeats; per-lemma net gain; use count; rejected alternatives with their scores (preference pairs).
3. **What it means** (Phase 2, unvalidated): plain-math statement, proposed name, rationale. A fixed random sample is spot-checked by humans. Back-translation validation happens before Phase 4 publication or any training.
Plus provenance: toolchain, Mathlib rev, corpus hash, config, seed, container image.

## Phase 0: go/no-go (4 to 6 weeks)
**Step A, the measurement (before building infrastructure):**
- Fetch the archive mirror, verify its hash against the original (9631b4f0…), and get oleans from the community cache (about 100 GB) instead of a 400 to 800 core-hour build.
- **Scope change (2026-11-26):** the archive has no independently rebuildable branches; the smallest branch closure (17,276 modules) is entirely shared and estimated at 96 h to rebuild. So statistics and editing are separated:
  - **Repetition statistics** come from compiled proofs, without re-elaboration: a term-level extractor reads have/letFun statements from prebuilt modules and normalizes them with the existing code. Run on a seeded, stratified 2,000-module archive sample, cross-validated against the source extractor on 50 modules. Term-only, auto-generated statements are flagged or excluded.
  - **Workset:** a set of 3,000 to 8,000 `Development/` modules edited together, with everything upstream prebuilt, chosen so that the workset plus its reverse dependencies rebuilds in one overnight run. Literature (577 exclusive modules) is reported only as a diagnostic.
- Run the dependency-cone script and apply dead-code removal to the workset. This is the deletion baseline.
- Run a deliberately simple scripted miner on the post-deletion workset: exact and alpha-equivalent duplicate `have` statements and tactic subtrees, extracted automatically into lemmas with call sites rewritten, checked with plain lake builds plus lean4checker, an axiom audit and a statement diff.
- Report the workset's repetition statistics next to the archive sample's, so it's clear whether the workset is typical.
- Report the automated miner's net abstraction gain next to a hand-picked ceiling (the top 5 picked by hand), and repeat on one held-out LeanLean repo in its native toolchain with Comparator.
- **Go threshold (set before running; proposed):** the automated miner achieves ≥ 3% net token reduction beyond the deletion baseline on the workset, with ≥ 20 lemmas of ≥ 5 uses each. Revisit the numbers only before running, never after.
- **No-go:** publish the repetition statistics and dead-code audit data, and stop or re-scope to an audit tool.

**Step B, infrastructure (only after a go):**
- Inner tier: Kimina or a REPL pool with pickled environments. Cache key: toolchain, Mathlib rev, transitive import hashes, declaration syntax, options.
- Commit tier: per-module lake builds over reverse dependencies, ending in Comparator (LeanLean) or lean4checker plus the axiom audit and statement diff (archive).
- Extractor (Pantograph or REPL allTactics), the multi-file Move transaction, and the ledger with layers 1 and 2.
- Measure inner-tier latency on real archive declarations and project the Phase 4 cost.
- Freeze the LeanLean train/test split by repo, weighting the over-1M-token band.

## Phase 1: deletion and linter baseline (1 week)
- Linter-guided deletion plus a ddmin fixpoint behind the gate: identical statements, forbidden-construct filter, no sorry, axiom audit, paired win.
- **Exit:** reproducible deletion baseline numbers on the workset and the LeanLean test split. This is the bar for Phase 2.

## Phase 2: abstraction mining (8 to 12 weeks)
- Grow the Phase 0 miner into syntactic anti-unification over normalized tactic subtrees and repeated have/goal statements: generalize hypotheses, rewrite call sites atomically across files, commit through reverse-dependency builds.
- Expect most of the engineering time to go to hygiene, implicit arguments and instance problems in generalized lemmas.
- Corpus MDL scorer with the per-lemma net-gain definition. The macro-notation trick is run as a named baseline.
- Ledger layer 3 captured unvalidated; rater protocol applied to a fixed sample.
- Add e-graph equivalence (babble-style) only if syntactic mining plateaus.
- **Exit:** positive corpus abstraction gain over the deletion baseline at equal budget on the workset and the LeanLean test split; beats the macro baseline once macros are excluded; nameability ≥ a preset threshold.

## Phase 3: decision point (not a spec)
This threshold is about training-data volume, not success. Phase 4 doesn't depend on it.
- **≥ 500 verified lemmas with ≥ 5 uses each, plus validated layer-3 samples:** write the model spec then (likely expert iteration on ledger data with near-miss preference pairs).
- **Fewer than 500:** read the ledger to see why, then take the matching branch:
  - *Few lemmas but large net gain each:* the symbolic miner is the product. Go to Phase 4 without a model. If a model is still wanted, grow the data from more machine-generated corpora first.
  - *Many candidates rejected at the gate* (hygiene, implicits, instances): an engineering problem. Fix the generalizer, and/or call a frontier model as a prompted proposer on stuck candidates. No training.
  - *Repetition exists but isn't syntactic:* add e-graph equivalence (babble-style) and re-run Phase 2.
  - *Little repetition after deletion:* abstraction here needs new ideas, not compression. Ship deletion plus audit tooling, and treat model-proposed restructuring of targeted sections as a separate research track.

## Phase 4: archive scale and publication
Phase 4 is the full application to the RH archive. Phase 0 touches one workset to test feasibility. Phase 4 produces a compressed archive that still proves the same 5 protected statements, plus the explained lemmas. It simplifies the existing proof; it doesn't re-prove or evaluate RH.
- Run mining across worksets covering the archive using a shared prebuilt .olean cache, sharded by dependency graph. The archive stays at the pinned 4.33.1 hash, with Comparator runs on the community 4.36 port at milestones. Port bugs are reported upstream, not absorbed.
- Back-translation validation of layer 3 before release.
- Publish: repetition statistics, the explained lemma dataset, LeanLean submissions, and a short preprint.

## Budget tiers (approved; cumulative cloud and API spend, excluding coding-agent subscriptions)
| Tier | Cumulative cap | Covers |
|---|---|---|
| 1: unproven | $100 | Phase 0, Phase 1, Phase 2 up to its first real result. Mostly local; model API ≤ $20 |
| 2: promising and novel | $600 | Rest of Phase 2, held-out LeanLean evals, layer-3 annotations, Phase 4 pilot on 1 to 2 more worksets |
| 3: confident | Discussed then | Full Phase 4, Phase 3 GPU training if justified |

- **Gate to tier 2 (all required):** Phase 0 go threshold met; mid-Phase 2, positive per-lemma net gain over the deletion baseline on the workset and on ≥ 1 held-out LeanLean repo, macros excluded; a novelty check finds no published positive repo-scale abstraction gains.
- **Gate to tier 3:** Phase 2 exit met on the frozen held-out split; nameability passed; the Phase 4 pilot shows the gains transfer; something worth publishing or submitting.
- Every paid action is estimated in advance, logged in docs/SPEND.md, and approved by Os.

## Run policy (approved)
- Local (Os's macOS laptop) by default. A job runs locally if it splits into resumable chunks of ≤ 8 h each and its total time is ≤ about 2 weeks of overnight runs.
- Otherwise: a spot instance (x86), proposed with machine type, hours and cost, approved before launch, with auto-shutdown and the cache kept in cloud storage between runs.
- Every long job checkpoints at least every 15 minutes, reruns skip completed work, and no essential state lives in memory or /tmp.
- GPUs (Phase 3 only) also run on spot or marketplace instances with frequent checkpoints.
- Agent model: GPT-6.2 Sol in Codex at **high** reasoning effort (not the Light default); xhigh only when stuck. Astra isn't needed.

## Iteration speed (approved; a first-class requirement)
- **Extract once, analyze many times.** Lean elaboration writes per-module extraction files (elaborated statements, normalized syntax trees, goals), keyed by a hash of the module source plus its imports' hashes. Only changed modules are re-extracted. Statistics and mining run in Python over these files.
- **Dev slice.** A self-contained subset of the workset (a few hundred modules) that rebuilds and re-extracts in under 10 minutes. Every script takes --slice dev|branch (where "branch" now means the workset).
- **Tiered, fail-fast checks.** Each tier has a target time:

  | Tier | Target |
  |---|---|
  | Tiny Lean fixtures | < 1 min |
  | Dev slice | < 10 min |
  | Full workset | One overnight run at most |
  | Held-out LeanLean repos | Milestones only |

  A more expensive tier never runs when a cheaper one fails.
- **Loop times are measured.** Logged in docs/RUNS.md and reported in every PR. A tier that misses its target gets a proposed fix.
- **No waiting.** The agent keeps working while long jobs run.
- **Human loop.** Small PRs with measured numbers. Claude reviews each PR before the next one starts.

## Job runner and control plane (approved)
- **Engine:** Pueue (MIT), not a custom scheduler. Groups:
  - "heavy": parallel limit 1, pause_on_failure;
  - "light": parallel limit 2;
  - "spot": never runs locally.
- **Job contract.** Every long job has --resume, writes a progress file (percent, current item, ETA, peak memory) at least every minute, and on SIGTERM flushes a checkpoint and exits within 60 s. A test checks that stop then resume redoes no work.
- **Proposals.** Every job over 10 minutes starts as a proposal (jobs/proposals/*.json) with estimates from a timed sample, for both targets:
  - local: wall time, chunks under 8 h, finish time, peak memory;
  - spot: x86 machine type, wall time, cost, finish time;
  - plus the run-policy recommendation and the reason for it.
- **Dashboard.** A single-file local web app on 127.0.0.1 with token auth, reachable from Os's phone over Tailscale (never bound to 0.0.0.0).
  - Proposal cards: Run locally / Run on spot / Reject. Run on spot shows the cumulative spend after the job and counts as budget approval.
  - Unified queue view: target, status, progress, ETA, cost so far.
  - Buttons: Pause/Resume (instant freeze), Stop (checkpoint and exit, frees memory), Resume-from-checkpoint, Kill, "Pause group heavy".
  - make targets that do the same as the buttons.
- **Remote design.** Spot VMs run independently of the laptop and sync progress and checkpoints to cloud storage. The dashboard catches up when the laptop wakes. A stopped job can resume on the other target from its last checkpoint.
- **Build order.**
  - PR 1b: local runner, proposals and dashboard. Spot button disabled ("not yet available").
  - Spot backend: built when the first job needs it (likely Phase 2 held-out evals).
- Optional later: push notifications on finish or failure (for example via ntfy).

## Cross-cutting
- **Repo and licensing:** our repo is private and unlicensed (all rights reserved). Private work on third-party code is fine. The open question only comes up if we publish or redistribute something derived from the archive or LeanLean repos (a compressed archive, a lemma dataset) or train a model on them. Check each source's terms at that point; until then, any public output is statistics and diffs, not redistributed source.
- **Storage:** about 1.3 GB archive checkout, about 100 GB cache, about 62 GB if exported, plus per-repo Mathlib oleans (share where toolchains match). Plan for about 500 GB of disk.
- **Budget:** set a dollar cap per phase before starting. The Phase 0 go/no-go should fit in one large cloud VM for days, not weeks.
- **Reproducibility:** pinned container images per corpus, seeds, paired measurements, heartbeat noise reported.
- **Neutrality:** the RH proof's validity is contested. Dead-code and dependency-cone results are published as neutral audit data.

## Open measurements
Automated miner gain after deletion (the go/no-go); archive check latency; tool compatibility with Lean 4.33.1; LeanLean license terms per repo.
