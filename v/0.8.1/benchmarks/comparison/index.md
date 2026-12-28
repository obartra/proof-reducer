# Comparing Lean tools

A lemma can be useful elsewhere in a library and still be unnecessary for a particular theorem. The tools below differ in which uses they count.

## Similar projects

[lean-strip](https://github.com/eth-sri/lean-strip) is the closest tool. It removes what a project’s main theorems don’t need, then rebuilds and checks the result with Comparator. It has been tested on far more projects than `proof-reducer`. Try it first if your project already has a Comparator configuration.

[OpenAIproofs](https://github.com/b-mehta/OpenAIproofs) has smaller versions of several openai/math results, including Schanuel, Beal and the Riemann hypothesis. Start there if you need one of those.

We haven’t run these two. Our descriptions come from their documentation.

## Unused declarations

`#show_unused` inspects the current file. `leaner` can identify candidates and propose edits. `proof-reducer report` starts from the theorems you name and looks for declarations you could remove while keeping those proofs.

## Batteries and zeta23

`trim` checks the final project or complete patch series. In the [historical comparison](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md), leaner’s deletion output failed to build on both tested inputs. The diagnostic from `#show_unused` was read-only.

For `extract`, the fractions show how many of the constant names removed by proof-reducer [v0.1](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md) each tool also flagged. One source command can define several constants.

| Corpus | Tool | Overlap |
| --- | --- | --- |
| Batteries | leaner | [5 / 13](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md) |
| Batteries | #show_unused | [13 / 13](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md) |
| zeta23 | leaner | [459 / 495](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md) |
| zeta23 | #show_unused | [0 / 495](https://github.com/obartra/proof-reducer/blob/b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671/docs/COMPARISON.md) |

In zeta23, `#show_unused` examined only `Solution`, which contained the wrappers. The unused declarations were in imported modules.

## Verify a submission

Lean’s `leanchecker` replays compiled declarations. Comparator tests a solution against a trusted challenge under a configured policy. Neither step searches for source deletions.

[Verify a result →](https://obartra.github.io/proof-reducer/v/0.8.1/verification/)
