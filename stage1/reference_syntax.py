"""Parse referenced source commands using retained syntax extensions, without elaboration."""

import json
import re
from pathlib import Path

from .core import original_offsets
from .runtime import atomic, sha

HELPER = Path(__file__).with_name("ReferenceSyntax.lean")


def parser_scopes(source, start):
    """Imported parser scopes named before a command; no source execution.

    This restores notation for parsing, not name resolution or elaboration.
    Ignore comments, strings and inline `open ... in` wrappers. Extra scopes
    from an earlier closed section cannot authorize an edit: all dependency
    analysis, exact inventory, source build and kernel gates still apply.
    """
    from .leanlean_tokens import remove_lean_comments
    prefix=remove_lean_comments(source[:start].decode(),mask_strings=True)
    scopes=set()
    for line in prefix.splitlines():
        match=re.fullmatch(r'[ \t]*(?:open(?:[ \t]+scoped)?|namespace)[ \t]+([\w.\' \t]+)',line)
        if match:
            names=match[1].split()
            if not any(n in {'in','hiding','renaming'} for n in names):scopes.update(names)
    return sorted(scopes)


def parser_modules(ctx):
    """One proof-side import environment for parser execution and receipt replay."""
    return sorted({r["module"] for r in ctx["index"]} -
                  {(ctx.get("config") or {}).get("challenge_module")})


def consumer_commands(ctx, mapping, tentative):
    relevant = {
        tentative["references"][i]["consumer"]
        for row in tentative["commands"]
        for i in row["surviving_references"]
    }
    actual = {
        e["consumer"]
        for e in tentative["references"]
        if e.get("evidence") == "ilean" and e["consumer"] is not None
    }
    relevant.update(actual)
    commands = []
    for c in mapping["commands"]:
        if c["id"] not in relevant:
            continue
        raw = ctx["sources"][c["module"]][c["start"] : c["end"]]
        if c["id"] not in actual and b"[" not in raw and b"add" not in raw:
            continue
        commands.append(dict(id=c["id"], text=raw.decode()))
    return commands


def parse_consumers(ctx, mapping, tentative, runner, out):
    commands = consumer_commands(ctx, mapping, tentative)
    request = out / "syntax-request.json"
    output = out / "syntax-output.json"
    runner.admit(
        "export-parser-request",
        out,
        512 * 1024 * 1024,
        basis="parser request and syntax-node output budget",
    )
    atomic(
        request,
        # Parse using the solution's syntax environment. A separate challenge
        # stub may repeat its names; it is metadata, never a solution import.
        dict(modules=parser_modules(ctx), commands=commands),
    )
    receipt = runner.run(
        "parse-reference-syntax",
        ["lake", "env", "lean", "--run", str(HELPER), str(request), str(output)],
        ctx["baseline"],
    )
    rows = json.loads(output.read_text())
    if {r["id"] for r in rows} != {r["id"] for r in commands} or len(rows) != len(
        commands
    ):
        raise ValueError("parser omitted or duplicated a command")
    texts = {c["id"]: c["text"].encode() for c in commands}
    result = {r["id"]: original_offsets(r, texts[r["id"]]) for r in rows}
    evidence = dict(
        helper_sha256=sha(HELPER),
        request=str(request),
        request_sha256=sha(request),
        output=str(output),
        output_sha256=sha(output),
        receipt=receipt,
        commands=len(commands),
        parsed=sum(r["parsed"] for r in rows),
        no_source_elaboration=True,
    )
    atomic(out / "syntax-evidence.json", evidence)
    return result, evidence


def load_syntax(evidence, ctx=None, mapping=None):
    if sha(HELPER) != evidence["helper_sha256"]:
        raise ValueError("syntax helper changed")
    for key in ("request", "output"):
        if sha(Path(evidence[key])) != evidence[key + "_sha256"]:
            raise ValueError("syntax artifact changed")
    rows = json.loads(Path(evidence["output"]).read_text())
    request = json.loads(Path(evidence["request"]).read_text())
    if ctx is not None:
        if request["modules"] != parser_modules(ctx):
            raise ValueError("parser import environment differs")
        commands = {c["id"]: c for c in mapping["commands"]}
        for item in request["commands"]:
            c = commands[item["id"]]
            if (
                item["text"].encode()
                != ctx["sources"][c["module"]][c["start"] : c["end"]]
            ):
                raise ValueError("parser source differs from immutable baseline")
    texts = {c["id"]: c["text"].encode() for c in request["commands"]}
    lengths = {i: len(text) for i, text in texts.items()}
    if set(lengths) != {r["id"] for r in rows} or len(rows) != len(lengths):
        raise ValueError("parser command coverage changed")
    rows = [original_offsets(r, texts[r["id"]]) for r in rows]
    for row in rows:
        for node in row.get("nodes", []):
            if not 0 <= node["start"] <= node["end"] <= lengths[row["id"]]:
                raise ValueError("parser node exceeds immutable command")
    return {r["id"]: r for r in rows}
