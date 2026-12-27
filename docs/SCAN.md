# Source scan

`proof-reducer scan` finds code that a project's targets don't use. It reads source text only, so it needs no Lean installation and no build. It never changes the project.

```sh
proof-reducer scan ./project --target Namespace.main
proof-reducer scan ./repository --subdir lean --comparator ComparatorChallenges --json unused.json
```

The first command keeps the theorems that you name. The second keeps every theorem listed in a folder of [Comparator](https://github.com/leanprover/comparator) challenge files. `--json` writes each likely unused declaration with its module, line count and step. Step 1 is a declaration that nothing mentions. Step 2 is one that only step 1 declarations mention, and so on.

## What it does

1. Follow imports from the targets' modules. Modules outside the package count as dependencies and aren't read.
2. Find each theorem, lemma, definition and abbreviation, and count where its name appears.
3. Mark a declaration as unused when only its own body mentions it. Repeat with those bodies ignored.

Names are matched by their last component. If two declarations end in `main`, a mention of either one keeps both. Declarations with attributes always count as used, and so do instances, structures and anything else that the scan doesn't read in full.

## How close it is

**Treat the total as a minimum.** What the scan flags is usually unused, but it can miss most of the unused code. We compared it with three finished proofs:

| Project | Flagged declarations that were unused | Unused declarations that it found |
|---|---:|---:|
| [MarkoffModP](MARKOFFMODP.md), 14 targets | 96% (1,208 of 1,257) | 95% (1,208 of 1,276) |
| [openai/math](https://github.com/openai/math), four exponentials | 100% (6,558 of 6,558) | 6% (6,558 of 112,139) |
| openai/math, Schanuel | 100% (7,186 of 7,186) | 6% (7,186 of 118,071) |

For MarkoffModP, unused means removed by our published extract, which Lean checked. For openai/math at commit `0a7d702`, it means missing from the [proof exports](https://math.mit.edu/~drew/schanuel/) that Andrew Sutherland published. An export lists every declaration that the finished proof depends on. A tactic or notation can need a declaration without leaving its name there, so those unused counts are upper limits.

The scan misses so much in openai/math because it matches names by their last component. Thousands of declarations there share endings, and a mention of one keeps them all. The result is closer when most names are distinct.

## Limits

- **A low total doesn't mean that a project is lean.** See the table above.
- **It verifies nothing.** Use `proof-reducer trim` to remove code and have Lean check the result.
- Unused doesn't mean unwanted. A declaration can explain an argument, follow a paper or prove a result that you didn't list as a target.
- A macro or tactic that builds a name from parts can hide a use.
- A macro that opens a namespace can hide a target's full name. Pass the module with `--module` in that case.
