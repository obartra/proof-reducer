# Takeover Phase 2 checkpoint — 15 December 2026

All three corpora pass the same fixed implementation, including SardMoreira's emitted patches: Batteries accepts 46 source commands, SardMoreira 69 and Zeta23 502. Implementation commit: 7d69bdc. Runtime manifest: df3e5ebe32e055c1a8de3401bc1a6e37299dfcd40dec4b4378853976c8a020d2. Production code remains byte-identical to that runtime. Final documentation and release checks are pending.

Batteries' 28 misses had one blanket-attribute cause: fourteen expose-only definitions, twelve expose plus inline, and two inline-only. One parser-backed general correction accepts all 28 names in 28 commands. Scoped miss-set recall improves from 0/28 to 28/28 names. Closure savings are 2,700 tokens and 166 lines; whole-package savings are 224,681 tokens and 20,218 lines. Sixteen compilation simplification lemmas remain protected.

SardMoreira's closure saves 5,070 tokens and 397 lines; its whole package saves 7,442 tokens and 588 lines. Zeta23's closure saves 72,914 tokens and 5,173 lines; its whole package saves 545,132 tokens and 37,047 lines. Both command sets and savings are unchanged from their respective 69-command and 502-command comparisons. Whole-module cuts remain separate from source commands.

The corrected Zeta recall probe passes 47 additional names in 47 commands jointly. The automatic planner still retains them: scoped recall is 0/47 names. Seven mapped command deletions fail source builds in recorded retained-project contexts, and two compiled cone owners remain protected. Original causes are 33 surviving-reference cases, nineteen unknown command heads, two decorated or externally referenced cases, and two cone owners. A broader general correction needs authenticated context and source extents; it is deferred. No name-specific planner exceptions were added.

The first Zeta probe failed exact data identity. Its failure remains preserved. One conservative source-owner correction passed the fresh complete gate. No kernel results were cached. The final gate SHA is fd45ee69d210f0a9d0f280d295c5661c98bfa9403435c04198c66de37c8c6700. All source manifests, 192 compiled module artifact sets, 150 runtime files and 26 command/evidence receipts were verified. Inherited baseline version logs retain their historical scope.

Portable evidence lives in docs/evidence: unattended-takeover-Batteries-recall-causes.json; unattended-takeover-v031-SardMoreira-pass.json; unattended-takeover-v031-zeta23-pass.json; unattended-takeover-zeta23-recall-classification.json; unattended-takeover-zeta23-recall-causes.json. These include per-name witnesses, source hashes, gate hashes and scoped counts.

The cold pair is incomplete: slow passed in 9,785.747 seconds; fast failed before its gate on a drive-identity query timeout. No cold comparison is claimed. Original clocks and storage origins remain intact. Phase 2 admission ends at 18:52:17 UTC; final publication requires all release checks. This checkpoint is not a release receipt.

Decisions for Os: retain exact data identity and conservative generic protections; report miss-set denominators and context dependence; hold publication for final checks. There were no upstream contacts, erasures, settings changes or private-checkout edits.
