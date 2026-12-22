# Exit codes

Interpret the process result together with the requested command and its receipt.

## 0 · Completed

For trim, check the target list, status, completion and gate tier in the fresh receipt. For report, success means the candidate list was written.

## 1 · Run failure

Handled build, resource and validation failures print details on stderr. If the pipeline initialized, inspect the stopped receipt.

## 2 · Invalid invocation

Check required arguments, numeric ranges and conflicting flags. [Review command syntax.](https://obartra.github.io/proof-reducer/v/0.5.1/reference/)

## Other termination

Treat any other exit, signal, missing receipt or malformed JSON as unknown. Never reuse an earlier success.
