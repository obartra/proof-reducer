# Performance

Plan for the build and final checks, even when the candidate list is short.

## Measured runs

Batteries took about 28 minutes including maintenance. A warm zeta23 trim took about an hour on v0.4.1. These runs used different conditions. [Timings and methodology](https://github.com/obartra/proof-reducer/blob/958c97416d117c7e5b22e4f38822a9e3a4576daf/docs/PERFORMANCE.md)

## Before a large run

One 50-target zeta23 `extract` run with compiled inputs peaked at 26.88 GiB RSS and 30.93 GiB memory footprint. [See target scope and checks.](https://obartra.github.io/proof-reducer/v/0.8.0/benchmarks/) Cache misses can trigger substantial source builds. [Set resource limits.](https://obartra.github.io/proof-reducer/v/0.8.0/docs/configuration/)

## Analysis only

For a compiled checkout, [report --fast](https://obartra.github.io/proof-reducer/v/0.8.0/reference/cli/report/#fast) skips the build and gate. Its runtime is not comparable to a verified trim.
