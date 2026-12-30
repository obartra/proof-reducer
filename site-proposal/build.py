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
REV = "fd97e177a3facb39e4ac25b51b335f04a1d444e4"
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


def cite(label, path=None):
    path = path or "README.md#" + match(r"^## (Install.*)$", md).lower().replace(" ", "-")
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
report, = re.findall(r"^proof-reducer report \./project .+$", examples, re.M)
trim, patch = re.findall(r"^proof-reducer trim \./project .+$", examples, re.M)
# The example in the 0.9.0 README fails. This one works in 0.9.0 and later.
batteries = match(r"^(proof-reducer trim https://github.com/leanprover-community/batteries.git@.+)",
                  (ROOT / "README.md").read_text(encoding="utf-8").replace("\\\n", " "))
batteries = re.sub(r" +--target ", lambda _: " \\\n  --target ", batteries, count=1)
fast = report.replace("./project", "./already-built-project") + " --fast"
setup = match(r"```sh\n((?:(?!```)[\s\S])+?) &&\nproof-reducer --help", md)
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
        "The first build shows what your theorems use. Later builds test which changes Lean will accept.", [
    ("What happens during a run", f'''<p><code>trim</code> works on its own copy. It builds that copy and records the exact statement of each theorem before it removes anything. Downloading the compiler and building dependencies can take much of the first run.</p>
    <p>Look over a project before you run this on it. Building a Lean project can run its code.</p>
    {code(batteries)}'''),
    ("Follow imports from your theorems", '''<p>Starting from the file that holds the theorem, <code>trim</code> follows every import. Files that it never reaches are left out. Patches keep the original files in place.</p>'''),
    ("Try removing unused code", '''<p>Inside the remaining files, it tries removing the definitions and lemmas that neither the theorems nor the remaining code use. One Lean definition can create several hidden helpers, so <code>trim</code> looks for uses of those too.</p>
    <p>Some uses are hard to see, such as notation. If a group of removals breaks the build, <code>trim</code> splits the group and tries smaller ones. These repeated builds can take time even when few lines change.</p>'''),
    ("Check the finished project", f'''<p>The result has to build with exactly the planned removals. Lean’s kernel then <a href="pins.html">checks the proofs again</a>. The tool also confirms that each target has the same compiled statement and uses only allowed axioms.</p>
    <p>For patches, it applies the whole set to a clean copy of your project and checks that.</p>
    <p>{cite("Technical details ↗", "docs/METHOD.md")}</p>{action("guarantees", "Checks and exceptions")}''')
])

article("limits", "Limits",
        "<code>trim</code> only deletes. It never rewrites a proof to need less, and it can leave some unused code behind.", [
    ("What it always keeps", '''<p>The theorems you name, the names in your keep file and everything they depend on. It also keeps syntax it doesn’t recognize, and it’s cautious with instances, attributes and code that runs at startup.</p>''' + action("configuration", "How to write a keep file")),
    ("Other packages", '''<p>The check on definitions covers your own project. For Mathlib and other dependencies, it relies on the exact version your project specifies. The axiom check does follow proofs into other packages.</p>''' + action("guarantees", "Definition and proof checks")),
    ("Lean versions", f'''<p>It works with Lean {pin_list}. If your <code>lean-toolchain</code> file names another version, it stops before it copies anything.</p>''' + action("pins", "Supported Lean versions")),
    ("Time, memory and disk", f'''<p>Expect minutes for a small project and hours for a large one. Keep at least 15 GB of disk space free, and more for a large project. See the {cite("disk rules", "docs/METHOD.md#bounded-disk-use")} before a long run.</p>
    <aside>If time runs short, <code>trim</code> may leave out some removals so that it can finish the final checks. You could end up with no changes at all.</aside>'''),
    ("Code you don’t trust", '''<p>Building a Lean project can run its code. Only use <code>trim</code> on projects you trust. For anything else, set up an isolated machine first and get the statement from a separate source.</p>''' + action("verify", "Review a submission"))
])

install_help = setup + " &&\nproof-reducer --help"
install_uv = f"uv tool install git+{REPO}@v{version} &&\nproof-reducer --help"
keep_example = "# Replace these examples with existing names\nNamespace.publicLemma\nNamespace.publicDef"

article("docs", "Quickstart",
        "Try <code>trim</code> on a theorem from Batteries. Then use it on your own project without changing your checkout.", [
    ("What you’ll need", f'''<p>Use macOS or Linux, {cite(python_version)}, Git, curl and tar with zstd support. Compare your project’s <code>lean-toolchain</code> with the {link("pins.html", "supported versions")}.</p>
    <aside>Only build a project you trust. Lake hooks can execute code on your machine. Check the {link("limits.html", "memory and disk requirements")} before starting.</aside>'''),
    ("Install", f'''<p>With {link("https://docs.astral.sh/uv/getting-started/installation/", "uv")}, one command installs {link(REPO + "/releases/tag/v" + version, "v" + version)}. If you don’t have a suitable Python, uv downloads one.</p>
    {code(install_uv)}
    <h3 id="install-in-a-virtual-environment">Without uv</h3>
    <p>Choose a directory where <code>.venv</code> and <code>proof-reducer</code> don’t already exist. If installation succeeds, continue in the same shell.</p>
    {code(install_help)}'''),
    ("Try it on Batteries", f'''<p>You don’t need a local project. Review the {link("https://github.com/leanprover-community/batteries/tree/" + batteries.split("@")[1].split()[0], "Batteries source")} first. Run this in the same shell with an unused output path.</p>
    {code(batteries)}
    <p>This keeps <code>Nat.bisect_true</code>, which says that a bisection search ends at a number that passes the test. It took about a minute on a 2-core machine, after downloading the compiler. At the end you’ll see:</p>
    {code("kernel tier passed: /home/you/batteries-trimmed\nReport: /home/you/batteries-trimmed.proof-reducer/report.md", "Output")}
    <p>The original has 270 files and 20,548 lines of code. The result has 3 files and 78 lines.</p>
    <p><code>kernel tier passed</code> means Lean’s kernel rechecked the proof. The tool also checked that <code>Nat.bisect_true</code> still has exactly the same statement and uses only allowed axioms.</p>
    <p>Open <code>./batteries-trimmed</code> to see the smaller project. It’s a link into <code>./batteries-trimmed.proof-reducer</code>. That folder holds the project and the run’s report, <code>report.md</code>. Deleting it breaks the link.</p>'''),
    ("Find the name Lean uses", '''<p>Look for the theorem in its source file. If you see <code>theorem main</code> inside <code>namespace Namespace</code>, the full name is <code>Namespace.main</code>. After the namespace ends, try <code>#check Namespace.main</code> in your Lean editor. If Lean shows the expected statement, use that name.</p>
    <p>Repeat <code>--target</code> for every result you need. <a href="extract.html#targets">Which results should I keep?</a></p>'''),
    ("Trim your project", f'''<p>Replace <code>./project</code> with your Lake project directory and <code>Namespace.main</code> with the full name. Choose a fresh output path.</p>
    {code(trim)}
    <p>Open <code>./trimmed</code> and keep <code>./trimmed.proof-reducer</code> beside it. Before sharing, copy the source and project configuration into a clean directory and build there. The folder with the report can contain private inputs and caches.</p>
    <p>See also {link("review.html", "report")} for a list of possible deletions. You can skip that step.</p>
    {action("verify", "Recheck the result")}''')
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
    <p>Lower <code>--jobs</code> to run fewer tasks at once. Set <code>--memory-gib</code> to limit how much memory the run may use.</p>
    {code(trim + " --jobs 2 --memory-gib 8")}
    <p>To save time across runs, give each one the same <code>--cache-dir</code>. See <a href="trim.html#speed-and-limits">all the limits</a> and their defaults.</p>'''),
    ("Interrupted runs", f'''<p>Keep <code>&lt;out&gt;.proof-reducer</code>. Its <code>checkpoint.json</code> file tells the tool where to continue. Repeat the original command with <code>--resume</code> and the same <code>--out</code> path, even if the output symlink doesn’t exist yet. For the keep-file example, run</p>
    {code(trim + " --keep ./keep.txt --resume")}
    <p>If you’ve changed the source, options or saved files, the checkpoint may no longer match. Start a new run in a different output directory.</p>
    {action("limits", "Resource limits")}''')
])

gate = read("docs/GATE.md")
fixtures = re.findall(r"4\.\d+\.\d+", match(r"Public fixtures exercise full tier on (.*)", gate))
pin_rows = [[cite(pin), "Candidate" if "-rc" in pin else "Stable",
             "Root modules and fresh replay" if pin.startswith(("4.32.", "4.33.", "4.34.")) else "Target export",
             cite("Passes", "docs/GATE.md") if pin in fixtures else "None listed"] for pin in pins]
fresh_scope = "Lean checks declarations in the selected project modules. A separate <code>leanchecker --fresh</code> run then rechecks each target module and everything it imports, including Lean’s core library."
article("pins", "Supported Lean versions",
        "Use the exact version listed in your project’s <code>lean-toolchain</code> file. A release candidate and the final release count as different versions.", [
    ("Finding your version", f'''<p>Run this in the root of your Lean project.</p>
    {code("cat lean-toolchain")}
    <p>For example, <code>leanprover/lean4:v{pins[-2]}</code> selects the exact version after the <code>v</code>. If your version isn’t listed below, the tool stops before copying or building the project.</p>'''),
    ("Version table", f'''<p><code>report</code> and <code>trim</code> support every version below. The last column identifies the versions with a passing Comparator example in this repository.</p>
    {table("Supported Lean versions", ["Lean", "Channel", "Stock replay", "Comparator test"], pin_rows)}
    <p><strong>Root modules and fresh replay.</strong> {fresh_scope}</p>
    <p><strong>Target export.</strong> Lean checks the exported target declarations and the dependencies included in that export. Other declarations in those modules may be absent.</p>
    <p>On versions that use target exports, <a href="verify.html">run a separate fresh replay</a> of each target module to check its full import closure.</p>
    <p>{cite("Compiler specifications ↗", "stage1/adapter.py")} · {cite("Verification policy ↗", "docs/GATE.md")}</p>'''),
    ("What to include with a proof", '''<p>Include the exact compiler and dependency revisions along with the original statements. If you ran Comparator independently, include its result and the trusted statement you used.</p>''' + action("verify", "Check the result"))
])

# Version headings come from the changelog. Write a user-facing summary for each.
entries = re.findall(r"^## (\d+\.\d+\.\d+)\b", changes, re.M)
if reviewed not in entries:
    entries.insert(0, reviewed)
summaries = {
    "0.10.1": "Runs with no options in a project with one Comparator file, installs with one uv command, and has a guide for people who use lean-strip.",
    "0.10.0": "Does the same checks in much less time, adds a quick mode, removes empty files and more unused lemmas, and supports more Lean versions.",
    "0.9.0": "Cuts much more unused code, supports six more Lean versions, uses the whole machine by default, and needs far less memory and disk space.",
    "0.8.1": "Fixes two false rejections in <code>trim</code> on projects that unfold definitions from other modules.",
    "0.8.0": "Adds <code>split</code>, which cuts the files that one module imports without building the project.",
    "0.7.1": "Adds <code>--lake-update</code> for projects whose <code>lake update</code> hook patches their dependencies.",
    "0.7.0": "Corrects the target statement check, which now compares complete compiled types. Lean 4.33 and 4.34 runs also replay every import of the target modules. Use this release or later to check statements.",
    "0.6.0": "Patch output now defaults to <code>cleanup</code>. Use <code>--profile extract</code> for broader removal. Certificate verification is experimental.",
    "0.5.1": "Use <code>trim --trim-imports</code> to remove redundant direct imports after declaration selection. The full result must pass the final checks.",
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
