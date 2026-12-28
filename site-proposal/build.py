"""Page text and release facts for the website. portal.py writes the site."""
import argparse
import json
import hashlib
import re
import tomllib
import subprocess
from functools import cache
from html import escape
from pathlib import Path
from string import Template
from html.parser import HTMLParser

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "mockup"
REV = "e0d2ad8b608129045ba154bd98482eba8bde98a7"
REPO = "https://github.com/obartra/proof-reducer"
SOURCE = f"{REPO}/blob/{REV}/"


snapshot = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
if snapshot["commit"] != REV:
    raise ValueError("sources.json and build.py name different commits")


parser = argparse.ArgumentParser()
parser.add_argument("--releases", type=Path, help="Published GitHub releases as JSON")
args, _ = parser.parse_known_args()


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


md = read("README.md")
version = tomllib.loads(read("pyproject.toml"))["project"]["version"]
changes = read("CHANGELOG.md")
citation = read("CITATION.cff")
if snapshot["tag"] != "v" + version:
    raise ValueError("Package and reviewed release must agree")
prior = match(r"^version: (\S+)", citation)
if prior != version or changes.splitlines()[2] != f"## {version}":
    raise ValueError("Citation and changelog disagree")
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
pin_text = read("docs/GATE.md").split("| Lean pin |")[1].split("\n\n")[0]
pins = re.findall(r"4\.\d+\.\d+(?:-rc\d+)?", pin_text)
if set(pins) != set(re.findall(r'leanprover/lean4:v([^"]+)"', read("stage1/adapter.py"))):
    raise ValueError("Gate documentation and compiler adapters disagree")
pin_list = ", ".join(pins[:-1]) + " and " + pins[-1]
cli = read("stage1/v01.py")
hours = str(int(match(r"'--max-seconds',type=int,default=(\d+)", cli)) // 3600) + " hours"
python_version = match(r"Linux, use (Python [\d.]+\+)", md)
examples = md.replace("\\\n", " ")
report, trim, patch = re.findall(r"^proof-reducer (?:trim|report) \./project .+$", examples, re.M)
batteries = match(r"^(proof-reducer trim https://github.com/leanprover-community/batteries.git@.+)", examples)
fast = report.replace("./project", "./already-built-project") + " --fast"
setup = match(r"```sh\n([\s\S]+?) &&\nproof-reducer --help", md)
setup = re.sub(r"(--depth 1 )?--branch v[\d.]+ ", f"--depth 1 --branch v{version} ", setup)
results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
bodies = {}
@cache
def versioned_asset(name):
    digest = hashlib.sha256((OUT / name).read_bytes()).hexdigest()[:12]
    return f"{name}?v={digest}"


def register(slug, body):
    bodies[slug] = body


def article(slug, heading, intro, parts):
    body = f'<div class="hero"><h1>{heading}</h1><p class="lead">{intro}</p></div>'
    for i, (title, content) in enumerate(parts, 1):
        anchor = re.sub("[^a-z0-9]+", "-", re.sub("<[^>]+>", "", title).lower()).strip("-")
        marker = f'<span class="num">{i:02}</span>' if slug in {"how", "docs"} else ""
        body += f'''
<section id="{anchor}">{marker}
<div><h2>{title}</h2>{content}</div></section>'''
    register(slug, body)


register("guarantees", template("guarantees"))
register("verify", template("verify"))

article("how", "How trim works",
        "It starts from the theorems you name, finds everything they depend on, removes the rest and has Lean check what’s left.", [
    ("The original project", f'''<p><code>trim</code> works on its own copy. It builds that copy and records the exact statement of each theorem before it removes anything.</p>
    <p>Look over a project before you run this on it. Building a Lean project can run its code.</p>
    {code(batteries.replace("/work/batteries-trimmed", "./batteries-trimmed"))}'''),
    ("Files", '''<p>Starting from the file that holds the theorem, <code>trim</code> follows every import. Files that it never reaches are left out. Patches keep the original files in place.</p>'''),
    ("Declarations", '''<p>Inside the remaining files, it removes the definitions and lemmas that neither the theorems nor the remaining code use. One Lean definition can create several hidden helpers, so <code>trim</code> looks for uses of those too.</p>
    <p>Some uses are hard to see, such as notation. If a group of removals breaks the build, <code>trim</code> splits the group and tries smaller ones.</p>'''),
    ("Checking the result", f'''<p>The result has to build with exactly the planned removals. Lean’s kernel then <a href="pins.html">checks the proofs again</a>. The tool also confirms that the statements haven’t changed and that no new axioms appear.</p>
    <p>For patches, it applies the whole set to a clean copy of your project and checks that.</p>
    <p>{cite("Technical details ↗", "docs/METHOD.md")}</p>{action("guarantees", "Checks and exceptions")}''')
])

article("limits", "Limits",
        "<code>trim</code> only deletes. It never rewrites a proof to need less, and it can leave some unused code behind.", [
    ("What it always keeps", '''<p>The theorems you name, the names in your keep file and everything they depend on. It also keeps syntax it doesn’t recognize, and it’s cautious with instances, attributes and code that runs at startup.</p>''' + action("configuration", "How to write a keep file")),
    ("Other packages", '''<p>The check on definitions covers your own project. For Mathlib and other dependencies, it relies on the exact version your project pins. The axiom check does follow proofs into other packages.</p>''' + action("guarantees", "Definition and proof checks")),
    ("Lean versions", f'''<p>It works with Lean {pin_list}. If your <code>lean-toolchain</code> file names another version, it stops before it copies anything.</p>''' + action("pins", "Supported Lean versions")),
    ("Time, memory and disk", f'''<p>Expect minutes for a small project and hours for a large one. Keep at least 15 GB of disk space free, and more for a large project. See the {cite("disk rules", "docs/METHOD.md#bounded-disk-use")} before a long run.</p>
    <aside>If time runs short, <code>trim</code> may leave out some removals so that it can finish the final checks. You could end up with no changes at all.</aside>'''),
    ("Code you don’t trust", '''<p>Building a Lean project can run its code. Only use <code>trim</code> on projects you trust. For anything else, set up an isolated machine first and get the statement from a separate source.</p>''' + action("verify", "Review a submission"))
])

install_help = setup + " &&\nproof-reducer --help"
trim_build = trim + " &&\n(cd ./trimmed && lake build)"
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
    {action("reference", "All commands")}''')
])

article("configuration", "Configuration",
        "Pass options on the command line. If you need to preserve additional declarations, list them in a text file and give its path to <code>--keep</code>.", [
    ("Redundant imports", "<p>Add <code>--trim-imports</code> to remove imports that another import already provides. The whole project is checked afterwards. See the <a href='trim.html#trim-imports'>option</a>.</p>"),
    ("Multiple theorems", f'''<p>Repeat <code>--target</code> for each theorem. If the Lean package is in a subdirectory, pass its path with <code>--subdir</code>. For a Git URL, append <code>@</code> and the commit hash in hexadecimal.</p>
    {code(trim.replace("--out ./trimmed", "--target Namespace.other --out ./both"))}
    <p>Replace both example names with declarations in your project.</p>'''),
    ("The keep file", f'''<p>Write one fully qualified declaration name per line. Blank lines and comments beginning with <code>#</code> are allowed. The tool keeps each declaration and its compiled dependencies. An unknown name stops the run.</p>
    {code(keep_example, "keep.txt")}
    {code(trim + " --keep ./keep.txt")}'''),
    ("Time, memory and disk", f'''<p>The time limit is {cite(hours, "stage1/v01.py")} unless you change it. The number of jobs and the memory limit depend on your machine.</p>
    <p>To leave room for other work, or if a run stops because it needs too much memory, lower them.</p>
    {code(trim + " --jobs 2 --memory-gib 8")}
    <p>To save time across runs, give each one the same <code>--cache-dir</code>. See <a href="trim.html#speed-and-limits">all the limits</a> and their defaults.</p>'''),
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
    "0.9.0": "Cuts much more unused code, supports six more Lean versions, uses the whole machine by default, and needs far less memory and disk space.",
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
    updates.append((link(REPO + "/tree/v" + ver, "v" + ver),
                    f'<p>{summaries[ver]}</p><p>{link(REPO + "/releases/tag/v" + ver, "Release notes ↗") if ver != "0.1.0" else cite("Changelog ↗", "CHANGELOG.md")}</p>'))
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
