# Supported Lean versions

Use the exact version listed in your project’s `lean-toolchain` file. A release candidate and the final release count as different versions.

## Finding your version

Run this in the root of your Lean project.

```text
cat lean-toolchain
```

For example, `leanprover/lean4:v[4.36.0](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands)` selects the exact version after the `v`. If your version isn’t listed below, the tool stops before copying or building the project.

## Version table

`report` and `trim` support every version below. The last column identifies the versions with a passing full-tier Comparator example in this repository.

| Lean | Channel | Comparator test |
| --- | --- | --- |
| [4.33.0-rc2](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Candidate | None listed |
| [4.33.0](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Stable | None listed |
| [4.33.1](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Stable | None listed |
| [4.34.1](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Stable | [Passes](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/docs/GATE.md) |
| [4.35.0](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Stable | [Passes](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/docs/GATE.md) |
| [4.36.0](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Stable | None listed |
| [4.37.0-rc1](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/README.md#install-and-commands) | Candidate | None listed |

[Compiler specifications ↗](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/stage1/adapter.py) · [Gate tiers ↗](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/docs/GATE.md)

## What to include with a proof

Include the exact compiler and dependency revisions along with the original statements. To claim full tier, include the passing Comparator result for your own challenge.

[Check the result →](https://obartra.github.io/proof-reducer/v/0.5.1/verification/)
