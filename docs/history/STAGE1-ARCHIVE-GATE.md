# RH archive gate and publication tiers

Policy `archive-proof-owner-plus-rebuilt-v1`, authorized by the maintainer for the block
reported in `STAGE1-RH-ARCHIVE-2026-12-09.md`. This policy is specific to the
pinned Lean 4.33.1 RH archive. Other project gates retain their existing rules.

## Required replay set

For frozen root modules R, frozen proof-owner cone C, removed modules D and
rebuilt modules B, require stock kernel replay receipts for `(C ∪ B) − D`.
Every rebuilt module needs a fresh receipt for its candidate compiled bytes,
even if outside C. Unchanged modules in C reuse baseline receipts only when
compiled SHA-256, exact compiler/checker identity, stock script and completed
ordered markers validate. Removed modules need no receipts. Unchanged modules
outside C need no receipts. The frozen cone has 146,440 root modules; this is
not a claim that all 175,187 root modules were replayed.

The source/config/link inventory must match the module-removal and import-edit
plan exactly. Retained source commands are unchanged; generated changes are
recorded in provenance. Build, stock kernel replay, the stock axiom allowlist
and exact elaborated target statement/owner comparison remain mandatory.
No missing receipt, mismatch, failed compiler/replay, forbidden axiom or changed
target statement may be treated as a successful completed check.

The pinned stock `replayFromImports` checks a module’s own constants against its
imported environment. Replaying Main therefore does not fill the separate
receipts for unchanged imported modules. See [the pinned stock implementation](https://github.com/leanprover/lean4/blob/819816b2e0a3bf405af45ae5c7af2491d8f5bee6/src/LeanChecker.lean#L12).

## Publication labels

- **Projected:** source accounting or a plan; no completed gate is claimed.
- **Rebuilt-kernel:** the exact source plan, incremental build, stock replay of
  every rebuilt module, axiom audit and exact target statements pass. Baseline
  replay of unchanged required modules is pending. This is a published result
  with pending baseline assurance; it is not an accepted kernel-tier result.
- **Kernel / accepted:** the rebuilt-kernel checks pass and baseline receipts
  cover every unchanged required module with zero mismatches.

Every result and per-tier savings table records its label. Rebuilt-kernel
numbers are never added to accepted savings. Immutable publication events bind
component hashes; `result.json` is the latest state. The published workspace is
protected immediately, including while baseline replay is pending.

The replay coordinator checks registered publications at least once per minute
while it owns the heavy lock, including before unrelated baseline modules finish.
Once every unchanged required receipt exists, it upgrades through the same
component/coverage validator.
It appends a transition event; it does not rebuild or waive a check. A resource
or deadline stop can defer validation, leaving the old label intact; resuming
the coordinator retries the transition. A manual refresh uses the same guarded
publisher. An accepted result cannot silently downgrade.

## Parallel and foreground work

A single coordinator owns the replay database and a separate lifetime lock.
The persistent scheduler owns the shared heavy lock and passes its open-file
description only to its admitted replay and candidate children. Independent
workers replay immutable compiled modules; only the coordinator commits complete
stock-check prefixes. All descendants count toward the aggregate RSS budget.
Worker admission uses a per-worker reserve plus parent headroom. The scheduler
counts its complete process tree, including bootstrap and caffeinate. The v5
policy stops a candidate first at 32.5 GiB and all owned work at 34 GiB, below
the 36 GiB hard limit. Replay retains its own 30 GiB throttle.
The internal 15 GB and external 60 GB floors retain their 11 GB stop reserves.

Standalone bounded coordinators retain the original drain/unlock behavior.
The persistent scheduler instead reduces running replay workers immediately,
committing complete stock prefixes before requeueing unfinished modules. Its
combined worker allowance is four after ten minutes of HID inactivity or from
01:00 to 08:00 Europe/Madrid, otherwise three (one replay plus up to two
independent candidates). While enabled, replay reserves one worker while active
and two while idle/night, before candidate admission. With no pending candidate,
idle replay can use four workers; active replay uses one. Candidate reservations
cannot assign replay zero. Only an explicit stop, resource hold or unavailable
volume can override replay's minimum. Such safety exceptions are recorded.
The v6 policy returns an unused candidate slot to idle replay when the remaining
candidate's memory reservation permits it. An upgrade keeps replay working while
waiting for the current candidate checkpoint and drains it only at replacement.

Separate candidate workspaces and records may run concurrently, even when they
contain module names in common. Overlapping writable paths are serialized;
the shared current alias is claimed only during publication. Durable decisions
record HIDIdleTime, local time, policy reason, requested/observed replay workers,
candidate assignments and wait reasons every fifteen seconds. This replaces
v4's candidate-first policy, which could starve replay even with idle capacity.

Persistent replay and explicitly admitted class-B work are authorized to outlive
the reporting block. launchd restarts their caffeinated supervisor after login
or reconnection to the same owned volume UUID. Each candidate build/replay/audit
is a bounded, independently checkpointed transaction; a block boundary does not
leave a built candidate without a scheduled gate. A missing/replaced volume
never creates an internal fallback. Unexplained exits latch off rather than
silently repeating compiler work. The floors retain their 11 GB stop reserves.
Chunk sources, markers and ordinary output remain hash-bound; interrupted
complete prefixes are resumable.
