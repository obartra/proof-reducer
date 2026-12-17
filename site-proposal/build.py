"""Build the local, self-contained review site with Python 3.11+."""
import argparse
import json
import hashlib
import re
import tomllib
from gzip import compress
from html import escape
from pathlib import Path
from string import Template
from html.parser import HTMLParser

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "mockup"
REV = "88d3c7a81e6b93e80cdca2033f3746f60676e6c4"
REPO = "https://github.com/obartra/proof-reducer"
SOURCE = f"{REPO}/blob/{REV}/"


snapshot = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
if snapshot["commit"] != REV:
    raise ValueError("Source manifest and evidence revision disagree")


def read(path):
    data = (ROOT / path).read_text(encoding="utf-8")
    # The two local metadata corrections intentionally postdate the cited release.
    if not path.startswith("site-proposal/") and path not in {"CITATION.cff", "CHANGELOG.md"}:
        if hashlib.sha256(data.encode()).hexdigest() != snapshot["sha256"].get(path):
            raise ValueError(f"Review changed source against {REV}: {path}")
    return data


def template(name, **fields):
    return Template(read(f"site-proposal/templates/{name}.html")).substitute(
        source=SOURCE, **fields
    )


def match(pattern, text):
    found = re.search(pattern, text, re.M)
    if not found:
        raise ValueError(f"Missing published evidence for {pattern}")
    return found[1]


def link(url, label, current=False):
    attr = ' aria-current="page"' if current else ""
    return f'<a href="{escape(url)}"{attr}>{escape(str(label))}</a>'


def cite(label, path="README.md#install-and-commands"):
    if not (ROOT / path.split("#")[0]).is_file():
        raise ValueError(path)
    return link(SOURCE + path, label)


def number(n, path="README.md#results"):
    return cite(f"{n:,}", path)


def code(command, label="Shell"):
    return f'''<div class="block"><div class="bar">{label}
<button class="copy">Copy</button></div>
<pre>{escape(command)}</pre></div>'''


def table(label, headings, rows):
    head = "".join(f'<th scope="col">{t}</th>' for t in headings)
    body = "".join('<tr><th scope="row">' + r[0] + '</th>' +
                   ''.join(f'<td>{v}</td>' for v in r[1:]) + '</tr>' for r in rows)
    return f'<table aria-label="{label}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def action(slug, label):
    return '<div class="actions">' + link(slug + ".html", label + " →") + '</div>'


def rows(markdown, header):
    lines = markdown.split(header, 1)[1].strip().splitlines()
    for line in lines[1:]:
        if not line.startswith("|"):
            break
        yield [s.strip() for s in line.strip("|").split("|")]


md = read("README.md")
version = tomllib.loads(read("pyproject.toml"))["project"]["version"]
changes = read("CHANGELOG.md")
citation = read("CITATION.cff")
if match(r"^version: (\S+)", citation) != version or snapshot["tag"] != "v" + version:
    raise ValueError("Package, public tag and citation versions must agree")
date = match(r"^date-released: (\S+)", citation)
if changes.splitlines()[2] != f"## {version} ({date})" or date != snapshot["published"]:
    raise ValueError("Check the release date in CITATION.cff and CHANGELOG.md")
release = f"docs/releases/v{version}.md"
notes = read(release)
miss = match(r"probe found (\d+) names", notes)
pin_text = match(r"^Supported compiler pins: (.*?)\. Unsupported", md)
pins = re.findall(r"4\.\d+\.\d+(?:-rc\d+)?", pin_text)
if set(pins) != set(re.findall(r'leanprover/lean4:v([^"]+)"', read("stage1/adapter.py"))):
    raise ValueError("README and compiler adapters disagree")
pin_list = ", ".join(pins[:-1]) + " and " + pins[-1]
rss = match(r"up to (\d+ GiB RSS)", md)
cap = match(r"with a (\d+ GiB RSS) hard limit", md)
hours = match(r"Defaults are (\d+ hours)", md)
python_version = match(r"Linux, (Python [\d.]+\+)", md)
commands = re.findall(r"^proof-reducer (?:trim|report) .+$", md, re.M)
trim, report, patch, batteries, internal = [" ".join(c.split()) for c in commands[:5]]
fast = next(c for c in commands if c.endswith("--fast"))
if not all(k in c for k, c in zip(["trim ./project", "report ./project", "--emit-patches",
                                    "batteries.git@", "--only internal"], commands)):
    raise ValueError("Review the examples after README changes")
checkout = match(r"^(git clone [^\n]+\ncd proof-reducer\npython3 -m pip install .)", md)
install = checkout.replace("git clone ", f"git clone --branch v{version} ")
setup = " &&\n".join(["python3 -m venv .venv", ". .venv/bin/activate",
                       *install.splitlines(), "cd .."])
accepted_by_corpus = {
    name.split(",")[0]: fraction
    for name, fraction, *_ in rows(notes, "| Corpus | Proposed declaration commands accepted | Accepted commands missing from report | Additional whole modules cut |")
}
savings = {
    name.lower(): tuple(int(value.split(" → ")[-1].replace(",", "")) for value in (closure, whole))
    for name, _, closure, _, whole, _ in rows(read("docs/releases/v0.3.1.md"),
        "| Corpus | Earlier → current commands | Closure tokens saved | Closure lines saved | Whole-package tokens saved | Whole-package lines saved |")
}
metrics = {}
for name, value, accepted, recall in rows(md, "| Current corpus | Closure tokens saved | Accepted commands | Scoped miss-protocol recall |"):
    saved, total = [int(v.replace(",", "")) for v in value.split("/")]
    count = int(accepted.split()[0].rstrip(","))
    if not 0 <= saved <= total or accepted_by_corpus[name] != f"{count}/{count}" or saved != savings[name.lower()][0]:
        raise ValueError(name)
    metrics[name] = (total, saved, count)
if set(metrics) != {"Batteries", "SardMoreira", "zeta23"}:
    raise ValueError("Review the current corpus set")
counts = table("Root-package closure tokens", ["Corpus", "Starting tokens", "Tokens saved"],
               [(name, number(n), number(s)) for name, (n, s, _) in metrics.items()])
sard_file = "docs/evidence/unattended-sard-source-scope-metrics.json"
sard = json.loads(read(sard_file))
results = read("docs/RESULTS.md")
target = match(r"R010 pins .*?targeting `([^`]+)`", results)
if sard["pin"] not in results or sard["compiler"] not in pins:
    raise ValueError("Review Sard reproduction details")
scope_rows = []
for key, title in [("whole_package", "Package"), ("closure", "Closure")]:
    data = sard["metrics"][key]
    before, after = data["baseline"], data["fast"]
    n, m = before["leanlean_tokens"], after["leanlean_tokens"]
    if before["files"] != after["files"] or n - m != savings["sardmoreira"][key == "whole_package"]:
        raise ValueError(key)
    if key == "closure" and (n, n-m) != metrics["SardMoreira"][:2]:
        raise ValueError("Closure mismatch")
    scope_rows.append([title] + [number(v, sard_file) for v in (before["files"], n, m)])
scope_table = table("SardMoreira source scopes", ["Scope", "Files", "Before", "After"], scope_rows)
pages = {}
groups = {
    "Guide": ["how", "guarantees", "verify", "limits", "comparison"],
    "Evidence": ["benchmarks", "showcase"],
    "Docs": ["docs", "commands", "configuration", "pins", "changelog"],
}
titles = dict(index="Home", how="How it works", guarantees="Guarantees", verify="Verify a result",
              benchmarks="Benchmarks", showcase="Showcase", limits="Limits", comparison="Comparison",
              docs="Quickstart", commands="Commands", configuration="Configuration",
              pins="Lean versions", changelog="Changelog")


def register(slug, body):
    desc = match(r'<p class="lead">(.+?)</p>', body)
    group = next((key for key, items in groups.items() if slug in items), None)

    def navlink(dest, label=None):
        return link(dest + ".html", label or titles[dest], dest == slug)

    primary = "".join(navlink(dest, label) for dest, label in [
        ("how", None), ("guarantees", None), ("verify", None),
        ("benchmarks", "Evidence"), ("docs", "Docs")])
    secondary = "".join(navlink(dest) for dest in groups.get(group, []))
    sections = "".join(f'<div><strong>{g}</strong>' + "".join(navlink(k) for k in keys)
                       + '</div>' for g, keys in groups.items())
    mobile_sections = sections.replace(navlink("verify"), "")
    nav = f'''<nav aria-label="Main"><div class="wide">{primary}</div>
<div class="narrow"><details><summary>Menu</summary>
<div class="menu">{mobile_sections}</div></details>{navlink("verify")}</div>
{link(REPO, "GitHub ↗")}</nav>'''
    if group:
        body = body.replace('<div class="hero">', f'<nav class="local" aria-label="{group}">{secondary}</nav>\n<div class="hero">', 1)
    footer = f'''<footer><div><strong>proof-reducer</strong>
{link(REPO + "/releases/tag/v" + version, "v" + version)}
{cite("Apache 2.0", "LICENSE")}{link("showcase.html#cite-a-result", "Cite a result")}</div>{sections}</footer>'''
    pages[slug] = template("layout", title=("proof-reducer | Lean 4 proof dependency extraction" if slug == "index" else escape(titles[slug]) + " | proof-reducer"), nav=nav,
                           description=escape(re.sub("<.*?>", "", desc)), footer=footer,
                           content=body, kind="article" if group else "home")


def article(slug, tag, heading, intro, parts):
    body = f'<div class="hero"><div class="tag">{tag}</div><h1>{heading}</h1><p class="lead">{intro}</p></div>'
    for i, (title, content) in enumerate(parts, 1):
        anchor = re.sub("[^a-z0-9]+", "-", re.sub("<[^>]+>", "", title).lower()).strip("-")
        marker = f'<span class="num">{i:02}</span>' if slug in {"how", "docs"} else ""
        body += f'''
<section id="{anchor}">{marker}
<div><h2>{title}</h2>{content}</div></section>'''
    register(slug, body)


register("index", template("index", counts=counts, install=escape(setup), trim=escape(trim),
                           report=escape(report), pins=pin_list, miss=miss, rss=rss, cap=cap,
                           python=python_version, version=version))
register("guarantees", template("guarantees"))
register("verify", template("verify"))

batteries_files = match(r"^\| R005 \| Batteries package → import closure \| ([^|]+) \|", results)
article("how", "Method", "How trim works",
        "Suppose you want to cite <code>List.headD_eq_head?</code> from Batteries. How much of the library would you need to send a reader so they could check the proof?", [
    ("The original theorem", f'''<p>The {cite("Batteries example")} gives <code>trim</code> a Git commit and the theorem’s full name. In the {cite("original run", "docs/RESULTS.md#pins-and-targets")}, the number of Batteries source files fell from {cite(batteries_files.replace(" → ", " to "), "docs/RESULTS.md")}.</p>
    <p>Before deleting anything, <code>trim</code> builds a private copy with the project’s compiler and dependencies. It records the type Lean assigns to the theorem. That’s the type the reduced project has to reproduce.</p>'''),
    ("Following imports", '''<p>Starting at the module that defines the theorem, <code>trim</code> follows each import, then the imports of those modules, and so on. The files it reaches form the <strong>import closure</strong>. In project mode it drops files outside that set.</p>
    <p>If you ask for patches, this step leaves the directory layout and Lake configuration intact.</p>'''),
    ("Deleting declarations", '''<p>Lean can generate several declarations from a single definition. Before deleting that definition, <code>trim</code> checks whether any code it plans to keep uses those names.</p>
    <p>A search for references can miss a use of notation or an open namespace. That’s one reason to rebuild. If a batch of deletions breaks the build, <code>trim</code> splits the batch to find what it needs to put back.</p>'''),
    ("Check the final project", f'''<ol class="pipeline">
    <li><b>Build</b> Did the project build with exactly the planned edits?</li>
    <li><b>Replay</b> Does Lean’s kernel accept the remaining declarations?</li>
    <li><b>Audit</b> Which axioms does the proof depend on?</li>
    <li><b>Compare</b> Does the theorem still have the same type and owning module?</li>
    <li><b>Check definitions</b> Did any data definition the proof uses change in this package?</li></ol>
    <p>If any check fails, <code>trim</code> rejects the result. In patch mode it also applies the full series to a clean checkout and checks that copy.</p>
    <p>{cite("Read the method ↗", "docs/METHOD.md")}</p>{action("guarantees", "What each check establishes")}''')
])

registry_path = "docs/evidence/results/registry.json"
registry = json.loads(read(registry_path))
assets = {r["id"]: r for r in registry["results"]}
history = []
for rid, step, files, lines, tokens, tier in rows(results, "| ID | Corpus / step | Files | Lines | Tokens | Tier |"):
    asset = assets[rid]
    history.append(f'''<details class="record"><summary>{rid} · {escape(step)}</summary>
    <p>{cite(tier.replace(";", " ·"), "docs/RESULTS.md")}</p>
    <dl>{"".join(f"<dt>{unit}</dt><dd>{cite(value, 'docs/RESULTS.md')}</dd>" for unit, value in [("Files", files), ("Lines", lines), ("Tokens", tokens)])}</dl>
    <p>{link(asset["release_url"], "Download evidence ↗")} · {cite("Source pins ↗", "docs/RESULTS.md#pins-and-targets")}</p></details>''')
charts = []
for name, (n, saved, count) in metrics.items():
    charts.append(f'''<div class="plot"><h3>{name}</h3>
    <p>{number(saved)} of {number(n)} tokens removed · {number(count, release)} source commands removed</p>
    <div class="track" aria-hidden="true"><span style="width:{100*saved/n:.4f}%"></span></div></div>''')
article("benchmarks", "Evidence", "Benchmarks",
        "If you count tokens, trim removed more code from zeta23 than from Batteries. As a fraction of the code in the import closure, it removed more from Batteries.", [
    ("Tokens removed", f'''<p>{cite("Kernel tier", "docs/releases/v0.4.0.md")} · {cite("LeanLean tokens", "docs/METHOD.md#leanlean-token-metric-and-scopes")} in root-package source. The colored part of each bar shows the fraction removed. Counts exclude external dependencies and whole modules that were dropped.</p>
    {"".join(charts)}
    <aside>A separate test on zeta23 found {cite(miss + " removable names", release + "#report-accuracy")} that the automatic run left in place.</aside>
    {action("showcase", "SardMoreira counts explained")}'''),
    ("Historical results", f'''<p>Each {cite("result ID", "docs/RESULTS.md")} identifies an earlier run. Where an ID appears twice, the rows describe different parts of the same run.</p>
    <p>{cite("R006", "docs/RESULTS.md#weak-and-failed-results")} is an upper bound. {cite("R007", "docs/RESULTS.md#weak-and-failed-results")} checked rebuilt modules, but baseline replay remained incomplete. The {cite("original archive checkpoints", "README.md#results")} were retired. Experimental folding falls outside <code>trim</code>.</p>
    {"".join(history)}'''),
    ("What’s in a download?", f'''<p>Each archive contains the run specification and sanitized records. Check its SHA-256 against the {cite("asset registry", registry_path)}. To replay the proof you’ll need to rebuild from the original inputs, where those are still available.</p>
    <p>{cite("Timing conditions and limitations ↗", "docs/PERFORMANCE.md")} · {cite("Tests for missed deletions ↗", "docs/RECALL.md")}</p>{action("verify", "Verify a result")}''')
])

scope_ref = "docs/RESULTS.md#sardmoreira-scope-reconciliation"
outside = int(match(r"Both paths remove ([0-9,]+) tokens", results).replace(",", ""))
extra = int(match(r"saving ([0-9,]+) closure tokens", results).replace(",", ""))
if outside != savings["sardmoreira"][1] - savings["sardmoreira"][0]:
    raise ValueError("Review SardMoreira counts")
example = assets["R010"]
article("showcase", "Showcase  /  Patch mode", "SardMoreira",
        "The SardMoreira patches changed files outside the theorem’s import closure. That’s why the same diff gives two different token counts.", [
    ("The target", f'''<p>This run kept the following theorem from <strong>urkud/SardMoreira</strong>. The patches left every file in place and preserved the Lake configuration.</p>
    {code(target, "Lean declaration name")}
    <p>{cite("Source " + sard["pin"][:8], "docs/RESULTS.md#pins-and-targets")} · {cite("Lean " + sard["compiler"], sard_file)}</p>'''),
    ("Why the counts differ", f'''<p>The first row counts LeanLean tokens in the whole package. The second counts only files reachable by following imports from the theorem’s module.</p>
    {scope_table}
    <p>The patches removed {number(savings["sardmoreira"][1], scope_ref)} tokens in all. Of those, {number(savings["sardmoreira"][0], scope_ref)} came from the import closure. The remaining {number(outside, scope_ref)} came from <code>ConstantRank.lean</code>, <code>MeasureNNReal.lean</code> and <code>Unused.lean</code>.</p>
    <p>The {cite("original count", sard_file)} predates the current definition checks. A {cite("later run", "docs/releases/v0.4.0.md")} applied the patches, passed the updated checks and reproduced the savings.</p>'''),
    ("The earlier R010 result", f'''<p>If you download {cite("R010", scope_ref)}, you’ll find a slightly different patch. The later run also removed a lemma in <code>ContDiff.lean</code>. That accounts for the {number(extra, scope_ref)} additional tokens in the table above.</p>
    <p>{link(example["release_url"], "Download " + example["asset"] + " ↗")}</p>
    {code("shasum -a 256 " + example["asset"])}
    <p>Compare the output with the {cite("registry digest", registry_path)}. A match confirms the archive bytes only. If the digest differs, stop.</p>
    {code(example["asset_sha256"], "Expected SHA-256")}'''),
    ("Cite a result", f'''<p>Include the tool version actually used, source revision, theorem name, compiler pin and measurement scope. For historical records, also include the result ID and link the original asset.</p>
    <p>For example, cite {cite("R010", "docs/RESULTS.md")} in the {link(REPO + "/releases/tag/" + registry["release"], registry["release"] + " evidence release")} for the historical SardMoreira patch measurement. For the table above, cite the {cite("scope file", sard_file)} and {cite("gate record", "docs/evidence/unattended-takeover-Sard-phase3-certification.json")} together.</p>
    {action("benchmarks", "All benchmarks")}''')
])

article("limits", "Scope", "Limits",
        "If a proof uses a lemma just once, <code>trim</code> still has to keep it. A different proof might avoid the dependency, but <code>trim</code> doesn’t rewrite proofs. It can also miss valid deletions.", [
    ("Protected declarations", '''<p><code>trim</code> keeps the theorems you name, the declarations in your keep file and their compiled dependencies. It also keeps unfamiliar syntax and commands it can’t trace to source. It treats instances, scoped commands and initialization conservatively.</p>
    <p>An attribute alone doesn’t always protect a definition. For example, <code>trim</code> can remove an unused definition marked <code>inline</code>. It leaves unfamiliar wrappers intact.</p>''' + action("configuration", "How to write a keep file")),
    ("Definitions in other packages", '''<p>The definition check covers data and computational helpers in your own package that the theorem depends on. If your project imports Mathlib, for example, the check relies on the pinned Mathlib revision. It doesn’t hash the bodies of Mathlib definitions. Kernel replay and the axiom audit still follow those dependencies.</p>''' + action("guarantees", "Definition and proof checks")),
    ("Compiler support", f'''<p>The supported Lean versions are {cite(pin_list)}. If the version in <code>lean-toolchain</code> differs, the run stops before copying any source.</p>''' + action("pins", "Lean versions and Comparator support")),
    ("Time, memory and storage", f'''<p>The zeta23 run used up to {cite(rss)}. The hard limit is {cite(cap, "README.md#status-and-limits")}. Cache misses can trigger large builds.</p>
    <p>The tool requires at least {cite(match(r"Production floors are ([^+]+?) plus", md), "README.md#status-and-limits")} of free space, plus room to shut down safely. Check the {cite("disk policy", "docs/METHOD.md#bounded-disk-use")} before a long run.</p>
    <aside>If time runs short, <code>trim</code> may skip a deletion to leave enough time for the final build and checks. That can leave you with an empty diff.</aside>'''),
    ("Untrusted submissions", '''<p>Lake hooks and project files can execute code. Only run <code>trim</code> on projects you trust. For an unfamiliar submission, get the statement independently and set up an isolated environment before running anything.</p>''' + action("verify", "Review a submission"))
])

comparison = "docs/COMPARISON.md"
overlap = []
for corpus, tool, _, shared, *_ in rows(read(comparison), "| Corpus | Tool | Reported constant names | Overlap with v0.1 accepted constant names | Analysis seconds | Edited output builds? |"):
    if "proof-reducer" not in tool:
        overlap.append([corpus, escape(tool.strip("`")), cite(shared, comparison)])
article("comparison", "Guide", "Comparing Lean tools",
        "A lemma that other files use can still be irrelevant to the theorem you want to publish. Which tools would flag it?", [
    ("Unused declarations", '''<p><code>#show_unused</code> inspects the current file. <code>leaner</code> can identify candidates and propose edits. <code>proof-reducer report</code> starts from the theorems you name and looks for declarations you could remove while keeping those proofs.</p>
    '''),
    ("Batteries and zeta23", f'''<p><code>trim</code> checks the final project or complete patch series. In the {cite("historical comparison", comparison)}, leaner’s deletion output failed to build on both tested inputs. The diagnostic from <code>#show_unused</code> was read-only.</p>
    <p>Of the names removed by proof-reducer {cite("v0.1", comparison)}, how many did each tool flag? The table counts constant names. One source command can define several.</p>
    {table("Historical overlap by constant name", ["Corpus", "Tool", "Overlap"], overlap)}
    <aside>Why did <code>#show_unused</code> find nothing in zeta23? The file it inspected contained wrappers. The unused declarations were in imported files.</aside>'''),
    ("Verify a submission", '''<p>Lean’s <code>leanchecker</code> replays compiled declarations. Comparator tests a solution against a trusted challenge under a configured policy. Neither step searches for source deletions.</p>''' + action("verify", "Verify a result"))
])

install_help = setup + " &&\nproof-reducer --help"
trim_build = trim + " &&\n(cd ./trimmed && lake build)"
command_help = "proof-reducer report --help &&\nproof-reducer trim --help"
keep_example = "# Replace these examples with existing names\nNamespace.publicLemma\nNamespace.publicDef"

article("docs", "Documentation", "Quickstart",
        "This example takes a theorem from a local Lean project and writes a smaller project to <code>./trimmed</code>. Your original files stay where they are.", [
    ("What you’ll need", f'''<p>Use macOS or Linux, {cite(python_version)}, Git, curl and tar with zstd support. Compare your project’s <code>lean-toolchain</code> with the {link("pins.html", "supported versions")}.</p>
    <aside>Only build a project you trust. Lake hooks can execute code on your machine. Check the {link("limits.html", "memory and disk requirements")} before starting.</aside>'''),
    ("Install in a virtual environment", f'''<p>In the parent directory of your Lean project, install {link(REPO + "/releases/tag/v" + version, "v" + version)}. Choose a directory where <code>.venv</code> and <code>proof-reducer</code> don’t already exist. If installation succeeds, continue in the same shell.</p>
    {code(install_help)}'''),
    ("See what could be removed", f'''<p>Replace <code>./project</code> with the path to the project and <code>Namespace.main</code> with the full theorem name. Choose an unused output directory.</p>
    {code(report)}
    <p>The Markdown and JSON files in <code>./review</code> tell you where each proposed deletion starts and ends, and why it looks safe. At this point only the original project has been checked.</p>'''),
    ("Build the reduced project", f'''<p>Use the same theorem name as above. The second command builds the result again, so you’ll need Lake and the matching Lean toolchain in your shell.</p>
    {code(trim_build)}
    <p>Keep <code>./trimmed.proof-reducer</code> on disk. Deleting it breaks the <code>./trimmed</code> symlink.</p>
    <p>Before publishing, copy the reduced source and project configuration into a clean directory and build it there. Share that copy with the relevant records. The state directory can contain private inputs and caches.</p>
    {action("verify", "Recheck the result")}'''),
    ("Example with Batteries", f'''<p>If you’d like to try a library example, this {cite("command from the README")} uses a specific Batteries commit. Check the source before running it.</p>
    {code(batteries.replace("/work/batteries-trimmed", "./batteries-trimmed"))}
    {action("commands", "Command reference")}''')
])

article("commands", "Documentation", "Commands",
        "Use <code>report</code> to see what might be removable. You can run <code>trim</code> directly if you already know which theorems you want to keep.", [
    ("report", f'''<p>Builds and checks a copy of the original project, then writes the proposed deletions as Markdown and JSON. It leaves your files alone.</p>{code(report)}'''),
    ("report --fast", f'''<p>Use this after you’ve built the project. It reads the compiled files as they are, skips cache downloads and runs no kernel checks. Missing targets cause an error. Stale files can give you a stale report.</p>
    {code(fast)}<p>Restrict the list to internal commands with <code>--only internal</code>.</p>{code(internal, "Shell · Internal only")}'''),
    ("trim", f'''<p>Tests deletions in batches and checks the resulting project. Give it a new output directory.</p>{code(trim)}
    <p>Use <code>--only internal</code> to keep public declarations and the module layout intact. You can’t combine it with <code>--slow</code>, which uses the older algorithm.</p>'''),
    ("trim --emit-patches", f'''<p>Start from a clean, committed Git checkout. Prepare a {link("configuration.html", "keep file")} or omit the keep option. Patch mode keeps the Lake configuration and skips module extraction. The patch directory links into the run state. Share the actual patch files and summary together.</p>
    {code(patch)}
    <aside>You can apply each patch separately to the base commit. Only the full series has passed all the checks.</aside>
    {action("showcase", "SardMoreira patches")}'''),
    ("Built-in help", f'''{code(command_help)}
    <p>{cite("Command reference ↗")} · {cite("Planner and protection rules ↗", "docs/METHOD.md")}</p>''')
])

article("configuration", "Documentation", "Configuration",
        "Pass options on the command line. If you need to preserve additional declarations, list them in a text file and give its path to <code>--keep</code>.", [
    ("Multiple theorems", f'''<p>Repeat <code>--target</code> for each theorem. If the Lean package is in a subdirectory, pass its path with <code>--subdir</code>. For a Git URL, append <code>@</code> and the commit hash in hexadecimal.</p>
    {code(trim.replace("--out", "--target Namespace.other --out"))}
    <p>Replace both example names with declarations in your project.</p>'''),
    ("The keep file", f'''<p>Write one fully qualified declaration name per line. Blank lines and comments beginning with <code>#</code> are allowed. The tool keeps each declaration and its compiled dependencies. A misspelled name stops the run.</p>
    {code(keep_example, "keep.txt")}
    {code(trim + " --keep ./keep.txt")}'''),
    ("Time, memory and disk", f'''<p>The default time budget is {cite(hours)}. By default, the tool chooses the worker count and memory budget for your machine. The hard memory limit is {cite(cap, "README.md#status-and-limits")}.</p>
    <dl><dt>--jobs</dt><dd>Limit concurrent workers.</dd>
    <dt>--memory-gib</dt><dd>Set the memory budget in GiB.</dd>
    <dt>--max-seconds</dt><dd>Bound the run time in seconds.</dd>
    <dt>--cache-dir</dt><dd>Share a stable cache directory across runs.</dd>
    <dt>--max-run-bytes</dt><dd>Cap volume free-space loss, including other writers.</dd></dl>
    <p>{cite("Storage and shutdown rules ↗", "docs/METHOD.md#bounded-disk-use")}</p>'''),
    ("Interrupted runs", f'''<p>Run the same command again with <code>--resume</code>. You’ll need both the output and its <code>.proof-reducer</code> directory. Here’s how to resume the keep-file example.</p>
    {code(trim + " --keep ./keep.txt --resume")}
    <p>If you’ve changed the source, options or saved files, the checkpoint may no longer match. Start a new run in a different output directory.</p>
    {action("limits", "Resource limits")}''')
])

gate = read("docs/GATE.md")
fixtures = re.findall(r"4\.\d+\.\d+", match(r"Public fixtures exercise full tier on (.*)", gate))
pin_rows = [[cite(pin), "Candidate" if "-rc" in pin else "Stable",
             cite("Covered", "docs/GATE.md") if pin in fixtures else "No claim"] for pin in pins]
article("pins", "Documentation", "Supported Lean versions",
        "Use the exact version listed in your project’s <code>lean-toolchain</code> file. A release candidate and the final release count as different versions.", [
    ("Finding your version", f'''<p>Run this in the root of your Lean project.</p>
    {code("cat lean-toolchain")}
    <p>For example, <code>leanprover/lean4:v{cite(pins[-2])}</code> selects the exact version after the <code>v</code>. If your version isn’t listed below, the tool stops before copying or building the project.</p>'''),
    ("Version table", f'''<p>Both commands support every version below. The last column shows where the repository includes a passing full-tier Comparator example.</p>
    {table("Supported compiler pins", ["Lean", "Channel", "Comparator test"], pin_rows)}
    <p>{cite("Compiler specifications ↗", "stage1/adapter.py")} · {cite("Gate tiers ↗", "docs/GATE.md")}</p>'''),
    ("What to include with a proof", '''<p>Include the exact compiler and dependency revisions along with the original statements. To claim full tier, include the passing Comparator result for your own challenge.</p>''' + action("verify", "Check the result"))
])

# Require a dedicated entry for each release note.
entries = dict(re.findall(r"^## (\d+\.\d+\.\d+)[^\n]*\n\n([^\n]+)", changes, re.M))
for path in (ROOT / "docs/releases").glob("v*.md"):
    if path.stem[1:] not in entries:
        raise ValueError(f"Missing changelog entry for {path.stem}")
updates = []
for ver in sorted(entries, key=lambda value: tuple(map(int, value.split("."))), reverse=True):
    note = f"docs/releases/v{ver}.md"
    first = entries[ver].removeprefix("- ").split(". ")[0].rstrip(".")
    first = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(first)).replace("; keep", ". Keep")
    if not (ROOT / note).exists():
        note = "CHANGELOG.md"
    updates.append((link(REPO + "/tree/v" + ver, "v" + ver),
                    f'<p>{first}.</p><p>{cite("Changelog ↗" if note == "CHANGELOG.md" else "Release notes ↗", note)}</p>'))
article("changelog", "Release history", "Changelog",
        "If you’re comparing <code>report --fast</code> timings, check which version you ran. Root-package analysis used to require a flag. It’s now the default.", updates)


class Audit(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.ids = set()
        self.refs = []
        self.headings = 0
        self.feed(body)
        if self.headings != 1 or "—" in body:
            raise ValueError("Check heading or punctuation")

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.headings += tag == "h1"
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError("Duplicate ID " + attrs["id"])
            self.ids.add(attrs["id"])
        for attr in ("href", "src"):
            if attr in attrs:
                self.refs.append(attrs[attr])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Check tracked output without writing")
    args = parser.parse_args()
    audits = {key + ".html": Audit(body) for key, body in pages.items()}
    if pages.keys() != titles.keys():
        raise ValueError("Navigation and pages differ")
    for name, audit in audits.items():
        for ref in audit.refs:
            if ref.startswith(SOURCE):
                file, _, section = ref[len(SOURCE):].partition("#")
                text = read(file)
                if section:
                    anchors = {re.sub("[^a-z0-9 -]", "", h.lower()).replace(" ", "-")
                               for h in re.findall("^#+ (.*)", text, re.M)}
                    if section not in anchors:
                        raise ValueError(f"{name}: missing section {ref}")
                continue
            if ref.startswith("https://"):
                continue
            path, _, fragment = ref.partition("#")
            path = path or name
            if path not in audits and not (OUT / path).is_file():
                raise ValueError(f"{name}: {ref}")
            if fragment and fragment not in audits[path].ids:
                raise ValueError(f"{name}: {ref}")
    shared = sum(len(compress(f.read_bytes())) for f in OUT.iterdir()
                 if f.suffix in {".js", ".css", ".ttf"})
    largest = shared + max(len(compress(body.encode())) for body in pages.values())
    if largest > 250 * 1024 or len(compress((OUT / "ui.js").read_bytes())) > 8192:
        raise ValueError("Page assets exceed the proposed transfer budget")
    for slug, body in pages.items():
        path = OUT / (slug + ".html")
        if args.check:
            if path.read_text(encoding="utf-8") != body:
                raise ValueError(f"Stale generated page: {slug}")
        else:
            path.write_text(body, encoding="utf-8")
    print(f"{len(pages)} pages · {len(pins)} pins · {len(history)} historical rows · v{version}")


if __name__ == "__main__":
    main()
