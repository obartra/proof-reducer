# proof-reducer · Website proposal

**Original design brief.** The [implementation review](README.md) supersedes the original scope, copy and tooling below. See the [current homepage](screenshots/index-mobile-dark.png) for the revised wording.

**Review only.** Open [index.html](mockup/index.html) from a checkout, or use the [full-page captures](screenshots). The mockup needs no build, network or server. The three working pages share a short navigation. Other destinations link directly to their repository sources.

| Page | Desktop | Mobile |
|---|---|---|
| Home | [Light](screenshots/index-desktop-light.png) · [Dark](screenshots/index-desktop-dark.png) | [Light](screenshots/index-mobile-light.png) · [Dark](screenshots/index-mobile-dark.png) |
| Guarantees | [Light](screenshots/guarantees-desktop-light.png) · [Dark](screenshots/guarantees-desktop-dark.png) | [Light](screenshots/guarantees-mobile-light.png) · [Dark](screenshots/guarantees-mobile-dark.png) |
| Verify a result | [Light](screenshots/verify-desktop-light.png) · [Dark](screenshots/verify-desktop-dark.png) | [Light](screenshots/verify-mobile-light.png) · [Dark](screenshots/verify-mobile-dark.png) |

## Goals and non-goals

The opening screen should let a publisher identify what gets smaller, what must stay identical and where a skeptical reader can recheck it.

| Reader, in priority order | Task and success condition | Boundary |
|---|---|---|
| Proof publisher | Choose targets, export a project or patches, and link a reviewer to the baseline and checks. | Never promise a globally smallest project or a saving on every run. |
| Reviewer or benchmark maintainer | Locate the trusted statement, reproduce replay and distinguish kernel from full tier. | No browser upload, remote execution or blanket safety claim. |
| Lean author citing one result | Find the exact name, source commit, compiler and retained dependencies to cite. | No guarantee for unrelated declarations. |
| Maintainer | Inspect report candidates, protect public names and test the complete patch series. | No automated rewriting, API stability promise or general linter. |

**Editorial baseline.** [Snapshot 88d3c7a](https://github.com/obartra/proof-reducer/tree/88d3c7a81e6b93e80cdca2033f3746f60676e6c4) exposes [trim and report](../stage1/v01.py#L1120). The [gate policy](../docs/GATE.md) qualifies definition identity. The [README](../README.md) explicitly disclaims global minimality. Statement-only and certify appear as proposed workflows until documented and tested. No affiliations, user counts or endorsement language.

## Research

The observations below concern the linked entry surfaces, including the text hierarchy and treatment of technical notation. They are qualitative observations, without assumptions about exact fonts or accessibility conformance.

| Reference | Purpose and evidence | Structure and docs route | Type, code and math | Tone and lesson |
|---|---|---|---|---|
| [Lean](https://lean-lang.org/) | Language and prover demonstrated through concrete theorems and tactics | Product overview with routes to learning and reference | Large headings paired with Lean source. Equations live in examples | Confident. Put the actual operation within sight |
| [Lean FRO](https://lean-lang.org/fro/) | Mission and direction supported by a roadmap | Vision, mission, organization. Route outward for language docs | Display headings and narrative paragraphs. Little technical notation | Institutional. Separate project direction from shipped behavior |
| [Mathlib project](https://github.com/leanprover-community/mathlib4) | Library purpose backed by build and test instructions | README directs contributors to guides and users to generated docs | Repository hierarchy, inline Lake commands and module paths. Limited display math | Collegial. Explain the cache and build cost early |
| [Mathlib docs](https://leanprover-community.github.io/mathlib4_docs/) · [sample module](https://leanprover-community.github.io/mathlib4_docs/Mathlib/Data/Nat/Basic.html) | Lookup grounded in compiler version and linked source | Search, module index, imports, declarations and return links | Compact headings. Selectable Lean signatures preserve notation | Referential. Deep link every claim to its context |
| [Reservoir](https://reservoir.lean-lang.org/) | Package discovery anchored to Lean releases and indexed packages | Search and package groups lead to records and docs | Short names, metadata and descriptions. No equation needed | Economical. Make version context scannable |
| [Lean community](https://leanprover-community.github.io/) | Introduces the prover and library with papers, statistics and formalizations | Try, learn and meet routes link to books and guides | Linked section headings and mathematical project names in prose | Welcoming. Use readers’ tasks as navigation |
| [Comparator](https://github.com/leanprover/comparator#readme) | Relates a trusted challenge to a solution under explicit assumptions | README sections move between setup, configuration, guarantees and internals | Lists, fenced JSON, shell and exact theorem identifiers | Cautious. Put trust assumptions before commands |
| [lean4checker](https://github.com/leanprover/lean4checker#readme) | Defines module replay and explains the current bundled checker | Migration notice, current usage, original README | Compact headings and standalone invocations. Modules replace abstract notation | Direct. Explain what replay alone establishes |
| [Rocq](https://rocq-prover.org/) | Introduces interactive proving with a worked proof | Overview, examples, package search and learning routes | Prominent title with code and symbolic goals alongside prose | Demonstrative. Let a small example explain a concept |
| [Dafny](https://dafny.org/) | Describes verification through specifications and compilation targets | Install, guide, manual and documentation snapshots available immediately | Shallow heading hierarchy, text links, little source or math on entry | Practical. Keep release-specific references reachable |
| [uv](https://docs.astral.sh/uv/) | Names the tool category and links features to guides and measurements | Getting started, tasks, concepts and reference with search | Strong hierarchy, CLI literals and a comparison graphic. No formula needed | Brisk. Borrow task separation and supply denominators |
| [just](https://just.systems/man/en/) | Explains recipes with an example and distinguishes book from development README | Searchable manual, keyboard chapter navigation and version links | Book title, inline identifiers and recipe example. No display math | Conversational. Mark which revision a reader is seeing |

**Adopt** a specific verb and object, stable anchors, copyable identifiers, inspectable examples, separate tutorials and reference, explicit exceptions, and versioned evidence. **Avoid** borrowed branding or page compositions, marketing gloss, vague superlatives, stock images, animated heroes, testimonial strips, unsourced counters and cherry-picked charts. A corpus name identifies an input only.

## Sitemap, navigation and opening copy

The wordmark returns home. Primary links are How it works, Guarantees, Verify a result, Evidence and Docs. Evidence opens Benchmarks with a sibling Showcase tab. Limits and Comparison are persistent links in the guide rail and footer, alongside Changelog, GitHub and license. On phones keep Verify visible, with remaining groups under a native disclosure. Each inner page has a stable URL and a short local contents list.

| Route | H1 | Opening text | First action |
|---|---|---|---|
| / | Less source. Same theorem. | Trim a Lean project around the theorems you name. Lean’s kernel rechecks the result, and you can replay it independently of the tool. | Quickstart |
| /how/ | From target to project | Start with a pinned baseline. Follow the imported modules, test candidate deletions and check the final project against the original. | Trace a target |
| /guarantees/ | Guarantees | A successful trim preserves the named statements and checks their proofs against the baseline’s assumptions. Other clients of the original library may break. | Read the gate policy |
| /verify/ | Verify a result | You can rebuild and replay a trusted project without installing proof-reducer. To check that it proves the intended theorem, bring an independent copy of the statement. | Establish the baseline |
| /showcase/ | Follow a reduction | Inspect the SardMoreira patches. Compare the files that remain in the project with the smaller set of modules the target imports. | [Inspect the scopes](../docs/releases/v0.3.1.md) |
| /benchmarks/ | What changed in each run? | Compare like scopes. Module extraction, declaration removal and whole-package patching count different source sets. Incomplete runs stay visible. | [Browse results](../docs/RESULTS.md) |
| /limits/ | What stays in the project? | Trim deletes source and leaves proof text intact. Protected commands, unresolved references and the build budget can all limit removal. | Check pins and memory |
| /comparison/ | Which check do you need? | Use a report to find possible deletions, kernel replay to recheck declarations and Comparator to test a solution against a trusted challenge. | [Compare outputs](../docs/COMPARISON.md) |
| /docs/ | Quickstart | Start with a trusted checkout and one fully qualified theorem name. Choose a fresh output directory. | Install locally |
| /docs/commands/ | Commands | Use report for a list of proposals. Use trim for a checked project or patch series. | Choose output |
| /docs/configuration/ | Protect names and budget a run | List declarations to keep and set worker, memory and time limits. Keep the state directory if you plan to resume. | Write a keep file |
| /docs/pins/ | Supported Lean versions | Match your lean-toolchain file to an exact supported pin. A compatible trim pin alone does not establish Comparator coverage. | Check pin table |
| /changelog/ | Changelog | Check which commands, gate rules and measurements changed before comparing runs across releases. | [Read changes](../CHANGELOG.md) |

## Home sequence

1. **Value.** Pair the claim with an illustrative dependency diagram and immediate publisher and reviewer actions.
2. **Method.** Name targets, trace dependencies, check output. Separate candidates from accepted deletions.
3. **Guarantees.** Summarize each check and link the precise scope beside it.
4. **Evidence.** Use comparable closure measurements and disclose a known miss.
5. **Quickstart.** State prerequisites and execution risk before the install and command selectors.
6. **Independent review.** Separate kernel acceptance from statement comparison.
7. **Limits and comparison.** Keep protected code, pins and observed memory visible before the footer.

## Full home copy

Lean 4   /   Proof reduction

### Less source. Same theorem.

Trim a Lean project around the theorems you name. Lean’s kernel rechecks the result, and you can replay it independently of the tool.

<a href="mockup/index.html#quickstart" class="btn">Quickstart ↓</a> · [Verify a result →](mockup/verify.html)

*Figure legend · Retained / Removed / Target*

#### How it works

##### 01 · Name the targets

Point to a project and give each theorem’s full name. The original project stays untouched.

##### 02 · Trace dependencies

`report` lists candidates. `trim` tries deletions and restores code when checks fail.

##### 03 · Check the result

The final project must pass the gate. Keep the separate project or request a series of deletion patches.

#### Guarantees

These checks apply to a successful trim. A report only proposes deletions.

[Read the gate policy →](mockup/guarantees.html)

##### Fresh build

The emitted project must pass `lake build`.

##### Kernel replay

Lean’s stock kernel rechecks the target dependencies.

##### Axiom audit

Only `propext`, `Classical.choice` and `Quot.sound` are allowed.

##### Exact statements

Each target’s elaborated type must match the baseline exactly.

##### Definition identity

Root-package data dependencies and their computational helpers must keep their types and bodies.

#### Measured results

LeanLean tokens in the root package’s target module closure. External dependencies and whole-module cuts are excluded.

[Source and method ↗](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results)

| Corpus      | Starting tokens                                                                                                     | Tokens saved                                                                                                       |
|-------------|---------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| Batteries   | [7,719](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results)   | [2,700](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results)  |
| SardMoreira | [40,239](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results)  | [5,070](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results)  |
| zeta23      | [677,650](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results) | [72,914](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#results) |

On zeta23 a separate probe found [47 removable names](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/docs/releases/v0.4.1.md#report-accuracy) the planner missed. A passing trim can still contain unused code.

#### Quickstart

Use macOS or Linux with [Python 3.11+](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#install-and-commands), Git, curl and tar with zstd support. Install in a virtual environment.

Only build trusted projects. Lake hooks can execute code.

Shell · Install

    git clone https://github.com/obartra/proof-reducer.git
    cd proof-reducer
    python3 -m pip install .

Replace `./project` and `Namespace.main` with your project path and target. Run from the directory containing the project.

trim

    proof-reducer trim ./project --target Namespace.main --out ./trimmed

report

    proof-reducer report ./project --target Namespace.main --out ./review

Keep the output and its sibling `.proof-reducer` state directory together.

#### Verify it yourself

Start with the original statement and the pinned toolchain. Replay the reduced project, then compare it with a trusted challenge. Replay alone cannot tell you whether the statement changed.

[Follow the verification steps →](mockup/verify.html)

#### Limits

[Compare tools ↗](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/docs/COMPARISON.md)

Trim deletes source. It does not rewrite proofs or guarantee a global minimum. It protects explicit keep names and their compiled dependencies, and conservatively retains instances, attributes, syntax, initialization and unmapped commands.

Supported Lean pins for trim are [4.33.0-rc2, 4.33.0, 4.33.1, 4.34.1, 4.35.0, 4.36.0 and 4.37.0-rc1](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#install-and-commands). Both rc pins are release candidates.

Memory depends on the project. The zeta23 run reached [18 GiB RSS](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#install-and-commands). The hard limit is [36 GiB RSS](https://github.com/obartra/proof-reducer/blob/88d3c7a81e6b93e80cdca2033f3746f60676e6c4/README.md#status-and-limits).

[What the gate excludes →](mockup/guarantees.html#scope)


## Visual direction and reusable components

Treat the site as a short technical paper with runnable margins. The title identifies the invariant. A static illustration beside it distinguishes retained paths, discarded branches and the requested theorem through line style and shape. It illustrates a concept and encodes no measured graph.

- **Reading hierarchy.** Lora’s serif shapes distinguish section titles from reference text. IBM Plex Sans carries prose, labels and tabular numerals. Keep paragraphs near 65 characters and command names in the local monospace stack. The mockup includes renamed Latin subsets Folio and Index, derived from [Lora](mockup/lora-license.txt) and [IBM Plex Sans](mockup/ibm-plex-sans-license.txt), both SIL OFL 1.1. Original inline SVG mark, theme symbol and diagram use the [repository license](../LICENSE). No icon library or downloaded third-party branding.
- **Code.** Render Lean and shell at build time, with keywords in bold teal, comments in muted ink, strings in rust and identifiers in normal ink. Preserve Unicode, whitespace and raw command text. Soft wrap on phones. Copy only the selected command without prompts, announce success or select the text for manual copying. Use adjacent pressed buttons for mutually exclusive trim and report examples. Keep every example readable without scripting in production.
- **Math.** Keep Lean expressions selectable as source. For prose equations use native MathML with a plain-language reading and an adjacent Lean expression when correspondence matters. Avoid retypesetting an exact statement into a potentially ambiguous formula. No runtime math service.
- **Pipeline.** Use a solid ordered spine from a frozen baseline through build, replay, axiom audit, statement comparison and identity to output. Show inventory alongside build, a dashed restore loop for failed trial deletions and a separate optional branch for Comparator. A final failure stops emission. Use this as a conceptual checklist, without claiming an execution schedule. Stack vertically on phones. A checkmark labels a requirement, never a live status indicator.
- **Evidence.** Right-align numbers with tabular figures. Link values to a frozen source and label unit, tier and denominator. On Benchmarks add optional paired bars sharing a zero baseline within one scope, alongside exact values. Use text for incomplete runs and retain true zeroes. Collapse secondary metadata below rows on mobile.
- **Review.** Ordered instructions pair each command with input, expected result and stopping condition. Show tool version and compiler pin in separate linked badges, with release candidates identified in text. A rust rule and explicit label mark trust boundaries and limits. When certificates ship, add a worked bundle with independently sourced Challenge, hashes, commands and an example mismatch before offering a download.

| Role | Light | Dark |
|---|---|---|
| Paper | #FAF9F4 | #191b1e |
| Ink | #182D30 | #F2F1E7 |
| Secondary text | #485C5E | #BEC2C7 |
| Action and retained path | #006554 | #87E1C3 |
| Code surface | #E7EFE8 | #25282D |
| Warning and focus | #8B471D | #FFBF88 |

Warm backgrounds and quiet rules separate long sections without enclosing every paragraph in a card. Underlines, shape, weight and explicit status words carry meaning even without color.

## Production plan

**Proposed, inactive.** Use Eleventy with Markdown-it for a small static build and relative URLs under the GitHub Pages project base path. Use free Pages hosting only after separate approval. No tracking, analytics, remote fonts, embedded widgets, external scripts or client-side search service. Tiny local JavaScript handles theme and clipboard controls. Remember only an explicit theme preference when storage is available.

**One source per claim.** Read Markdown as a syntax tree. Select the README install, commands and limits sections by heading, route the gate and comparison documents to their respective pages, and take technical details from [METHOD](../docs/METHOD.md), [PERFORMANCE](../docs/PERFORMANCE.md) and [RECALL](../docs/RECALL.md). Rebase relative links to the snapshot. Whitelist public sections, preserve code fences and fail a missing anchor. Generate a quickstart excerpt from the same nodes. Keep editorial transitions separate. Build Changelog from linked change entries, with tag status checked independently.

**Maintenance at each release**

1. Freeze the commit and release tag separately. Derive CLI availability from parser help and check the README pin list against compiler specs. Label untagged snapshots by commit. Keep historical pin coverage and current support distinct.
2. Load the [published results](../docs/RESULTS.md) by ID. Read current closure counts separately from [README results](../README.md#results) until all receipts expose a common schema. Associate each measurement with corpus commit, compiler, scope, unit, policy revision, tier, outcome and immutable evidence path. For example, [Sard source metrics](../docs/evidence/unattended-sard-source-scope-metrics.json) distinguish closure from package and carry an earlier gate label. Never promote that label from a later run.
3. Validate before and after counts against reported deltas, reconcile with release notes and reject conflicting or unsourced values. Missing results render as **[pending evidence]**. Derive homepage rows, benchmark tables and showcase cases from the same records. Require a source and a named limitation for each featured run.
4. Have the release maintainer review the generated diff, copied commands, links, policy changes and representative pages before any future release. Keep previous snapshots reproducible. No CI or publishing changes accompany this proposal.

**Proposed acceptance budgets** (design targets, not measured product results). Serve at most 250 KiB compressed on initial load including fonts, with at most 8 KiB compressed JavaScript and no third-party requests. Reserve diagram dimensions. Aim for LCP under 2.5 s and CLS below 0.1 in a throttled mobile lab run. Keep screenshots out of the production payload.

**Accessibility and responsive review.** Target WCAG 2.2 AA with contrast of at least 4.5 to 1 for ordinary text and 3 to 1 for essential graphical controls. Use semantic headings, native links and buttons, visible focus, a skip link, text alternatives, scoped table headers and no motion. Follow the system theme until overridden. At narrow widths stack the diagram, method, labels and article steps. Test keyboard order, screen reader output, text spacing, high contrast, zoom and copy failure before production. The mockup was rendered from local files at 1440 and 390 CSS pixels in each mode, with additional overflow checks at 320. This is a layout review, not an accessibility certification.

## Decisions for Os

1. **Should the headline promise minimality?** Keep “Less source. Same theorem.” with the measured miss beside results. A global minimum exceeds the published claim.
2. **When should certificate export get a primary action?** Keep manual verification prominent now. Promote export only when the documented CLI and a reproducible public bundle agree.
3. **Which case should lead the showcase?** Start with SardMoreira because reviewers can examine a complete patch series and distinguish package size from closure size. Pair it with the zeta23 miss on Benchmarks.
