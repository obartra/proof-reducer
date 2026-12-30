# Exit codes

Check the exit code and the report from the same run.

## 0 · Completed

For `trim`, check the target list and confirm that `complete` is true, `status` is `done` and `gate_tier` is `kernel`. For report, success means the candidate list was written.

## 1 · Run failure

Read the error in the terminal. If the run wrote `report.json`, `error_code` and `error_hint` say what went wrong and what to try. `error_prompt` is a [prompt for a coding agent](https://obartra.github.io/proof-reducer/v/0.10.0/docs/troubleshooting/#agent).

## 2 · Invalid invocation

Check required arguments, numeric ranges and conflicting flags. [Review command syntax.](https://obartra.github.io/proof-reducer/v/0.10.0/reference/)

## Other termination

Treat any other exit, signal, missing report or malformed JSON as unknown. Never reuse an earlier success.
