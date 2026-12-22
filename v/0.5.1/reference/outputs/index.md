# Files and directories

Choose a new output path. Preserve its sibling state directory when moving or resuming a run.

## trim --out ./trimmed

`./trimmed` points into `./trimmed.proof-reducer/`. The sibling directory holds checkpoint.json, report.md, report.json and provenance-map.json. It can contain private inputs, caches and absolute paths.

## report --out ./review

Read `./review/report.json` for candidate details or `./review/report.md` for the human-readable list. The internal state receipt may lack these review fields.

## --emit-patches ./patches

The patch path links into run state. Distribute the patch files and summary together. Check the complete series against the original commit.

## Publishing

Copy the reduced project behind its link and rebuild it in isolation. Inspect records before sharing. [Report field reference](https://obartra.github.io/proof-reducer/v/0.5.1/reference/outputs/report-json/) · [Resume a run](https://obartra.github.io/proof-reducer/v/0.5.1/docs/troubleshooting/#resume)
