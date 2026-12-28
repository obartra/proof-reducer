"""Build the local, self-contained review site with Python 3.11+."""
import argparse
import json
import hashlib
import re
import tomllib
import subprocess
from functools import cache
from gzip import compress
from html import escape
from pathlib import Path
from string import Template
from html.parser import HTMLParser

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "mockup"
REV = "b50ade0a7e9ff461fd4ab65ed7fa9a43eb27b671"
REPO = "https://github.com/obartra/proof-reducer"
SOURCE = f"{REPO}/blob/{REV}/"


snapshot = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
if snapshot["commit"] != REV:
    raise ValueError("Source manifest and evidence revision disagree")


parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true", help="Check tracked output without writing")
parser.add_argument("--releases", type=Path, help="Published GitHub releases as JSON")
args = parser.parse_args()


@cache
def read(path):
    if path.startswith("site-proposal/"):
        return (ROOT / path).read_text(encoding="utf-8")
    data = subprocess.check_output(["git", "show", f"{REV}:{path}"], cwd=ROOT)
    if hashlib.sha256(data).hexdigest() != snapshot["sha256"].get(path):
        raise ValueError(f"Review changed source against {REV}: {path}")
    return data.decode("utf-8")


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
    read(path.split("#")[0])
    return link(SOURCE + path, label)


def number(n, path="docs/releases/v0.5.0.md"):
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
if snapshot["tag"] != "v" + version:
    raise ValueError("Package and reviewed release must agree")
prior = match(r"^version: (\S+)", citation)
if prior != version or changes.splitlines()[2] != f"## {version}":
    raise ValueError("Citation and changelog disagree")
# Declaration and import measurements belong to their original releases.
release = "docs/releases/v0.5.1.md"
notes = read(release)
reviewed = version
published = []
if args.releases:
    for item in json.loads(args.releases.read_text()):
        if item["draft"] or not item["published_at"]:
            continue
        tag = item["tag_name"]
        if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][a-zA-Z0-9.-]+)?", tag):
            continue
        published.append((item["published_at"], tag, item["prerelease"]))
    if not any(tag == snapshot["tag"] and stamp[:10] == snapshot["published"] and not preview
               for stamp, tag, preview in published):
        raise ValueError("Reviewed release date or tag differs from published releases")
    published.sort(reverse=True)
    # A backported fix or preview belongs in history without rolling back installs.
    def semver(v):
        return tuple(map(int, v.split(".")))

    stable = [tag[1:] for _, tag, preview in published
              if not preview and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag)]
    if not stable:
        raise ValueError("No stable GitHub releases found")
    version = max(stable, key=semver)
    if semver(version) < semver(reviewed):
        raise ValueError("Release feed predates the reviewed version")
closure_evidence = read("docs/releases/v0.5.0.md")
verified = json.loads(read("docs/evidence/v051-import-results.json"))
recovered, possible = map(int, re.search(r"(\d+) of (\d+) previously missed names", closure_evidence).groups())
miss = str(possible - recovered)
pin_text = read("docs/GATE.md").split("| Lean pin |")[1].split("\n\n")[0]
pins = re.findall(r"4\.\d+\.\d+(?:-rc\d+)?", pin_text)
if set(pins) != set(re.findall(r'leanprover/lean4:v([^"]+)"', read("stage1/adapter.py"))):
    raise ValueError("Gate documentation and compiler adapters disagree")
pin_list = ", ".join(pins[:-1]) + " and " + pins[-1]
cli = read("stage1/v01.py")
cap = match(r"0<args.memory_gib<=(\d+)", cli) + " GiB"
hours = str(int(match(r"'--max-seconds',type=int,default=(\d+)", cli)) // 3600) + " hours"
python_version = match(r"Linux, use (Python [\d.]+\+)", md)
examples = md.replace("\\\n", " ")
report, trim, patch = re.findall(r"^proof-reducer (?:trim|report) \./project .+$", examples, re.M)
batteries = match(r"^(proof-reducer trim https://github.com/leanprover-community/batteries.git@.+)", examples)
fast = report.replace("./project", "./already-built-project") + " --fast"
internal = fast + " --only internal"
setup = match(r"```sh\n([\s\S]+?) &&\nproof-reducer --help", md)
setup = re.sub(r"--branch v[\d.]+ ", f"--branch v{version} ", setup)
accepted_by_corpus = {
    name.split(",")[0]: fraction.replace(" ", "")
    for name, fraction, *_ in rows(notes, "| Corpus | Accepted / proposed declaration commands | Explicit imports before → after | Previous source builds (s) | With import trimming (s) |")
}
savings = {
    name.split(",")[0].lower(): tuple(int(value.split("/")[0].replace(",", "")) for value in (closure, whole))
    for name, _, closure, whole in rows(closure_evidence,
        "| Corpus | Accepted / proposed commands | Closure tokens / lines saved | Whole package tokens / lines saved |")
}
metrics = {}
results = read("docs/RESULTS.md")
for name, rid in [("Batteries", "R005"), ("SardMoreira", "R010"), ("zeta23", "R003")]:
    row = match(rf"^\| {rid} \| {name} closure [^\n]+?\| ([\d,]+) → [\d,]+ \| kernel", results)
    total = int(row.replace(",", ""))
    saved = savings[name.lower()][0]
    count = int(verified[name]["gate_accepted_report_candidates"])
    if not 0 <= saved <= total or accepted_by_corpus[name] != f"{count}/{count}":
        raise ValueError(name)
    record = verified[name]
    if not record["same_command_and_module_spans"]:
        raise ValueError("Changed declaration coverage")
    metrics[name] = (total, saved, count)
if set(metrics) != {"Batteries", "SardMoreira", "zeta23"}:
    raise ValueError("Review the current corpus set")
markoff_record = (ROOT / "docs/MARKOFFMODP.md").read_text(encoding="utf-8")
markoff_url = f"{REPO}/blob/main/docs/MARKOFFMODP.md"
markoff_targets = re.findall(r"^  --target (\S+)", markoff_record, re.M)
if len(markoff_targets) != 14 or len(set(markoff_targets)) != 14:
    raise ValueError("Check MarkoffModP target coverage")
markoff_before, markoff_after, markoff_saved = (
    int(v.replace(",", "")) for v in re.search(
        r"^\| Target closure \| Tokens \| ([\d,]+) \| ([\d,]+) \| ([\d,]+) \|", markoff_record, re.M
    ).groups()
)
if markoff_before - markoff_after != markoff_saved:
    raise ValueError("Check MarkoffModP closure savings")
zeta_record = (ROOT / "docs/ZETA23.md").read_text(encoding="utf-8")
zeta_url = f"{REPO}/blob/main/docs/ZETA23.md"
zeta_targets = re.findall(r"^- `([^`]+)`$", zeta_record, re.M)
if len(set(zeta_targets)) != 50 or len(zeta_targets) != 50:
    raise ValueError("Check zeta23 target coverage")
zeta_before, zeta_after, zeta_saved = (
    int(v.replace(",", "")) for v in re.search(
        r"^Target closure \| Tokens \| ([\d,]+) \| ([\d,]+) \| ([\d,]+)", zeta_record, re.M
    ).groups()
)
if zeta_before - zeta_after != zeta_saved:
    raise ValueError("Check zeta23 closure savings")
metrics["MarkoffModP"] = (markoff_before, markoff_saved,
                          int(match(r"accepted ([\d,]+) source commands", markoff_record).replace(",", "")))
metrics["zeta23"] = (zeta_before, zeta_saved, int(match(r"accepted (\d+) source commands", zeta_record)))


def closure_number(name, value):
    url = {"zeta23": zeta_url, "MarkoffModP": markoff_url}.get(name)
    return link(url, f"{value:,}") if url else number(value)


target_labels = {
    "MarkoffModP": "<details><summary>14 targets · strong approximation for the Markoff surface</summary><ul>"
                   + "".join(f"<li><code>{escape(t)}</code></li>" for t in markoff_targets)
                   + "</ul></details>" + link(markoff_url, "Reduced project, patches, checks and command"),
    "Batteries": "<code>List.headD_eq_head?</code> · for this theorem only",
    "SardMoreira": "<code>dimH_image_le_sardMoreiraBound_of_finrank_le</code> · for this theorem only",
    "zeta23": "<details><summary>50 targets · includes Lemma R tightness and weaker forms of B to E</summary><ul>"
              + "".join(f"<li><code>{escape(t)}</code></li>" for t in zeta_targets)
              + "</ul>17 Solution, 6 ξ′, 11 PairCeiling, Lemma R tightness and 15 related forms of B to E.</details>"
              + link(zeta_url, "Reduced project, checks and command"),
}
counts = table("Root-package closure tokens", ["Project and targets", "Starting tokens", "Tokens saved"],
               [(name + "<br>" + target_labels[name], closure_number(name, n), closure_number(name, s)) for name, (n, s, _) in metrics.items()])
sard_file = "docs/evidence/unattended-sard-source-scope-metrics.json"
sard = json.loads(read(sard_file))
results = read("docs/RESULTS.md")
target = match(r"R010 pins .*?targeting `([^`]+)`", results)
if sard["pin"] not in results or sard["compiler"] not in pins:
    raise ValueError("Review Sard reproduction details")
scope_rows = []
for key, title in [("closure", "Closure"), ("whole_package", "Package")]:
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
bodies = {}
groups = {
    "Guide": ["how", "guarantees", "verify", "limits", "comparison"],
    "Evidence": ["benchmarks", "showcase"],
    "Docs": ["docs", "commands", "configuration", "pins", "changelog"],
}
titles = dict(index="Home", how="How it works", guarantees="Guarantees", verify="Verify a result",
              benchmarks="Benchmarks", showcase="Showcase", limits="Limits", comparison="Comparison",
              docs="Quickstart", commands="Commands", configuration="Configuration",
              pins="Lean versions", changelog="Changelog")


@cache
def versioned_asset(name):
    digest = hashlib.sha256((OUT / name).read_bytes()).hexdigest()[:12]
    return f"{name}?v={digest}"


def register(slug, body):
    bodies[slug] = body
    desc = match(r'<p class="lead">(.+?)</p>', body)
    group = next((key for key, items in groups.items() if slug in items), None)

    def navlink(dest, label=None):
        return link(dest + ".html", label or titles[dest], dest == slug)

    sections = "".join(f'<div><strong>{g}</strong>' + "".join(navlink(k) for k in keys)
                       + '</div>' for g, keys in groups.items())
    primary = []
    for name, keys in groups.items():
        current = ' aria-current="location"' if slug in keys and slug != "verify" else ""
        primary.append(f'<a href="{keys[0]}.html"{current}>{name}</a>')
    nav = ('<nav aria-label="Main" class="primary">' + "".join(primary)
           + navlink("verify") + '</nav><a class="repo" href="' + REPO + '">GitHub ↗</a>')
    if group:
        # Keep published fragment URLs, including those used by citations.
        anchors = []
        def index_heading(m):
            title = re.sub("<[^>]+>", "", m[3])
            anchor = m[1] or re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
            anchors.append(link("#" + anchor, title))
            return f'<section id="{anchor}">{m[2]}<h2>{m[3]}</h2>'

        body = re.sub(r'<section(?: id="([^"]+)")?>(.*?)<h2>(.*?)</h2>',
                      index_heading, body, flags=re.S)
        related = ""
        if slug != "verify":
            siblings = "".join(navlink(k) for k in groups[group] if k != "verify")
            related = f'<nav class="siblings" aria-label="{group}">{siblings}</nav>'
        outline = ('<nav class="outline" aria-label="On this page">'
                   '<strong>On this page</strong>' + "".join(anchors) + '</nav>')
        hero, rest = body.split("</p></div>", 1)
        body = (hero + '</p></div><div class="rail">' + related + outline
                + '</div><div class="reading">' + rest + '</div>')
    if version != reviewed:
        notice = (f'<aside>Examples, compiler support and results refer to '
                  f'{link(REPO + "/tree/v" + reviewed, "v" + reviewed)}. '
                  f'See {link(REPO + "/releases/tag/v" + version, "v" + version + " release notes")} for changes.</aside>')
        body = body.replace('<div class="hero">', '<div class="hero">' + notice, 1)
    footer = f'''<footer><div><strong>proof-reducer</strong>
{link(REPO + "/releases/tag/v" + version, "v" + version)}
{cite("Apache 2.0", "LICENSE")}{link("showcase.html#cite-a-result", "Cite a result")}</div>{sections}</footer>'''
    pages[slug] = template("layout", css=versioned_asset("style.css"), js=versioned_asset("ui.js"), title=("proof-reducer | Lean 4 proof dependency extraction" if slug == "index" else escape(titles[slug]) + " | proof-reducer"), nav=nav,
                           description=escape(re.sub("<.*?>", "", desc)), footer=footer,
                           content=body, kind="article" if group else "home")


def article(slug, heading, intro, parts):
    body = f'<div class="hero"><h1>{heading}</h1><p class="lead">{intro}</p></div>'
    for i, (title, content) in enumerate(parts, 1):
        anchor = re.sub("[^a-z0-9]+", "-", re.sub("<[^>]+>", "", title).lower()).strip("-")
        marker = f'<span class="num">{i:02}</span>' if slug in {"how", "docs"} else ""
        body += f'''
<section id="{anchor}">{marker}
<div><h2>{title}</h2>{content}</div></section>'''
    register(slug, body)


register("index", template("index", counts=counts, install=escape(setup), trim=escape(trim),
                           report=escape(report), pins=pin_list, miss=miss, cap=cap,
                           python=python_version, version=version, reviewed=reviewed))
register("guarantees", template("guarantees"))
register("verify", template("verify"))

batteries_files = match(r"^\| R005 \| Batteries package → import closure \| ([^|]+) \|", results)
original_files, kept_files = batteries_files.split(" → ")
article("how", "How trim works",
        f'For <code>List.headD_eq_head?</code>, the <code>extract</code> {cite("R005 run", "docs/RESULTS.md#pins-and-targets")} kept {cite(kept_files + " of the " + original_files, "docs/RESULTS.md")} source files in Batteries. This count excludes dependencies and the generated root module.', [
    ("The original project", f'''<p>Start with the {cite("Batteries commit", "docs/RESULTS.md#pins-and-targets")} and the fully qualified theorem name. Before deleting anything, <code>trim</code> builds a private copy of the library and records the theorem’s elaborated type and defining module.</p>
    <p>Review the pinned source before running this command. Lake hooks can execute code.</p>
    {code(batteries.replace("/work/batteries-trimmed", "./batteries-trimmed"))}'''),
    ("Following imports", '''<p>Starting from the module that defines the theorem, <code>trim</code> follows imports recursively. The modules it reaches, including the starting module, form the <strong>import closure</strong>.</p>
    <p>By default, <code>trim</code> drops the package’s source files outside that closure. Patch mode keeps the original file layout.</p>'''),
    ("Deleting declarations", '''<p>A single Lean definition can generate several declarations. Before deleting the definition, <code>trim</code> checks for references to those declarations in the code it intends to keep.</p>
    <p>Those references don’t capture every use of notation or an open namespace. If a batch of deletions breaks the build, <code>trim</code> splits the batch and retries smaller groups.</p>'''),
    ("Checking the result", f'''<p>The reduced project must build with exactly the planned edits. Lean’s kernel checks the <a href="pins.html">replay scope for the selected compiler</a>. The tool checks the axioms, compares the targets with the original statements and modules, and checks the data definitions they depend on.</p>
    <p>In patch mode, <code>trim</code> also applies the full series to a clean checkout and checks that copy.</p>
    <p>{cite("Method ↗", "docs/METHOD.md")}</p>{action("guarantees", "Checks and exceptions")}''')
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
    charts.append(f'''<div class="result">
    <h3>{name}</h3>
    <div class="track" aria-hidden="true"><span style="width:{100*saved/n:.4f}%"></span></div>
    <strong>{saved/n:.1%}</strong>
    <span class="quantity">{saved:,} of {n:,}<span> tokens</span></span>
    <span class="commands">{count:,}<span> commands</span></span>
    <div style="grid-column:1/-1;text-align:left;overflow-wrap:anywhere">{target_labels[name]}</div></div>''')
article("benchmarks", "Benchmarks",
        "How many tokens did <code>extract</code> remove from each target’s files and their local imports?", [
    ("Tokens removed", f'''<div class="results">
    <div class="columns" aria-hidden="true"><span>Project</span><span>Share removed</span><span>Tokens removed</span><span>Commands</span></div>
    {"".join(charts)}</div>
    <p class="sources">Batteries and SardMoreira · {cite("Token counts", "docs/releases/v0.5.0.md")} · {cite("Source commands removed", release)} · {cite("Kernel checks", "docs/releases/v0.4.0.md")}</p>
    <p>For the 50-target zeta23 <code>extract</code>, peak RSS was 26.88 GiB and peak memory footprint was 30.93 GiB. This single run reused compiled inputs. Both fresh replays passed. This extract retains the weaker forms of B to E and the independent tightness result <code>lemmaR_tight</code>.</p>
    <p>Each percentage counts deletions within the target modules and their imports in the same package. It excludes whole modules removed during extraction and external dependencies. The {cite("token counter", "docs/METHOD.md#leanlean-token-metric-and-scopes")} skips comments, docstrings and imports.</p>
    <p>An earlier test on 17 targets found {cite(miss + " more names", "docs/releases/v0.5.0.md")} that could be removed from zeta23.</p>
    {action("showcase", "How the SardMoreira counts differ")}'''),
    ("Historical results", f'''<p>These historical <code>extract</code> runs predate the profile flag. Each {cite("result ID", "docs/RESULTS.md")} identifies an earlier run. Where an ID appears twice, the rows describe different parts of the same run.</p>
    <p>{cite("R006", "docs/RESULTS.md#weak-and-failed-results")} is an upper bound. {cite("R007", "docs/RESULTS.md#weak-and-failed-results")} checked rebuilt modules, but baseline replay remained incomplete. The {cite("original archive checkpoints", "README.md#results")} were retired. Experimental folding falls outside <code>trim</code>.</p>
    {"".join(history)}'''),
    ("Evidence archives", f'''<p>Each archive contains the run specification and sanitized records. Check its SHA-256 against the {cite("asset registry", registry_path)}. To replay the proof you’ll need to rebuild from the original inputs, where those are still available.</p>
    <p>{cite("Timing conditions and limitations ↗", "docs/PERFORMANCE.md")} · {cite("Tests for missed deletions ↗", "docs/RECALL.md")}</p>{action("verify", "Verify a result")}''')
])

scope_ref = "docs/RESULTS.md#sardmoreira-scope-reconciliation"
outside = int(match(r"Both paths remove ([0-9,]+) tokens", results).replace(",", ""))
extra = int(match(r"saving ([0-9,]+) closure tokens", results).replace(",", ""))
if outside != savings["sardmoreira"][1] - savings["sardmoreira"][0]:
    raise ValueError("Review SardMoreira counts")
example = assets["R010"]
article("showcase", "SardMoreira patches",
        "Some of the <code>extract</code> patches touched files outside the target’s import closure. Counting the entire package therefore gives a larger reduction than counting the closure alone.", [
    ("The target", f'''<p>The figures are <strong>for this theorem only</strong>. This run kept the following theorem from <strong>urkud/SardMoreira</strong>. The patches left every file in place and preserved the Lake configuration.</p>
    {code(target, "Lean declaration name")}
    <p>{cite("Source " + sard["pin"][:8], "docs/RESULTS.md#pins-and-targets")} · {cite("Lean " + sard["compiler"], sard_file)}</p>'''),
    ("Why the counts differ", f'''<p>The first row covers files reachable from the theorem’s module. The second covers the entire package.</p>
    {scope_table}
    <p>The patches removed {number(savings["sardmoreira"][0], scope_ref)} tokens from the import closure and {number(savings["sardmoreira"][1], scope_ref)} across the package. The remaining {number(outside, scope_ref)} came from <code>ConstantRank.lean</code>, <code>MeasureNNReal.lean</code> and <code>Unused.lean</code>.</p>
    <p>The {cite("original count", sard_file)} predates the current definition checks. A {cite("later run", "docs/releases/v0.4.0.md")} applied the patches, passed the updated checks and reproduced the savings.</p>'''),
    ("The earlier R010 result", f'''<p>The later run removed one more lemma from <code>ContDiff.lean</code> than {cite("R010", scope_ref)} did. Its output therefore contains {number(extra, scope_ref)} fewer tokens than the earlier result.</p>
    <p>{link(example["release_url"], "Download " + example["asset"] + " ↗")}</p>
    {code("shasum -a 256 " + example["asset"])}
    <p>Compare the output with the {cite("registry digest", registry_path)}. A match confirms the archive bytes only. If the digest differs, stop.</p>
    {code(example["asset_sha256"], "Expected SHA-256")}'''),
    ("Cite a result", f'''<p>For the figures in the table, cite the {cite("token counts", sard_file)} and the {cite("verification record", "docs/evidence/v051-import-results.json")} together.</p>
    <blockquote>Using <code>extract</code> in <em>urkud/SardMoreira</em> at {cite(sard["pin"][:8], scope_ref)} (Lean {cite(sard["compiler"], sard_file)}), the target <code>{target}</code> retained {number(sard["metrics"]["closure"]["fast"]["leanlean_tokens"], sard_file)} tokens in its closure. The entire package retained {number(sard["metrics"]["whole_package"]["fast"]["leanlean_tokens"], sard_file)} tokens.</blockquote>
    <p>For the earlier patch series, cite {cite("R010", scope_ref)} in the {link(REPO + "/releases/tag/" + registry["release"], registry["release"] + " evidence release")}.</p>
    {action("benchmarks", "All benchmarks")}''')
])

article("limits", "Limits",
        "A proof by <code>simp</code> can depend on a lemma whose name never appears in the source. <code>trim</code> follows the elaborated proof term. It won’t rewrite the proof to avoid a dependency, and it can leave unused declarations behind.", [
    ("Protected declarations", '''<p><code>trim</code> keeps the theorems you name, the declarations in your keep file and their compiled dependencies. It also keeps unfamiliar syntax and commands it can’t trace to source. It treats instances, scoped commands and initialization conservatively.</p>
    <p>An attribute alone doesn’t always protect a definition. For example, <code>trim</code> can remove an unused definition marked <code>inline</code>. It leaves unfamiliar wrappers intact.</p>''' + action("configuration", "How to write a keep file")),
    ("Definitions in other packages", '''<p>The definition check covers data and computational helpers in your own package that the theorem depends on. If your project imports Mathlib, for example, the check relies on the pinned Mathlib revision. It doesn’t hash the bodies of Mathlib definitions. The axiom audit follows references into other packages. <a href="pins.html">Replay coverage</a> depends on the Lean version.</p>''' + action("guarantees", "Definition and proof checks")),
    ("Compiler support", f'''<p>The supported Lean versions are {cite(pin_list)}. If the version in <code>lean-toolchain</code> differs, the run stops before copying any source.</p>''' + action("pins", "Lean versions and Comparator support")),
    ("Time, memory and storage", f'''<p>The memory limit is {cite(cap, "stage1/v01.py")}. Cache misses can trigger large builds.</p>
    <p>Keep at least 15 GB free on internal storage or 60 GB on external storage, plus room to shut down safely. Check the {cite("disk policy", "docs/METHOD.md#bounded-disk-use")} before a long run.</p>
    <aside>If time runs short, <code>trim</code> may skip a deletion to leave enough time for the final build and checks. That can leave you with an empty diff.</aside>'''),
    ("Untrusted submissions", '''<p>Lake hooks and project files can execute code. Only run <code>trim</code> on projects you trust. For an unfamiliar submission, get the statement independently and set up an isolated environment before running anything.</p>''' + action("verify", "Review a submission"))
])

comparison = "docs/COMPARISON.md"
overlap = []
for corpus, tool, _, shared, *_ in rows(read(comparison), "| Corpus | Tool | Reported constant names | Overlap with v0.1 accepted constant names | Analysis seconds | Edited output builds? |"):
    if "proof-reducer" not in tool:
        overlap.append([corpus, escape(tool.strip("`")), cite(shared, comparison)])
article("comparison", "Comparing Lean tools",
        "A lemma can be useful elsewhere in a library and still be unnecessary for a particular theorem. The tools below differ in which uses they count.", [
    ("Similar projects", f'''<p>{link("https://github.com/eth-sri/lean-strip", "lean-strip")} is the closest tool. It removes what a project’s main theorems don’t need, then rebuilds and checks the result with Comparator. It has been tested on far more projects than <code>proof-reducer</code>. Try it first if your project already has a Comparator configuration.</p>
    <p>{link("https://github.com/b-mehta/OpenAIproofs", "OpenAIproofs")} has smaller versions of several openai/math results, including Schanuel, Beal and the Riemann hypothesis. Start there if you need one of those.</p>
    <p>We haven’t run these two. Our descriptions come from their documentation.</p>
    '''),
    ("Unused declarations", '''<p><code>#show_unused</code> inspects the current file. <code>leaner</code> can identify candidates and propose edits. <code>proof-reducer report</code> starts from the theorems you name and looks for declarations you could remove while keeping those proofs.</p>
    '''),
    ("Batteries and zeta23", f'''<p><code>trim</code> checks the final project or complete patch series. In the {cite("historical comparison", comparison)}, leaner’s deletion output failed to build on both tested inputs. The diagnostic from <code>#show_unused</code> was read-only.</p>
    <p>For <code>extract</code>, the fractions show how many of the constant names removed by proof-reducer {cite("v0.1", comparison)} each tool also flagged. One source command can define several constants.</p>
    {table("Historical overlap by constant name", ["Corpus", "Tool", "Overlap"], overlap)}
    <aside>In zeta23, <code>#show_unused</code> examined only <code>Solution</code>, which contained the wrappers. The unused declarations were in imported modules.</aside>'''),
    ("Verify a submission", '''<p>Lean’s <code>leanchecker</code> replays compiled declarations. Comparator tests a solution against a trusted challenge under a configured policy. Neither step searches for source deletions.</p>''' + action("verify", "Verify a result"))
])

install_help = setup + " &&\nproof-reducer --help"
trim_build = trim + " &&\n(cd ./trimmed && lake build)"
command_help = "proof-reducer report --help &&\nproof-reducer trim --help"
keep_example = "# Replace these examples with existing names\nNamespace.publicLemma\nNamespace.publicDef"

article("docs", "Quickstart",
        "Run <code>trim</code> on a local Lean project and build the result in <code>./trimmed</code>. The original checkout stays unchanged.", [
    ("What you’ll need", f'''<p>Use macOS or Linux, {cite(python_version)}, Git, curl and tar with zstd support. Compare your project’s <code>lean-toolchain</code> with the {link("pins.html", "supported versions")}.</p>
    <aside>Only build a project you trust. Lake hooks can execute code on your machine. Check the {link("limits.html", "memory and disk requirements")} before starting.</aside>'''),
    ("Install in a virtual environment", f'''<p>In the parent directory of your Lean project, install {link(REPO + "/releases/tag/v" + version, "v" + version)}. Choose a directory where <code>.venv</code> and <code>proof-reducer</code> don’t already exist. If installation succeeds, continue in the same shell.</p>
    {code(install_help)}'''),
    ("See what could be removed", f'''<p>Replace <code>./project</code> with the path to the project and <code>Namespace.main</code> with the full theorem name. Choose an unused output directory.</p>
    {code(report)}
    <p>Open <code>./review/report.md</code> for the file, line range and reason for each proposed deletion. The same data is in <code>./review/report.json</code>. Only the original project has been checked.</p>'''),
    ("Build the reduced project", f'''<p>Use the same theorem name as above. The second command builds the result again, so you’ll need Lake and the matching Lean toolchain in your shell.</p>
    {code(trim_build)}
    <p>Keep <code>./trimmed.proof-reducer</code> on disk. Deleting it breaks the <code>./trimmed</code> symlink.</p>
    <p>Before publishing, copy the reduced source and project configuration into a clean directory and build it there. Share that copy with the relevant records. The state directory can contain private inputs and caches.</p>
    {action("verify", "Recheck the result")}'''),
    ("Example with Batteries", f'''<p>This {cite("example from the README")} uses a fixed revision of Batteries and the theorem <code>List.headD_eq_head?</code>. Check the source before running it.</p>
    {code(batteries.replace("/work/batteries-trimmed", "./batteries-trimmed"))}
    {action("commands", "Command reference")}''')
])

article("commands", "Commands",
        "Both commands require at least one <code>--target</code>. Running <code>report</code> before <code>trim</code> is optional.", [
    ("report", f'''<p>Builds and checks a copy of the original project, then writes the proposed deletions as Markdown and JSON. It leaves your files alone.</p>{code(report)}'''),
    ("report --fast", f'''<p>Run <code>lake build</code> after changing the source. Fast mode reads existing <code>.olean</code> and <code>.ilean</code> files without checking their freshness. It skips project cache downloads and kernel checks. It can still download a matching Lean toolchain. Missing compiled targets cause an error.</p>
    {code(fast.replace("./review", "./fast-review"))}<p>Restrict the list to internal commands with <code>--only internal</code>.</p>{code(internal, "Shell · Internal only")}'''),
    ("trim", f'''<p>Tests deletions in batches and checks the resulting project. Give it a new output directory.</p>{code(trim)}
    <p>Use <code>--only internal</code> to keep public declarations and the module layout intact. You can’t combine it with <code>--slow</code>, which uses the older algorithm.</p>'''),
    ("trim --trim-imports", f'''<p>After selecting declarations, check for imports already supplied by earlier imports. This adds a rebuild and checks the resulting import order. It cannot run with <code>--slow</code> or <code>--only internal</code>.</p>
    {code(trim.replace("./trimmed", "./fewer-imports") + " --trim-imports")}
    <p>See <code>import_trimming</code> in <code>report.json</code> for the before and after counts.</p>'''),
    ("trim --emit-patches", f'''<p>Start from a clean, committed Git checkout. Prepare a {link("configuration.html", "keep file")} or omit the keep option. Patch mode keeps the Lake configuration and skips module extraction. The patch directory links into the run state. Share the actual patch files and summary together.</p>
    {code(patch.replace("./trimmed", "./patched-project"))}
    <aside>Each patch applies separately to the base commit. The verification result covers the complete series.</aside>
    {action("showcase", "SardMoreira patches")}'''),
    ("Built-in help", f'''{code(command_help)}
    <p>{cite("Command reference ↗")} · {cite("Planner and protection rules ↗", "docs/METHOD.md")}</p>''')
])

article("configuration", "Configuration",
        "Pass options on the command line. If you need to preserve additional declarations, list them in a text file and give its path to <code>--keep</code>.", [
    ("Redundant imports", "<p>Add <code>--trim-imports</code> to the default trim command to check redundant direct imports. The full project is checked after deletion. See the <a href='commands.html#trim-trim-imports'>command and restrictions</a>.</p>"),
    ("Multiple theorems", f'''<p>Repeat <code>--target</code> for each theorem. If the Lean package is in a subdirectory, pass its path with <code>--subdir</code>. For a Git URL, append <code>@</code> and the commit hash in hexadecimal.</p>
    {code(trim.replace("--out ./trimmed", "--target Namespace.other --out ./both"))}
    <p>Replace both example names with declarations in your project.</p>'''),
    ("The keep file", f'''<p>Write one fully qualified declaration name per line. Blank lines and comments beginning with <code>#</code> are allowed. The tool keeps each declaration and its compiled dependencies. An unknown name stops the run.</p>
    {code(keep_example, "keep.txt")}
    {code(trim + " --keep ./keep.txt")}'''),
    ("Time, memory and disk", f'''<p>The default time limit is {cite(hours, "stage1/v01.py")}. The worker count and memory budget depend on your machine. The hard memory limit is {cite(cap, "stage1/v01.py")}.</p>
    <dl><dt>--jobs</dt><dd>Limit concurrent workers.</dd>
    <dt>--memory-gib</dt><dd>Set the memory budget in GiB.</dd>
    <dt>--max-seconds</dt><dd>Bound the run time in seconds.</dd>
    <dt>--cache-dir</dt><dd>Share a stable cache directory across runs.</dd>
    <dt>--max-run-bytes</dt><dd>Limit the drop in free disk space, including writes by other processes.</dd></dl>
    <p>{cite("Storage and shutdown rules ↗", "docs/METHOD.md#bounded-disk-use")}</p>'''),
    ("Interrupted runs", f'''<p>Keep the entire <code>&lt;out&gt;.proof-reducer</code> directory, including <code>checkpoint.json</code>. Repeat the original command with <code>--resume</code> and the same <code>--out</code> path, even if the output symlink doesn’t exist yet. For the keep-file example, run</p>
    {code(trim + " --keep ./keep.txt --resume")}
    <p>If you’ve changed the source, options or saved files, the checkpoint may no longer match. Start a new run in a different output directory.</p>
    {action("limits", "Resource limits")}''')
])

gate = read("docs/GATE.md")
fixtures = re.findall(r"4\.\d+\.\d+", match(r"Public fixtures exercise full tier on (.*)", gate))
pin_rows = [[cite(pin), "Candidate" if "-rc" in pin else "Stable",
             "Root modules and fresh replay" if pin.startswith(("4.33.", "4.34.")) else "Target export",
             cite("Passes", "docs/GATE.md") if pin in fixtures else "None listed"] for pin in pins]
article("pins", "Supported Lean versions",
        "Use the exact version listed in your project’s <code>lean-toolchain</code> file. A release candidate and the final release count as different versions.", [
    ("Finding your version", f'''<p>Run this in the root of your Lean project.</p>
    {code("cat lean-toolchain")}
    <p>For example, <code>leanprover/lean4:v{cite(pins[-2])}</code> selects the exact version after the <code>v</code>. If your version isn’t listed below, the tool stops before copying or building the project.</p>'''),
    ("Version table", f'''<p><code>report</code> and <code>trim</code> support every version below. The last column identifies the versions with a passing full-tier Comparator example in this repository.</p>
    {table("Supported compiler pins", ["Lean", "Channel", "Stock replay", "Comparator test"], pin_rows)}
    <p><strong>Root modules and fresh replay.</strong> Lean checks declarations in the selected project modules. A separate <code>leanchecker --fresh</code> run then rechecks each target module and everything it imports, including Lean’s core library.</p>
    <p><strong>Target export.</strong> Lean checks the exported target declarations and the dependencies included in that export. Other declarations in those modules may be absent.</p>
    <p>On versions that use target exports, <a href="verify.html">run a separate fresh replay</a> of each target module to check its full import closure.</p>
    <p>{cite("Compiler specifications ↗", "stage1/adapter.py")} · {cite("Gate tiers ↗", "docs/GATE.md")}</p>'''),
    ("What to include with a proof", '''<p>Include the exact compiler and dependency revisions along with the original statements. To claim full tier, include the passing Comparator result for your own challenge.</p>''' + action("verify", "Check the result"))
])

# Version headings come from the changelog. Write a user-facing summary for each.
entries = re.findall(r"^## (\d+\.\d+\.\d+)\b", changes, re.M)
if reviewed not in entries:
    entries.insert(0, reviewed)
summaries = {
    "0.8.1": "Fixes two false rejections in <code>trim</code> on projects that unfold definitions from other modules.",
    "0.8.0": "Adds <code>split</code>, which cuts the files that one module imports without building the project.",
    "0.7.1": "Adds <code>--lake-update</code> for projects whose <code>lake update</code> hook patches their dependencies.",
    "0.7.0": "Corrects the target statement check, which now compares complete compiled types. Lean 4.33 and 4.34 runs also replay every import of the target modules. Use this release or later to check statements.",
    "0.6.0": "Patch output now defaults to <code>cleanup</code>. Use <code>--profile extract</code> for broader removal. Certificate verification is experimental.",
    "0.5.1": "Use <code>trim --trim-imports</code> to remove redundant direct imports after declaration selection. The full result must pass the kernel gate.",
    "0.5.0": "Check declarations inside nested <code>open</code>, <code>omit</code> and <code>set_option</code> commands.",
    "0.4.1": "Made root-package analysis the default for <code>report --fast</code>. Use <code>--no-root-analysis</code> to select the previous implementation.",
    "0.4.0": "Added <code>--root-analysis</code> as an option for fast reports.",
    "0.3.1": "Allowed <code>trim</code> to remove unused definitions marked <code>@[inline]</code>, <code>@[expose]</code> or <code>@[specialize]</code> when the other checks pass.",
    "0.3.0": "Combined compiled and source references in the default deletion plan. The <code>--slow</code> flag retains the previous algorithm.",
    "0.2.0": "Added <code>report</code>, keep files and the option to write deletion patches.",
    "0.1.1": "Corrected spacing in the documentation and split the test suite into separate jobs.",
    "0.1.0": "Introduced <code>trim</code> with checkpoints for interrupted runs.",
}
if set(entries) != summaries.keys():
    raise ValueError("Check the release summaries against CHANGELOG.md")
updates = []
for stamp, tag, preview in published:
    if tag[1:] in entries:
        continue
    label = "Preview" if preview else "Release notes"
    updates.append((link(REPO + "/tree/" + tag, tag),
                    f'<p>{escape(stamp[:10])} · {link(REPO + "/releases/tag/" + tag, label + " ↗")}</p>'))
for ver in entries:
    note = f"docs/releases/v{ver}.md"
    if note not in snapshot["sha256"]:
        note = "CHANGELOG.md"
    updates.append((link(REPO + "/tree/v" + ver, "v" + ver),
                    f'<p>{summaries[ver]}</p><p>{cite("Changelog ↗" if note == "CHANGELOG.md" else "Release notes ↗", note)}</p>'))
full_log = (cite("Full changelog ↗", "CHANGELOG.md") if version == prior
            else link(REPO + "/releases", "All releases ↗"))
article("changelog", "Changelog",
        f'Current release · {link(REPO + "/releases/tag/v" + version, "v" + version)} · {full_log}', updates)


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
            path = path.partition("?")[0] or name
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
