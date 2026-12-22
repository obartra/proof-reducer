# Performance

Plan for the build and final checks, even when the candidate list is short.

## Measured runs

Batteries took about 28 minutes including maintenance. A warm zeta23 trim took about an hour on v0.4.1. These runs used different conditions. [Timings and methodology](https://github.com/obartra/proof-reducer/blob/e4abe8842a49a882e24815fd6b4f8afd964d5ca3/docs/PERFORMANCE.md)

## Before a large run

The zeta23 build reached 26 GiB RSS. Cache misses can trigger substantial source builds. [Set resource limits.](https://obartra.github.io/proof-reducer/v/0.5.1/docs/configuration/)

## Analysis only

For a compiled checkout, [report --fast](https://obartra.github.io/proof-reducer/v/0.5.1/reference/cli/report/#fast) skips the build and gate. Its runtime is not comparable to a verified trim.
