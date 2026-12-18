# RH archive: Stage 1 measurement, 2026-12-07

Status: measurement complete; archive kernel gate interrupted and resumable.
Planned block: 06:11:30–14:11:30 CET (05:11:30–13:11:30 UTC).
Last live observation: 13:23:04 CET (12:23:04 UTC). Recovery/report completion
was after the host reboot, at 22:56 CET. Stacked on PR #14, commit
`1d3ba63f975e27aa30afda09187e5912d3872484`, in
[draft PR #15](https://github.com/obartra/proof-reducer-dev/pull/15).
No merges, project baseline source rebuilds, source deletions, or erases occurred.

## Pins and retained data

| Item | Pin / measurement |
|---|---|
| Lean | 4.33.1, `819816b2e0a3bf405af45ae5c7af2491d8f5bee6` |
| Mathlib | `0df444a360eaa60ab8c11dca51a86af692955474` |
| Lake manifest SHA-256 | `fee57ee9ed399d0a638ca955e5ad40a37a36eeb9b6dfd9f5964114fa7bbe4774` |
| Original source tree | `24df20b62d9976ccd20da819bc20b16f808f0fdd` |
| Public cache publication | `e50d09817ad81469f737e8f637561e6ccf86c670` |
| Original source tarball SHA-256 (retained receipt) | `9631b4f020199e580ba86178cb56c6e9b09f690c2369a80dc4334aa93f49c7fc` |
| Cache manifest SHA-256 | `292caa386a620d935cfc736b56fcceaab9fe7073086693b62e899c1ee4725f04` |
| Native compiler binary SHA-256 | `1b370cfcbf44e80d1b004ab1b1ab9a4c73951f9f7c242140bcff9bc577576554` |
| Stock checker source SHA-256 | `eb5dee411837629f09c5c18d63cc833d30335a46048bc586642742e90aa65d5f` |
| Root source modules | 175,187 |
| Root source bytes | 1,030,531,854 |
| Root build output bytes | 100,344,532,412 |
| Root `.olean` / `.ilean` counts | 175,187 / 175,187 |
| Dependency files / bytes | 140,572 / 7,579,622,799 |

The original is `${RUN_VOLUME}/Extreme/proof-reducer.sparsebundle`.
It was attached read-only at
`${RUN_VOLUME}/stage1-runs/rh-archive-1207/source-image-ro`.
Its project is `proof-reducer/lean`. The partial native copy is actually
`${RUN_VOLUME}/proof-reducer`; its README records 99/633 copy batches.
The cold directory contains the pinned native toolchain, not the complete RH
project. The original image contains all compiled root modules; cache restoration
is complete according to its 175,187-entry receipt database. Availability is not
a kernel verification claim. The [pinned public cache documentation](https://github.com/homeowmorphism/riemann-hypothesis-original/blob/545e2b54604508ae6845a05d431a9c966cfe7276/verification/CACHE.md)
describes its layout; this block used the retained local cache, with no download.
The native toolchain is
`${RUN_VOLUME}/cold-2026-11-30/lean-4.33.1-darwin_aarch64`.

The five source targets in `Main` are `riemannHypothesis`,
`riemannZeta_eq_zero_re`, `LFunction_ne_zero_of_half_lt_re`,
`LFunction_eq_zero_re`, and `LFunction_eq_zero_re_of_isPrimitive`.

The verified native-copy payload is 108,956,133,509 logical file bytes.
Starting external free space was 483,252,314,112 bytes;
this fits the 60 GB floor and 11 GB shutdown reserve. A linear extrapolation of
the supplied 17,276-module / 96-hour sample is 973.5 sequential hours for 175,187
modules; this is an estimate, not a measured full build. The existing cache
avoids that rebuild.

## Gates and independent support

The adapter selects the exact 4.33.1 compiler and uses the existing stock
kernel-replay, axiom-audit and exact-statement gate. Full tier is refused rather
than silently accepted: Comparator has tag `v4.33.0`, but no `v4.33.1` tag in
the remote tag inventory checked during this block.

[Independent archive verification](https://github.com/chubakueno/riemann-lean-verification/blob/25b91fab23739d971fdd1c2bf43690dafadf3eba/README.md)
documents `lean4export` v4.33.0 (`15f6055e299ad5b89345e533cc2192f4cc00f659`)
built with 4.33.1 and `nanoda_lib`
`0da9f98feadd3a0a2ef4b3dbcf52a298a6fef929`. That demonstrates upstream
format support; this run has not performed that independent check. Published
resource measurements exceed this run's 36 GiB limit: approximately 80 GB RSS
for nanoda and 43.65 GiB for con-leche comparison; exporting the original project
used 165 GB RAM. These are upstream measurements, not measurements on this Mac.

A fresh ordinary Lake build is also inadmissible: upstream reports 6–11 MB
`setup.json` files per module and well over 1 TB scratch at full scale. At
175,187 modules that alone models 1.05–1.93 TB, beyond this volume's available
space. No such build will be started. The compiled-cache copy fits. A later
closure candidate can use `lake build --no-build` to validate warm-cache
freshness: the pinned Lake `buildAction` refuses before `mkModuleSetup` and
artifact clearing when a rebuild is needed. If a source rebuild is required,
the fallback is a bounded minimal-setup direct-Lean scheduler, rather than a
full Lake setup forest; that requires separate measured calibration.

## Housekeeping

The migration receipts record 48,440,651,776 bytes free at 2026-12-06
21:00:24 UTC and 40,225,554,432 at 2026-12-07 02:29:37 UTC: a decrease of
8,215,097,344 bytes. Current swap usage is zero; `vm_stat` also reports zero
swap-ins and swap-outs since the boot preceding this interval. `.elan` is absent,
and the Data volume has no local APFS snapshots. Current directory sizes and file-time
evidence are retained under the run's `evidence` directory. They do not establish
historical growth without a before inventory. An 8.34 GB local session file was
modified in that window, but timestamp-only scanning finds just 2,423,385 bytes
of records dated within the window; its full size must not be attributed to it.
No files were erased in this block. Internal free space at block start was
182,707,605,504 bytes following the separately authorized original-tree erases.

A live repeat identifies an internal writer: Docker's VM has its disk at
`~/Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw`, on the
internal Data volume. Its VM process began at 2026-12-06 20:21 UTC, before the
reported interval. The image is sparse: 494,384,709,632 logical bytes and
17,178,320,896 allocated bytes at the first detailed sample. In a subsequent
55.081-second interval it gained 170,115,072 allocated bytes while host free
space fell 184,135,680 bytes (92.4% accounted for); the VM wrote 669,974,528
bytes during that interval. This confirms ongoing internal growth despite
external Stage 1 work. It does not quantify the historical 8.215 GB without a
prior VM-allocation sample. Docker and other jobs were left running.

| Checked location | Current logical bytes | Historical-window evidence |
|---|---:|---|
| `/private/var/tmp` | 780,030,070 | No surviving files modified in the interval |
| `/private/tmp` | 99,260,950 | 31,699,198 bytes in surviving modified files |
| Accessible `/private/var/folders` | 5,342,046,618 | About 74 MB in modified files; protected subdirectories unreadable |
| `~/.cache` | 3,110,497,136 | 3,837,500 bytes in modified files |
| `~/Library/Caches` | 10,857,907,950 | 19,284,646 bytes in modified files |
| `~/Library/Logs` | 378,047,800 | 2,299,850 bytes in modified files |

Modified-file sizes are not before/after growth measurements. The log query
returned no swap events and warned of a wall-clock adjustment; the zero
since-boot VM counters are the stronger swap evidence. Receipts:
`evidence/housekeeping-*.json`, `live-docker-allocation.jsonl`, and
`live-process-io.jsonl`. No internal erases were performed.

## CI

Full workflow rerun:
[47754545038](https://github.com/obartra/proof-reducer-dev/actions/runs/47754545038),
PR #14 head. Configured maximum: 2 + 14 + 14 = 30 runner minutes; compiler
jobs are sequential. Planner passed; Lean 4.35 kernel fixtures passed 12/12 in
462.193 seconds. That job reached its 14-minute cap during Stage 2 controls
(four controls had passed). Full-tier fixtures and stream/import parity were
skipped; the dependent 4.34 job was skipped. This is an incomplete CI result,
not a full-tier or second-pin pass. The exact cancellation and job results are
retained in `evidence/ci-47754545038-{435.log,jobs.json}`. The simulated
filesystem-policy test is isolated from the host's volume selection.

GitHub's check annotation confirms the cause exactly:
`The job has exceeded the maximum execution time of 14m0s`.
Actions is enabled; this was not a 404 or a permissions failure. Subsequent local
coverage before recovery was 152 collected tests: 149 pure checks passed and
three opt-in native tests were skipped. All three native tests passed separately
on the pinned 4.33.1 toolchain. After adding the calendar-deadline guards, the
expanded suite collected 154 tests: 151 passed, three native tests skipped,
1.350 seconds on Python 3.13. The initial recovery invocation selected macOS
Python 3.9, below the documented 3.11 minimum; rerunning with the explicit 3.13
binary passed. No native compiler fixtures were rerun after the deadline.

## Checkpoints and measurements

### Import closure (complete)

| Scope / step | Root modules | Code lines | LeanLean tokens | Compiled records |
|---|---:|---:|---:|---:|
| Whole package | 175,187 | 15,531,759 | 237,123,043 | 1,945,519 |
| Target import closure | 175,187 | 15,531,759 | 237,123,043 | 1,945,519 |
| Module-pass reduction | 0 | 0 | 0 | 0 |
| Declaration pass | Not run | Not run | Not run | Not run |

There are 17,374,215 physical source lines and 1,030,531,854 source bytes.
Code lines count nonblank, comment-stripped lines, including imports. LeanLean
tokens exclude imports and comments, using the unchanged counter
`382d71a148b6c29e4b3ac538fc451dd041c63b75b504730a522d93d37f0ddd2c`.
Compiled records count module records, including generated copies; they are
not unique source declarations.

The compiled header pass read 186,372 available modules. Main reaches 186,200:
175,187 root modules and 11,013 dependency modules; 172 available dependency
modules are outside that import closure. Header indexing took 204.928 seconds,
sampled peak RSS 377,831,424 bytes. Source measurement took 552.530 seconds,
sampled peak RSS 210,370,560 bytes. A separate Main-only data stream confirmed
all five target names have theorem records in Main (14.306 seconds, sampled peak
RSS 1,396,834,304 bytes). Its type hashes are measurement metadata, not an exact
statement gate.

The archive-wide import closure was described in earlier Phase 0 notes; this
run confirms it from compiled data. The separate table below measures modules
owning reachable target declarations. It includes generated-family
dependencies and uses the existing stream resolver's canonical-owner rule.
Neither module-owner absence nor a graph axiom list is a four-part gate pass.

### Proof-dependency owner cone (complete)

| Scope | Root modules | Code lines | LeanLean tokens |
|---|---:|---:|---:|
| Whole package / import closure | 175,187 | 15,531,759 | 237,123,043 |
| Modules owning reachable declarations | 146,440 | 13,454,792 | 205,032,772 |
| Modules owning no reachable declaration | 28,747 | 2,076,967 | 32,090,271 |
| Outside-owner proportion | 16.4093% | 13.3724% | 13.5332% |

The target cone has 1,478,243 declaration names, including generated families,
out of 2,701,132 distinct indexed declarations. The 186,200-module import
closure contains 2,741,727 records; the 172 unused available dependency modules
account for another 11,144 records. These scopes include Lean/Mathlib when
counting declarations, and only root sources when counting lines/tokens.

The graph reaches axiom records only for `propext`, `Classical.choice` and
`Quot.sound`. This measurement does not replace the mandatory gate audit.
First launch to result: 2,849.833 seconds, including the controlled pause and
fixture; resumed invocation to result: 1,444.121 seconds. Peak sampled aggregate
RSS across both index invocations: 1,706,688,512 bytes (1.589 GiB).

The 32,090,271 tokens are a module-owner projection, not accepted deletions.
Main itself owns five reachable declarations and imports the complete archive.
Consequently, a build-closed project with unchanged imports still retains all
175,187 modules. Realizing the owner-slice reduction needs a later source/import
transform and its gates; declaration pruning is deferred as instructed.
No source commands or modules were removed in this block.

`stage1.archive_cone` indexes declarations from the frozen compiled import
closure and checkpoints every completed module. It then checkpoints the target
frontier every 256 declarations. It uses direct toolchain calls with a captured
search path, rather than evaluating Lake configuration per reader batch.
The derived reader preserves the dependency/record loop; its scheduled mode
disables automatic import traversal because the complete module list is frozen.

The first invocation was deliberately stopped by the operator after 85,718 modules
and 733,213 records. No checkpoint data was erased. A 4.33.1 generated-copy
fixture then matched the streamed names and owners exactly against Lean's
imported environment, including `demo.congr_simp` (53.121 seconds, sampled peak
RSS 3,556,474,880 bytes). The resumed invocation uses counters instead of
repeated growing-table counts for progress; native reader identity is unchanged.
The controlled signal receipt is `evidence/proof-cone-controlled-stop-v7.json`.

### Closure workspace

All root modules are in the import closure, so emission makes no source edit.
The complete 108,956,133,509-byte payload was cloned within the APFS volume in
318.497 seconds, sampled peak RSS 127,909,888 bytes. It is an unfinished gate
workspace, not a published result. The baseline cache is retained separately.
The native clone fixture verified copy-on-write separation and refusal to
overwrite a changed destination.

| Cache-copy measurement | Value |
|---|---:|
| Entries verified | 1,016,518 (1,016,507 regular files, 11 symlinks) |
| Logical file bytes verified | 108,956,133,509 |
| Cached outputs matched to restoration receipts | 700,748 |
| Original source/config files matched | 175,190 |
| Identity mismatches | 0 |
| Copy wall time | 1,477.673 s |
| Copy peak RSS | 233,324,544 bytes |
| External free before copy | 483,265,699,840 bytes |
| External free at verification launch after copy | 370,395,201,536 bytes |
| Real external free-space cost | 112,870,498,304 bytes |
| Lowest sampled internal free during copy | 177,479,409,664 bytes |

The post-copy internal sample was 185,403,191,296 bytes; concurrent Docker
allocation/reclamation explains why it is not a controlled copy-cost metric.
Receipt cross-check took approximately 40.340 seconds from launch to its result
file; its early metadata-only phase did not retain an RSS peak. Subsequent
phases retain aggregate RSS and free-space receipts.

The copy manifest SHA-256 is
`71bf6db80db6d9493bda005871ecb3036369a17b699e0c574aa6676fbf82f00a`.
Eight broken absolute package-cache links were replaced by relative
`lean-portable-original` links to the preserved cache files inside the copied
project; three existing relative script/document links remain relative.
Before/after link values are in `evidence/source-cache-links.json`. The original
image, partial native copy, GRH and Nonvanishing current results were not edited.
The source image is no longer mounted after the reboot. The verified native
cache is sufficient for replay; the resume command does not need the image.

All mutable archive work is under
`${RUN_VOLUME}/stage1-runs/rh-archive-1207`.
`stage1.archive copy` hashes each source stream and rereads the destination,
committing a SQLite checkpoint every 256 files. The compiled-import reader opens
individual module files in batches bounded by 256 modules and 384 MiB; it never
imports `Main` or runs project initializers. The measurement distinguishes the
safe import closure from later declaration pruning, which is not part of this
block. The measurements above are complete; the stock replay below is checkpointed separately.


### Warm build and stock replay

`lake build --no-build +Main` passed on the closure workspace in 790.165 seconds
(13 minutes 10 seconds), sampled aggregate peak RSS 4,217,110,528 bytes.
This checks cache freshness and refuses source compilation; no project source
was rebuilt. Its admission reserved 16,966,369,280 bytes of estimated writes,
plus the 60 GB floor and 11 GB shutdown reserve. Lowest external free recorded
in this phase was 356,432,580,608 bytes.

Stock replay checkpointed 1,128 of 175,187 root modules (26,695 compiled module
records), using the exact pinned, unmodified
`LeanChecker.replayFromImports` function. Direct calls to this function were
previously authorized for this archive in `docs/REPORT_A1.md` (2026-11-26);
the driver avoids repeating the stock CLI's whole-package discovery for each
module. It replays root modules in dependency order, checks each compiled input
against the verified baseline manifest, and checkpoints each completed prefix.
No original Main environment is imported by the driver. This is a kernel
component checkpoint, not a complete gate. The target axiom audits and exact
statement comparison remain mandatory and have not yet passed on this archive.

The 90-second replay canary verified 24 modules before its planned time stop;
that stop was not a kernel rejection. Its peak RSS was 3,225,681,920 bytes.
The resumed run was scheduled to stop at 14:06:30 CET (13:06:30 UTC).
The last committed chunk ended at 13:17:28 CET (12:17:28 UTC), after
15,170.902 seconds of that invocation. A following 16-module chunk has an empty
output and no completion/exit receipt. Its process was observed alive at
13:23:04 CET (12:23:04 UTC). There are no later replay receipts.

Recovery found a new host boot at 19:56:06 CET (18:56:06 UTC), no archive
processes, and no mounted source image. The exact termination time and mechanism
between the last live observation and reboot are not established. The scheduled
stop is not recorded, so this report does not claim it fired. Power logs do not
supply a matching stop or sleep event. No recorded kernel rejection exists;
the unfinished chunk's result is unknown. No compiler job was restarted after
the original deadline.

The recovery audit passed SQLite `quick_check`, rehashed all 1,128 completed
module inputs, and verified all 93 replay receipts, script hashes and output
markers: zero mismatches, 2.227 seconds, 61,751,296 bytes peak RSS. Completed
work is retained; at most the unreceipted chunk needs repeating. Per-chunk limits
are 1,200 seconds and 16 modules. The next invocation rechecks completed inputs.

Recorded replay peak aggregate RSS was 8,546,942,976 bytes (7.960 GiB). The
unfinished chunk has no final resource receipt, so its peak cannot be recovered.
The resumed driver now checks calendar time as well as the existing monotonic
budget, including after sleep/forward clock changes. Two regression tests pass;
stock replay, resource floors, memory limits and gate policy are unchanged.

### Resume

The complete measurement needs no rerun. Kernel progress, input identities,
per-module SHA-256 values, chunk scripts, outputs and resource receipts are under
`${RUN_VOLUME}/stage1-runs/rh-archive-1207/checkpoints/kernel`.
The copy and graph databases are separate from that mutable checkpoint.

For a subsequent authorized seven-hour block, run:

```sh
${RUN_VOLUME}/stage1-runs/rh-archive-1207/resume-kernel-v11.sh 25200
```

The script uses frozen runtime v11 (v10 and its original script are retained), caffeinate, the exact 4.33.1 toolchain,
one Lean thread, the shared heavy lock, the 36 GiB aggregate RSS cap, and both
volume guards. It changes directory to the external run root before starting;
a missing drive cannot create an internal fallback directory. This resumes
only the stock replay component. It does not publish a result or waive the
remaining axiom/statement gates. A new measurement can be reproduced with the
pinned commands and per-phase identities in the retained launch receipts.


## Resource closure and retained work

All quantities marked GB use decimal bytes; RSS in GiB uses 2^30 bytes.
Minimums are recorded samples, not measurements during the unobserved host gap.

| Phase | Wall seconds | Recorded peak RSS bytes | Result |
|---|---:|---:|---|
| Verified native cache copy | 1,477.673 | 233,324,544 | Complete |
| Original cache/source receipt cross-check | 40.340 approximate launch-to-result | Not retained | Pass |
| Compiled import index | 204.928 | 377,831,424 | Complete |
| Source metrics | 552.530 | 210,370,560 | Complete |
| Five compiled target records | 14.306 | 1,396,834,304 | Confirmed |
| Proof-owner cone, first launch to result including controlled pause/fixture | 2,849.833 | 1,706,688,512 | Complete |
| APFS closure clone, file copy only | 318.497 | 127,909,888 | Complete; zero source edits |
| Warm cache freshness | 790.165 | 4,217,110,528 | Pass |
| Main stock replay invocation through last committed chunk | 15,170.902 | 8,546,942,976 | 1,128 modules; incomplete |
| Recovery checkpoint audit | 2.227 | 61,751,296 | Pass |

| Free-space observation | Internal bytes | ProofReducer/container bytes |
|---|---:|---:|
| Block start | 182,707,605,504 | 483,252,314,112 |
| Minimum recorded during active work | 177,479,409,664 | 356,419,231,744 |
| Last live sample, 13:23:04 CET | 182,656,581,632 | 356,438,503,424 |
| Recovery/report sample, 22:56:08 CET | 181,774,209,024 | 359,259,750,400 |

All recorded samples exceeded the 15/60 GB floors and the additional 11 GB
shutdown reserves. The external column is real free space shared by the APFS
container; clone-allocated folder sizes are not added as disk consumption.
External free decreased by 126,813,810,688 bytes from block start to the last
live observation. The later recovery sample includes unrelated activity and
reboot effects; it is not an isolated Stage 1 disk-cost measurement. The measured
real cost of the closure emission itself was 1,002,500,096 bytes, versus its
108,956,133,509 logical file bytes. The two cache/workspace trees share APFS
blocks. No cleanup or internal erase was performed.

| Retained item | State / role |
|---|---|
| `baseline-cache` | SHA-256 verified immutable archive cache; not a full kernel-verified baseline |
| `closure-project` | Unfinished resumable gate workspace; all 175,187 root modules retained |
| `checkpoints/native-copy` and `cache-verify` | Complete copy manifest, original-source/cache identity checks |
| `checkpoints/measurement` | Complete import index, source metrics, target metadata |
| `checkpoints/proof-cone` | Complete declaration graph/frontier and module-owner measurement |
| `checkpoints/kernel` | 1,128 completed root modules; 174,059 remaining; one unreceipted chunk |
| `runtime*`, logs, evidence, receipts | Frozen versions and complete provenance retained |

The next work is the resumed stock replay and mandatory target audits/statement
comparison. Ordinary full source rebuild remains inadmissible under the disk
floor; independent original-archive verification remains outside the RSS budget.
Declaration-level pruning was not started. The module-owner projection requires
a future source/import transform before it can become accepted savings.
CI still needs full-tier and second-pin completion within an appropriate
fixture schedule; this block did not spend additional runner minutes after the
capped rerun. No result has been published and the PR remains a draft.
