# Choose a tool

Several tools remove unused Lean code. Pick the one that fits your project.

## Which one to use

| If | Use |
| --- | --- |
| Your project has a Comparator configuration | [lean-strip](https://github.com/eth-sri/lean-strip). It’s been tested on far more projects and works with more Lean versions. |
| Your project doesn’t have one | [proof-reducer trim](https://obartra.github.io/proof-reducer/v/0.9.0/docs/extract/). You only need the theorem’s name. |
| Your project is too large to build | [proof-reducer split](https://obartra.github.io/proof-reducer/v/0.9.0/docs/large-projects/). The other tools have to build it first. |
| You maintain the project and want patches to review | [proof-reducer trim --emit-patches](https://obartra.github.io/proof-reducer/v/0.9.0/docs/patches/) |
| You want to choose which other names stay | [proof-reducer trim --keep](https://obartra.github.io/proof-reducer/v/0.9.0/docs/protect/) |
| You want a quick look at one file | `#show_unused`, which comes with Mathlib |
| You need one of OpenAI’s results | First see if [OpenAIproofs](https://github.com/b-mehta/OpenAIproofs) has it. It holds smaller versions of the Riemann hypothesis, Schanuel, Beal, Fermat’s Last Theorem, abc and Vojta. |

## lean-strip

This is the closest tool to `trim`. It removes what a project’s main theorems don’t need, then has [Comparator](https://github.com/leanprover/comparator) check the result. Its authors ran it on [739 published results](https://github.com/eth-sri/lean-strip/blob/main/RESULTS.md). Comparator accepted 735, and the other 4 had nothing to remove. Overall it removed 36% of the code.

It reads the theorems from a Comparator configuration and edits the project in place, with a backup. `trim` takes theorem names on the command line and writes a separate copy or patches.

## Tools for unused code in general

[#show_unused](https://leanprover-community.github.io/mathlib4_docs/Batteries/Tactic/ShowUnused.html) lists what the current file doesn’t use. [leaner](https://github.com/gmntl/leaner) looks through a whole project and can delete what it finds.
