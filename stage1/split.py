"""Split connector files so that a module stops importing what it never uses.

A connector file holds only short linking theorems and writes every name in full.
Importing one pulls in everything that any of its theorems needs. This module moves the
theorems that a target reaches into new files with only the imports they need. The old
files import the new ones.

It reads source text and builds nothing. The result is a proposal for Lean to check.
"""
from . import messages
import collections
import re
import subprocess
import tempfile
from pathlib import Path

WORD = r"(?:[^\W\d][\w'!?₀-₉ₐ-ₜᵢⱼ]*|«[^»]*»)"
NAME = re.compile(WORD + r"(?:\." + WORD + r")*")
IMPORT = re.compile(r"^[ \t]*((?:public |private |meta )*)import (?:all )?(\S+)[ \t]*$", re.M)
KINDS = ("theorem", "lemma", "def", "abbrev", "structure", "class inductive", "class",
         "inductive", "instance", "opaque", "alias", "irreducible_def", "axiom")
MODIFIERS = (r"(?:(?:private|protected|noncomputable|public|nonrec|unsafe|partial|local|"
             r"scoped|meta)\s+)*")
COMMAND = re.compile(
    r"^[ \t]*(?:(?:set_option\s+\S+\s+\S+|open\s+[^\n]*?|omit\s+[^\n]*?|include\s+[^\n]*?)"
    r"\s+in\s+)*(?:@\[[^\]]*\]\s*)*" + MODIFIERS +
    r"(?P<kind>section|namespace|end|open|" + "|".join(KINDS) + r")\b[ \t]*"
    r"(?:(?<!section)(?<!end)\n)?[ \t]*(?P<rest>[^\n]*)", re.M)
# Anything here means that a file is not a plain connector.
NOT_CONNECTOR = re.compile(
    r"^[ \t]*(?:@\[|(?:local |scoped |private |protected |noncomputable )*"
    r"(?:namespace|open|variable|universe|local|scoped|notation|macro|syntax|elab|attribute|"
    r"set_option|include|omit|def|abbrev|structure|class|inductive|instance|opaque|alias|"
    r"axiom|irreducible_def|lemma|example|mutual|run_cmd|initialize|simproc)\b)", re.M)


def blank_comments(text):
    """Replace comments with spaces, so that positions still match the original."""
    text = re.sub(r"/-.*?-/", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    return re.sub(r"--[^\n]*", lambda m: " " * len(m[0]), text)


def leading_name(text):
    m = NAME.match(text)
    return m[0] if m else ""


class Project:
    def __init__(self, root, target):
        self.root, self.target = Path(root), target
        self.raw, self.text, self.imports = {}, {}, {}
        todo = [target]
        while todo:
            module = todo.pop()
            path = self.root / (module.replace(".", "/") + ".lean")
            if module in self.raw or not path.is_file():
                continue
            self.raw[module] = path.read_text(encoding="utf-8")
            self.text[module] = blank_comments(self.raw[module])
            self.imports[module] = [(name, mods.split())
                                    for mods, name in IMPORT.findall(self.text[module])]
            todo += [name for name, _ in self.imports[module]]
        if target not in self.raw:
            raise ValueError(f"module {target} not found under {root}")
        self.owners = collections.defaultdict(set)  # declaration -> modules that declare it
        self.links = {}                             # connector theorem -> its file
        self.connectors = {}                        # file -> ([(theorem, start, end)], end)
        self.reexports = {}
        for module in self.raw:
            self.index(module)
        self.by_last = collections.defaultdict(set)
        for name in self.links:
            self.by_last[name.rpartition(".")[2]].add(name)

    def index(self, module):
        text = self.text[module]
        commands = list(COMMAND.finditer(text))
        declared = [c for c in commands if c["kind"] in KINDS]
        local = [name for name, _ in self.imports[module] if name in self.raw]
        starts = [m.start() for m in re.finditer(r"^theorem\s", text, re.M)]
        if (len(local) > 1 and len(declared) > 1 and len(starts) == len(declared)
                and all(c["kind"] == "theorem" for c in declared)
                and not NOT_CONNECTOR.search(text)):
            tail = re.search(r"^end\b", text[starts[-1]:], re.M)
            stop = starts[-1] + tail.start() if tail else len(text)
            rows = [(leading_name(text[a:].split(None, 1)[1]), a, b)
                    for a, b in zip(starts, starts[1:] + [stop])]
            self.connectors[module] = (rows, stop)
            for name, _, _ in rows:
                self.links[name] = module
        stack = []
        for c in commands:
            if c["kind"] == "section":
                stack.append("")
            elif c["kind"] == "namespace":
                stack.append(leading_name(c["rest"]))
            elif c["kind"] == "end":
                if stack:
                    stack.pop()
            elif c["kind"] != "open":
                name = leading_name(c["rest"])
                if name.startswith("_root_."):
                    self.owners[name[7:]].add(module)
                elif name:
                    self.owners[".".join([s for s in stack if s] + [name])].add(module)

    def reexported(self, module):
        """The module and everything it imports publicly."""
        if module not in self.reexports:
            seen, todo = set(), [module]
            while todo:
                m = todo.pop()
                if m not in seen:
                    seen.add(m)
                    todo += [n for n, mods in self.imports.get(m, ()) if "public" in mods]
            self.reexports[module] = seen
        return self.reexports[module]

    def scopes(self, module):
        """Namespaces that a short name in this file could belong to."""
        spaces, stack, opened = {""}, [], set()
        for c in COMMAND.finditer(self.text[module]):
            if c["kind"] == "namespace":
                stack.append(leading_name(c["rest"]))
                parts = ".".join(s for s in stack if s).split(".")
                spaces |= {".".join(parts[:i]) for i in range(1, len(parts) + 1)}
            elif c["kind"] == "section":
                stack.append("")
            elif c["kind"] == "end":
                if stack:
                    stack.pop()
            elif c["kind"] == "open":
                words = re.split(r"\bin\b|\(", c["rest"])[0].split()
                opened |= {w for w in words if re.match(r"[A-Za-z_]", w)}
        return spaces | {f"{s}.{o}" if s else o for s in spaces for o in opened}

    def links_used_by(self, module):
        """Connector theorems that an ordinary file mentions."""
        scopes, used = None, set()
        for token in set(NAME.findall(self.text[module])):
            for name in self.by_last.get(token.rpartition(".")[2], ()):
                if name == token:
                    used.add(name)
                elif name.endswith("." + token):
                    scopes = self.scopes(module) if scopes is None else scopes
                    if name[:-len(token) - 1] in scopes:
                        used.add(name)
        return used

    def reduce(self):
        """Follow references outward from the target."""
        self.kept = collections.defaultdict(set)     # connector -> theorems to keep
        self.needed = collections.defaultdict(set)   # connector -> imports to keep
        self.modules, self.unresolved = set(), []
        self.todo, seen = [("module", self.target)], set()
        prefix = self.target.split(".")[0] + "."
        while self.todo:
            item = self.todo.pop()
            if item in seen:
                continue
            seen.add(item)
            kind, name = item
            if kind == "module":
                if name not in self.raw:
                    continue
                self.modules.add(name)
                if name not in self.connectors:
                    self.todo += [("module", n) for n, _ in self.imports[name]]
                    self.todo += [("link", n) for n in sorted(self.links_used_by(name))]
                continue
            home = self.links[name]
            self.modules.add(home)
            self.kept[home].add(name)
            start, end = next((a, b) for n, a, b in self.connectors[home][0] if n == name)
            block = self.text[home][start:end]
            cut = block.find(":=")
            for in_statement, part in ((True, block[:cut]), (False, block[cut:])):
                for token in sorted(set(NAME.findall(part))):
                    self.follow(home, name, token, in_statement, prefix)
        return self

    def follow(self, home, name, token, in_statement, prefix):
        parts = token.split(".")
        for i in range(len(parts), 0, -1):
            found = ".".join(parts[:i])
            if found == name:
                return
            if found in self.links:
                self.todo.append(("link", found))
                if self.links[found] != home:
                    self.need(home, {self.links[found]}, in_statement)
                return
            if found in self.owners:
                if "." in found:
                    self.need(home, self.owners[found], in_statement)
                return
        if token.startswith(prefix):
            self.unresolved.append((name, token))

    def need(self, home, owners, in_statement):
        """Keep one import of this connector that provides any of the owners."""
        if home in owners:
            return
        public = {n for n, mods in self.imports[home] if "public" in mods}
        provides = lambda n: n in owners or (n not in self.connectors
                                             and bool(owners & self.reexported(n)))
        if any(provides(n) and (not in_statement or n in public) for n in self.needed[home]):
            return
        options = [(in_statement and n not in public, n not in owners,
                    len(self.reexported(n)), n)
                   for n, _ in self.imports[home] if provides(n)]
        if not options:
            self.unresolved.append((home, min(owners)))
            return
        choice = min(options)[-1]
        self.needed[home].add(choice)
        self.todo.append(("module", choice))

    def reduced(self, module):
        """A file's new text: unchanged, or a connector with only what is needed."""
        if module not in self.connectors:
            return self.raw[module]
        rows, stop = self.connectors[module]
        raw = self.raw[module]
        header = []
        for line in raw[:rows[0][1]].splitlines(keepends=True):
            m = IMPORT.match(line)
            if m and m[2] in self.raw and m[2] not in self.needed[module]:
                continue
            header.append(line)
        return ("".join(header)
                + "".join(raw[a:b] for n, a, b in rows if n in self.kept[module])
                + raw[stop:])

    def split(self, suffix):
        """Yield (module, text) for each new or changed file."""
        new = {c: f"{c}.{suffix}" for c in self.connectors if self.kept.get(c)}
        for module in sorted(new.values()):
            if (self.root / (module.replace(".", "/") + ".lean")).exists():
                raise ValueError(f"{module} already exists. Choose another --name.")
        redirect = lambda text: IMPORT.sub(
            lambda m: m[0].replace(m[2], new[m[2]]) if m[2] in new else m[0], text)
        for module in sorted(new):
            yield new[module], redirect(self.reduced(module))
            rows, stop = self.connectors[module]
            raw = self.raw[module]
            header = raw[:rows[0][1]]
            at = IMPORT.search(self.text[module]).start()
            rest = "".join(raw[a:b] for n, a, b in rows if n not in self.kept[module])
            is_module = re.search(r"^module\b", self.text[module], re.M)
            line = f"{'public ' if is_module else ''}import {new[module]}\n"
            yield module, header[:at] + line + header[at:] + rest + raw[stop:]
        for module in sorted(self.modules - set(self.connectors)):
            if any(n in new for n, _ in self.imports[module]):
                yield module, redirect(self.raw[module])


def git_patch(project, suffix):
    """A patch that applies from the root of the project's Git repository."""
    prefix = subprocess.run(
        ["git", "-C", str(project.root), "rev-parse", "--show-prefix"],
        check=True, capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        for module, text in project.split(suffix):
            relative = prefix + module.replace(".", "/") + ".lean"
            versions = [("b", text)]
            if module in project.raw:
                versions.append(("a", project.raw[module]))
            for side, content in versions:
                path = Path(tmp, side, relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8", newline="")
        Path(tmp, "a").mkdir(exist_ok=True)
        done = subprocess.run(
            ["git", "-c", "core.quotePath=false", "diff", "--no-index", "--no-prefix",
             "--no-color", "--no-ext-diff", "--no-renames", "a", "b"],
            cwd=tmp, capture_output=True)
        if done.returncode not in (0, 1):
            raise ValueError(done.stderr.decode(errors="replace").strip())
        return done.stdout


def main(argv=None):
    parser = messages.Parser(
        prog="proof-reducer split",
        description="Cut the files that one module needs, without building the project.",
        epilog="The result is a proposal. Apply the patch, build the module and check "
               "its statement and axioms with Lean.")
    parser.add_argument("project", type=Path, help="local Lake project directory")
    parser.add_argument("--module", required=True,
                        help="module that holds the theorem you want, such as Foo.Main")
    parser.add_argument("--patch", type=Path, metavar="FILE",
                        help="write a Git patch. Without it, only show the savings")
    parser.add_argument("--name", default="Core",
                        help="name of the new file under each connector (default: Core)")
    args = parser.parse_args(argv)
    if not re.fullmatch(WORD, args.name):
        parser.error("--name must be a single Lean name")
    if args.patch and args.patch.exists():
        parser.error(f"{args.patch} already exists")
    try:
        project = Project(args.project, args.module).reduce()
        kept = sum(1 for names in project.kept.values() if names)
        lines = lambda text: text.count("\n")
        print(f"Project files imported: {len(project.raw):,} -> {len(project.modules):,}")
        print(f"Lines: {sum(map(lines, project.raw.values())):,} -> "
              f"{sum(lines(project.reduced(m)) for m in project.modules):,}")
        print(f"Connector files: {len(project.connectors)} found, {kept} still needed")
        for where, what in project.unresolved:
            print(f"warning: couldn't find {what}, used in {where}. "
                  "You may need to add an import.")
        if len(project.modules) == len(project.raw):
            print("Splitting wouldn't remove any files.")
            return 0
        if args.patch:
            args.patch.write_bytes(git_patch(project, args.name))
            print(f"Wrote {args.patch}. Nothing has been built or checked. "
                  f"Apply it, then run: lake build {args.module}")
    except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", None) or error
        hint = "Check the project folder and --module name, or choose an unused --name."
        parser.exit(1, messages.Message("split-input", str(detail).strip(), hint).render()+"\n")
    except Exception as error:
        parser.exit(1, messages.bug(error,"splitting files").render()+"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
