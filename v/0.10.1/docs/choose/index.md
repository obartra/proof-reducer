# Choose a tool

Both lean-strip and `trim` read Comparator files. Choose based on where you want the changes and how you want to check them.

## Which one to use

| If | Use |
| --- | --- |
| You want to edit in place with a backup and use Comparator | [lean-strip](https://github.com/eth-sri/lean-strip). It’s been tested on far more projects. |
| You want a separate project | [proof-reducer trim](https://obartra.github.io/proof-reducer/v/0.10.1/docs/extract/). Give theorem names or a Comparator file. |
| Your project is too large to build | [proof-reducer split](https://obartra.github.io/proof-reducer/v/0.10.1/docs/large-projects/). The other tools have to build it first. |
| You maintain the project and want patches to review | [proof-reducer trim --emit-patches](https://obartra.github.io/proof-reducer/v/0.10.1/docs/patches/) |
| You want to choose which other names stay | [proof-reducer trim --keep](https://obartra.github.io/proof-reducer/v/0.10.1/docs/protect/) |
| You want a quick look at one file | `#show_unused`, which comes with Mathlib |
| You need one of OpenAI’s results | First see if [OpenAIproofs](https://github.com/b-mehta/OpenAIproofs) has it. It holds smaller versions of the Riemann hypothesis, Schanuel, Beal, Fermat’s Last Theorem, abc and Vojta. |

## lean-strip

This is the closest tool to `trim`. It removes what a project’s main theorems don’t need, then has [Comparator](https://github.com/leanprover/comparator) check the result. Its authors ran it on [739 published results](https://github.com/eth-sri/lean-strip/blob/main/RESULTS.md). Comparator accepted 735, and the other 4 had nothing to remove. Overall it removed 36% of the code.

It reads the theorems from a Comparator configuration and edits the project in place, with a backup. `trim` accepts `--target ./comparator.json` or repeated theorem names. It writes a separate copy or patches. Reading the file doesn’t run Comparator. [How the options compare](https://obartra.github.io/proof-reducer/v/0.10.1/docs/from-lean-strip/).

We ran both once on eight published projects, on the same Mac. `trim` passed on all eight. lean-strip 1.1.8 passed on seven, and doesn’t support Lean 4.37.1 yet. On those seven, each removed about 15% of the code. `trim` took 1 h 40 min in total and lean-strip 1 h 24 min. `trim` also has Lean check the original’s own proofs again, unless you use `--quick`.

## Tools for unused code in general

[#show_unused](https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/ShowUnused.html) lists what the current file doesn’t use. [leaner](https://github.com/gmntl/leaner) looks through a whole project and can delete what it finds.
