"""Version-pinned Lean and Comparator adapters."""

from collections import defaultdict
from functools import partial
from pathlib import Path
import glob
import hashlib
import json
import os
import platform
import re
import shutil
import threading
import tomllib

from .core import original_offsets, read_sources
from .runtime import BudgetExceeded, CommandFailed, MemoryExceeded, atomic, sha, together
from .stream import build_cone


PIN = "leanprover/lean4:v4.35.0"
PIN434RC2 = "leanprover/lean4:v4.34.0-rc2"
PIN434 = "leanprover/lean4:v4.34.1"
PIN433 = "leanprover/lean4:v4.33.1"
PIN433RC2 = "leanprover/lean4:v4.33.0-rc2"
PIN4330 = "leanprover/lean4:v4.33.0"
COMPARATOR434_REV = "d03acab154d269c06e60e4de7e4cc85deebff94b"
EXPORT434_REV = "076e8e57707e813375e8f9da8bf989799ace9680"
PATHS = threading.Lock()
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
HELPER = Path(__file__).with_name("Native.lean")
NAME = re.compile(r"[\w'!?]+(?:\.[\w'!?]+)*")
# Exact primitiveTargets/builtinTargets from Lake/CLI/Check.lean at the 4.35 pin.
# Stock Comparator compares these even when a small target proof never uses them.
COMPARATOR_PRIMITIVES = [
    "Nat.add", "Nat.sub", "Nat.mul", "Nat.pow", "Nat.gcd", "Nat.div", "Nat.mod",
    "Nat.beq", "Nat.ble", "Nat.land", "Nat.lor", "Nat.xor", "Nat.shiftLeft", "Nat.shiftRight",
    "String.ofList", "Char.ofNat", "List", "eagerReduce", "Nat", "String", "String.mk",
    "Char", "optParam", "autoParam", "semiOutParam", "outParam",
    "Quot", "Quot.mk", "Quot.lift", "Quot.ind",
]


def export_targets(names, definitions=()):
    return list(dict.fromkeys([*names, *definitions, *sorted(AXIOMS), *COMPARATOR_PRIMITIVES]))


def challenge_modules(project, config=None):
    """Discover isolation boundaries independently of Comparator target coverage."""
    modules = set()
    solutions = set()
    specs = [config] if config else []
    for path in sorted(project.glob("comparator*.json")):
        if path.name == "comparator.json" or path.name.startswith("comparator-"):
            spec = json.loads(path.read_text())
            if isinstance(spec, dict) and "challenge_module" in spec:
                specs.append(spec)
    # A collection of proofs keeps one file per entry in subfolders. These only
    # say which modules state the same results again, so skip any odd ones.
    nested = []
    for path in comparator_files(project):
        if path.parent != project:
            try:
                spec = json.loads(path.read_text())
                pair = [spec["challenge_module"], spec["solution_module"]]
                if all(isinstance(m, str) and NAME.fullmatch(m) for m in pair):
                    nested.append(pair)
            except (OSError, ValueError, KeyError, TypeError):
                continue
    for spec in specs:
        challenge, solution = spec.get("challenge_module"), spec.get("solution_module")
        if not all(isinstance(m, str) and NAME.fullmatch(m) for m in (challenge, solution) if m is not None) or challenge is None:
            raise ValueError("invalid Comparator module name")
        modules.add(challenge)
        if solution is not None:
            solutions.add(solution)
    if modules & solutions:
        raise ValueError("Comparator challenge also registered as a solution")
    solutions |= {solution for _, solution in nested}
    return modules | {challenge for challenge, _ in nested} - solutions


def comparator_files(project):
    """Comparator files in the project, without its dependencies and hidden folders."""
    found = []
    for folder, names, files in os.walk(project):
        names[:] = sorted(n for n in names if not n.startswith(".") and n != "lake-packages")
        found += [Path(folder)/n for n in sorted(files)
                  if n == "comparator.json" or n.startswith("comparator-") and n.endswith(".json")]
    return found


def solution_modules(project, targets):
    """Solution modules of the Comparator files whose results are all targets.

    The module may only import the files that prove the results. Without it,
    the project's own Comparator file would stop working.
    """
    return set(solution_targets(project, targets))


def solution_targets(project, targets):
    """The same modules, with the results that each file lists."""
    found = defaultdict(set)
    for path in comparator_files(project):
        try:
            spec = json.loads(path.read_text())
            names = {*spec.get("theorem_names", []), *spec.get("definition_names", [])}
            if names and names <= set(targets) and isinstance(spec["solution_module"], str):
                found[spec["solution_module"]] |= names
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return found


def named_targets(raw, project):
    """Replace the path of a Comparator file with the results that it lists."""
    if not raw.endswith(".json"):
        return [raw]
    places = [Path(raw).expanduser(), Path(project).expanduser()/raw]
    path = next((p for p in places if p.is_file()), None)
    if path is None:
        if "/" not in raw:
            return [raw]  # A Lean name can end in .json.
        raise ValueError(f"Comparator file not found: {raw}")
    try:
        spec = json.loads(path.read_text())
        names = [*spec.get("theorem_names", []), *spec.get("definition_names", [])]
    except (ValueError, AttributeError, TypeError) as error:
        raise ValueError(f"could not read the Comparator file {raw}: {error}") from error
    if not names or not all(isinstance(n, str) and NAME.fullmatch(n) for n in names):
        raise ValueError(f"the Comparator file {raw} lists no results")
    return names


def comparator_configs(project):
    """Every Comparator file in a project, whatever it's called.

    Like comparator_files, but it also finds JSON files with other names that
    give both a solution and a challenge module.
    """
    found = comparator_files(project)
    for folder, names, files in os.walk(project):
        names[:] = sorted(n for n in names if not n.startswith(".") and n != "lake-packages")
        for path in (Path(folder)/n for n in sorted(files) if n.endswith(".json")):
            try:
                if path in found or path.stat().st_size > 1_000_000:
                    continue
                spec = json.loads(path.read_text())
            except (OSError, ValueError, RecursionError):
                continue
            if isinstance(spec, dict) and {"solution_module", "challenge_module"} <= spec.keys():
                found.append(path)
    return found


def chosen_targets(args):
    """The names to keep. Without any, use the project's only Comparator file."""
    project = Path(args.project).expanduser()
    root = project/(args.subdir or "")
    raw = list(args.target or [])
    for file in args.comparator or []:
        path = next((p for p in (Path(file).expanduser(), root/file, project/file) if p.is_file()), None)
        if path is None:
            raise ValueError(f"Comparator file not found: {file}")
        if path.suffix != ".json":
            raise ValueError(f"the Comparator file {file} must end in .json")
        raw.append(str(path.resolve()))
    if raw:
        return list(dict.fromkeys(name for r in raw for name in named_targets(r, args.project)))
    if not project.is_dir():
        if re.match(r"[\w+.-]+://|[^/]+@[^/]+:", args.project):
            raise ValueError("a Git address needs --target. Give the full name of each theorem to keep")
        raise ValueError(f"the folder {args.project} does not exist")
    files = comparator_configs(root)
    names = [str(p.relative_to(root)) for p in files]
    if not files:
        raise ValueError("no --target, and this project has no Comparator file. Give the full name of each theorem to "
                         "keep, for example --target Demo.main")
    if len(files) > 1:
        more = f" and {len(files) - 5} more" if len(files) > 5 else ""
        raise ValueError(f"this project has {len(files)} Comparator files: {', '.join(names[:5])}{more}. "
                         f"Choose one, for example --comparator {names[0]}")
    targets = list(dict.fromkeys(named_targets(str(files[0].resolve()), args.project)))
    args.found_targets = (names[0], targets)
    return targets


def target_spec(raw, project):
    path = Path(raw)
    if path.suffix == ".json":
        spec = json.loads(path.read_text())
        names = spec["theorem_names"]
        if (not spec.get("challenge_module") or not spec.get("solution_module")
                or set(spec.get("permitted_axioms", ())) - AXIOMS):
            raise ValueError("invalid Comparator challenge configuration or extra permitted axioms")
    else:
        names = [name for name in re.split(r"[,\s]+", raw) if name]
        spec = None
        default = project / "comparator.json"
        if default.is_file():
            candidate = json.loads(default.read_text())
            if names and set(names) <= set(candidate.get("theorem_names", [])):
                if set(candidate.get("permitted_axioms", ())) - AXIOMS:
                    raise ValueError("project Comparator permits extra axioms")
                spec = {**candidate, "theorem_names": names}
    if not names or len(set(names)) != len(names) or not all(NAME.fullmatch(n) for n in names):
        raise ValueError("provide unique fully qualified theorem names")
    return names, spec


COMBINED = "ProofReducerTargets"
DEPENDENCIES = "ProofReducerDependencies"
RECORDED = "recorded stock leanchecker --fresh"
QUICK = "quick"


def fresh_command(argv, module, combines=None):
    """A stock fresh replay of one module: the project's own, or one that only imports the targets."""
    stock = ["leanchecker", "-v", "--fresh", module]
    if not combines:
        return argv == ["lake", "env", *stock]
    return (module in (COMBINED, DEPENDENCIES) and argv[:3] == ["lake", "env", "env"] and argv[3].startswith("LEAN_PATH=")
            and argv[4:] == stock)


def recorded_closure(row, module):
    """The import closure that Lean reported for a single module, with its exact bytes."""
    raw = row.get("closure_json", "")
    witness = row.get("closure_receipt", {})
    if (witness.get("exit_code") != 0 or witness.get("module") != module
            or witness.get("evidence_sha256") != hashlib.sha256(raw.encode()).hexdigest()):
        raise ValueError(f"invalid compiled closure receipt for {module}")
    closure = json.loads(raw)
    if not isinstance(closure, list) or module not in closure:
        raise ValueError(f"compiled closure omitted replay root {module}")
    return set(closure)


def require_fresh_coverage(gate, pin, targets):
    if not replays_fresh(pin):
        return
    statements = gate["statements"]
    if set(statements) != set(targets) or not statements:
        raise ValueError("fresh replay target list differs")
    pending = {row["module"] for row in statements.values()}
    dependencies, own = set(), set()
    for row in gate["kernel_replay"]:
        if row["replay"]["exit_code"] == 0 and not row["replay"].get("stopped"):
            own.update(row.get("checked_modules", ()))
        if row.get("protocol") not in ("stock leanchecker --fresh", RECORDED):
            continue
        module, receipt = row["module"], row["replay"]
        if (receipt["exit_code"] == 0 and not receipt.get("stopped")
                and fresh_command(receipt["argv"], module, row.get("combines"))
                and row.get("marker") == f"replaying {module} with --fresh"):
            closure = recorded_closure(row, module)
            pending.difference_update(closure)
            if module == DEPENDENCIES:
                dependencies.update(closure)
    # A target is also covered if its dependencies had a fresh replay and this
    # gate replayed every other module that it imports.
    for row in gate["kernel_replay"]:
        for target in row.get("targets", ()) if row.get("module") == DEPENDENCIES else ():
            if recorded_closure(target, target["module"]) <= dependencies | own:
                pending.discard(target["module"])
    if pending:
        raise ValueError("missing stock fresh replay for " + ", ".join(sorted(pending))
                         + ". Run a new baseline with the current gate.")


def covering_prefixes(modules):
    """Leave out each module that another one covers by name: leanchecker A also replays A.B.

    It searches every compiled file again for each name, Mathlib's included.
    """
    names = set(modules)
    def covered(module):
        parts = module.split(".")
        return any(".".join(parts[:n]) in names for n in range(1, len(parts)))
    return sorted(m for m in names if not covered(m))


def drop_outdated(root, required, current):
    """Delete compiled files that are left over from modules that the project no longer has.

    `leanchecker A` also replays every compiled A.B that it finds. A removed
    module's proofs can use results that are gone too. Checks after this still
    compare what was replayed with every required module.
    """
    library = Path(root)/".lake/build/lib/lean"
    for module in required:
        folder = library.joinpath(*module.split("."))
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*.olean")):
            if ".".join(path.relative_to(library).with_suffix("").parts) not in current:
                for part in path.parent.glob(glob.escape(path.name) + "*"):
                    part.unlink()


def replayed_modules(log):
    """The modules that `leanchecker -v` reports in this log."""
    return sorted({line.removeprefix("replaying ").strip() for line in Path(log).read_text().splitlines()
                   if line.startswith("replaying ")})


def compiled_parts(search_path, module, suffixes):
    """The compiled files of a module, in the first folder of the path that has its package, as Lean looks."""
    package, *_ = module.split(".")
    for folder in filter(None, search_path.split(":")):
        folder = Path(folder)
        if (folder/package).is_dir() or (folder/(package + ".olean")).is_file():
            base = folder.joinpath(*module.split("."))
            parts = {s: p for s in suffixes if (p := base.with_name(base.name + s)).is_file()}
            if ".olean" in parts:
                return parts
            break
    raise ValueError(f"compiled module missing: {module}")


def replays_targets(rows, owners):
    """Whether these passed stock replays check every target and everything that it depends on."""
    rows = [row for row in rows or () if row.get("replay", {}).get("exit_code") == 0]
    # The replay of the dependencies lists modules here, which aren't targets.
    targets = {name for row in rows for name in row.get("targets", ()) if isinstance(name, str)}
    modules = {m for row in rows for m in row.get("checked_modules", ())}
    modules.update(m for row in rows if row.get("module") == COMBINED for m in row.get("combines", ()))
    return set(owners) <= targets or set(owners.values()) <= modules


def quote_module(name):
    """Spell a module name as Lean source, with guillemets where a part needs them."""
    return ".".join(p if re.fullmatch(r"[^\W\d][\w'!?]*", p) else f"«{p}»" for p in name.split("."))


def import_reader(paths):
    """Follow import lines in the project's own sources, reading each file once."""
    from .references import remove_lean_comments
    header = re.compile(r"^[ \t]*(?:public[ \t]+)?(?:meta[ \t]+)?import[ \t]+(?:all[ \t]+)?([^\s]+)", re.M)
    imports = {}
    def closure(module):
        seen, pending = set(), [module]
        while pending:
            name = pending.pop()
            if name not in imports:
                path = paths.get(name)
                text = remove_lean_comments(path.read_text()) if path and path.is_file() else ""
                imports[name] = [m.replace("«", "").replace("»", "") for m in header.findall(text)]
            new = set(imports[name]) - seen
            seen |= new
            pending += new
        return seen
    return closure


def source_closure(modules, paths):
    closure = import_reader(paths)
    return set().union(*(closure(m) for m in modules))


def needed_paths(modules, paths):
    """The files of these modules and of every project module that they import."""
    needed = set(modules) | source_closure(modules, paths)
    return {m: p for m, p in paths.items() if m in needed}


def covering_modules(wanted, paths):
    """Map each wanted module to another wanted one that imports it, if any.

    A wrong answer can't hide a target: the export fails if a name is missing.
    """
    closure = import_reader(paths)
    reach = {module: closure(module) for module in wanted}
    top = {m for m in wanted if not any(m in reach[n] for n in wanted if n != m)}
    return {m: min(n for n in top if m in reach[n]) for m in wanted if m not in top}


def fresh_replay_cost(rows):
    """Serial wall times add. Process-tree peaks do not."""
    receipts = [r["replay"] for r in rows if r.get("protocol") == "stock leanchecker --fresh"]
    if not receipts:
        return None
    return dict(modules=len(receipts),
                wall_seconds=sum(r["wall_seconds"] for r in receipts),
                peak_rss_bytes=max(r["peak_rss_bytes"] for r in receipts),
                peak_footprint_bytes=max(r["command_peak_memory_footprint_bytes"] for r in receipts) or None)


class Lean435:
    pin = PIN
    version = "4.35.0"
    commit = "eb6cafb7290e8bd5f2937522d8d804f58f02bafc"
    bundled_comparator = True  # Lake has shipped it since 4.35.

    def __init__(self, runner, config, targets, tier="auto", comparator_reason=None, nanoda=None):
        self.runner = runner
        self.config = config
        self.targets = targets
        self.evidence = runner.evidence
        self.serial = 0
        self.tier = tier
        self.comparator_reason = comparator_reason
        self.nanoda = nanoda
        self.fresh_kernel_replay = False

    def run(self, root, label, *args, output=None):
        return self.runner.run(label, ["lake", *args], root, output=output)

    def preflight(self, root):
        if (root / "lean-toolchain").read_text().strip() != self.pin:
            raise ValueError(f"project toolchain differs from the adapter pin {self.pin}")
        version = self.evidence / "lean-version.txt"
        if version.exists():
            version = self.new_path("lean-version", ".txt")
        lean = self.run(root, "lean-version", "env", "lean", "--version", output=version)
        if f"version {self.version}," not in version.read_text() or self.commit not in version.read_text():
            raise ValueError(f"Lake resolved a compiler other than pinned Lean {self.version}")
        lake = self.run(root, "lake-version", "--version")
        self.gate_preflight(root)

        return {"pin": self.pin, "lean": version.read_text().strip(), "lean_receipt": lean,
                "lake_receipt": lake, "native_helper_sha256": sha(HELPER),
                "leanlean_counter_sha256": sha(HELPER.with_name("leanlean_tokens.py"))}

    def gate_preflight(self, root):
        self.run(root, "comparator-help", "help", "comparator")
        self.run(root, "check-help", "help", "check")

    def native_run(self, root, label, *args, path=()):
        from .native_helpers import run
        return run(self, root, HELPER, lambda program: self.run(root, label, "env", *path, *program, *args))

    def compile_stream_reader(self, root):
        import hashlib
        from .reader import source as reader_source, MODULES, BYTES
        source_text = reader_source(HELPER.read_text())
        source_hash = hashlib.sha256(source_text.encode()).hexdigest()
        atomic(self.evidence / "stream-reader-identity.json", {
            "native_gate_helper_sha256": sha(HELPER), "reader_source_sha256": source_hash,
            "module_limit": MODULES, "input_byte_limit": BYTES})
        cache = os.getenv("STAGE1_STREAM_CACHE")
        cached = None
        if cache:
            cache = Path(cache).resolve()
            cache.mkdir(parents=True, exist_ok=True)
            cached = cache / f"{self.commit}-{platform.system()}-{platform.machine()}-{source_hash}"
            if cached.is_file():
                return cached
        source = self.new_path("stream-reader", ".c")
        binary = source.with_suffix(".bin")
        generated = self.evidence / "stream-reader-source" / "Native.lean"
        generated.parent.mkdir(exist_ok=True)
        generated.write_text(source_text)
        self.run(root, "compile-stream-lean", "env", "lean", "--root=" + str(generated.parent),
                 "--c=" + str(source), str(generated))
        self.run(root, "compile-stream-native", "env", "leanc", "-O2", str(source),
                 "-o", str(binary))
        if cached is not None:
            staging = cached.with_name(cached.name + "-" + str(os.getpid()))
            self.runner.admit("copy-stream-reader", cache, binary.stat().st_size + 65536,
                              basis="compiled reader logical bytes plus metadata")
            shutil.copy2(binary, staging)
            try:
                os.link(staging, cached)
            except FileExistsError:
                pass
            return cached
        return binary

    def cone(self, root, modules, mode):
        if mode == "stream":
            return build_cone(self, root, modules)
        return self.inspect_targets(root, modules, cone=True)

    def new_path(self, label, extension=".json"):
        while True:
            with PATHS:
                self.serial += 1
                path = self.evidence / f"{self.serial:06d}-{label}{extension}"
            if not path.exists():
                return path

    def native(self, root, label, args, payload=None, path=()):
        output = self.new_path(label)
        if payload is not None:
            request = self.new_path(label + "-request")
            atomic(request, payload)
            args = [*args, str(request)]
        receipt = self.native_run(root, label, *args, str(output), **({"path": path} if path else {}))
        return json.loads(output.read_text()), {**receipt, "evidence": output.name,
                                               "evidence_sha256": sha(output)}

    def discover(self, root):
        resolved = self.new_path("lake-config", ".toml")
        self.run(root, "lake-config", "translate-config", "toml", str(resolved))
        data = tomllib.loads(resolved.read_text())
        self.resolved_config = data
        manifest = root / "lake-manifest.json"
        recorded = json.loads(manifest.read_text()) if manifest.is_file() else {}
        packages = Path(recorded.get("packagesDir") or data.get("packagesDir", ".lake/packages"))
        if packages.is_absolute() or ".." in packages.parts:
            raise ValueError("Lake packages directory must be relative to the copied workspace")
        return data["name"], *read_sources(root, data), packages

    def build(self, root, modules=()):
        if getattr(self, "scope_module", None):
            return [self.run(root, "build-closure", "build", "+" + self.scope_module)]
        # Once the module pass removes unrelated default targets, build every
        # surviving local module explicitly. This is the complete affected build.
        receipts = [] if getattr(self, "closure_build", False) else [self.run(root, "build", "build")]
        # Include modules outside the default target and modules emptied by the plan.
        targets = ["+" + name for name, path in sorted(modules.items()) if path.is_file()]
        for start in range(0, len(targets), 200):
            receipts.append(self.run(root, "build-modules", "build", *targets[start:start + 200]))
        return receipts

    def index(self, root, modules):
        names = sorted(modules)
        isolated = challenge_modules(root, self.config).intersection(names)
        ordinary = [m for m in names if m not in isolated]
        rows = self.native(root, "index", ["index"], {"modules": ordinary})[0] if ordinary else []
        for module in sorted(isolated):
            rows.extend(self.native(root, "challenge-index", ["index"], {"modules": [module]})[0])
        return rows

    def inspect(self, root, module, source):
        setup = self.new_path("setup")
        self.run(root, "setup", "setup-file", str(source), output=setup)
        rows = self.native(root, "commands", ["commands", str(source), module, str(setup)])[0]
        return original_offsets(rows, Path(source).read_bytes())

    def inspect_targets(self, root, modules, *, cone=False):
        return self.native(root, "cone" if cone else "target-audit", ["analyze"], {
            "modules": sorted(modules), "targets": self.targets, "walk": cone,
        })

    def dependency_identity(self, root, baseline_root, owners, inventory_audit, replays=()):
        """Compare the statements and data of both projects, once for each pair.

        If Lean's own checker replays the targets of every project, their
        proofs need no second check here.
        """
        from .dependency_audit import audit_pair
        self.targets_replayed = bool(replays) and all(replays_targets(rows, owners) for rows in replays)
        done, self.compared = getattr(self, "compared", None), None
        if done and done[0] == (root, baseline_root, owners) and done[1] is inventory_audit:
            return done[2]
        return audit_pair(self, root, baseline_root, owners, inventory_audit)

    def gate(self, root, modules, owners, versions, baseline=None, builds=None, inventory_audit=None, baseline_root=None, axioms=None):
        """Check the proofs. With a baseline root, compare the two projects too.

        The comparison reads the statements and axioms of both projects from the
        files that it loads anyway. An original that gets this comparison later
        gives only the axioms that its compiled files list.
        """
        builds = self.build(root, modules) if builds is None else list(builds)
        if axioms is not None:
            if set(axioms) - AXIOMS:
                raise ValueError(f"forbidden axioms on the targets: {sorted(axioms)}")
            statements = {name: dict(name=name, module=module) for name, module in owners.items()}
            audit = dict(axioms=sorted(axioms), scope="compiled files; the comparison with the result repeats it in Lean")
        elif baseline_root is None:
            statements, audit = self.audit_statements(root, owners, baseline)
        if baseline_root is None:
            exports, replays = self.kernel_replay(root, owners, modules)
        else:
            def replay():
                return self.started_replay(root, owners, modules) or self.kernel_replay(root, owners, modules)
            def identity():
                # The replay of the result has to pass too, or this gate fails.
                return self.dependency_identity(root, baseline_root, owners, inventory_audit, [baseline.get("kernel_replay")])
            beside = self.fits_beside(baseline)
            (exports, replays), compared = together(replay, identity) if beside else (replay(), identity())
            self.compared = (root, baseline_root, dict(owners)), inventory_audit, compared
            statements = self.compared_statements(compared, owners)
            audit = compared.get("candidate") or compared["contexts"][0]["candidate"]
            audit = audit["receipt"]
        result = dict(passed=True, tier="kernel", versions=versions, build=builds,
                    kernel_replay=replays, statements=statements, axiom_audit=audit,
                    exact_statement_diff="pass" if baseline else "trusted baseline",
                    solution_exports=exports, inventory_audit=inventory_audit)
        if isinstance(self, Lean434) and self.trust_dependencies and not self.fresh_kernel_replay:
            own = {m for row in replays for m in row.get("checked_modules", ())}
            result.update(tier=QUICK, dependencies=self.trusted_dependencies(root, set(owners.values()), own))
        elif isinstance(self, Lean434):
            if not self.fresh_kernel_replay and not any(row.get("module") == COMBINED for row in replays):
                own = {m for row in replays for m in row.get("checked_modules", ())}
                replays.extend(self.fresh_replays(root, {r["module"] for r in statements.values()}, own))
            require_fresh_coverage(result, self.pin, self.targets)
        costs = fresh_replay_cost(replays)
        if costs is not None:
            result["fresh_replay_cost"] = costs
        return result

    def compared_statements(self, compared, owners):
        """The targets as Lean printed them in the comparison, for both projects."""
        sides = {side: {row["name"]: row for row in rows} for side, rows in compared["statements"].items()}
        for rows in sides.values():
            if {name: row["module"] for name, row in rows.items()} != dict(owners):
                raise ValueError("the comparison omitted a target or changed its module")
            for row in rows.values():
                if set(row["axioms"]) - AXIOMS:
                    raise ValueError(f"forbidden axioms on {row['name']}: {row['axioms']}")
        return sides["after"]

    def can_replay_ahead(self):
        """Whether a second checker fits in memory. Older versions already use all of it for one."""
        from .runtime import peaks, room_beside
        largest, own = peaks(self.evidence)
        return not isinstance(self, Lean434) and room_beside(self.runner.rss_limit_kib, largest + own)

    def replay_ahead(self, root, owners, modules):
        """Replay the result while the original's replay still runs. The gate uses it if nothing changed."""
        from .dependency_audit import compiled_key
        key = compiled_key(root, modules)
        try:
            self.replayed_ahead = key, dict(owners), self.kernel_replay(root, owners, modules)
        except MemoryExceeded:
            pass  # The gate replays it later, on its own.

    def started_replay(self, root, owners, modules):
        from .dependency_audit import compiled_key
        done, self.replayed_ahead = getattr(self, "replayed_ahead", None), None
        if done and done[:2] == (compiled_key(root, modules), dict(owners)):
            return done[2]
        return None

    def fits_beside(self, baseline):
        """Whether two checks fit in memory, going by what the original needed.

        Both load the same dependency files. The comparison also holds about
        as much of its own data as an export does.
        """
        receipts = [r for row in baseline["kernel_replay"] for r in (row.get("export_receipt"), row.get("replay")) if r]
        if not receipts or any("peak_private_bytes" not in r for r in receipts):
            return False
        largest = max(r["peak_rss_bytes"] for r in receipts)
        own = max(r["peak_private_bytes"] or r["peak_rss_bytes"] for r in receipts)
        return largest + own <= .9 * self.runner.rss_limit_kib * 1024

    def audit_statements(self, root, owners, baseline=None):
        """Read each target's printed type and axioms from the compiled files."""
        evidence, audit = self.inspect_targets(root, set(owners.values()))
        statements = {row["name"]: row for row in evidence["targets"]}
        if set(statements) != set(self.targets):
            raise ValueError("target audit omitted a target")
        for row in statements.values():
            if set(row["axioms"]) - AXIOMS:
                raise ValueError(f"forbidden axioms on {row['name']}: {row['axioms']}")
        # Early check on printed text. A removal can renumber the generated
        # proofs it names; compare() then checks the complete compiled type.
        def printed(row):
            return re.sub(r"\b_proof_\d+\b", "_proof_", row["type"]), row["module"]
        if baseline and any(
            printed(row) != printed(baseline["statements"][name])
            for name, row in statements.items() if "type" in baseline["statements"][name]
        ):
            raise ValueError("exact elaborated target statement or owner changed")
        return statements, audit

    def quick_exports(self, root, statements):
        """Export every theorem target with everything it needs. Lean refuses clashing modules."""
        groups = defaultdict(list)
        for name, row in statements.items():
            groups[row["module"]].append(name)
        def export(modules, names):
            path = self.new_path("solution-export", ".jsonl")
            self.run(root, "kernel-export", "env", "leanexport", *modules, "--", *export_targets(sorted(names)), output=path)
            return dict(modules=modules, names=sorted(names), path=path.name, sha256=sha(path))
        if len(groups) > 1:
            try:
                return [export(sorted(groups), list(statements))]
            except CommandFailed as exc:
                if exc.receipt["exit_code"] < 0:
                    raise
        return [export([module], names) for module, names in sorted(groups.items())]

    def quick_original(self, root, owners, versions, builds, index):
        """Read what the result must match. This doesn't check the original's proofs."""
        kinds = {d["name"]: d.get("theorem") is True for r in index for d in r["declarations"] if owners.get(d["name"]) == r["module"]}
        result = dict(passed=True, tier=QUICK, versions=versions, build=list(builds), kernel_replay=[], solution_exports={},
                      original_proofs_checked=False, exact_statement_diff="not compared; original project")
        # Older versions of Lean don't ship these tools.
        if not self.bundled_comparator:
            statements, audit = self.audit_statements(root, owners)
            return dict(result, statements=statements, axiom_audit=audit, quick_exports=None)
        statements = {name: dict(name=name, module=module) for name, module in owners.items()}
        return dict(result, statements=statements, axiom_audit="Comparator checks the result",
                    definitions=sorted(name for name in owners if not kinds[name]),
                    quick_exports=self.quick_exports(root, statements))

    def quick_result(self, root, owners, versions, baseline, builds, original):
        """Judge the result against the original's statements.

        Each statement and every definition it uses must be the same, only the
        standard axioms may appear, and a checker must accept every proof in the
        result's export. nanoda, which ships with Lean, does that in much less
        time than Lean's own kernel. If it doesn't accept the export for any
        reason, or a statement differs, Lean's Comparator has the last word.

        Comparator lets the value of a definition change. If a target is one,
        its value must be the same here, and Lean's own kernel is the fallback.
        """
        references = baseline["quick_exports"]
        statements = baseline["statements"]
        if {name: row["module"] for name, row in statements.items()} != owners:
            raise ValueError("target owners changed")
        mine = self.quick_exports(root, statements)
        if [r["names"] for r in references] != [r["names"] for r in mine]:
            raise ValueError("the original and the result export different target groups")
        pairs = []
        for reference, result in zip(references, mine):
            challenge, solution = original / reference["path"], self.evidence / result["path"]
            if sha(challenge) != reference["sha256"]:
                raise ValueError("the original's export changed")
            pairs.append((challenge, solution, result))
        gate = dict(passed=True, tier=QUICK, versions=versions, build=list(builds), kernel_replay=[], statements=statements,
                    exact_statement_diff="pass", original_proofs_checked=False, quick_exports=mine)
        try:
            checked = [self.nanoda_accepts(root, *pair) for pair in pairs]
            return dict(gate, axiom_audit="export of the result", nanoda=dict(status="pass", receipts=checked),
                        comparator=dict(status="not run", reason="nanoda checked every proof in the result"))
        except (CommandFailed, ValueError) as exc:
            if isinstance(exc, CommandFailed) and exc.receipt["exit_code"] < 0:
                raise
            gate["nanoda"] = dict(status="not accepted", reason=str(exc))
        if baseline["definitions"]:
            from .export_statements import compare
            for challenge, solution, result in pairs:
                statements = compare(challenge, solution, result["names"], AXIOMS, COMPARATOR_PRIMITIVES)
                replay = self.run(root, "kernel-replay", "env", "leanchecker", "--silent", "--from-export", str(solution))
                gate["kernel_replay"].append(dict(replay=replay, statements=statements, targets=result["names"]))
            return dict(gate, axiom_audit="export of the result", comparator=dict(status="not run", reason="a target is a definition"))
        receipts = []
        for challenge, solution, result in pairs:
            config = self.new_path("comparator")
            module = result["modules"][0]
            atomic(config, dict(challenge_module=module, solution_module=module, theorem_names=result["names"],
                                permitted_axioms=sorted(AXIOMS)))
            # It writes both exports again.
            self.runner.space_estimates["comparator"] = int(1.1 * (challenge.stat().st_size + solution.stat().st_size))
            receipts.append(self.run(root, "comparator", "comparator", "--config", str(config), "--inadvisably-no-sandbox",
                                     "--challenge-from-export", str(challenge), "--solution-from-export", str(solution)))
        return dict(gate, axiom_audit="Comparator", comparator=dict(status="pass", receipts=receipts, sandbox=False))

    def nanoda_accepts(self, root, challenge, solution, result):
        """Compare the statements in two exports while nanoda checks every proof in the second."""
        from .export_statements import compare
        config = self.new_path("nanoda")
        atomic(config, dict(use_stdin=False, export_file_path=str(solution), permitted_axioms=sorted(AXIOMS),
                            unpermitted_axiom_hard_error=True, num_threads=max(1, min(getattr(self, "kernel_max_workers", 1), os.cpu_count() or 1)),
                            nat_extension=True, string_extension=True, print_success_message=True))
        receipt, statements = together(
            lambda: self.run(root, "nanoda", "env", "nanoda_bin", str(config)),
            lambda: compare(challenge, solution, result["names"], AXIOMS, COMPARATOR_PRIMITIVES))
        if not re.search(r"^Checked \d+ declarations with no typechecker errors", (self.evidence / receipt["log"]).read_text(errors="replace"), re.M):
            raise ValueError("nanoda didn't say that it accepts the result")
        # Both have to read the same bytes.
        if sha(solution) != result["sha256"]:
            raise ValueError("the result's export changed while it was checked")
        return dict(receipt, statements=statements, export_sha256=result["sha256"], config_sha256=sha(config))

    def kernel_replay(self, root, owners, modules):
        exports, replays = {}, []
        by_module = defaultdict(list)
        for name, mod in owners.items():
            by_module[mod].append(name)
        # A module that imports another target's module can export both, so shared
        # dependencies are checked once. Comparator needs one export per module, but it
        # only runs above the kernel tier.
        covers = {}
        definitions = self.config.get("definition_names", []) if self.config else []
        if self.tier == "kernel" and not self.nanoda:
            covers = covering_modules(by_module, modules)
        tops = [m for m in sorted(by_module) if m not in covers]
        groups = {mod: by_module[mod] + [n for m, over in sorted(covers.items()) if over == mod for n in by_module[m]]
                  for mod in tops}
        combined = None
        if len(tops) > 1 and self.tier == "kernel" and not self.nanoda:
            # One export of all targets checks their shared dependencies once.
            # Lean refuses modules that it can't import together. Then export each.
            combined = self.new_path("solution-export", ".jsonl")
            try:
                receipt = self.run(root, "kernel-export", "env", "leanexport", *tops, "--",
                                   *export_targets(sorted(owners), definitions), output=combined)
                groups, covers = {tops[0]: sorted(owners)}, {m: tops[0] for m in by_module if m != tops[0]}
            except CommandFailed as exc:
                if exc.receipt["exit_code"] < 0:
                    raise
                combined = None
        for mod, names in sorted(groups.items()):
            export = combined or self.new_path("solution-export", ".jsonl")
            export_receipt = receipt if combined else self.run(
                root, "kernel-export", "env", "leanexport", mod, "--",
                *export_targets(names, definitions), output=export)
            replay = self.run(root, "kernel-replay", "env", "leanchecker", "--silent",
                              "--from-export", str(export))
            exports[mod] = {"path": export.name, "sha256": sha(export)}
            if self.nanoda:
                config = self.new_path("nanoda")
                atomic(config, {
                    "use_stdin": False, "export_file_path": str(export),
                    "permitted_axioms": sorted(AXIOMS), "unpermitted_axiom_hard_error": True,
                    "num_threads": 2, "nat_extension": True, "string_extension": True,
                })
                independent = self.runner.run("nanoda", [str(self.nanoda), str(config)], root)
                replay["nanoda"] = {**independent, "checker_sha256": sha(self.nanoda)}
            replays.append({"module": mod, "export": exports[mod], "export_receipt": export_receipt,
                            "replay": replay, "targets": sorted(names)})
        checked = {name for row in replays for name in row["targets"]}
        if checked != set(owners):
            raise ValueError("kernel replay omitted a target")
        exports.update({mod: exports[over] for mod, over in covers.items()})
        return exports, replays

    def compare(self, root, baseline_root, owners, baseline, result):
        from .dependency_audit import POLICY
        result = {**result, "dependency_identity": self.dependency_identity(root, baseline_root, owners, result.get("inventory_audit"), [baseline.get("kernel_replay"), result.get("kernel_replay")]), "gate_policy": POLICY}
        """Add Comparator only to an already verified kernel result."""
        reason = self.comparator_reason
        if reason is None and self.tier == "kernel":
            reason = "kernel tier explicitly selected"
        if reason is None and platform.system() != "Linux":
            reason = "stock Comparator needs Linux with Bubblewrap"
        if reason is None and not shutil.which("bwrap"):
            reason = "Bubblewrap is unavailable on this Linux host"
        if reason is None:
            try:
                self.runner.run("bubblewrap-probe", [
                    "bwrap", "--unshare-all", "--ro-bind", "/", "/", "--proc", "/proc",
                    "--dev", "/dev", "--", "/bin/true",
                ], root)
            except CommandFailed as exc:
                reason = "Bubblewrap cannot create the required namespaces: " + str(exc)
        if reason:
            return {**result, "comparator": {"status": "not run", "reason": reason}}

        groups = defaultdict(list)
        for name, module in owners.items():
            groups[module].append(name)
        receipts = []
        try:
            for mod, names in sorted(groups.items()):
                spec = self.config or {
                    "challenge_module": mod, "solution_module": mod,
                    "theorem_names": names, "permitted_axioms": sorted(AXIOMS),
                }
                if spec["solution_module"] != mod or (self.config and len(groups) != 1):
                    raise ValueError("challenge solution module does not own all requested targets")

                trusted = self._export_path(baseline["solution_exports"][mod])
                if self.config:
                    challenge = spec["challenge_module"]
                    self.run(baseline_root, "trusted-challenge-build", "build", "+" + challenge)
                    trusted = self.new_path("trusted-challenge", ".jsonl")
                    self.run(baseline_root, "trusted-export", "env", "leanexport", challenge, "--",
                             *export_targets(names, spec.get("definition_names", [])), output=trusted)
                solution = self._export_path(result["solution_exports"][mod])
                config = self.new_path("comparator")
                atomic(config, spec)
                receipt = self.run(root, "comparator", "comparator", "--config", str(config),
                                   "--challenge-from-export", str(trusted),
                                   "--solution-from-export", str(solution))
                receipts.append({**receipt, "config_sha256": sha(config),
                                 "challenge_sha256": sha(trusted), "solution_sha256": sha(solution)})
        except BudgetExceeded as exc:
            if "aggregate RSS" not in str(exc):
                raise
            return {**result, "comparator": {"status": "incomplete", "reason": str(exc),
                                              "completed": receipts}}
        return {**result, "tier": "full", "comparator": {"status": "pass", "receipts": receipts}}

    def _export_path(self, reference):
        path = self.evidence / reference["path"]
        if sha(path) != reference["sha256"]:
            raise ValueError("kernel export changed")
        return path


class Lean434(Lean435):
    pin = PIN434
    version = "4.34.1"
    commit = "5045d0056413266e57c625dcd7c365b10e377c52"
    bundled_comparator = False

    def gate_preflight(self, root):
        if self.nanoda:
            raise ValueError("standalone Nanoda is only supported by the 4.35 adapter")

    def compiled_closure(self, root, module, path=()):
        # Use the same compiled input and Lake search path as the checker.
        # Importing a union here could attribute one target's imports to another.
        request = self.new_path("fresh-root", ".txt")
        request.write_text(module)
        names, receipt = self.native(root, "fresh-closure", ["closure", str(request)], path=path)
        raw = (self.evidence / receipt["evidence"]).read_bytes()
        if (module not in names or json.loads(raw) != names
                or hashlib.sha256(raw).hexdigest() != receipt["evidence_sha256"]):
            raise ValueError(f"invalid compiled import closure for {module}")
        return set(names), raw.decode(), dict(receipt, module=module)

    def fresh_replays(self, root, modules, own=()):
        """Run serially so overlapping closures never occupy memory together."""
        closures = {}
        for module in sorted(set(modules)):
            try:
                closures[module] = self.compiled_closure(root, module)
            except BudgetExceeded as exc:
                if "budget exhausted" not in str(exc):
                    raise
                raise BudgetExceeded(
                    f"Fresh replay planning for {module} incomplete: {exc}. "
                    "Allow more time for the complete import closure."
                ) from exc
        if own and getattr(self, "checked_folder", None):
            row = self.check_dependencies(root, closures, set(own))
            if row:
                return [row]
        roots = set(closures)
        for module, (imports, _, _) in closures.items():
            roots.difference_update(imports - {module})
        combined = self.combine_roots(root, sorted(roots), closures) if len(roots) > 1 else None
        if combined:
            roots, closures = {COMBINED}, {COMBINED: combined["closure"]}
        rows = []
        for module in sorted(roots):
            rows.append(self.fresh_replay(root, module, closures[module], combined, len(rows)))
        return rows

    def fresh_replay(self, root, module, closure, combined=None, completed=0):
        try:
            replay = self.run(root, "kernel-replay", "env", *(combined["path"] if combined else ()),
                              "leanchecker", "-v", "--fresh", module)
        except BudgetExceeded as exc:
            reason = str(exc)
            if "budget exhausted" in reason and ("wall" in reason or "time" in reason):
                advice = "Allow more time for the complete import closure."
            elif "RSS" in reason or "footprint" in reason:
                advice = "Use a machine with enough available memory for the complete import closure."
            else:
                raise
            raise BudgetExceeded(
                f"Fresh replay of {module} incomplete after {completed} completed modules: "
                f"{reason}. {advice} No verification result was issued."
            ) from exc
        marker = f"replaying {module} with --fresh"
        log = self.evidence / replay["log"]
        if (sha(log) != replay["log_sha256"] or
                [line for line in log.read_text().splitlines() if line.startswith("replaying ")] != [marker]):
            raise ValueError(f"missing or ambiguous fresh replay marker for {module}")
        _, raw, witness = closure
        return dict(module=module, replay=replay, marker=marker,
                    closure_json=raw, closure_receipt=witness,
                    **({"combines": combined["roots"], "source_sha256": combined["source_sha256"]}
                       if combined else {}),
                    protocol="stock leanchecker --fresh")

    def check_dependencies(self, root, closures, own):
        """Replay the imported dependencies once, or use the record of the same files.

        This gate already replayed the project's own modules. Return None to use
        separate replays, for example if Lean can't import the dependencies together.
        """
        from .checked_modules import find, fingerprint, inspect, store
        names = set().union(*(found for found, _, _ in closures.values()))
        outside = names - own
        if not outside or COMBINED in names or DEPENDENCIES in names:
            return None
        combined = self.combine_roots(root, sorted(outside), {"": (outside, None, None)}, DEPENDENCIES)
        if not combined or combined["closure"][0] != outside | {DEPENDENCIES}:
            return None
        files, shared, _ = inspect(self, root, DEPENDENCIES, combined["path"])
        files.pop(DEPENDENCIES)
        if files.keys() != outside:
            raise ValueError("dependency file list differs from the import closure")
        compiler = f"{self.pin} {self.commit}"
        digests = fingerprint(files)
        path, record = (None, None) if self.recheck_dependencies else find(self.checked_folder, compiler, digests)
        if record:
            _, raw, witness = combined["closure"]
            row = dict(module=DEPENDENCIES, replay=record["replay"], marker=record["marker"], closure_json=raw,
                       closure_receipt=witness, combines=combined["roots"], source_sha256=combined["source_sha256"],
                       record=path.name, record_sha256=record["sha256"], protocol=RECORDED)
        else:
            row = self.fresh_replay(root, DEPENDENCIES, combined["closure"], combined)
            if fingerprint(files) != digests:
                raise ValueError("a dependency file changed during its replay")
            store(self.checked_folder, compiler, digests, shared, row)
        row["combines"] = len(outside)  # The closure lists them by name.
        row["files_sha256"] = hashlib.sha256(json.dumps(digests, sort_keys=True).encode()).hexdigest()
        row["targets"] = [dict(module=m, closure_json=raw, closure_receipt=witness)
                          for m, (_, raw, witness) in sorted(closures.items())]
        return row

    recheck_dependencies = False
    trust_dependencies = False

    def trusted_dependencies(self, root, modules, own):
        """Say which imported files a quick run used without checking them again.

        A published record names the files of a whole Mathlib release that a
        public run checked. A file with another hash is trusted as it is, like
        in any build.
        """
        from .checked_modules import coverage, fingerprint, published
        names = set().union(*(self.compiled_closure(root, m)[0] for m in sorted(modules)))
        if not modules <= own:
            raise ValueError("stock checker omitted a target module")
        outside = names - own
        records = list(published(f"{self.pin} {self.commit}"))
        if not records:
            return coverage(dict.fromkeys(outside, ""), [])
        search = self.new_path("lean-path", ".txt")
        self.run(root, "lean-path", "env", "printenv", "LEAN_PATH", output=search)
        prefix = self.new_path("lean-prefix", ".txt")
        self.run(root, "lean-prefix", "env", "lean", "--print-prefix", output=prefix)
        paths = f"{search.read_text().strip()}:{prefix.read_text().strip()}/lib/lean"
        files = {m: compiled_parts(paths, m, (".olean",))[".olean"] for m in outside}
        return coverage(fingerprint(files), records)

    def one_replay(self, root, required):
        """Replay the whole project and its dependencies together, from an empty kernel.

        A separate replay of each module loads Mathlib again every time. Return
        None to use separate replays, for example if Lean can't import every
        module together.

        Two modules can declare the same theorem, and this checks the copy that
        Lean keeps. Another copy with the same proof needs no check of its own.
        A module with a different proof gets a separate replay too.
        """
        from .checked_modules import inspect
        own = set(required)
        combined = self.combine_roots(root, sorted(own), {"": (own, None, None)})
        if not combined:
            return None
        files, _, different = inspect(self, root, COMBINED, combined["path"])
        if files.keys() != combined["closure"][0]:
            raise ValueError("module file list differs from the import closure")
        apart = set()
        for modules, others in different:
            if not own.isdisjoint(modules):
                apart.update(others)
        # Separate replays also cover every module below a name. Many of them cost
        # more than this saves.
        if sum(any(name == m or name.startswith(m + ".") for m in apart) for name in files) > 50:
            return None
        rows = [self.fresh_replay(root, COMBINED, combined["closure"], combined)]
        if apart:
            names = covering_prefixes(apart)
            receipt = self.run(root, "kernel-replay", "env", "env", "LEAN_NUM_THREADS=1", "leanchecker", "-v", *names)
            observed = replayed_modules(self.evidence/receipt["log"])
            if not apart <= set(observed):
                raise ValueError("stock checker omitted a module with its own copy of a theorem")
            rows.append(dict(modules=sorted(apart), checked_modules=observed, replay=receipt,
                             protocol="stock leanchecker, modules with a different copy of a theorem"))
        return rows

    def combine_roots(self, root, roots, closures, name=COMBINED):
        """Compile a module that only imports the targets, so one replay checks shared dependencies once.

        It lives outside the project. Lean reports its import closure, which must
        hold every separate closure. If Lean can't import the targets together,
        each one keeps its own replay.
        """
        if any(name in names for names, _, _ in closures.values()):
            return None
        folder = self.new_path("combined-targets", "")
        folder.mkdir()
        source = folder / (name + ".lean")
        source.write_text("".join(f"import {quote_module(m)}\n" for m in roots))
        try:
            self.run(root, "combine-targets", "env", "lean", "--root=" + str(folder), "-o", str(source.with_suffix(".olean")), str(source))
        except CommandFailed as exc:
            if exc.receipt["exit_code"] < 0:
                raise
            return None
        search = self.new_path("lean-path", ".txt")
        self.run(root, "lean-path", "env", "printenv", "LEAN_PATH", output=search)
        path = ("env", f"LEAN_PATH={folder}:{search.read_text().strip()}")
        closure = self.compiled_closure(root, name, path)
        if not set().union(*(names for names, _, _ in closures.values())) <= closure[0]:
            raise ValueError("combined target module omitted an import")
        return dict(roots=list(roots), path=path, closure=closure, source_sha256=sha(source))

    def separate_replays(self, root, required, processes):
        """Replay each project module once, in several stock checkers at the same time.

        More threads in one checker barely help. Each process replays its own
        modules, and together they must cover every required one.
        """
        from .checked_modules import PARTS
        from .replay_budget import split
        search = self.new_path("lean-path", ".txt")
        self.run(root, "lean-path", "env", "printenv", "LEAN_PATH", output=search)
        paths = search.read_text().strip()
        files = {m: compiled_parts(paths, m, PARTS) for m in required}
        # leanchecker A also replays A.B. So A gets a copy with a name of its own.
        folder = self.new_path("renamed-modules", "")
        folder.mkdir()
        renamed = {}
        for module in required:
            if not any(other.startswith(module + ".") for other in required):
                continue
            name = f"ProofReducerModule{len(renamed)}"
            digests = {}
            for part, path in files[module].items():
                copy = folder / (name + part)
                shutil.copyfile(path, copy)
                digests[part] = sha(copy)
                if digests[part] != sha(path):
                    raise ValueError(f"compiled file changed while copying: {path}")
            renamed[module] = dict(name=name, files_sha256=digests)
        sizes = {m: sum(p.stat().st_size for p in files[m].values()) for m in required}
        groups = split(sizes, processes)

        def job(number, group):
            names = [renamed[m]["name"] if m in renamed else m for m in group]
            receipt = self.run(root, f"kernel-replay-part-{number}", "env", "env", "LEAN_NUM_THREADS=1",
                               f"LEAN_PATH={folder}:{paths}", "leanchecker", "-v", *names)
            real = {r["name"]: m for m, r in renamed.items()}
            observed = sorted(real.get(m, m) for m in replayed_modules(self.evidence/receipt["log"]))
            if not set(group) <= set(observed):
                raise ValueError("stock checker omitted a required module")
            return dict(modules=group, checked_modules=observed, replay=receipt, processes=len(groups),
                        renamed={m: renamed[m] for m in group if m in renamed},
                        protocol="stock leanchecker verbose, one of several processes")
        rows = together(*(partial(job, i, group) for i, group in enumerate(groups, 1)))
        if {m for row in rows for m in row["modules"]} != set(required):
            raise ValueError("separate replays omitted a required module")
        return rows

    def kernel_replay(self, root, owners, modules):
        if self.fresh_kernel_replay:
            return {}, self.fresh_replays(root, {self.scope_module, *owners.values()})
        required=sorted(set(owners.values()) | {
            name for name,path in modules.items() if path.is_file()})
        drop_outdated(root, required, {*modules, *challenge_modules(root, getattr(self, "config", None))})
        if getattr(self,'kernel_batch',False):
            # Stock leanchecker already accepts multiple module prefixes and
            # deduplicates their overlap. One invocation checks the same union
            # instead of rechecking descendants for every prefix separately.
            from .replay_budget import choose_workers, mostly_one_module, one_replay_is_faster, replay_processes
            from .worker_policy import current
            maximum=getattr(self,'kernel_max_workers',5)
            idle_cap=current()
            pilot_receipts=[]
            if mostly_one_module(root,required):
                decision=dict(workers=1,scope='one module holds at least half of the compiled code, so nothing ran first to measure memory')
            else:
                leaves=[m for m in required if not any(n.startswith(m+'.') for n in required)]
                pilots=list(dict.fromkeys([m for m in sorted(set(owners.values())) if m in leaves]+leaves[-1:]))[:2]
                samples=[]
                for module in pilots:
                    pilot=self.run(root,'kernel-replay-pilot','env','env','LEAN_NUM_THREADS=1','leanchecker','-v',module)
                    pilot_receipts.append(dict(module=module,replay=pilot))
                    footprint=pilot.get('command_peak_memory_footprint_bytes',0)
                    # Non-macOS CI has no ri_phys_footprint; use sampled RSS there.
                    samples.append(footprint or pilot['peak_rss_bytes'])
                measured=getattr(self.runner,'peak_footprint_bytes',0)
                requested=min(idle_cap['workers'],maximum) if idle_cap else maximum
                decision=choose_workers(samples,measured,requested,self.runner.rss_limit_kib*1024)
            decision['requested_maximum_workers']=maximum
            decision['idle_admission']=idle_cap
            measured=[p['replay'] for p in pilot_receipts]
            processes=min(len(required),replay_processes(measured,decision['workers'],self.runner.rss_limit_kib*1024)) if measured else 1
            decision['processes']=processes
            decision['together']=not self.trust_dependencies and one_replay_is_faster(measured,len(required),processes)
            atomic(self.new_path('kernel-replay-admission'),dict(**decision,pilots=pilot_receipts))
            if decision['together'] and (rows:=self.one_replay(root,required)):
                return {},[dict(rows[0],parallelism=decision,pilots=pilot_receipts),*rows[1:]]
            if processes>1:
                rows=self.separate_replays(root,required,processes)
                return {},[dict(rows[0],parallelism=decision,pilots=pilot_receipts),*rows[1:]]
            receipt=self.run(root,'kernel-replay','env','env',f"LEAN_NUM_THREADS={decision['workers']}",'leanchecker','-v',*covering_prefixes(required))
            observed=replayed_modules(self.evidence/receipt['log'])
            if not set(required)<=set(observed):
                raise ValueError('stock batched checker omitted required module coverage')
            return {},[dict(modules=required,checked_modules=observed,replay=receipt,
                            parallelism=decision,pilots=pilot_receipts,
                            protocol='stock leanchecker verbose multi-prefix union; all required modules covered')]
        return {}, [
            {"module": mod, "replay": self.run(root, "kernel-replay", "env", "leanchecker", mod)}
            for mod in required
        ]

    def compare(self, root, baseline_root, owners, baseline, result):
        from .dependency_audit import POLICY
        result = {**result, "dependency_identity": self.dependency_identity(root, baseline_root, owners, result.get("inventory_audit"), [baseline.get("kernel_replay"), result.get("kernel_replay")]), "gate_policy": POLICY}
        reason = self.comparator_reason
        if reason is None and self.tier == "kernel":
            reason = "kernel tier explicitly selected"
        if reason is None and (platform.system() != "Linux" or os.getenv("GITHUB_ACTIONS") != "true"):
            reason = "4.34.1 standalone Comparator is enabled only on the Linux CI runner"
        tool = os.getenv("STAGE1_COMPARATOR_434")
        if reason is None and not tool:
            reason = "CI has not installed the pinned standalone Comparator"
        if reason is None and not self.config:
            reason = "standalone Comparator requires an explicit challenge configuration"
        if reason:
            return {**result, "comparator": {"status": "not run", "reason": reason}}

        spec = self.config
        if set(owners.values()) != {spec["solution_module"]}:
            raise ValueError("challenge solution module does not own all requested targets")
        config = self.new_path("comparator")
        atomic(config, spec)
        exports = ("COMPARATOR_LEAN4EXPORT", "COMPARATOR_LANDRUN")
        env = ["--setenv=PATH=" + os.environ["PATH"]]
        env += [f"--setenv={name}={os.environ[name]}" for name in exports]
        receipt = self.runner.run("comparator-434", [
            "sudo", "-n", "systemd-run", "--wait", "--pipe", "--quiet",
            f"--uid={os.getuid()}", f"--gid={os.getgid()}",
            "--property=RestrictAddressFamilies=~AF_UNIX", f"--working-directory={root}",
            *env, shutil.which("lake"), "env", tool, str(config),
        ], root)
        return {**result, "tier": "full", "comparator": {"status": "pass", "receipts": [receipt],
                 "comparator_revision": COMPARATOR434_REV, "export_revision": EXPORT434_REV}}


class Lean433(Lean434):
    """The archive pin: stock kernel replay, without a Comparator claim.

    The standalone Comparator has a 4.33.0 tag, not a 4.33.1 tag. Independent
    verification with lean4export/nanoda exists upstream, but is not this gate.
    """
    pin = PIN433
    version = "4.33.1"
    commit = "819816b2e0a3bf405af45ae5c7af2491d8f5bee6"

    def gate_preflight(self, root):
        if self.nanoda:
            raise ValueError(f"{self.version} independent kernel is not integrated into this adapter")
        if self.tier == "full":
            raise ValueError(f"{self.version} adapter supports kernel tier only; no pinned Comparator")

    def compare(self, root, baseline_root, owners, baseline, result):
        from .dependency_audit import POLICY
        result = {**result, "dependency_identity": self.dependency_identity(root, baseline_root, owners, result.get("inventory_audit"), [baseline.get("kernel_replay"), result.get("kernel_replay")]), "gate_policy": POLICY}
        return {**result, "comparator": {"status": "not run", "reason":
                f"{self.version} kernel tier; no pinned Comparator adapter"}}


class Lean433RC2(Lean433):
    pin = PIN433RC2
    version = "4.33.0-rc2"
    commit = "d8b18978322de05a8f3dba51ef03cf5461676c17"


class Lean4330(Lean433RC2):
    pin = PIN4330
    version = "4.33.0"


class ExportKernelAdapter(Lean435):
    """Shared stock-export protocol for newer pins; no untested full-tier claim."""
    def gate_preflight(self, root):
        if self.tier == "full" or self.nanoda:
            raise ValueError(f"{self.version} supports stock kernel tier only")
        self.run(root, "check-help", "help", "check")

    def compare(self, root, baseline_root, owners, baseline, result):
        from .dependency_audit import POLICY
        result = {**result, "dependency_identity": self.dependency_identity(root, baseline_root, owners, result.get("inventory_audit"), [baseline.get("kernel_replay"), result.get("kernel_replay")]), "gate_policy": POLICY}
        return {**result, "comparator": {"status": "not run", "reason":
                f"{self.version} kernel tier; Comparator not validated for this pin"}}


# One registry is shared by CLI admission and native adapters. Adding a pin to
# a compatible protocol needs metadata and fixture certification, not a class.
from dataclasses import dataclass

@dataclass(frozen=True)
class CompilerSpec:
    version: str
    commit: str
    protocol: type
    release_candidate: bool = False

COMPILERS = {
    cls.pin: CompilerSpec(cls.version, cls.commit, cls, "-rc" in cls.version)
    for cls in (Lean435, Lean434, Lean433, Lean433RC2, Lean4330)
}
COMPILERS.update({
    # Stock module replay only. The standalone Comparator is pinned to 4.34.1.
    "leanprover/lean4:v4.32.0": CompilerSpec("4.32.0", "8c9756b28d64dab099da31a4c09229a9e6a2ef35", Lean433),
    "leanprover/lean4:v4.33.0-rc1": CompilerSpec("4.33.0-rc1", "62eed1db4d67327ec8120be05f1a1b0847d74561", Lean433, True),
    "leanprover/lean4:v4.34.0-rc1": CompilerSpec("4.34.0-rc1", "3447a668783dbce1a8fdb97101dd067687b2b418", Lean433, True),
    "leanprover/lean4:v4.34.0": CompilerSpec("4.34.0", "293d5d0c0c3f3dded4688b3ccd6a33939ac5102b", Lean433),
    PIN434RC2: CompilerSpec("4.34.0-rc2", "6a10ac8c22beadecabdbb0919c2b50214762f91d", Lean433, True),
    "leanprover/lean4:v4.35.0-rc2": CompilerSpec("4.35.0-rc2", "11acb17ec6b07a8f9e9173e6845197929540936b", ExportKernelAdapter, True),
    "leanprover/lean4:v4.35.0-rc3": CompilerSpec("4.35.0-rc3", "470d5ce1400764999581fd26d5d72b00d990b0f4", ExportKernelAdapter, True),
    "leanprover/lean4:v4.35.0-rc4": CompilerSpec("4.35.0-rc4", "c29b6dda4f7c20e3eeaa717c4e565663c5cfa364", ExportKernelAdapter, True),
    "leanprover/lean4:v4.36.0-rc1": CompilerSpec("4.36.0-rc1", "c9afcddf514a6772bd4d649f7cfc04eff0b9f15e", ExportKernelAdapter, True),
    "leanprover/lean4:v4.36.0-rc2": CompilerSpec("4.36.0-rc2", "b35cb10cf2ced51a2fd1880cfdbf75c71ab7a35a", ExportKernelAdapter, True),
    "leanprover/lean4:v4.36.0": CompilerSpec("4.36.0", "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9", ExportKernelAdapter),
    "leanprover/lean4:v4.37.0-rc1": CompilerSpec("4.37.0-rc1", "0b77e12952ad39077d80d8bd6b66d601f225c321", ExportKernelAdapter, True),
    "leanprover/lean4:v4.37.0-rc2": CompilerSpec("4.37.0-rc2", "97c12b4b3a30da846df0acb6ea9bedffa21428ea", ExportKernelAdapter, True),
    "leanprover/lean4:v4.37.0": CompilerSpec("4.37.0", "8ace68f13a4e75a6379035dc8cb6366221ca8c1d", ExportKernelAdapter),
    "leanprover/lean4:v4.37.1": CompilerSpec("4.37.1", "6be762c4573d467cf3159beda61a8e74cc269a36", ExportKernelAdapter),
})


def replays_fresh(pin):
    """Lean 4.34 and earlier check a whole module with its imports, not an export."""
    return issubclass(COMPILERS[pin].protocol, Lean434)


def adapter_for(project, *args):
    pin = (project / "lean-toolchain").read_text().strip()
    if pin not in COMPILERS:
        raise ValueError(f"Stage 1 has no adapter for {pin}")
    spec = COMPILERS[pin]
    adapter = spec.protocol(*args)
    adapter.pin, adapter.version, adapter.commit = pin, spec.version, spec.commit
    return adapter
