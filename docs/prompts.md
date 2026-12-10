# proof-reducer: agent prompts log

Each prompt sent to the coding agent, in order, with the date. Agent: GPT-6.2 Sol in Codex, high reasoning effort.

---

## 2026-11-25: PR 1 (Phase 0 Step A, part 1)

You are working on "proof-reducer", a private research project. The repo is private and unlicensed (all rights reserved): do not add a license file. Read docs/plan.md and docs/research.md first. They are the approved plan and the research it is based on. If anything below conflicts with them, follow this prompt and point out the conflict in your PR description.

# Your task: PR 1 of Phase 0 Step A
Phase 0 Step A is a measurement that decides whether the project continues. It is split into two PRs. You are doing PR 1 only: environment, deletion baseline, repetition statistics and check latency. Stop after opening PR 1 and wait for review. PR 2 (an automated miner and the go/no-go verdict) is described at the end only so your design leaves room for it. Do not start it.

# Why this matters
We want to make abstraction measurable: extracting reusable lemmas across a large Lean 4 codebase such that each lemma saves more tokens at its call sites than it costs to state and prove. Published results show frontier agents currently lose tokens when they add lemmas. Before building anything, we need to know whether the target corpus has enough real repetition, after dead code is removed, for automated lemma extraction to pay off. PR 1 produces the data for that decision. Accuracy matters more than speed, and an honest negative result is a good outcome.

# Target corpus
Levent Alpöge's Lean archive claiming a proof of the Riemann hypothesis:
- 175,187 .lean files, about 17.4M lines.
- Lean v4.33.1; Mathlib at 0df444a360eaa60ab8c11dca51a86af692955474.
- Original release: 14 parts from alpo.ge, joined into lean.tar.gz with SHA-256 9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc (239,275,554 bytes).
- GitHub mirrors: CocoSgt/riemann-hypothesis-lean, tamnd/riemann-lean, Deicyde/riemann-hypothesis.
- Community verification work with reusable scripts: leanprover-community/riemann-hypothesis (cache scripts), leecrossley/riemann-lean-account (verify/cut.sh computes the dependency cone in about 10 minutes), Nondual-Observer/rh-lean-reproduction.
- The 5 protected theorems are in src/Main.lean: riemannHypothesis, riemannZeta_eq_zero_re, LFunction_ne_zero_of_half_lt_re, LFunction_eq_zero_re, LFunction_eq_zero_re_of_isPrimitive.
- About 31% of the archive's theorems are outside the dependency cone of the main theorem. That is why every measurement happens after dead-code removal.
- The proof's mathematical validity is publicly contested. That is out of scope: stay neutral and report only what the code shows.

# Definitions (use exactly these)
- Tokens: Lean syntax tokens in .lean files, excluding comments, whitespace and imports, matching LeanLean (github.com/eth-sri/lean-lean). Reuse their counter if possible. If you reimplement it, validate it against LeanLean's own counter on at least one of their repos and report any difference.
- Deletion baseline: remove every declaration outside the dependency cone of the 5 protected theorems, then remove modules left empty, then fix imports.
- Valid corpus: after any edit, all of these hold:
  1. every affected module builds with lake;
  2. lean4checker passes on every affected module;
  3. #print axioms on each of the 5 protected theorems lists only propext, Classical.choice and Quot.sound;
  4. the 5 protected statements are unchanged: diff the pretty-printed elaborated types before and after.
  Never skip or weaken a check. If one is too slow, say so in the PR and propose an equivalent cheaper check, but keep running the real one until I approve the change.

# PR 1 work items

## 1. Repo and environment
- Layout: scripts/ (Python 3.11+, managed with uv), lean/ (any Lean metaprograms, as their own lake package pinned to the archive's toolchain), data/ (gitignored large artifacts), docs/, ledger/.
- Never commit archive source or build outputs. Gitignore them. Record source hashes, mirror URLs and commit SHAs in docs/SOURCES.md.
- Fetch the archive from a GitHub mirror and verify it is byte-identical to the original tarball (hash the joined tarball, or hash-compare the checkout against its contents).
- No GitHub Actions. Run all checks locally, using a pre-push git hook for formatting, lint and unit tests.
- Provide a Dockerfile pinning the toolchain, for later spot runs. On the laptop, use native elan.

## 2. Where jobs run (approved policy)
- Default to my laptop (macOS). Before anything heavy, report cores, RAM and free disk.
- Test whether the community .olean cache works on macOS. If it doesn't, building the cache locally is acceptable: lake resumes, so it can run over several nights. Report the expected nights before you start.
- Limit parallel build jobs so peak memory stays under 75% of RAM. Log peak memory and wall time for every heavy job in docs/RUNS.md.
- Every long job must be resumable: checkpoint at least every 15 minutes to persistent disk, make reruns skip completed work, keep no essential state in memory or /tmp. Assume the laptop may sleep, close or lose power.
- A job runs locally if it splits into resumable chunks of at most 8 hours each and its total expected time is at most about 2 weeks of overnight runs. Before any heavy job, time a small sample, extrapolate, and state which rule applies.
- If a job fails the local rule, propose a spot-instance run instead (x86 machine type, hours, estimated cost, auto-shutdown, cache kept in cloud storage between runs) and wait for my approval.

## 3. Budget (approved)
- Keep docs/SPEND.md with every cloud and API charge: date, purpose, estimate, actual and cumulative total.
- The current cumulative cap is $100 for all cloud and API spend. Model API spend is capped at $20 within that.
- Before any paid action, state the estimate and the new cumulative total, and wait for my approval. Never exceed the cap; if a task needs more, stop and explain what the extra spend would buy.
- PR 1 should need no paid compute. If you think it does, ask first.

## 4. Choose one archive branch
- Published analyses describe an eight-theorem trunk with large branches of roughly 52k to 89k declarations.
- Choose the smallest branch that can be rebuilt independently of the others, given prebuilt oleans for everything outside it.
- In docs/REPORT_A1.md, give the reasons for your choice and its module list, declaration count and token count.

## 5. Deletion baseline on that branch
- Compute the dependency cone of the 5 protected theorems. Reuse an existing tool if it works; otherwise write a small Lean program that walks constants from the 5 theorems.
- Remove out-of-cone declarations within the branch, remove empty modules, fix imports, and run the full validity check.
- Record tokens before and after, the number of declarations and modules removed, and the wall time of each step.
- Be careful with declarations that are used only implicitly: instances, simp lemmas, attributes, coercions, macros, notation and auto-generated equation lemmas. If constant-walking misses them, the build or a check will fail. When that happens, keep the declaration, record why, and continue. Report how many of each kind you had to keep.

## 6. Repetition statistics on the post-deletion branch
Write a Lean metaprogram, or use Pantograph or the REPL's allTactics output if that is simpler and reliable on v4.33.1, to extract:
- every have, show, suffices and obtain statement's elaborated type, normalized so that alpha-equivalent statements hash equal and distinct statements don't: instantiate metavariables, erase binder names, and abstract local free variables in a canonical order (order of first occurrence);
- every tactic block's syntax tree, normalized: hygiene stripped, local names canonicalized, positions dropped.

Report:
- counts of distinct normalized statements occurring at least 2, 5 and 20 times, and the token mass they cover;
- the top 50 clusters by (occurrences × statement size), each with count, size, the pretty-printed normalized statement and 3 example locations;
- the same for tactic subtrees above a minimum size you choose and justify;
- counts of macro, notation and syntax definitions, and of decide +kernel sites;
- a validation of the normalization: for 20 random clusters, show that the members really are alpha-equivalent, and for 20 random near-miss pairs (same hash prefix, different hash), show that they really differ. Report any false merges or false splits you find.

## 7. Check latency
- Re-elaborate 200 randomly chosen declarations from the branch against prebuilt imports, one at a time, with no result caching.
- Report p50, p95 and max wall time, and peak memory.
- Then project the Phase 4 cost using the formula in docs/plan.md, with your measured numbers.

## 8. Ledger
- Create ledger/schema.json (versioned, starting at v1) and write ledger/*.jsonl.
- Layer 1, what changed: a multi-file diff, the action type, and before/after spans and goals where available.
- Layer 2, why it's better: token and heartbeat deltas, use counts, rejected alternatives with their scores.
- Layer 3, what it means: plain-math statement, name, rationale. These fields exist but stay empty in PR 1.
- Provenance on every row: toolchain, Mathlib rev, corpus hash, git commit, seed, machine.
- In PR 1, log each deletion and each extraction run so the format gets exercised.

# Deliverables for PR 1
- The scripts and Lean code above, with unit tests on tiny Lean files that don't import Mathlib.
- data/stats_a1.json with every number above. Gitignore large intermediates, but commit this summary.
- docs/REPORT_A1.md: machine spec, every measurement, wall times, peak memory, spend ($0 expected), the branch choice and why, the normalization validation, and a short "what this suggests" section. That section must not claim go/no-go: that verdict needs PR 2's miner.
- docs/RUNS.md and docs/SPEND.md, kept up to date.
- A PR description with: what changed; how each result was validated; all measured numbers; known limitations; surprises; and anything you would change in docs/plan.md based on what you saw.

# Rules
- Keep it simple: plain lake builds and scripts. No worker pools, caching services, schedulers or model calls in PR 1.
- If you are unsure whether something is valid, assume it isn't, and report it.
- Prefer small, reviewable commits with clear messages.
- When you hit a decision that affects later phases, pick the simplest option that keeps PR 2 possible, and explain it in the PR description.

# For context only: PR 2 (do not start)
PR 2 adds a deliberately simple automated miner. It extracts every normalized have statement occurring at least 5 times across declarations into a top-level lemma, rewrites the call sites, keeps only lemmas with positive per-lemma net gain (tokens saved at call sites minus the lemma's statement and proof tokens), and validates everything. It compares the result with a hand-picked ceiling of 5 lemmas, repeats on one held-out LeanLean repo, and renders the verdict against a fixed threshold: at least 3% net token reduction beyond the deletion baseline, and at least 20 lemmas with at least 5 uses each. Macros and notation never count as abstractions. Design PR 1's extraction output and ledger so PR 2 can consume them directly.

Start now with item 1, then report the machine spec and the cache test result before any heavy job.

---

## 2026-11-26: PR 1 addendum (iteration speed)

Addendum: iteration speed is a first-class requirement, because later phases depend on trying many miner variants quickly.

1. Extract once, analyze many times. Extraction (elaborated statements, normalized syntax trees, goals) writes per-module output files keyed by a hash of the module's source and its imports' hashes. Re-extract only changed modules. All statistics and later mining run over these files, not over Lean.
2. Define a dev slice: a self-contained subset of the chosen branch (a few hundred modules) that rebuilds and re-extracts in under 10 minutes. Record its module list. Every script must accept --slice dev|branch.
3. Make checks tiered and fail-fast: tiny Lean fixture tests (under 1 minute), then the dev slice (under 10 minutes), then the full branch (one overnight run at most). Never run a more expensive tier when a cheaper one fails.
4. Log the wall time of every tier run in docs/RUNS.md. Report loop times in the PR description, and flag any tier that misses its target with a proposed fix.
5. When a long job is running, keep working on other items rather than waiting.

---

## 2026-11-26: PR 1b (job runner and control plane)

Side task (separate small PR, "PR 1b", on its own branch; don't block PR 1 on it):

Build a job runner so I can start, pause, stop and resume long jobs with a button.

1. Engine: use Pueue (github.com/Nukesor/pueue, install via Homebrew), not a custom scheduler. Groups:
   - "heavy": parallel limit 1, for memory-heavy Lean jobs;
   - "light": parallel limit 2;
   - "spot": jobs queued here never run locally; they wait for approval.
   Enable pause_on_failure for "heavy".
2. Job contract: every long job is a script with --resume. It writes a progress file (percent done, current item, ETA, peak memory) at least every minute. On SIGTERM it flushes a checkpoint and exits cleanly within 60 seconds. Write a test that starts a fixture job, sends SIGTERM, resumes it, and checks that no work is redone.
3. Dashboard: a single-file local web app (Python, no build step) on 127.0.0.1 that shows every task with status, progress, ETA, peak memory and log tail, and has these buttons:
   - Pause and Resume (Pueue pause/start, instant freeze);
   - Stop (SIGTERM, then checkpoint and exit; frees memory);
   - Resume-from-checkpoint (re-enqueue with --resume);
   - Kill (last resort);
   - Approve, for spot jobs only. It shows the machine type, expected hours, estimated cost and the cumulative spend after approval, read from docs/SPEND.md. Until the spot launcher exists (later phase), Approve only marks the job approved.
   - "Pause group heavy", for when I need the laptop.
   Put a simple token on it, and document how to reach it from my phone over Tailscale. Never bind to 0.0.0.0.
4. CLI parity: `make jobs-add`, `make jobs-status` and `make jobs-stop ID=` do the same as the buttons, so you can use them too.
5. From now on, queue every job over 10 minutes through this runner instead of running it in the foreground.
Keep it small. If a piece gets complicated, ship the simplest version and list the rest as follow-ups in the PR description.

---

## 2026-11-26: PR 1b addendum (job proposals and unified queue)

Addendum to PR 1b: job proposals.

Every job over 10 minutes starts as a proposal, not a running task. A proposal is a JSON file in jobs/proposals/ with: name, purpose, command, the resume command, and an estimate for each target. Base the estimates on a timed sample, and include the sample size and method.
- local: wall time, number of chunks under 8 hours, expected finish time, peak memory;
- spot: suggested x86 machine type, wall time, estimated cost, expected finish time.
Also record which option the run policy recommends (from docs/plan.md) and why.

The dashboard shows proposals as cards with buttons: Run locally, Run on spot, Reject. "Run on spot" shows the cumulative spend after the job, read from docs/SPEND.md, and counts as my budget approval. Until the spot launcher exists, keep that button disabled with "not yet available".

Queue view: every job in one list, showing target (local or spot), status, progress, ETA and cost so far, with Pause, Stop, Resume and Kill.

Design the job record so a later PR can add a spot backend: progress and checkpoints synced to cloud storage, so the dashboard can show remote jobs while the laptop was asleep, and a stopped job can resume on a different target from its last checkpoint. Don't build the spot backend now.

---

## 2026-11-26: PR 1 review feedback (round 1)

Review feedback (Claude), in priority order. Merge main first: docs/plan.md and docs/prompts.md were updated.

PR 1 (phase0-a1):
1. Blocking correctness: Normalize.normalizeWithState hashes only d.type for collected locals. For let-bound locals (ldecl, from set/let/obtain with :=), include the value in the normalized encoding, and in evidence and pretty, or zeta-reduce let fvars before hashing; pick one and justify it. Add a fixture where `have : x = 1` under `x := 1` and under `x := 2` must hash differently, and one where two alpha-equivalent let contexts hash equal.
2. Performance: `expression` rebuilds JSON for shared subterms, which is exponential on DAG-shared Exprs. Memoize by pointer within one normalization, add a size cap, and report how many statements hit it (never silently drop).
3. Latency methodology: a fresh process includes the Mathlib/archive import (30 to 50 s here) and prefix elaboration. For each of the 200 samples, report import, prefix elaboration and target-declaration elaboration separately (timestamps or the profiler). Use the target-only number for the Phase 4 projection, and give fresh-process totals as an upper bound.
4. Deletion efficiency: command_deletions deletes syntax-producing commands (notation, macro, syntax, elab, macro_rules, infix and similar) when their generated constants are outside the cone, so failures only surface as hours-long build failures. Retain syntax-extension commands by default and report their count. When deleting a declaration, also handle `attribute [...]` and `export` commands that name it. Pre-scan for these before the first build.
5. Scope check: before spending about 3 nights on the full dependency-graph export, say why it's needed. If only the cone and ownership mapping are needed, validate leecrossley's cut.sh or the cone module against a sample and skip the full export.
6. Branch size: the smallest closure is 17,276 modules and 39.6M tokens. Estimate its full rebuild time from a sample now. Report deletion and repetition stats for (a) the full closure and (b) only modules not shared with other branches, so shared trunk code doesn't dominate.
7. Nit: anchor the axiom regex on the quoted name (`'name' depends on axioms`).
8. Open PR 1 as a draft now, so review happens on GitHub as results arrive.

PR 1b (#1):
1. State in the PR description that you built a custom supervisor instead of Pueue, and why. Freeze its scope: if queueing or parallel limits are needed later, put Pueue underneath rather than growing store.py.
2. Phone access: the Host check only allows localhost, and the token is served to any page load. Add `--allow-host NAME` for `tailscale serve`. For non-loopback hosts, require a persistent token entered once (stored client-side), not one embedded in the GET response. Document the exact Tailscale steps.
3. Spot estimates: replace the flat $1/h plus $5 with a per-machine-type rate from a dated config with a cited source, and storage cost proportional to GB and hours. Keep the "not a quote" label.
4. After PR 1 merges, retarget this PR to main.

---

## 2026-11-26: PR 1 review feedback (round 2, scope change to workset)

Review feedback on PR 1 #3 (Claude). The fixes look right. Scope change for the branch problem:

1. Separate statistics from editing.
   a. Repetition statistics: add a term-level extractor that imports prebuilt modules and walks compiled constant values, without re-elaborating. Collect have-statement types from letFun / have binders in proof terms, normalized with the existing Normalize code. Run it on a stratified random sample of modules across all top-level libraries, sized by measured cost (start with 2,000 modules, seeded). Report per-library statistics and the whole-sample statistics.
   b. Cross-validation: on 50 sampled modules, run the existing source extractor too, and report how the two agree on have-statement counts and clusters. List systematic differences (for example simp- or tactic-generated haves that appear only at the term level; show/obtain that appear only at source level). Exclude term-only auto-generated haves from the statistics, or flag them.
2. Replace "branch" with "workset": a set of modules edited together, with everything upstream prebuilt. Choose 3,000 to 8,000 modules from Development/ such that the workset plus its reverse dependencies rebuilds in one overnight run, estimated from a timed sample that includes Lake orchestration. Report its size, its reverse-dependency fan-out and the rebuild estimate. Don't use Literature as the workset, but report its statistics separately.
3. Deletion baseline and PR 2 mining both run on the workset. Report the workset's repetition statistics next to the archive sample's, so it's clear whether the workset is typical.
4. Measure the term-level extractor's cost per module (import vs walk), and give the dev-tier timing on a 200-module dev slice of the workset.
Keep all validity rules unchanged.
