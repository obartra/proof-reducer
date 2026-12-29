"""Run `python3 -m stage1 trim` from a checkout of proof-reducer."""

import argparse
from collections import Counter
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import tomllib

from .adapter import PIN433, PIN434, PIN434RC2, adapter_for, target_spec
from .core import metrics, module_plan, near_target_order, overlay, plan, recover, shared_declaration_keys
from .runtime import MIN_FREE, BudgetExceeded, CommandFailed, Runner, atomic, copy_budget, disk, manifest, sha, tree_sha


def copy_file(source, dest, runner):
    runner.check(dest.parent)
    if sys.platform == "darwin" and source.stat().st_dev == dest.parent.stat().st_dev:
        need, basis = copy_budget(source, clone=True)
        runner.admit("copy-file-clone", dest.parent, need, basis=basis)
        cloned = subprocess.run(["/bin/cp", "-c", "-p", str(source), str(dest)],
                                capture_output=True, check=False)
        if cloned.returncode == 0:
            return "apfs_clone_or_copy"
        if dest.exists():
            raise OSError(f"copy failed with a partial destination: {dest}")
    need, basis = copy_budget(source)
    runner.admit("copy-file", dest.parent, need, basis=basis)
    shutil.copy2(source, dest)
    runner.check(dest.parent)
    return "copy"


def freeze_packages(baseline, relative):
    """Seal the one dependency tree after the baseline has populated it."""
    packages = baseline / relative
    if not packages.exists():
        return None
    if not packages.is_dir() or not packages.resolve().is_relative_to(baseline):
        raise ValueError("Lake packages directory must be inside the baseline")
    for root, dirs, files in os.walk(packages):
        root = Path(root)
        for path in [root, *(root / name for name in dirs + files)]:
            if path.is_symlink():
                if path.exists() and not path.resolve().is_relative_to(packages):
                    raise ValueError("Lake dependency link escapes the packages directory")
                continue
            path.chmod(path.stat().st_mode & ~0o222)
    return packages


def copy_source(source, dest, files, runner, *, allow_internal_file_links=False):
    disk(dest.parent)
    stats = Counter()
    dest.mkdir()
    for name, digest in files.items():
        runner.check(dest)
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        origin = source / name
        if origin.is_symlink() and allow_internal_file_links:
            origin = origin.resolve()
            if not origin.is_relative_to(source.resolve()) or not origin.is_file():
                raise ValueError(f"source link escaped during copy: {name}")
        stats[copy_file(origin, path, runner)] += 1
        if sha(path) != digest:
            raise ValueError(f"source changed during copy: {name}")
    if manifest(source, allow_internal_file_links=allow_internal_file_links) != files:
        raise ValueError("source tree changed during copy")
    return dict(stats)


def git_rev(project):
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=project,
                            text=True, capture_output=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


class UnsafeBuildLink(ValueError):
    """A retained Lake tree cannot be copied into another workspace."""


def clone_baseline_seed(seed, baseline, identity, runner, *, preserve_lake=None):
    seed = seed.resolve()
    if json.loads((seed / "identity.json").read_text()) != identity:
        raise ValueError("the retained baseline identity differs from this run")
    retained = seed / "work" / ".lake"
    if sys.platform != "darwin" or retained.stat().st_dev != baseline.stat().st_dev:
        raise ValueError("baseline seeds require APFS on the same volume")
    if retained.is_symlink():
        raise UnsafeBuildLink("the retained Lake build directory is a link")
    if not retained.is_dir() or seed.is_relative_to(baseline.parent):
        raise ValueError("invalid retained baseline build directory")
    for folder, dirs, files in os.walk(retained):
        runner.check(baseline)
        for name in dirs + files:
            path = Path(folder) / name
            if path.is_symlink() and (Path(os.readlink(path)).is_absolute() or
                                      not path.resolve().is_relative_to(retained)):
                raise UnsafeBuildLink("a retained Lake build link escapes the copied build directory")
    # Validate before moving the existing build. An optional miss leaves it intact.
    if preserve_lake is not None and (baseline / ".lake").exists():
        (baseline / ".lake").rename(preserve_lake)
    runner.run("clone-baseline-seed", ["/bin/cp", "-c", "-R", "-P", "-p",
               str(retained), str(baseline / ".lake")], baseline)


def edit_state(root, module_paths, sources, edits, retained):
    grouped = {}
    for edit in edits:
        grouped.setdefault(edit.module, []).append(edit)
    for mod, path in module_paths.items():
        active = grouped.get(mod, [])
        old = retained / path.relative_to(root)
        if active and active[0].whole:
            if path.exists():
                old.parent.mkdir(parents=True, exist_ok=True)
                path.rename(old)
            continue
        if not path.exists():
            old.rename(path)
        desired = overlay(sources[mod], active)
        if path.read_bytes() != desired:
            temp = path.with_suffix(".lean.stage1-pending")
            temp.write_bytes(desired)
            temp.replace(path)


def challenge_closure(challenge, index):
    imports = {row["module"]: row["imports"] for row in index}
    pending, protected = [challenge] if challenge else [], set()
    while pending:
        module = pending.pop()
        if module not in protected and module in imports:
            protected.add(module)
            pending.extend(imports[module])
    return protected


def compare_with_trusted_challenge(adapter, result, baseline, owners, trusted, gate,
                                   *, challenge, index, paths, out, runner, tier):
    """Supply the frozen challenge source to every standalone comparison."""
    transient=[]
    try:
        if adapter.pin == PIN434 and tier != 'kernel' and result != baseline and challenge:
            for module in challenge_closure(challenge,index):
                if module not in paths:continue
                original=paths[module]
                path=result/original.relative_to(baseline)
                if not path.exists():
                    path.parent.mkdir(parents=True,exist_ok=True)
                    copy_file(original,path,runner)
                    transient.append(path)
        return adapter.compare(result,baseline,owners,trusted,gate)
    finally:
        for path in transient:
            # Preserve each generated copy separately, including on failure.
            held=out/'comparator-challenge-source'/str(time.time_ns())/path.relative_to(result)
            held.parent.mkdir(parents=True,exist_ok=True)
            path.rename(held)


def check_inventory(baseline, candidate, selected):
    """Audit the reported before/after declaration set against compiled artifacts."""
    gone_modules = {edit.module for edit in selected if edit.whole}
    # A frozen challenge can repeat a solution's theorem name as an axiom.
    # Removing that whole module must not erase the solution's inventory key.
    gone_keys = {key for edit in selected if not edit.whole for key in edit.keys}

    def sets(rows, excluded_keys, excluded_modules):
        return {
            row["module"]: {
                (tuple(decl["key"]), decl.get("canonical_module", row["module"]))
                for decl in row["declarations"] if tuple(decl["key"]) not in excluded_keys
            }
            for row in rows if row["module"] not in excluded_modules
        }

    expected = sets(baseline, gone_keys, gone_modules)
    actual = sets(candidate, set(), set())
    if actual != expected:
        difference = sorted(module for module in expected.keys() | actual.keys()
                            if expected.get(module) != actual.get(module))
        raise ValueError(f"candidate compiled inventory differs from its edit plan: {difference}")


def clone_baseline(baseline, candidate, runner, shared, *, omitted=(), isolate_shared=False):
    """Clone local artifacts while linking the one read-only package tree."""
    need, basis = copy_budget(baseline, clone=sys.platform == "darwin", skip=None if isolate_shared else shared)
    runner.admit("copy-candidate-workspace", candidate.parent, need, basis=basis)
    for position, (folder, dirs, files) in enumerate(os.walk(baseline, followlinks=False)):
        if position % 64 == 0:
            runner.check(baseline)
        for name in dirs + files:
            path = Path(folder) / name
            if shared is not None and path == shared:
                if name in dirs:
                    dirs.remove(name)
                continue
            if path.is_symlink() and (Path(os.readlink(path)).is_absolute() or
                                      not path.resolve().is_relative_to(baseline)):
                raise ValueError("generated baseline link could bind a candidate outside its copy")
    candidate.mkdir()
    stats = Counter()

    def packages_copy(source, target):
        # A retained baseline is read-only input. Clone dependencies when it
        # cannot be sealed in place; Lake may update setup state in the copy.
        links = []
        for folder, dirs, files in os.walk(source, followlinks=False):
            for name in dirs + files:
                path = Path(folder) / name
                if path.is_symlink():
                    if path.exists() and not path.resolve().is_relative_to(source.resolve()):
                        raise ValueError("retained dependency link escapes package tree")
                    links.append((path.relative_to(source), os.readlink(path), path.exists()))
        if sys.platform == "darwin":
            runner.run("clone-isolated-packages", ["/bin/cp", "-c", "-R", "-P", "-p",
                       str(source), str(target)], candidate)
            stats["apfs_recursive_package_clone"] += 1
        else:
            runner.run("clone-isolated-packages", ["cp", "-R", "-P", "-p", str(source), str(target)], candidate)
            stats["isolated_package_copy"] += 1
        for relative, link, exists in links:
            dest = target / relative
            if not exists or Path(link).is_absolute():
                mode = dest.parent.stat().st_mode
                dest.parent.chmod(mode | 0o200)
                dest.unlink()
                if exists:
                    origin = (source / relative).resolve().relative_to(source.resolve())
                    dest.symlink_to(os.path.relpath(target / origin, dest.parent))
                else:
                    stats["dangling_dependency_links_omitted"] += 1
                dest.parent.chmod(mode)
        # Only the copied cache becomes writable; the retained input is untouched.
        for folder, dirs, files in os.walk(target, followlinks=False):
            runner.check(candidate)
            for path in [Path(folder), *(Path(folder) / name for name in dirs + files)]:
                if not path.is_symlink():
                    mode = path.stat().st_mode
                    if not mode & 0o200:
                        path.chmod(mode | 0o200)

    omitted = set(omitted)
    if omitted:
        # Materialize the module cut before copying source. In particular, never
        # create the 186,000 unrelated OAI files just to rename them afterward.
        # Warm generated build state is copied intact, including setup.json.
        for folder, dirs, files in os.walk(baseline, followlinks=False):
            parent = Path(folder)
            runner.check(candidate)
            for name in list(dirs):
                source = parent / name
                relative = source.relative_to(baseline)
                target = candidate / relative
                if source == shared:
                    dirs.remove(name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if isolate_shared:
                        packages_copy(source, target)
                    else:
                        target.symlink_to(os.path.relpath(shared.resolve(), target.parent), target_is_directory=True)
                elif name == ".git":
                    dirs.remove(name)
                elif relative.parts == (".lake", "build"):
                    dirs.remove(name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    allocation = allocated_bytes(source)
                    runner.workspace_check(need=allocation + 32 * 1024 * 1024, force=True)
                    if sys.platform == "darwin":
                        runner.run("clone-closure-build", ["/bin/cp", "-c", "-R", "-P", "-p",
                                   str(source), str(target)], candidate)
                        stats["apfs_recursive_build_clone"] += 1
                    else:
                        runner.run("clone-closure-build", ["cp", "-R", "-P", "-p", str(source), str(target)], candidate)
                        stats["build_copy"] += 1
                elif source.is_symlink():
                    dirs.remove(name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.symlink_to(os.readlink(source), target_is_directory=True)
                else:
                    target.mkdir(parents=True, exist_ok=True)
            for name in files:
                source = parent / name
                if source in omitted:
                    stats["outside_closure_not_copied"] += 1
                    continue
                target = candidate / source.relative_to(baseline)
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.is_symlink():
                    target.symlink_to(os.readlink(source))
                else:
                    stats[copy_file(source, target, runner)] += 1
        runner.workspace_check(force=True)
        return dict(stats)
    if sys.platform == "darwin" and baseline.stat().st_dev == candidate.stat().st_dev:
        # One recursive APFS operation per top-level item, including the complete
        # root .lake/build. Per-file cp subprocesses scale poorly to large trees.
        for path in sorted(baseline.iterdir()):
            if path.name == ".git":
                continue
            replacement = candidate / path.name
            entries = [(path, replacement)]
            if path.name == ".lake":
                replacement.mkdir()
                entries = [(p, replacement / p.name) for p in sorted(path.iterdir())]
            for entry, dest in entries:
                if shared is not None and entry == shared:
                    if isolate_shared:
                        packages_copy(entry, dest)
                    else:
                        dest.symlink_to(os.path.relpath(shared.resolve(), dest.parent), target_is_directory=True)
                    continue
                if entry.is_symlink():
                    raise ValueError(f"unexpected top-level generated symlink: {entry}")
                runner.run("clone-candidate", ["/bin/cp", "-c", "-R", "-P", "-p",
                           str(entry), str(dest)], candidate)
                stats["apfs_recursive_clone"] += 1
        return dict(stats)
    for root, dirs, files in os.walk(baseline):
        source = Path(root)
        target = candidate / source.relative_to(baseline)
        for name in sorted(dirs + files):
            path = source / name
            replacement = target / name
            runner.check(target)
            if shared is not None and path == shared:
                dirs.remove(name)
                if isolate_shared:
                    packages_copy(path, replacement)
                else:
                    replacement.symlink_to(os.path.relpath(shared.resolve(), target), target_is_directory=True)
            elif path.is_symlink():
                if not path.resolve().is_relative_to(baseline):
                    raise ValueError("generated baseline symlink escapes the copied project")
                link = Path(os.readlink(path))
                if link.is_absolute():
                    raise ValueError("generated baseline symlink binds to an absolute location")
                if name in dirs:
                    dirs.remove(name)
                replacement.symlink_to(link)
            elif path.is_dir():
                replacement.mkdir()
            else:
                stats[copy_file(path, replacement, runner)] += 1
    return dict(stats)


def allocated_bytes(path):
    return int(subprocess.check_output(["du", "-sk", str(path)], text=True).split()[0]) * 1024


def cleanup_candidate(path, out, baseline):
    """Erase only this run's unpublished scratch, preserving any embedded logs."""
    if path.parent != out or path.name not in {"candidate", "module-candidate"} or path.is_symlink():
        raise ValueError("cleanup path is not a generated candidate")
    if path.resolve() == baseline.resolve() or (out / "result").exists():
        raise ValueError("cannot clean a baseline or a published run")
    if os.getenv('PROOF_REDUCER_NO_ERASE')=='1':
        atomic(out/'evidence'/f'cleanup-deferred-{path.name}.json',{'path':str(path),'erased_files':0,'reason':'explicit erase authorization required'})
        return
    before = shutil.disk_usage(out).free
    allocation = allocated_bytes(path)
    preserved = []
    folders = []
    def protected(child):
        parts = child.relative_to(path).parts
        return (child.is_symlink() or child.name.endswith((".setup.json", ".trace", ".log", ".log.gz"))
                or (len(parts) >= 2 and parts[0] == ".lake" and parts[1] != "build") or any(
                    part == ".git" or "cache" in part.lower() or part.lower() in {"log", "logs"}
                    or any(word in part.lower() for word in ("receipt", "provenance", "evidence"))
                    for part in parts))
    for folder, dirs, files in os.walk(path, topdown=True, followlinks=False):
        folder = Path(folder)
        folders.append(folder)
        for name in list(dirs):
            child = folder / name
            if protected(child):
                preserved.append(str(child.relative_to(out)))
                dirs.remove(name)
        for name in files:
            child = folder / name
            if protected(child):
                preserved.append(str(child.relative_to(out)))
            else:
                child.unlink()
    for folder in reversed(folders):
        if folder != path and not any(folder.iterdir()):
            folder.rmdir()
    if not any(path.iterdir()):
        path.rmdir()
    atomic(out / "evidence" / f"cleanup-{path.name}.json", {
        "path": str(path), "allocated_bytes_before": allocation, "preserved": preserved,
        "free_bytes_before": before, "free_bytes_after": shutil.disk_usage(out).free,
    })


def report(out, package, index, sources, selected, restored, reasons, gate, fallback, unbuilt,
           *, closure=None, module_edits=(), whole_before=None, source_paths=None, global_families=False,
           actual_index=None):
    from .sizes import size_scopes
    all_sources = dict(sources)
    for path in unbuilt:
        all_sources[path.as_posix()] = path.read_bytes()
    closure = set(sources) if closure is None else set(closure)
    module_names = {e.module for e in module_edits}
    declaration_edits = [e for e in selected if e.module not in module_names]
    scopes = size_scopes(index, all_sources, closure, module_edits, declaration_edits,
                         whole_before=whole_before, source_paths=source_paths, global_families=global_families)
    removed = {(edit.module, key) for edit in selected for key in edit.keys}
    if global_families:
        gone = {key for edit in selected for key in edit.keys}
        removed = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                   if tuple(d["key"]) in gone}
    compiled_after = None
    if actual_index is not None:
        compiled_after = {(r["module"], tuple(d["key"])): d for r in actual_index for d in r["declarations"]}
        removed = {(r["module"], tuple(d["key"])) for r in index for d in r["declarations"]
                   if (r["module"], tuple(d["key"])) not in compiled_after}
    compiled_by_module = {}
    for (module, key), decl in (compiled_after or {}).items():
        compiled_by_module.setdefault(module, {})[key] = decl
    restorations = {key: why for edit, why in restored.items() for key in edit.keys}
    shared = shared_declaration_keys(index)
    removed_modules = {e.module for e in selected if e.whole}
    provenance = []
    indexed = set()
    for row in index:
        name = row["module"]
        indexed.add(name)
        decls = []
        for decl in row["declarations"]:
            key = tuple(decl["key"])
            status = ("outside-closure" if name in module_names else
                      "removed" if (name, key) in removed else
                      "restored-after-failure" if key in restorations else "kept")
            reason = ("module outside target import closure" if name in module_names else
                      "outside target cone and passed the gate" if (name, key) in removed else
                      "generated theorem recorded by multiple compiled modules" if key in shared else
                      restorations.get(key, reasons.get(name, "retained by conservative plan")))
            after = compiled_after.get((name, key)) if compiled_after is not None else None
            owner_change = ({"canonical_module_after": after.get("canonical_module", name)}
                            if after is not None and after.get("canonical_module", name) != decl.get("canonical_module", name) else {})
            decls.append({**decl, **owner_change, "status": status, "reason": reason})
        if compiled_after is not None:
            original = {tuple(d["key"]) for d in row["declarations"]}
            decls.extend({**decl, "status": "generated-appeared",
                          "reason": "new compiled occurrence; see generated inventory audit"}
                         for key, decl in compiled_by_module.get(name, {}).items()
                         if key not in original)
        status = ("outside-closure" if name in module_names else
                  "removed" if name in removed_modules else "restored-after-failure" if
                  any(e.whole and e.module == name for e in restored) else "kept")
        provenance.append({**row, "declarations": decls, "status": status,
                           "reason": "module outside target import closure" if name in module_names else
                           reasons.get(name, "retained by conservative plan")})
    provenance.extend({"module": name, "declarations": [], "compiled_inventory": "unavailable",
                       "status": "outside-closure" if name in module_names else "kept",
                       "reason": "module outside target import closure" if name in module_names else
                       "unbuilt source retained"} for name in sorted(all_sources.keys() - indexed))
    totals = {key: scopes["whole_package"][key] for key in ("before", "after")}
    atomic(out / "provenance.json", {"modules": provenance, "restored_commands": [
        {**asdict(edit), "reason": why} for edit, why in restored.items()
    ]})
    atomic(out / "size.json", {"packages": {package: totals}, "total": totals,
                               "scopes": scopes,
                               "scope": "root package Lake modules",
                               "declarations_scope": "exact for compiled closure; null when unbuilt modules exist",
                               "unchanged_unbuilt_modules": sum(name not in indexed and name not in module_names
                                                                 for name in all_sources)})
    atomic(out / "gate.json", gate)
    comparator = gate.get("comparator", {"status": "not run", "reason": "retained baseline; no new candidate comparison"})
    (out / "REPORT.md").write_text(
        f"# Stage 1 result\n\n{fallback or 'Pruned copy passed its validity gate.'}\n\n"
        f"Gate tier: **{gate['tier']}**. Comparator: {comparator['status']}"
        f"{' (' + comparator['reason'] + ')' if 'reason' in comparator else ''}.\n\n"
        f"Files {totals['before']['files']} → {totals['after']['files']}, LeanLean tokens "
        f"{totals['before']['leanlean_tokens']} → {totals['after']['leanlean_tokens']}.\n\n"
        f"See size.json for closure/whole-package counts and separate module/declaration pass reductions.\n\n"
        f"Restored commands or modules after gate failures: {len(restored)}.\n")


def target_owners(index, targets, challenge=None):
    owners = {}
    excluded = {challenge} if isinstance(challenge, str) else set(challenge or ())
    for row in index:
        if row["module"] in excluded:
            continue
        for decl in row["declarations"]:
            if decl["name"] in targets:
                if decl["name"] in owners:
                    raise ValueError(f"ambiguous target owner for {decl['name']}")
                owners[decl["name"]] = row["module"]
    if set(owners) != set(targets):
        raise ValueError("target missing from the Lake module index: " + ", ".join(sorted(set(targets) - set(owners))))
    return owners


def workspace_policy(out):
    from .volume_guard import active
    external=active()
    if external:
        external.check(out)
    elif sys.platform == "darwin":
        existing=out
        while not existing.exists() and existing!=existing.parent:
            existing=existing.parent
        if existing.stat().st_dev != Path.home().stat().st_dev:
            raise ValueError("the Mac stage1 workspace requires an internal directory or guarded external volume")


def trim(args):
    source, out = args.project.resolve(), args.out.resolve()
    if source == out or out.is_relative_to(source) or source.is_relative_to(out):
        raise ValueError("output and input trees must be disjoint")
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose an empty output directory; prior evidence is preserved")
    targets, config = target_spec(args.targets, source)
    workspace_policy(out)
    out.mkdir(parents=True, exist_ok=True)
    evidence = out / "evidence"
    evidence.mkdir()
    runner = Runner(evidence, args.max_seconds, minimum_free=args.minimum_free_bytes,
                    workspace=args.workspace_root, workspace_cap=args.workspace_cap_bytes)
    signal.signal(signal.SIGTERM, runner.stop)
    baseline, candidate = out / "work", out / "candidate"
    adapter = adapter_for(source, runner, config, targets, args.tier, args.comparator_reason, args.nanoda)
    if args.fresh_kernel_replay and (adapter.pin not in {PIN434, PIN434RC2, PIN433} or not args.scope_module):
        raise ValueError("fresh kernel replay requires a scoped Lean 4.33.1, 4.34.0-rc2 or 4.34.1 project")
    adapter.fresh_kernel_replay = args.fresh_kernel_replay
    state = {"phase": "copy", "complete": False}

    def checkpoint(phase, **values):
        state.update(phase=phase, **values)
        atomic(out / "checkpoint.json", state)

    checkpoint("copy")
    began = time.monotonic()
    available_before = shutil.disk_usage(out).free
    try:
        whole_before = None
        if args.resume_verified:
            from .retained import load_retained
            baseline, identity, index, trusted = load_retained(args.resume_verified, targets)
            if manifest(source) != identity["files"]:
                raise ValueError("input no longer matches the retained baseline identity")
            if git_rev(source) != identity.get("git_revision"):
                raise ValueError("input revision differs from the retained baseline pin")
            (out / "work").symlink_to(baseline, target_is_directory=True)
            atomic(out / "identity.json", identity)
            atomic(evidence / "retained-baseline.json", {
                "run": str(args.resume_verified.resolve()), "source": str(baseline),
                "gate_sha256": sha(args.resume_verified / "evidence/baseline.json"),
                "identity_sha256": sha(args.resume_verified / "identity.json"),
                "note": "verified unpruned baseline reused; every candidate receives the unchanged gate",
            })
            copies = {"retained_baseline": str(baseline)}
            with runner.phase("baseline preflight", args.baseline_seconds):
                versions = adapter.preflight(baseline)
                package, full_modules, roots, packages_dir = adapter.discover(baseline)
            modules = {row["module"]: full_modules[row["module"]] for row in index}
            old_size = json.loads((args.resume_verified / "size.json").read_text())
            whole_before = old_size["total"]["before"]
            challenge = config["challenge_module"] if config else None
        else:
            with runner.phase("baseline", args.baseline_seconds):
                files = manifest(source)
                for file in ("lake-manifest.json", "lakefile.toml"):
                    path = source / file
                    if not path.exists():
                        continue
                    if file.endswith(".json"):
                        requirements = json.loads(path.read_text()).get("packages", [])
                    else:
                        requirements = tomllib.loads(path.read_text()).get("require", [])
                    for req in requirements:
                        if path_value := req.get("dir") or req.get("path"):
                            if not (source / path_value).resolve().is_relative_to(source):
                                raise ValueError("path dependency escapes input tree")
                copies = {"source": copy_source(source, baseline, files, runner)}
                identity = dict(source_tree_sha256=tree_sha(files), files=files, git_revision=git_rev(source),
                                toolchain=(baseline / "lean-toolchain").read_text().strip(),
                                manifest_sha256=files.get("lake-manifest.json"), targets=targets)
                atomic(out / "identity.json", identity)
                checkpoint("baseline")
                if args.seed_baseline:
                    clone_baseline_seed(args.seed_baseline, baseline, identity, runner)
                if args.lake_update:
                    update = adapter.run(baseline, "documented-setup", "--keep-toolchain", "update")
                    resolved_manifest = baseline / "lake-manifest.json"
                    resolved = json.loads(resolved_manifest.read_text())
                    actual = {package["name"]: package.get("rev") for package in resolved["packages"]}
                    if (baseline / "lean-toolchain").read_text().strip() != identity["toolchain"]:
                        raise ValueError("the project's Lake setup changed the pinned Lean toolchain")
                    for expected in args.expect_package:
                        name, rev = expected.split("=", 1)
                        if actual.get(name) != rev:
                            raise ValueError(f"the project's Lake setup resolved an unexpected revision for {name}")
                    atomic(evidence / "setup.json", {
                        "update": update, "resolved_manifest_sha256": sha(resolved_manifest),
                        "package_revisions": actual,
                    })
                versions = adapter.preflight(baseline)
                package, modules, roots, packages_dir = adapter.discover(baseline)
                if args.cache:
                    try:
                        adapter.run(baseline, "documented-cache", "exe", "cache", "get")
                    except CommandFailed as exc:
                        if not args.build_on_cache_failure:
                            raise
                        checkpoint("baseline", cache_fallback=str(exc))
                challenge = config["challenge_module"] if config else None
                full_modules = modules
                builds = None
                adapter.scope_module = args.scope_module
                if args.scope_module:
                    if args.scope_module not in modules:
                        raise ValueError(f"scope module is not part of the Lake project: {args.scope_module}")
                    builds = adapter.build(baseline)
                    request = adapter.new_path("closure-root", ".txt")
                    request.write_text(args.scope_module)
                    closure, _ = adapter.native(baseline, "build-closure-modules", ["closure", str(request)])
                    modules = {name: path for name, path in modules.items() if name in closure}
                    atomic(out / "build-scope.json", {"root": args.scope_module, "imports": closure,
                                                     "editable_modules": sorted(modules)})
                build_modules = {mod: path for mod, path in modules.items() if mod != challenge}
                if builds is None:
                    builds = adapter.build(baseline, build_modules)
                index = adapter.index(baseline, build_modules)
                owners = target_owners(index, targets, challenge)
                trusted = adapter.gate(baseline, build_modules, owners, versions, builds=builds)
                if challenge in modules:
                    adapter.run(baseline, "challenge-build", "build", "+" + challenge)
                    index.extend(adapter.index(baseline, [challenge]))
        atomic(evidence / "baseline.json", trusted)
        owners = target_owners(index, targets, challenge)
        adapter.scope_module = args.scope_module
        build_modules = {mod: path for mod, path in modules.items() if mod != challenge}
        if args.toolchain_check:
            atomic(out / "toolchain.json", versions)
        if args.isolate_packages:
            shared = baseline / packages_dir
            if not shared.exists():
                shared = None
            elif shared.is_symlink() or not shared.resolve().is_relative_to(baseline):
                raise ValueError("isolated package source must be inside the retained workspace")
        else:
            shared = freeze_packages(baseline, packages_dir)
        checkpoint("cone", baseline_passed=True)
        sources = {}
        for position, (mod, path) in enumerate(full_modules.items()):
            if position % 128 == 0:
                runner.check(out)
            sources[mod] = path.read_bytes()
        selected, restored, reasons = [], {}, {}
        module_edits, closure = [], set(modules)
        declaration_proposals = []
        result, result_gate, fallback = baseline, trusted, None

        def publish(result, result_gate, fallback):
            nonlocal selected, module_edits
            checkpoint("comparator")
            try:
                result_gate = compare_with_trusted_challenge(adapter,result,baseline,owners,trusted,result_gate,
                    challenge=challenge,index=index,paths=full_modules,out=out,runner=runner,tier=args.tier)
            except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
                fallback = f"Published the verified unpruned copy after Comparator failed. {exc}"
                selected, module_edits = [], []
                result = baseline
                result_gate = {**trusted, "comparator": {"status": "failed", "reason": str(exc)}}
            if args.cleanup_failed_candidates:
                for scratch in (out / "candidate", out / "module-candidate"):
                    if scratch.exists() and scratch != result:
                        cleanup_candidate(scratch, out, baseline)
            checkpoint("report")
            unbuilt = []
            report(out, package, index, sources, selected, restored, reasons,
                   {**result_gate, "fallback": fallback, "result": "work" if result == baseline else result.name,
                    "wall_seconds": time.monotonic() - began, "peak_rss_bytes": runner.peak * 1024,
                    "disk": {**copies, "volume_bytes_delta": available_before - shutil.disk_usage(out).free,
                             "peak_volume_bytes_delta": available_before - runner.minimum_free_bytes,
                             "minimum_free_bytes": runner.minimum_free_bytes,
                             "packages_shared": shared is not None and not args.isolate_packages,
                             "packages_isolated": shared is not None and args.isolate_packages}}, fallback, unbuilt,
                   closure=closure, module_edits=module_edits, whole_before=whole_before,
                   source_paths=full_modules)
            checkpoint("done", complete=True, result="work" if result == baseline else result.name, fallback=fallback)
            (out / "result").symlink_to("work" if result == baseline else result.name, target_is_directory=True)
            print(out / "result")

        if args.baseline_only:
            publish(baseline, trusted, "Published the verified unpruned copy. Baseline-only mode was selected.")
            return
        try:
            # This first cut uses the module import graph, never a proof-term cone.
            # The frozen trusted challenge remains in the retained baseline.
            protected = set()
            from .review import environment_keep, keep_owners
            keep_names=environment_keep()
            kept_modules=keep_owners(index,keep_names)
            cone_roots=set(owners.values()) | set(kept_modules.values())
            proposed_modules, closure = module_plan(index, sources, cone_roots)
            if getattr(args,'no_module_cut',False):
                proposed_modules=[]
                closure=set(full_modules)
            atomic(out / "module-plan.json", {
                "closure": sorted(closure), "protected_challenge": sorted(protected),
                "outside_closure": [asdict(e) for e in proposed_modules],
            })
            search_root = baseline
            if proposed_modules:
                checkpoint("module-pass", proposed=len(proposed_modules))
                module_began = time.monotonic()
                module_free_before = shutil.disk_usage(out).free
                module_candidate = out / "module-candidate"
                with runner.phase("module pass", args.module_seconds):
                    before_clone = shutil.disk_usage(out).free
                    if args.closure_copy:
                        omitted = {full_modules[e.module] for e in proposed_modules}
                        copies["module_candidate"] = clone_baseline(
                            baseline, module_candidate, runner, shared, omitted=omitted,
                            isolate_shared=args.isolate_packages)
                    else:
                        copies["module_candidate"] = clone_baseline(
                            baseline, module_candidate, runner, shared, isolate_shared=args.isolate_packages)
                    copies["module_candidate_volume_bytes_delta"] = before_clone - shutil.disk_usage(out).free
                    copies["module_candidate_allocated_before_edits"] = allocated_bytes(module_candidate)
                    module_paths = {mod: module_candidate / path.relative_to(baseline)
                                    for mod, path in full_modules.items()}
                    edit_state(module_candidate, module_paths, sources, proposed_modules, out / "held-modules")
                    surviving = {mod: path for mod, path in module_paths.items()
                                 if path.is_file() and mod in modules and mod != challenge}
                    adapter.closure_build = True
                    from .generated_inventory import exact_plan, exact_check
                    body_expected = exact_plan(index, proposed_modules, sources=sources, paths=full_modules, root=baseline, runner=runner)
                    atomic(evidence / "module-body-inventory-expected.json", body_expected)
                    builds = adapter.build(module_candidate, surviving)
                    body_inventory = exact_check(index, adapter.index(module_candidate, [mod for mod in modules
                                    if module_paths[mod].is_file()]), proposed_modules, body_expected)
                    module_gate = adapter.gate(module_candidate, surviving, owners, versions,
                                               baseline=trusted, builds=builds, inventory_audit=body_inventory)
                    module_gate = compare_with_trusted_challenge(adapter,module_candidate,baseline,owners,trusted,module_gate,
                        challenge=challenge,index=index,paths=full_modules,out=out,runner=runner,tier=args.tier)
                    atomic(evidence / "module-pass-gate.json", module_gate)
                    copies["module_candidate_allocated_after_gate"] = allocated_bytes(module_candidate)
                module_edits = proposed_modules
                selected = list(module_edits)
                result, result_gate = module_candidate, module_gate
                search_root = module_candidate
                atomic(out / "module-pass.json", {
                    "passed": True, "removed_modules": len(module_edits),
                    "wall_seconds": time.monotonic() - module_began,
                    "peak_rss_bytes": runner.peak * 1024,
                    "free_bytes_before": module_free_before,
                    "free_bytes_after": shutil.disk_usage(out).free,
                    "minimum_free_bytes": runner.minimum_free_bytes,
                    "result": str(module_candidate),
                })
            else:
                atomic(out / "module-pass.json", {"passed": True, "removed_modules": 0,
                                                   "gate": "unchanged verified baseline"})
            if getattr(args, "module_only", False):
                atomic(out / "plan.json", {"edits": [], "module_edits": [asdict(e) for e in module_edits]})
                publish(result, result_gate, None)
                return
            module_count = len(closure & full_modules.keys())
            mode = ("stream" if module_count > args.stream_threshold else "import") if args.cone == "auto" else args.cone
            checkpoint("cone", mode=mode)
            with runner.phase("cone", args.cone_seconds):
                if args.reuse_cone_from:
                    from .retained import load_cone
                    reach, receipt = load_cone(args.reuse_cone_from, identity, search_root, mode, versions)
                    reused = adapter.new_path("reused-cone")
                    copy_file(Path(receipt["evidence"]), reused, runner)
                    if sha(reused) != receipt["evidence_sha256"]:
                        raise ValueError("retained cone copy differs")
                    receipt = {**receipt, "source_evidence": receipt["evidence"], "evidence": reused.name}
                else:
                    original_targets=getattr(adapter,"targets",targets)
                    if keep_names and mode!='stream':
                        raise ValueError('--keep requires stream cone mode')
                    try:
                        if keep_names:
                            adapter.targets=list(dict.fromkeys([*original_targets,*keep_names]))
                        reach, receipt = adapter.cone(search_root, cone_roots, mode)
                    finally:
                        if keep_names:
                            adapter.targets=original_targets
                    receipt['protected_declarations']=keep_names
            checkpoint("plan", mode=mode, cone_receipt=receipt)
            if getattr(args, "cone_only", False):
                atomic(out / "plan.json", {"edits": []})
                publish(result, result_gate, None)
                return
            commands = {}
            outside_modules = {e.module for e in module_edits}
            active_index = [row for row in index if row["module"] not in outside_modules]
            active_modules = {mod: search_root / path.relative_to(baseline)
                              for mod, path in build_modules.items()
                              if mod in closure and mod not in protected}
            live = {tuple(key) for key in reach["cone"]} | shared_declaration_keys(active_index)
            possible = {row["module"] for row in active_index
                        if any(tuple(decl["key"]) not in live for decl in row["declarations"])}
            planning_end = min(runner.deadline, time.monotonic() + args.plan_seconds)
            inspection_attempts = 0
            ordering = (near_target_order(active_index, active_modules, owners.values())
                        if args.max_declaration_modules else sorted(active_modules))
            for mod in ordering:
                path = active_modules[mod]
                if mod not in possible:
                    reasons[mod] = "all compiled declarations are retained by the target cone or shared ownership"
                    continue
                if args.max_declaration_modules and inspection_attempts >= args.max_declaration_modules:
                    reasons[mod] = "declaration module limit reached; no edit proposed"
                    continue
                if time.monotonic() >= planning_end:
                    reasons[mod] = "source inventory planning budget exhausted; no edit proposed"
                    break
                try:
                    inspection_attempts += 1
                    with runner.phase("source inventory " + mod,
                                      min(args.inspect_seconds, planning_end - time.monotonic())):
                        commands[mod] = adapter.inspect(search_root, mod, path)
                except (BudgetExceeded, CommandFailed, ValueError) as exc:
                    runner.check(search_root)
                    reasons[mod] = "native source inventory incomplete: " + str(exc)
            if time.monotonic() >= planning_end:
                reasons.update({mod: "source inventory planning budget exhausted; no edit proposed"
                                for mod in active_modules if mod in possible and mod not in commands
                                and mod not in reasons})
            edits, plan_reasons = plan(active_index, commands, reach["cone"], sources,
                                       (roots & closure) | set(owners.values()), commands.keys())
            declaration_proposals = edits
            reasons = {**plan_reasons, **reasons}
            atomic(out / "plan.json", {"edits": [asdict(e) for e in edits], "retention": reasons,
                                      "inventoried_modules": len(commands), "closure_modules": len(active_modules),
                                      "potentially_editable_modules": len(possible & active_modules.keys()),
                                      "declaration_module_limit": args.max_declaration_modules,
                                      "source_inventory_attempts": inspection_attempts,
                                      "planning_budget_exhausted": time.monotonic() >= planning_end})
            checkpoint("build-and-gate")
            if edits:
                with runner.phase("candidate clone", args.module_seconds):
                    before_clone = shutil.disk_usage(out).free
                    copies["candidate"] = clone_baseline(search_root, candidate, runner,
                                                         search_root / packages_dir,
                                                         isolate_shared=args.isolate_packages)
                    copies["candidate_volume_bytes_delta"] = before_clone - shutil.disk_usage(out).free
                    copies["candidate_allocated_before_rebuild"] = allocated_bytes(candidate)
                candidate_modules = {mod: candidate / path.relative_to(baseline)
                                     for mod, path in build_modules.items()
                                     if mod in closure and mod != challenge}
                last_gate = None

                def attempt(active, *, verify=True):
                    nonlocal last_gate
                    ident = str(time.time_ns())
                    checkpoint("build-and-gate", attempt=ident,
                               active_edits=[asdict(e) for e in active])
                    from .generated_inventory import exact_plan, exact_check
                    scoped_index = [row for row in index if row["module"] in candidate_modules]
                    body_expected = exact_plan(scoped_index, active, sources=sources, paths=full_modules, root=baseline, runner=runner) if verify else None
                    if verify:
                        atomic(evidence / f"body-inventory-{ident}-expected.json", body_expected)
                    edit_state(candidate, candidate_modules, sources, active, out / "held-declarations")
                    free_before = shutil.disk_usage(out).free
                    try:
                        with runner.phase("candidate rebuild", args.rebuild_seconds):
                            builds = adapter.build(candidate, candidate_modules)
                        if verify:
                            with runner.phase("candidate gate", args.gate_seconds):
                                # Module removals were already checked against the full
                                # inventory. This stage audits every surviving build-scope
                                # module; frozen challenges are handled by Comparator.
                                scoped_index = [row for row in index if row["module"] in candidate_modules]
                                body_inventory = exact_check(scoped_index, adapter.index(candidate, candidate_modules), active, body_expected)
                                last_gate = adapter.gate(candidate, candidate_modules, owners, versions,
                                                         baseline=trusted, builds=builds, inventory_audit=body_inventory)
                                last_gate = compare_with_trusted_challenge(adapter,candidate,baseline,owners,trusted,last_gate,
                                    challenge=challenge,index=index,paths=full_modules,out=out,runner=runner,tier=args.tier)
                            atomic(evidence / f"gate-{ident}.json", last_gate)
                        else:
                            atomic(evidence / f"build-{ident}.json", {"passed": True, "build": builds})
                        return True
                    except (CommandFailed, ValueError, BudgetExceeded) as exc:
                        runner.check(out)
                        label = "gate" if verify else "build"
                        atomic(evidence / f"{label}-{ident}.json", {"passed": False, "reason": str(exc)})
                        return False
                    finally:
                        allocation = allocated_bytes(candidate)
                        copies["peak_candidate_allocated_bytes"] = max(
                            copies.get("peak_candidate_allocated_bytes", 0), allocation)
                        atomic(evidence / f"disk-{ident}.json", {
                            "free_before": free_before, "free_after": shutil.disk_usage(out).free,
                            "minimum_free_bytes": runner.minimum_free_bytes,
                            "candidate_allocated_bytes": allocation,
                        })

                def restoration(accepted, rejected):
                    checkpoint("restore", accepted=[asdict(e) for e in accepted],
                               restored=[{**asdict(e), "reason": why} for e, why in rejected.items()])

                with runner.phase("declaration search", args.search_seconds):
                    declarations, restored = recover(edits, lambda e: attempt(e, verify=False), restoration)
                    passed = bool(declarations) and attempt(declarations)
                    if declarations and not passed:
                        declarations, gate_restored = recover(declarations, attempt, restoration)
                        restored.update(gate_restored)
                        passed = bool(declarations) and attempt(declarations)
                    if passed:
                        surviving = [name for name, path in candidate_modules.items() if path.is_file()]
                        if challenge in modules and challenge not in {e.module for e in module_edits}:
                            adapter.run(candidate, "candidate-challenge-build", "build", "+" + challenge)
                            surviving.append(challenge)
                        check_inventory(index, adapter.index(candidate, surviving), [*module_edits, *declarations])
                        selected = [*module_edits, *declarations]
                        result, result_gate = candidate, last_gate
                    else:
                        fallback = "Published the last verified copy. No declaration trial passed."
            elif not module_edits:
                fallback = "Published the verified unpruned copy. No safe deletion was proposed."
        except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
            selected = list(module_edits)
            restored.update({edit: "declaration pass rolled back: " + str(exc)
                             for edit in declaration_proposals if edit not in restored})
            fallback = f"Published the last verified copy. {exc}"
            atomic(evidence / "search-fallback.json", {"reason": str(exc), "verified_result": str(result)})
        publish(result, result_gate, fallback)
    except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
        checkpoint(state["phase"], error=str(exc))
        raise


def main():
    if sys.argv[1:2] == ["reference-prune"]:
        from .reference_prune import main as reference_prune_main
        return reference_prune_main(sys.argv[2:])
    if sys.argv[1:2] == ["reference-classify"]:
        from .reference_classify import main as reference_main
        return reference_main(sys.argv[2:])
    if sys.argv[1:2] == ["classify"]:
        from .classify import main as classify_main
        return classify_main(sys.argv[2:])
    if sys.argv[1:2] == ["sweep"]:
        from .sweep import main as sweep_main
        return sweep_main(sys.argv[2:])
    if sys.argv[1:2] == ["probe"]:
        from .probe import main as probe_main
        return probe_main(sys.argv[2:])
    parser = argparse.ArgumentParser(prog="stage1")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("trim")
    cmd.add_argument("--project", type=Path, required=True)
    cmd.add_argument("--targets", required=True)
    cmd.add_argument("--out", type=Path, required=True)
    cmd.add_argument("--toolchain-check", action="store_true")
    cmd.add_argument("--scope-module", help="build and edit only this module and its Lake import closure")
    cmd.add_argument("--baseline-only", action="store_true", help="publish the gated unpruned copy")
    cmd.add_argument("--no-module-cut", action="store_true", help=argparse.SUPPRESS)
    cmd.add_argument("--module-only", action="store_true", help="stop after the gated module closure pass")
    cmd.add_argument("--cone-only", action="store_true", help="freeze the cone without declaration edits")
    cmd.add_argument("--fresh-kernel-replay", action="store_true",
                     help="replay a scoped Lean 4.33.1, 4.34.0-rc2 or 4.34.1 project from stock leanchecker's empty kernel environment")
    cmd.add_argument("--seed-baseline", type=Path,
                     help="APFS-clone a trusted earlier run's Lake build for the identical input and targets")
    cmd.add_argument("--resume-verified", type=Path,
                     help="reuse an unchanged verified unpruned baseline; gate all new candidates")
    cmd.add_argument("--reuse-cone-from", type=Path,
                     help="reuse a completed cone for the identical verified input, mode and helper")
    cmd.add_argument("--max-declaration-modules", type=int,
                     help="bound a declaration pilot, inspecting modules nearest the targets first")
    cmd.add_argument("--cleanup-failed-candidates", action="store_true",
                     help="erase only generated unpublished failed or superseded candidate scratch")
    cmd.add_argument("--closure-copy", action="store_true",
                     help="omit outside-closure modules before copying the warm module-pass workspace")
    cmd.add_argument("--isolate-packages", action="store_true",
                     help="clone dependency build state without changing retained baseline permissions")
    cmd.add_argument("--minimum-free-bytes", type=int, default=MIN_FREE)
    cmd.add_argument("--workspace-root", type=Path)
    cmd.add_argument("--workspace-cap-bytes", type=int)
    cmd.add_argument("--cone", choices=("auto", "import", "stream"), default="auto")
    cmd.add_argument("--stream-threshold", type=int, default=256,
                     help="auto mode streams above this target import-closure module count")
    for name, seconds in (("baseline", 10800), ("module", 1800), ("cone", 1800),
                          ("plan", 1800), ("inspect", 120), ("rebuild", 3600),
                          ("gate", 1800), ("search", 10800)):
        cmd.add_argument(f"--{name}-seconds", type=int, default=seconds)
    cmd.add_argument("--tier", choices=("auto", "kernel", "full"), default="auto")
    cmd.add_argument("--comparator-reason", help="explanation for explicitly choosing kernel tier")
    cmd.add_argument("--nanoda", type=lambda p: Path(p).resolve(),
                     help="run an additional compatible nanoda_bin, identified by SHA-256")
    cmd.add_argument("--cache", action="store_true", help="run the project's documented Mathlib cache command")
    cmd.add_argument("--lake-update", action="store_true",
                     help="run the project's documented Lake update and hooks in the copy")
    cmd.add_argument("--expect-package", action="append", default=[], metavar="NAME=REV",
                     help="verify this resolved package pin after the documented Lake update")
    cmd.add_argument("--build-on-cache-failure", action="store_true")
    cmd.add_argument("--approval-receipt", type=Path)
    cmd.add_argument("--max-seconds", type=int, default=600)
    args = parser.parse_args()
    if args.comparator_reason and args.tier != "kernel":
        parser.error("--comparator-reason requires --tier kernel")
    if args.max_seconds <= 0:
        parser.error("--max-seconds must be positive")
    if args.minimum_free_bytes < MIN_FREE:
        parser.error(f"minimum free space cannot be below {MIN_FREE:,} bytes")
    if bool(args.workspace_root) != bool(args.workspace_cap_bytes) or (args.workspace_cap_bytes is not None and args.workspace_cap_bytes <= 0):
        parser.error("workspace root and positive cap must be supplied together")
    if args.stream_threshold < 0 or any(getattr(args, name + "_seconds") <= 0 for name in
            ("baseline", "module", "cone", "plan", "inspect", "rebuild", "gate", "search")):
        parser.error("phase budgets must be positive and stream threshold nonnegative")
    if args.resume_verified and (args.seed_baseline or args.lake_update or args.cache):
        parser.error("verified resume cannot update, download or replace its baseline")
    if args.reuse_cone_from and not args.resume_verified:
        parser.error("cone reuse requires a verified baseline resume")
    if args.max_declaration_modules is not None and args.max_declaration_modules <= 0:
        parser.error("declaration module limit must be positive")
    if args.expect_package and (not args.lake_update or
                                any("=" not in pin or not all(pin.split("=", 1)) for pin in args.expect_package)):
        parser.error("--expect-package NAME=REV requires --lake-update")
    direct = False
    if args.approval_receipt:
        receipt = json.loads(args.approval_receipt.read_text())
        direct = (receipt.get("approved_by") == "Os" and receipt.get("cost_usd") == 0
                  and receipt.get("argv") == sys.argv[1:] and args.tier == "kernel"
                  and args.max_seconds <= 27000)
        if not direct:
            parser.error("direct approval must bind the exact zero-cost, bounded kernel command")
    if args.max_seconds > 600 and not direct and not (os.environ.get("PROOF_REDUCER_ATTEMPT_ID")
                                       and os.environ.get("PROOF_REDUCER_JOB_RECORD")):
        parser.error("runs over ten minutes require an approved dashboard attempt or a direct approval receipt")
    try:
        trim(args)
    except (BudgetExceeded, CommandFailed, ValueError, OSError) as exc:
        print(f"stage1: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
