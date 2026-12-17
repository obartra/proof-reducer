# PR G: generated inventory audit, 2026-12-04–05

PR 12 stacks on PR 11. Runtime c6123590b9b1f74d087eb326a96aafd4050ef27d.
Project baseline/cone rebuilds: 0. Merges: 0. Cost: $0. GRH project runs: 0.

| Project | Accepted commands | Lines removed | Tokens removed | Net compiled records removed | Rebuilds | Restores |
|---|---:|---:|---:|---:|---:|---:|
| Nonvanishing | 3089 | 60272 | 918652 | 4690 | 2 | 0 |
| GRH, skipped | 0 | 0 | 0 | 0 | 0 | 0 |

| Closure scope | Files | Lines | LeanLean tokens | Compiled records |
|---|---:|---:|---:|---:|
| Nonvanishing before G | 2924 | 399029 | 5187470 | 49092 |
| Nonvanishing after G | 2924 | 338757 | 4268818 | 44402 |
| GRH retained | 803 | 298537 | 4492258 | 64528 |

All 3089 frozen relaxed A commands were accepted in one source-closed batch,
affecting 2890 modules and editing 601 source modules. No bisection was needed.
The first edited rebuild passed inventory. The second warm rebuild passed the
complete kernel gate. Its build took 16.055 s, target audit 27.634 s and fresh
stock kernel replay 513.342 s. Exact target statement diff and axiom audit passed.
Independent reconstruction verified every result source byte, the frozen
eligibility graph, pre-build allowance, actual compiled inventory, gate/log hashes
and unchanged baseline before promoting nonvanishing-current.
No kernel or target-statement failure occurred. No logical soundness finding.

## Inventory policy and provenance

Source-command anchors, including authored generated-looking names, and unknown
compiled records match the plan exactly. Non-anchor generated families may
appear, disappear or move canonical owner, including helpers of retained
definitions. The policy records module, key, source owner, family and before/after
ownership. Build, fresh kernel replay, axiom audit and exact statement checks are
unchanged. Gate adapter, Native.lean and resource runtime are byte-identical to
PR 11; the final control archive contains the hashes.

| Generated event | New G pass | Baseline→final cumulative |
|---|---:|---:|
| Disappearance | 1969 | 2854 |
| Appearance | 368 | 368 |
| Canonical owner change | 30 | 30 |
| Kind change | 0 | 0 |
| Total | 2367 | 3252 |

There are 2000 distinct changed generated keys. Helpers of retained source owners
account for 1017 of the 2367 new events. The 885 earlier disappearances are excluded
from the new-pass counts. Compiled records removed: 3089 source anchors +1969
generated disappearances − 368 generated appearances =4690 net.

| New event family | Events |
|---|---:|
| congr_simp | 489 |
| equation | 683 |
| match | 20 |
| mk | 13 |
| proof | 351 |
| simp | 811 |

Policy v1 initially treated five generated copies of dependency definitions as
unknown: Ideal.associatesMulEquivIsPrincipal.congr_simp,
Complex.VerticalIntegrable.eq_1 (two modules),
ZMod.chineseRemainder.eq_1 and NumberField.classNumber.congr_simp.
A3 built successfully but failed inventory before kernel replay. Policy v2 binds
cached source/.ilean/.olean hashes for the four defining Mathlib modules; the
.ilean source selection must spell the declaration name. Dependency helpers
have source-name/artifact provenance and no root-package command ID. Root source
anchors remain exact. The offline A3 inventory recheck passed; that alone was
not a kernel certificate. A5 subsequently passed the full proof gate.

## Attempts and resource findings

| Attempt | Wall seconds | Driver peak RSS bytes | Minimum free bytes | Free after bytes | Outcome |
|---|---:|---:|---:|---:|---|
| A1 | 117.218 | 3298344960 | 28292497408 | 28376391680 | Copy admission refused; no build |
| A2 | 1929.751 | 15353610240 | 49146978304 | 49981480960 | Controlled scheduling stop during build |
| A3 | 6293.659 | 16349315072 | 34105978880 | 36720173056 | Full build passed; v1 external-helper inventory gap; next batch disk-refused |
| A4 | 6547.756 | 16187244544 | 31808761856 | 51555573760 | Full build passed; setup byte hashes changed; two guard refusals; controlled stop |
| A5 | 6473.950 | 16488185856 | 51722838016 | 52487544832 | 3089 commands accepted; all kernel-tier gates passed |

A1 copy required 29560505344 B, but only 28297789440 B was free:
strict-admission shortfall 1262715905 B. A3's post-inventory bisection was refused:
36728356864B free against 42110669919 B required; shortfall 5382313056 B.
A2 was stopped by the operator to revise its step budget; the sender receipt is
preserved. That scheduling estimate was conservative; later full builds completed.
A4's full build completed, but raw setup byte hashes changed. The setup-reuse
write premise was invalid, so the guard refused before inventory. Two automatic
subsets refused before compiling. The operator then stopped the controller; its
sender receipt is preserved. These are policy/resource findings, not proof failures.

A5 used the standard retained APFS built clone with setup bytes included:
16110669919B prospective build writes, 2890 affected modules, 17 GB ceiling.
No baseline or frozen cone was rebuilt. Four Lean threads;36 GiB aggregate hard
RSS limit. The 15 GB free floor, 11 GB shutdown reserve and 27 GB outer stop remained.
The fixed eight-hour deadline did not change. Final warm-build budget 60 s,
inventory 240 s and proof gate 900 s were based on prior measurements
(16.606 s, 42.194 s and 618.138 s replay +30.061 s audit). Reporting tail 300 s.

A5 wall: 6473.049 s. Maximum tool/driver peak RSS:
16664264704B (15.520 GiB). Minimum host free:51722838016B.
Host free before:62956466176B; after:52487544832B.
Driver sampling is 0.5 s; the per-step tool peak is included in the maximum above.
The minimum across G attempts was 28292497408B. No 15 GB-floor or 36 GiB breach.
The same-path setup discount remains experimental and was not used for A5.

## Approved failed-workspace cleanup

Host deltas below are measured around each erase, not folder sizes. Concurrent
authorized jobs continued; APFS shared blocks and other writes affect the delta.

| Attempt payload | Files erased | Host free before | Host free after | Observed host gain |
|---|---:|---:|---:|---:|
| nonvanishing-expected-A-resume1 | 2924 | 36691468288 | 46538956800 | 9847488512 |
| nonvanishing-expected-A-recovery2 | 2924 | 46530453504 | 55155924992 | 8625471488 |
| nonvanishing-generated-A3-after-stop | 3056 | 51632705536 | 62792552448 | 11159846912 |

The two PR F workspaces contained setup state after earlier compiled-payload
cleanup. Their records, build traces, dependency packages and config caches were
kept. A3 was initially protected while A4 used it. After A4 stopped unpublished,
the conditional erase was applied: no current or retained result/setup/link
pointed into A3. The scan covered 50 existing result workspaces, 25921 retained
setup files (112768577678B),2924 active setup files and run links. Records were
hash-verified unchanged. The three erases were approved by the user's latest
workspace instruction. No baseline, published result or current-linked payload
was erased. A5 is now published/current and protected.

[Two PR F erases](../evidence/generated-audit-2026-12-04/cleanup-approved-f/README.md).
[A3 transition and erase](../evidence/generated-audit-2026-12-04/cleanup-a3-after-stop/README.md).
Standing rule: erase an unpublished finished attempt's build workspace before
starting its successor, preserving records and caches. Active, current-linked,
baseline and published workspaces remain protected.

## Validation, CI and reproduction

98 pure checks passed at the final runtime pin. Native v2 dependency-helper and
same-path publication fixtures passed on 4.34.1 and 4.35.0. They cover a retained
definition's congr_simp disappearance/owner change, a dependency parent's helper,
hash-bound publication reload, an unplanned source-command change rejection and
a stale-clone setup-path refusal. Earlier harness-only failures and their
corrected reruns remain archived.

CI [47382585759](https://github.com/obartra/proof-reducer-dev/actions/runs/47382585759)
passed kernel fixtures on both Lean pins, stream checks, 4.35.0 full fixtures and
the 4.34.1 standalone full fixture. Pure-only runs
[47386007711](https://github.com/obartra/proof-reducer-dev/actions/runs/47386007711),
[47386547240](https://github.com/obartra/proof-reducer-dev/actions/runs/47386547240)
and [47420391876](https://github.com/obartra/proof-reducer-dev/actions/runs/47420391876)
passed; the last ran 98 checks at c612359. Total 1033 s, 22 rounded runner minutes;
configured maximum 28 minutes, below the 30-minute cap. Included quota/$0 limit
was confirmed. Project Comparator full tier is not claimed.

Nonvanishing pin 3344da59991ed94f9ba711217b29c1d760badfa6,Lean 4.34.1;
readable GRH pin 72fead102f663d5c7a407964a13dc0cf9d977207,Lean 4.35.0.
Current Nonvanishing: generated-g-1204/nonvanishing-generated-A5/result.
Current GRH: reference-1202/grh-final-prune/result.
Use the [saved spec](../evidence/generated-audit-2026-12-04/nonvanishing/nonvanishing-generated-A5/spec.json)
with its retained inputs, frozen graph/cone and dependency anchor artifacts.
The product flags are finish-class-a, only-class A, relax-generated-family,
all-relaxed-a, audit-generated-inventory and generated-dependency-artifacts.
A5 omits working-candidate and budgets all setup output.

[Independent validation](../evidence/generated-audit-2026-12-04/nonvanishing/nonvanishing-generated-A5/independent-result-validation.json).
[New-pass generated events](../evidence/generated-audit-2026-12-04/nonvanishing/nonvanishing-generated-A5/new-change-summary.json.gz).
[Final controls, logs, source and gate hashes](../evidence/generated-audit-2026-12-04/control-final/archive-manifest.json).
[Stage 1 cumulative results](STAGE1-RESULTS.md).
