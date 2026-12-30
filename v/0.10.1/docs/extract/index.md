# Extract a proof

Choose every theorem you want to keep before you run the command. The tool also keeps what those theorems depend on.

## Which results should I keep?

List every result the project claims. Read the README and the paper, then match each claim to a declaration in the statement files. A theorem can be an important result even if no other proof uses it.

In one project, choosing only theorems named `paper_...` made 46 of 109 files look unnecessary. When we included every result listed in the project’s notes, all 109 files were needed.

Repeat `--target` for each result or pass `--target ./comparator.json` if that file lists them all. Use [a keep file](https://obartra.github.io/proof-reducer/v/0.10.1/docs/protect/) for other names that callers need.

## Run

Replace the path and names. Omit the second target for a single theorem. For a monorepo, add `--subdir lean` if the package is under `lean/`.

```sh
proof-reducer trim ./project --target Namespace.main --target Namespace.other --out ./trimmed
```

## Check the result

`kernel tier passed` means Lean rechecked the proofs and the tool confirmed the target statements match. Check the `target` list in `./trimmed.proof-reducer/report.json` for missing results. The same folder holds the project that `./trimmed` links to. Deleting it removes the project.

## Share the project

Copy the files that the link points to into a clean directory and build there. [Check a submission.](https://obartra.github.io/proof-reducer/v/0.10.1/verification/)
