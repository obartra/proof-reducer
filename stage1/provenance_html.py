"""Render a Stage 1 provenance receipt as a standalone HTML report."""

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path

from .runtime import disk


def render(provenance, output):
    modules = sorted(provenance["modules"], key=lambda row: row["module"])
    module_counts = Counter(row["status"] for row in modules)
    declaration_counts = Counter(decl["status"] for row in modules for decl in row["declarations"])
    restorations = provenance["restored_commands"]
    disk(output.parent, 1_000_000)

    def counts(values):
        return ", ".join(f"{count:,} {escape(status)}" for status, count in sorted(values.items()))

    with output.open("x", encoding="utf-8") as page:
        page.write("""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Stage 1 provenance</title>
<style>
body { font: 1rem/1.5 system-ui, sans-serif; max-width: 76rem; margin: 2rem auto; padding: 0 1rem; }
table { border-collapse: collapse; width: 100%; text-align: left; }
th, td { padding: .35rem .7rem; border-bottom: 1px solid #bbb; vertical-align: top; }
summary { cursor: pointer; margin-top: .5rem; } code { overflow-wrap: anywhere; }
</style>
<h1>Stage 1 provenance</h1>
""")
        page.write(f"<p>Modules: {counts(module_counts) or 'none'}.</p>\n")
        page.write(f"<p>Compiled declarations: {counts(declaration_counts) or 'none'}.</p>\n")
        page.write(f"<h2>Restorations ({len(restorations):,})</h2>\n")
        if restorations:
            page.write("<ul>\n")
            for row in restorations:
                loc = "whole module" if row["whole"] else f"bytes {row['start']:,}–{row['end']:,}"
                page.write(f"<li><code>{escape(row['module'])}</code> ({loc}) "
                           f"{escape(row['reason'])}</li>\n")
            page.write("</ul>\n")
        page.write("<h2>Modules and declarations</h2>\n")
        for row in modules:
            disk(output.parent, 1_000_000)
            declarations = row["declarations"]
            totals = counts(Counter(decl["status"] for decl in declarations))
            page.write(f"<details><summary><code>{escape(row['module'])}</code> — "
                       f"{escape(row['status'])}</summary><p>{escape(row['reason'])}. "
                       f"{totals or 'No compiled declarations'}.</p>\n")
            if declarations:
                page.write("<table><thead><tr><th>Declaration</th><th>Status</th>"
                           "<th>Reason</th></tr></thead><tbody>\n")
                for decl in sorted(declarations, key=lambda item: item["name"]):
                    page.write(f"<tr><td><code>{escape(decl['name'])}</code></td>"
                               f"<td>{escape(decl['status'])}</td><td>{escape(decl['reason'])}</td></tr>\n")
                page.write("</tbody></table>\n")
            page.write("</details>\n")
        page.write("</html>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provenance", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(json.loads(args.provenance.read_text()), args.output)


if __name__ == "__main__":
    main()
