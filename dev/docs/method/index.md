# How trim works

The first build shows what your theorems use. Later builds test which changes Lean will accept.

## What happens during a run

`trim` works on its own copy. It builds that copy and records the exact statement of each theorem before it removes anything. Downloading the compiler and building dependencies can take much of the first run.

Look over a project before you run this on it. Building a Lean project can run its code.

```sh
proof-reducer trim https://github.com/leanprover-community/batteries.git@66e469188fe07963e5cf666c7d4433f45b8131c5 \
  --target Nat.bisect_true --out ./batteries-trimmed
```

## Follow imports from your theorems

Starting from the file that holds the theorem, `trim` follows every import. Files that it never reaches are left out. Patches keep the original files in place.

## Try removing unused code

Inside the remaining files, it tries removing the definitions and lemmas that neither the theorems nor the remaining code use. One Lean definition can create several hidden helpers, so `trim` looks for uses of those too.

Some uses are hard to see, such as notation. If a group of removals breaks the build, `trim` splits the group and tries smaller ones. These repeated builds can take time even when few lines change.

## Check the finished project

The result has to build with exactly the planned removals. Lean’s kernel then [checks the proofs again](https://obartra.github.io/proof-reducer/dev/reference/compatibility/). The tool also confirms that each target has the same compiled statement and uses only allowed axioms.

For patches, it applies the whole set to a clean copy of your project and checks that.

[Technical details ↗](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/METHOD.md)

[Checks and exceptions →](https://obartra.github.io/proof-reducer/dev/verification/checks/)

With `--quick`, Lean builds the result, and nanoda, an independent checker that ships with Lean, checks its proofs again. The original’s proofs aren’t checked. Use the default run if you need both checked.

To have Lean’s own kernel check a quick result, run `lake comparator --config comparator.json` in it. This needs Lean 4.35 or later and a Comparator file. On macOS it has no sandbox, so add `--inadvisably-no-sandbox` only for a project that you trust. Without a Comparator file, run `trim` again without `--quick`.

Removing code can also remove a hidden helper that Lean made for something else. Then `trim` puts that code back and builds again. Files with nothing left in them go too.
