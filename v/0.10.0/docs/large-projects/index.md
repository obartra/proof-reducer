# Split a large project

Some proofs need a lot of memory only because they import files they barely use. `split` cuts those imports before the first build.

## See the savings

```sh
proof-reducer split ./project --module Foo.Main
```

The command reads source text, so it takes seconds and builds nothing. `--module` is the module that holds the theorem you want.

## Apply the patch

```sh
proof-reducer split ./project --module Foo.Main --patch ./split.patch
```

Then run these from the root of the Git repository. If the Lake project is in a subdirectory, run `lake build` there.

```sh
git apply ./split.patch
lake build Foo.Main
```

## Check the result

Lean checks the proof when you build it. Compare the theorem’s statement and axioms with the original. Then use [trim](https://obartra.github.io/proof-reducer/v/0.10.0/reference/cli/trim/) to remove the unused code that remains.

## What it changes

Connector files hold only theorems that link other results. Importing one brings in whatever any of its theorems needs. The command moves the theorems that your module uses into a new file with only the imports they need. The original file imports the new one, so other modules keep every theorem.

## Examples

Both examples are from [openai/math](https://github.com/openai/math/tree/25d68c071b4859f800ddbe07a3d51f37830104d2).

| Theorem | Before | After |
| --- | --- | --- |
| Four exponentials | 4,808 | 690 |
| Schanuel | 5,985 | 1,886 |

The smaller four exponentials version built in 23 minutes on a 2-core machine with 8 GB of memory. The largest process used 2.9 GiB. [Details](https://github.com/obartra/proof-reducer/blob/main/docs/SPLIT.md)

## Limits

Most projects have no files of this kind, and for those the command changes nothing. In openai/math it cut more than 20% of the files for 5 of 226 larger proofs. It reports names that it couldn’t find, and you may need to add an import by hand. One large file that your proof uses will stay.
