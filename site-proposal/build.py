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
        body += f'''
<section id="{anchor}"><span class="num">{i:02}</span>
<div><h2>{title}</h2>{content}</div></section>'''
    register(slug, body)


register("index", template("index", counts=counts, install=escape(setup), trim=escape(trim),
                           report=escape(report), pins=pin_list, miss=miss, rss=rss, cap=cap,
                           python=python_version, version=version))
register("guarantees", template("guarantees"))
register("verify", template("verify"))

article("how", "Method", "From target to project",
        "Follow a theorem through the original project, the proposed deletions and the checks that decide which edits survive.", [
    ("Freeze the input", f'''<p>Start with a source commit, its compiler and dependency pins, and the full name of each theorem. For example, this {cite("Batteries run")} targets <code>List.headD_eq_head?</code>. The question is which parts of the root package can disappear while that theorem still checks.</p>
    <p>Trim works on a private copy. It builds a baseline and records the elaborated target types before it tests edits.</p>'''),
    ("Follow imports", '''<p>A module can import a whole library to use a single declaration. Project mode first keeps the modules reachable through imports from the targets. This set is the <strong>module closure</strong>.</p>
    <p>Patch mode preserves the package layout. A reviewer can apply the proposed changes without replacing the original Lake configuration.</p>'''),
    ("Test source deletions", '''<p>A single definition can generate several compiler declarations. The planner maps those names back to the source command that produced them and protects references from surviving code.</p>
    <p>Notation and namespace changes can affect elaboration even when a compiled reference is absent. If a batch fails to build, trim splits it and restores failing edits.</p>'''),
    ("Check the final project", f'''<ol class="pipeline">
    <li><b>Build</b> Match the planned source inventory.</li>
    <li><b>Replay</b> Check declarations with Lean’s stock kernel.</li>
    <li><b>Audit</b> Follow target dependencies to their axioms.</li>
    <li><b>Compare</b> Require the same elaborated target types.</li>
    <li><b>Check definitions</b> Compare root data dependencies and helpers.</li></ol>
    <p>A failed final check blocks acceptance. For patches, the complete series must also reproduce the checked project.</p>
    <p>{cite("Read the method ↗", "docs/METHOD.md")}</p>{action("guarantees", "Inspect the gate")}''')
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
    <p>{number(saved)} of {number(n)} tokens removed · {number(count, release)} commands accepted</p>
    <div class="track" aria-hidden="true"><span style="width:{100*saved/n:.4f}%"></span></div></div>''')
article("benchmarks", "Evidence", "Benchmarks",
        "How much source did declaration pruning remove? Compare declarations inside each target’s import closure, then inspect the underlying runs.", [
    ("Tokens removed", f'''<p>{cite("Kernel tier", "docs/releases/v0.4.0.md")} · {cite("LeanLean tokens", "docs/METHOD.md#leanlean-token-metric-and-scopes")} in root-package source. Each bar spans the original closure. The colored portion shows the fraction removed. External dependencies and whole-module cuts are excluded.</p>
    {"".join(charts)}
    <aside><strong>Coverage</strong> · On zeta23 a separate probe found {cite(miss + " removable names", release + "#report-accuracy")} missed by the planner. A successful run does not establish minimality.</aside>
    {action("showcase", "Follow the SardMoreira run")}'''),
    ("Historical results", f'''<p>These {cite("result IDs", "docs/RESULTS.md")} refer to earlier measurements. Expand a row for counts and evidence. The same ID can cover multiple stages. Do not add overlapping scopes.</p>
    <p>{cite("R006", "docs/RESULTS.md#weak-and-failed-results")} is an upper bound. {cite("R007", "docs/RESULTS.md#weak-and-failed-results")} checked rebuilt modules, but baseline replay remained incomplete. The {cite("original archive checkpoints", "README.md#results")} were retired. Experimental folding falls outside <code>trim</code>.</p>
    {"".join(history)}'''),
    ("Check the evidence", f'''<p>The {cite("asset registry", registry_path)} records archive digests. A historical bundle contains sanitized records. Replay requires access to the pinned inputs and a fresh build. Some historical inputs may no longer be available.</p>
    <p>{cite("Timing conditions and limitations ↗", "docs/PERFORMANCE.md")} · {cite("Miss protocols ↗", "docs/RECALL.md")}</p>{action("verify", "Verify a result")}''')
])

example = assets["R010"]
article("showcase", "Showcase  /  Patch mode", "SardMoreira",
        "What changes when a maintainer wants deletion patches and the original directory layout? Follow one theorem through two ways of counting the same edits.", [
    ("The target", f'''<p>In <strong>urkud/SardMoreira</strong>, the target is the theorem below. Patch mode keeps the Lake configuration and every source file.</p>
    {code(target, "Lean declaration name")}
    <p>{cite("Source " + sard["pin"][:8], "docs/RESULTS.md#pins-and-targets")} · {cite("Lean " + sard["compiler"], sard_file)}</p>'''),
    ("One edit set, two scopes", f'''<p>The package includes files the theorem never imports. The closure counts only the modules it reaches. The table shows LeanLean tokens before and after the same patch series.</p>
    {scope_table}
    <p>Whole-package savings already include the closure savings. Adding the rows would count some deletions twice.</p>
    <p>The {cite("scope measurement", sard_file)} records an earlier policy. A {cite("separate kernel run", "docs/releases/v0.4.0.md")} confirmed the savings and the applied patches under the updated checks.</p>'''),
    ("Check a historical archive", f'''<p>The earlier {cite("R010 result", "docs/RESULTS.md#sardmoreira-scope-reconciliation")} has different counts. Use it to inspect the historical record separately from the table above.</p>
    <p>{link(example["release_url"], "Download " + example["asset"] + " ↗")}</p>
    {code("shasum -a 256 " + example["asset"])}
    <p>Compare the output with the {cite("registry digest", registry_path)}. A match confirms the archive bytes only. If the digest differs, stop.</p>
    {code(example["asset_sha256"], "Expected SHA-256")}'''),
    ("Cite a result", f'''<p>Include the tool version actually used, source revision, theorem name, compiler pin and measurement scope. For historical records, also include the result ID and link the original asset.</p>
    <p>For example, cite {cite("R010", "docs/RESULTS.md")} in the {link(REPO + "/releases/tag/" + registry["release"], registry["release"] + " evidence release")} for the historical SardMoreira patch measurement. For the table above, cite the {cite("scope file", sard_file)} and {cite("gate record", "docs/evidence/unattended-takeover-Sard-phase3-certification.json")} together.</p>
    {action("benchmarks", "Browse measured runs")}''')
])

article("limits", "Scope", "What stays in the project?",
        "Trim deletes source. It cannot rewrite a proof to use a different argument, guarantee the smallest project or preserve every downstream use.", [
    ("Protected declarations", '''<p>Targets, explicit keep names and their compiled dependencies stay protected. The planner conservatively retains instances, syntax, initialization, scoped commands and commands it cannot map to source.</p>
    <p>Attributes can affect elaboration. Recognized compiler attributes on ordinary definitions can still allow removal. Unknown wrappers stay in place.</p>''' + action("configuration", "Keep additional names")),
    ("Where identity stops", '''<p>Root-package data dependencies and their computational helpers must match exactly. Pinned dependency bodies are outside the hash comparison. Proof declarations can differ under the gate’s proposition checks. Each target still needs the original elaborated type.</p>''' + action("guarantees", "Read the exact policy")),
    ("Compiler support", f'''<p>Supported Lean pins are {cite(pin_list)}. Unsupported pins fail before copying or building. Individual Comparator fixtures have a narrower scope.</p>''' + action("pins", "Check a pin")),
    ("Time, memory and storage", f'''<p>The documented zeta23 run reached {cite(rss)}. Your project may use more or less memory. The process limit is {cite(cap, "README.md#status-and-limits")}. Cache misses can trigger large builds.</p>
    <p>Production free-space floors are {cite(match(r"Production floors are ([^+]+?) plus", md), "README.md#status-and-limits")} plus shutdown reserves. Check the {cite("disk policy", "docs/METHOD.md#bounded-disk-use")} before a long run.</p>
    <aside><strong>Short budgets</strong> · The tool reserves time for rebuilding and final checks. A run can withdraw a proposed deletion without testing it.</aside>'''),
    ("Trust boundary", '''<p>Lake hooks and project files can execute code. Only run trim on inputs you trust. Reviewers handling an unfamiliar submission should establish a trusted statement and isolated verification environment first.</p>''' + action("verify", "Review a submission"))
])

comparison = "docs/COMPARISON.md"
overlap = []
for corpus, tool, _, shared, *_ in rows(read(comparison), "| Corpus | Tool | Reported constant names | Overlap with v0.1 accepted constant names | Analysis seconds | Edited output builds? |"):
    if "proof-reducer" not in tool:
        overlap.append([corpus, escape(tool.strip("`")), cite(shared, comparison)])
article("comparison", "Guide", "Which check do you need?",
        "Finding unused declarations, testing deletions and checking a submitted proof answer different questions.", [
    ("Find candidates", '''<p><code>#show_unused</code> inspects the current file. <code>leaner</code> can identify candidates and propose edits. A proof-reducer report starts from named targets and preserves the input.</p>
    <p>A declaration outside a target’s dependencies can still matter to other users of the library.</p>'''),
    ("Test deletions", f'''<p><code>trim</code> checks the final project or complete patch series. In the {cite("historical comparison", comparison)}, leaner’s deletion output failed to build on both tested inputs. The diagnostic from <code>#show_unused</code> was read-only.</p>
    <p>The fractions count constant names that each tool also reported among {cite("v0.1", comparison)} accepted names. A source command may define several names.</p>
    {table("Historical overlap by constant name", ["Corpus", "Tool", "Overlap"], overlap)}
    <aside><strong>Scope</strong> · The zeta23 targets are wrappers. A file-local check cannot see unused declarations in imported files. These examples do not establish a general ranking.</aside>'''),
    ("Verify a submission", '''<p>Lean’s <code>leanchecker</code> replays compiled declarations. Comparator tests a solution against a trusted challenge under a configured policy. Neither step searches for source deletions.</p>''' + action("verify", "Choose the verification steps"))
])

install_help = setup + " &&\nproof-reducer --help"
trim_build = trim + " &&\n(cd ./trimmed && lake build)"
command_help = "proof-reducer report --help &&\nproof-reducer trim --help"
keep_example = "# Replace these examples with existing names\nNamespace.publicLemma\nNamespace.publicDef"

article("docs", "Documentation", "Quickstart",
        "Start with a trusted Lean project. Review possible deletions first, then ask for a separate project that passes the gate.", [
    ("Check the environment", f'''<p>Use macOS or Linux, {cite(python_version)}, Git, curl and tar with zstd support. Compare your project’s <code>lean-toolchain</code> with the {link("pins.html", "supported versions")}.</p>
    <aside><strong>Before you build</strong> · Lake hooks execute project code. Only use trusted inputs. Check the {link("limits.html", "memory and disk requirements")} before starting.</aside>'''),
    ("Install in a virtual environment", f'''<p>From a clean workspace alongside your Lean project, install {link(REPO + "/releases/tag/v" + version, "v" + version)}. Use fresh paths for the virtual environment and checkout. Stop if any command fails. Keep this shell open.</p>
    {code(install_help)}'''),
    ("Review proposed edits", f'''<p>Replace <code>./project</code> with the path to the project and <code>Namespace.main</code> with the full theorem name. Choose an unused output directory.</p>
    {code(report)}
    <p>Open the Markdown or JSON in <code>./review</code>. Each candidate includes a file, source range and reason. The standard report checks the baseline. It does not verify the proposed edits.</p>'''),
    ("Produce the project", f'''<p>Use the same target and a fresh output directory. Trim runs its own checks. For the separate build below, your shell needs Lake and the matching Lean toolchain.</p>
    {code(trim_build)}
    <p>After a successful run, keep <code>./trimmed</code> and <code>./trimmed.proof-reducer</code> together. The output is a symbolic link into the state directory.</p>
    <p>For publication, copy the actual reduced source and project configuration to a clean directory. Check that it builds there. Share the reviewed files and relevant records. A lone link will break, and the full state directory can contain private inputs and caches.</p>
    {action("verify", "Recheck the result")}'''),
    ("Try a published input", f'''<p>This {cite("README example")} pins a Batteries commit. Review the source and make sure the output path is writable before running it.</p>
    {code(batteries.replace("/work/batteries-trimmed", "./batteries-trimmed"))}
    {action("commands", "Explore commands")}''')
])

article("commands", "Documentation", "Commands",
        "Choose an output first. A report lists candidates. Trim emits a checked project and can also produce deletion patches.", [
    ("Review a project", f'''<p>The standard report builds and checks a private baseline. Read the Markdown for a review or use JSON to process the candidates.</p>{code(report)}'''),
    ("Inspect compiled input", f'''<p>Use fast mode on an already built checkout. It reads compiled data without fetching project caches, rebuilding or running a kernel gate. Missing targets cause failure. You must check that compiled files are current.</p>
    {code(fast)}<p>Restrict the list to internal commands with <code>--only internal</code>.</p>{code(internal, "Shell · Internal only")}'''),
    ("Trim a project", f'''<p>Use a fresh output path. By default, trim combines compiled and source dependencies, tests candidate batches and gates the result.</p>{code(trim)}
    <p><code>--slow</code> selects the older sweep. With <code>--only internal</code>, trim keeps public commands and whole modules. The internal filter requires the merged path.</p>'''),
    ("Emit deletion patches", f'''<p>Start from a clean, committed Git checkout. Prepare a {link("configuration.html", "keep file")} or omit the keep option. Patch mode keeps the Lake configuration and skips module extraction. The patch directory links into the run state. Share the actual patch files and summary together.</p>
    {code(patch)}
    <aside><strong>Apply the full series</strong> · Each patch must apply independently to the base commit. Only the complete series has passed the verification gate.</aside>
    {action("showcase", "Examine a patch run")}'''),
    ("Check available options", f'''{code(command_help)}
    <p>{cite("Command reference ↗")} · {cite("Planner and protection rules ↗", "docs/METHOD.md")}</p>''')
])

article("configuration", "Documentation", "Configure a run",
        "Control which names survive, how much work the run can do and where to resume an interrupted project.", [
    ("Choose targets", f'''<p>Repeat <code>--target</code> for additional names. For a monorepo use <code>--subdir</code> to locate the Lean package. A Git URL must include a hexadecimal commit.</p>
    {code(trim.replace("--out", "--target Namespace.other --out"))}
    <p>Replace both example names with declarations in your project.</p>'''),
    ("Keep additional names", f'''<p>Write one fully qualified declaration name per line. Blank lines and comments beginning with <code>#</code> are allowed. The named declarations and their compiled dependencies stay protected. Unknown names fail.</p>
    {code(keep_example, "keep.txt")}
    {code(trim + " --keep ./keep.txt")}'''),
    ("Set a budget", f'''<p>The default time budget is {cite(hours)}. Worker and memory defaults depend on the machine. The hard memory limit is {cite(cap, "README.md#status-and-limits")}.</p>
    <dl><dt>--jobs</dt><dd>Limit concurrent workers.</dd>
    <dt>--memory-gib</dt><dd>Set the memory budget in GiB.</dd>
    <dt>--max-seconds</dt><dd>Bound the run time in seconds.</dd>
    <dt>--cache-dir</dt><dd>Share a stable cache directory across runs.</dd>
    <dt>--max-run-bytes</dt><dd>Cap volume free-space loss, including other writers.</dd></dl>
    <p>{cite("Storage and shutdown rules ↗", "docs/METHOD.md#bounded-disk-use")}</p>'''),
    ("Resume safely", f'''<p>Keep the output and sibling state directory. Repeat your original invocation with <code>--resume</code>. For the keep-file example above, use the following command.</p>
    {code(trim + " --keep ./keep.txt --resume")}
    <p>Changed inputs, arguments or artifact hashes can invalidate checkpoints. Preserve the records and use a fresh output for a different run.</p>
    {action("limits", "Review limits")}''')
])

gate = read("docs/GATE.md")
fixtures = re.findall(r"4\.\d+\.\d+", match(r"Public fixtures exercise full tier on (.*)", gate))
pin_rows = [[cite(pin), "Candidate" if "-rc" in pin else "Stable",
             cite("Covered", "docs/GATE.md") if pin in fixtures else "No claim"] for pin in pins]
article("pins", "Documentation", "Supported Lean versions",
        "Match the complete compiler pin, including any release candidate suffix. Trim support and full-tier fixture coverage are separate.", [
    ("Check the toolchain", f'''<p>From the original project root, inspect its compiler pin before starting a run.</p>
    {code("cat lean-toolchain")}
    <p>For example, <code>leanprover/lean4:v{cite(pins[-2])}</code> selects the exact version after the <code>v</code>. An unsupported pin stops the run before copying or building.</p>'''),
    ("Compiler pins", f'''<p>All rows support report and trim. The last column describes the repository’s public Comparator fixtures only.</p>
    {table("Supported compiler pins", ["Lean", "Channel", "Full fixture"], pin_rows)}
    <p>{cite("Compiler specifications ↗", "stage1/adapter.py")} · {cite("Gate tiers ↗", "docs/GATE.md")}</p>'''),
    ("Record the pin", '''<p>Keep the compiler identity, dependency revisions and trusted target statements with the result. A passing fixture does not grant full tier to another project. That requires a passing comparison for the configured challenge.</p>''' + action("verify", "Check the result"))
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
                    f'<p>{first}.</p><p>{cite("Read the change record ↗", note)}</p>'))
article("changelog", "Release history", "Changelog",
        "Selected changes by version. Open the linked records for the complete scope, evidence and limitations of each release.", updates)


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
