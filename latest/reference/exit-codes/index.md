# Exit codes

Check the exit code and the report from the same run.

## 0 · Completed

For `trim`, check the target list and confirm that `complete` is true, `status` is `done` and `gate_tier` is `kernel`. For report, success means the candidate list was written.

## 1 · Run failure

Read the error in the terminal. If the run wrote `report.json`, look for `error`.

## 2 · Invalid invocation

Check required arguments, numeric ranges and conflicting flags. [Review command syntax.](https://obartra.github.io/proof-reducer/latest/reference/)

## Other termination

Treat any other exit, signal, missing report or malformed JSON as unknown. Never reuse an earlier success.
