# Nonvanishing task 48 termination investigation

Task 48 ended at 2026-12-02T13:25:27.123634+01:00; its child recorded SIGTERM.
The resource wrapper had no stop_reason: last free≈49 GB, owned RSS≈9.4 GiB,
elapsed≈81min against a5h cap. The wrapper itself died without terminalizing
its status; the child subsequently published its last verified18-record fallback.

**Sender cannot be reliably identified from the available evidence.** The
receipts establish a SIGTERM termination, not who sent it. No available evidence
establishes a specific person, agent, or system daemon as sender. This is a
limitation, not a positive attribution to Pueue.

Checked read-only:

- Pueue task 48 state/timestamps, task logs and daemon stdout/stderr. Logs have
  zero bytes and contain no sender record. Pueued PID2196 has remained alive
  since Nov30; no queue-daemon restart accompanies this event.
- Pueue4.0.5 implementation: [finish.rs lines86–96](https://github.com/Nukesor/pueue/blob/v4.0.5/pueue/src/daemon/process_handler/finish.rs#L86)
  maps every signal termination (`exit_code=None`) to `TaskResult::Killed`.
  This status alone does not mean a `pueue kill` request was received.
- Unified macOS logs13:24–13:26:30 CET: no matching Pueue, launchd restart,
  Python/resource-kill or Task 48 event. The only exact SIGTERM text is an
  unrelated XProtect service installing its own handler; not evidence of sending.
- Tool calls in all recently active local tool sessions12:15–12:30 UTC: no
  signal/kill invocation against this job. Nearby calls are unrelated edits,
  with no sending action found. No claim that these jobs caused the signal.
- Local session log database12:24–12:27 UTC: no actual signal/kill/termination log match.
  Shell history in the nearby interval: no signal/Pueue stop command.
- launchd's goal-sync job started nearby. Its timeout implementation sends
  SIGKILL only to its own child created with `start_new_session=True`; neither
  signal nor target group matches this event. Do not change that job.

Raw investigation files are preserved under `${HOME}/stage1-runs/sweep-1202`:
`signal-tool-calls.json`, `system-signal.log`, `system-signal-exact.log`,
`session-signal-log-matches.json`, `shell-signal-history.json`, `pueue-source/`.
These are diagnostic snapshots, not proof evidence. No other job or daemon was
stopped/restarted. The old probe remains stopped. PR B's expressly requested
full sweep is a separate new run with its own source hashes, guard, checkpoint,
and received-signal receipts; it does not automatically restart after a signal.

Additional read-only checks: macOS diagnostic reports contain no Python crash
at 13:25. A later Python disk-write diagnostic at 13:51 explicitly says action
`none`; the14:30 Jetsam report is not contemporaneous. These do not establish
a sender for the earlier SIGTERM. An extended nearby tool-call search for
quit/close/stop/reset also found only unrelated code/document edits, not a
sending action. Raw matching excerpts stay outside Git in the control directory.
The old wrapper's actual argv confirms 18,000 s; its last 4,861.75 s snapshot has no
stop_reason. The old block deadline 19:41 CET also excludes a wall-clock expiry.

## Separate, known signal during PR B

At18:51 CET the PR B controller deliberately sent SIGTERM to its owned driver 64775 after free space dropped 25.9→19.1 GB in about one minute. Sender and intent are preserved in `rapid-free-space-stop.json`. Driver exit 2, final fallback and process-group cleanup are recorded; no unknown sender is implied for this event. Candidate cleanup preserved 3,354 protected paths, including 2,962 setup files and measured an immediate host-free increase of 153,378,816 bytes.

After all owned compiler jobs stopped, macOS swap continued growing to 19 GB and host free was observed at 9.255 GB, below the required 15 GB floor. Swap files have creation/write timestamps matching the burst. No other job or system swap file was stopped/erased. The user subsequently reported reclaimed space; free recovered above 42 GB. Recovery is a new explicit checkpoint finalization with a fresh full gate; it does not restart old task 48 or reuse a build-only checkpoint as proof. Raw disk-pressure receipts remain in the control directory.

## Separate post-exit cleanup correction

The optional PR B instance pass ended normally after nine rebuilds with no new cut. A known phase-budget SIGTERM exposed PermissionError in the subsequent group cleanup. All owned Lean/Lake/Stage1 processes had exited when audited. A simple child/grandchild reproducer stopped cleanly; the exact kernel group state at the original error is not recoverable. The final code tolerates permission denial only if the process table confirms no living group member, and retains failure for live/unknown groups. 37 mechanics tests and both pinned kernel fixtures pass after this fix. This gives no attribution for old task 48 and restarted no service or old probe.
