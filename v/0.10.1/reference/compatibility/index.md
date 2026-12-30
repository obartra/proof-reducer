# Supported Lean versions

Use the exact version listed in your project’s `lean-toolchain` file. A release candidate and the final release count as different versions.

## Finding your version

Run this in the root of your Lean project.

```text
cat lean-toolchain
```

For example, `leanprover/lean4:v4.37.0` selects the exact version after the `v`. If your version isn’t listed below, the tool stops before copying or building the project.

## Version table

`report` and `trim` support every version below. The last column identifies the versions with a passing Comparator example in this repository.

| Lean | Channel | Stock replay | Comparator test |
| --- | --- | --- | --- |
| [4.32.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Root modules and fresh replay | None listed |
| [4.33.0-rc1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Root modules and fresh replay | None listed |
| [4.33.0-rc2](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Root modules and fresh replay | None listed |
| [4.33.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Root modules and fresh replay | None listed |
| [4.33.1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Root modules and fresh replay | None listed |
| [4.34.0-rc1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Root modules and fresh replay | None listed |
| [4.34.0-rc2](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Root modules and fresh replay | None listed |
| [4.34.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Root modules and fresh replay | None listed |
| [4.34.1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Root modules and fresh replay | [Passes](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/GATE.md) |
| [4.35.0-rc2](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.35.0-rc3](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.35.0-rc4](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.35.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Target export | [Passes](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/GATE.md) |
| [4.36.0-rc1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.36.0-rc2](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.36.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Target export | None listed |
| [4.37.0-rc1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.37.0-rc2](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Candidate | Target export | None listed |
| [4.37.0](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Target export | None listed |
| [4.37.1](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/README.md#install) | Stable | Target export | None listed |

Root modules and fresh replay.  Lean checks declarations in the selected project modules. A separate `leanchecker --fresh` run then rechecks each target module and everything it imports, including Lean’s core library.

Target export.  Lean checks the exported target declarations and the dependencies included in that export. Other declarations in those modules may be absent.

On versions that use target exports, [run a separate fresh replay](https://obartra.github.io/proof-reducer/v/0.10.1/verification/) of each target module to check its full import closure.

[Compiler specifications ↗](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/stage1/adapter.py) · [Verification policy ↗](https://github.com/obartra/proof-reducer/blob/fd97e177a3facb39e4ac25b51b335f04a1d444e4/docs/GATE.md)

## What to include with a proof

Include the exact compiler and dependency revisions along with the original statements. If you ran Comparator independently, include its result and the trusted statement you used.

[Check the result →](https://obartra.github.io/proof-reducer/v/0.10.1/verification/)
