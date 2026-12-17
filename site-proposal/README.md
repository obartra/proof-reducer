# proof-reducer website review

The complete static site is in [mockup](mockup). Open **mockup/index.html** from a checkout. No build, server, sign-in or network is needed to read the pages. External references and GitHub downloads need a connection.

Start with the [mobile homepage](screenshots/index-mobile-dark.png) or [desktop homepage](screenshots/index-desktop-light.png). The [original proposal](PROPOSAL.md) records the design research. This implementation uses a Python standard-library generator and flat HTML files so relative links work both locally and under a project subpath.

## Review paths

- **Publisher** · From Home, open the SardMoreira example. Check which source files the patch keeps, how the two token counts overlap and which evidence to cite.
- **Reviewer** · Open Verify a result from any header. Check the trust assumptions before the commands. Compare what replay establishes with what Comparator and the root-data check add.
- **Lean author** · Open Docs, check the compiler pin, try the report example and locate the separate output and state directory.
- **Maintainer** · Follow Commands to patch mode and Configuration to the keep file. Confirm that the full series is the unit of verification.

## Screenshots

Each link shows a full page. Desktop captures are 1440 CSS pixels wide and mobile captures are 390. The older dark palette comparison remains a design record.

| Page | Desktop | Mobile |
|---|---|---|
| Home | [Light](screenshots/index-desktop-light.png) · [Dark](screenshots/index-desktop-dark.png) | [Light](screenshots/index-mobile-light.png) · [Dark](screenshots/index-mobile-dark.png) |
| How it works | [Light](screenshots/how-desktop-light.png) · [Dark](screenshots/how-desktop-dark.png) | [Light](screenshots/how-mobile-light.png) · [Dark](screenshots/how-mobile-dark.png) |
| Guarantees | [Light](screenshots/guarantees-desktop-light.png) · [Dark](screenshots/guarantees-desktop-dark.png) | [Light](screenshots/guarantees-mobile-light.png) · [Dark](screenshots/guarantees-mobile-dark.png) |
| Verify a result | [Light](screenshots/verify-desktop-light.png) · [Dark](screenshots/verify-desktop-dark.png) | [Light](screenshots/verify-mobile-light.png) · [Dark](screenshots/verify-mobile-dark.png) |
| Benchmarks | [Light](screenshots/benchmarks-desktop-light.png) · [Dark](screenshots/benchmarks-desktop-dark.png) | [Light](screenshots/benchmarks-mobile-light.png) · [Dark](screenshots/benchmarks-mobile-dark.png) |
| Showcase | [Light](screenshots/showcase-desktop-light.png) · [Dark](screenshots/showcase-desktop-dark.png) | [Light](screenshots/showcase-mobile-light.png) · [Dark](screenshots/showcase-mobile-dark.png) |
| Limits | [Light](screenshots/limits-desktop-light.png) · [Dark](screenshots/limits-desktop-dark.png) | [Light](screenshots/limits-mobile-light.png) · [Dark](screenshots/limits-mobile-dark.png) |
| Comparison | [Light](screenshots/comparison-desktop-light.png) · [Dark](screenshots/comparison-desktop-dark.png) | [Light](screenshots/comparison-mobile-light.png) · [Dark](screenshots/comparison-mobile-dark.png) |
| Quickstart | [Light](screenshots/docs-desktop-light.png) · [Dark](screenshots/docs-desktop-dark.png) | [Light](screenshots/docs-mobile-light.png) · [Dark](screenshots/docs-mobile-dark.png) |
| Commands | [Light](screenshots/commands-desktop-light.png) · [Dark](screenshots/commands-desktop-dark.png) | [Light](screenshots/commands-mobile-light.png) · [Dark](screenshots/commands-mobile-dark.png) |
| Configuration | [Light](screenshots/configuration-desktop-light.png) · [Dark](screenshots/configuration-desktop-dark.png) | [Light](screenshots/configuration-mobile-light.png) · [Dark](screenshots/configuration-mobile-dark.png) |
| Lean versions | [Light](screenshots/pins-desktop-light.png) · [Dark](screenshots/pins-desktop-dark.png) | [Light](screenshots/pins-mobile-light.png) · [Dark](screenshots/pins-mobile-dark.png) |
| Changelog | [Light](screenshots/changelog-desktop-light.png) · [Dark](screenshots/changelog-desktop-dark.png) | [Light](screenshots/changelog-mobile-light.png) · [Dark](screenshots/changelog-mobile-dark.png) |

## How it differs from the public repository

| Question | [Public README](../README.md) and [releases](https://github.com/obartra/proof-reducer/releases) | Website |
|---|---|---|
| What does it produce? | The opening paragraph specifies project and patch outputs and disclaims global minimality. | The first screen shows the target, both outputs and the route to independent replay. The limits section and a documented planner miss qualify reduction. |
| Which figures belong together? | Historical runs, module extraction and declaration savings appear in one large table before current results. | Comparable closure results lead. Historical measurements have expandable rows with exact scopes, weak outcomes and bundle links. |
| Can a reviewer check it? | Policies, manifests, CLI usage and release attachments are separate sources. | The reviewer guide starts with the trusted baseline. The showcase gives one archive digest check. Neither substitutes for the source policy. |
| How do I start? | The README leads with evidence and installs from a checkout. | The quickstart pins the release, isolates the installation and offers separate review and trim commands. |
| What do I lose? | GitHub shows current issues, commit dates, tags and the full technical record together. | A snapshot is easier to read but can age. Keep direct links to GitHub and check the version on each update. |

## Independent review and changes

Two independent reviews covered technical claims and reproducibility, then navigation and accessible interactions. Both reviewers rechecked the material fixes.

| Finding | Resolution |
|---|---|
| A failed command could leave the next command running against old output. | Setup, trim and replay chains now stop on failure. A shell test with failing stand-ins and pre-existing directories confirmed the later commands did not run. |
| An output path alone could produce a broken handoff. | Quickstart and Commands explain the links into run state and how to share actual files without exposing unrelated local data. |
| Manual replay could be mistaken for an exact reproduction of the gate. | Verify describes replay as supplemental, identifies shell prerequisites and uses a disposable copy. Guarantees covers owning modules. Historical rows explain the incomplete archive replay. |
| Navigation could cover keyboard focus. | Menu closes when focus leaves, follows the visible order and remains usable without JavaScript. |
| Copy confirmation could outlive a command change. | Each control has a distinct accessible name. Selection changes invalidate previous status and pending responses. Tests cover success, denial and late completion. |
| Figures could drift from a pinned citation. | [Source fingerprints](sources.json) bind inputs to the release. The builder checks counts per corpus and savings per scope. |
| The builder used syntax introduced after Python 3.11. | Multiline commands are defined separately. Python 3.11 passed the complete static check. |

[Metadata](../CITATION.cff) now matches the [0.4.1 release](https://github.com/obartra/proof-reducer/releases/tag/v0.4.1) and its publication date. The [changelog](../CHANGELOG.md) includes [0.4.0](../docs/releases/v0.4.0.md) as a separate entry. Current CLI commands are report and trim. Statement-only export and certify remain labeled as planned.

## Copy review

A separate pass reviewed all pages from two perspectives. The mathematical review asked what a reader could infer about the theorem and what to cite. The Lean review checked the commands against the CLI, including the behavior of partial runs. Both reviewers reread the revisions.

- The homepage now names the output as a trimmed project. Kernel replay and comparison with the intended statement have separate explanations.
- The Batteries example gives the source-file denominator. The SardMoreira citation distinguishes the later patch series from R010 and states which output contains fewer tokens.
- The command examples use distinct destinations. Resume instructions identify the checkpoint required even if the output symlink has yet to appear.
- Changelog summaries describe user-visible changes. Adding a version requires a matching summary in the generator.

## Rebuild and verify

From the repository root with Python 3.11 or newer, run

```sh
python3 site-proposal/build.py
python3 site-proposal/build.py --check
```

The generator writes HTML only. Edit the shared shell and original three page bodies in [templates](templates), additional page content and data bindings in [build.py](build.py), and the local CSS or JavaScript in [mockup](mockup). The font subsets and OFL notices travel with the output. The design contains no tracking or remote runtime dependencies.

For browser checks, install Python Playwright and its Chromium browser in a separate development environment. The optional axe argument accepts a local axe-core script. Neither dependency ships with the site.

```sh
python3 site-proposal/check_browser.py
python3 site-proposal/check_browser.py --axe /path/to/axe.min.js --capture site-proposal/screenshots
```

**Review results.** Chromium checked all pages at 320, 390, 840, 1024 and 1440 CSS pixels across seven viewport and theme combinations. All 91 checks passed, including overflow, expanded result rows, theme switching and relevant menu or command controls. Both landing-page commands remain readable with scripting disabled. Axe-core 4.10.3 reported no violations in the selected WCAG A and AA checks on desktop light and mobile dark. These are automated checks. Manual screen-reader and physical-device review remain outside this pass.

The local package install and CLI help were checked against the pinned source. The browser tests do not execute proof workloads. All eleven historical asset URLs and digests were compared with GitHub release metadata. The site does not claim to have independently replayed those archives.

## Editing the copy

Write for a colleague who already knows Lean. Read the heading and the first sentence together. If the sentence just repeats the heading or describes what the reader is about to learn, cut it.

- **Start with the observation.** The SardMoreira patches touched files outside the theorem’s import closure. That explains why the package count differs. Give readers that fact before introducing the table.
- **Use the names people will look for.** A reader searching for `report --fast` should find that literal heading. Reserve numbered steps for a sequence someone needs to follow.
- **Explain what can go wrong where it happens.** A reader about to share `trimmed` needs to know it’s a symlink. A reader replaying a proof needs to know that replay alone won’t catch a changed statement.
- **Keep technical terms when the distinction matters.** Explain the first use of a term such as import closure. Link the exact run and denominator. Avoid claims about optimality.

## Publication

[Publish website](../.github/workflows/website.yml) runs when GitHub publishes a release and when website code changes on main. Run it manually from Actions to refresh a corrected release. The workflow builds from main with full Git history and uploads only the public pages and assets. Only the deployment job can update gh-pages and request a Pages build. It preserves branch history and the repository’s Pages settings.

The highest stable vX.Y.Z release supplies the install commands and version links. Previews and backports appear in the changelog. New entries link directly to GitHub release notes. Until the next evidence review, pages identify the version covered by examples, compiler support and results.

To reproduce the public build in a full clone, run these commands from the repository root. The last command restores the reviewed preview.

```sh
python3 site-proposal/build.py --check
gh api --paginate repos/obartra/proof-reducer/releases --jq '.[]' | jq -s . > /tmp/proof-reducer-releases.json
python3 site-proposal/build.py --releases /tmp/proof-reducer-releases.json
python3 site-proposal/build.py
```

## Reviewing new evidence

Update the evidence commit and hashes in sources.json and build.py. The corrected metadata revision in read() can move to the same commit once the tagged citation and changelog agree. Review compiler pins, command syntax, summaries, gate boundaries and source links. Regenerate the preview and run the browser checks before committing the diff.
