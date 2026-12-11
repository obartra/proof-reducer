"""Source-closed class A batches and strictly private failed-output cleanup."""

from collections import defaultdict, deque
import json
from pathlib import Path
import shutil
import time

from .references import closed_removals
from .runtime import atomic, sha
from .sweep import edits_from, leaves_first


def inventory_recovery(previous, identity, reference_sha, prior_plan, edits, ids, edges, absent):
    """Retain failed inventory groups and their dependencies, never blame a name.

    Only diagnostics are reused. The new candidate starts from the unchanged
    verified input and must independently pass the ordinary complete gate.
    """
    from .references import observed_module_groups

    checkpoint = json.loads((previous / "checkpoint.json").read_text())
    result = json.loads((previous / "reference-results.json").read_text())
    plan = json.loads((previous / "plan.json").read_text())
    if (not checkpoint["complete"]
            or json.loads((previous / "identity.json").read_text()) != identity
            or json.loads((previous / "reference-input.json").read_text())["sha256"] != reference_sha
            or result["phases"]["A"]["accepted_commands"]
            or plan["edits"] != prior_plan["edits"]
            or plan.get("hint_edits", []) != prior_plan.get("hint_edits", [])):
        raise ValueError("inventory recovery requires a completed unchanged run of this verified input and reference graph")
    groups = observed_module_groups(previous)
    if not groups:
        raise ValueError("inventory recovery requires a built inventory failure")
    allowed = set(edits)
    for group in groups:
        failed = json.loads(Path(group["failed_trial"]).read_text())
        if not set(edits_from(failed["edits"])) - set(edits_from(prior_plan["edits"])) <= allowed:
            raise ValueError("inventory failure contains cuts outside the current proposals")
    modules = {m for g in groups for m in g["modules"]}
    direct = {e for e in edits if e.module in modules}
    if not direct:
        raise ValueError("inventory failure groups do not overlap current proposals")
    universe = {ids[e] for e in edits}
    safe = closed_removals({ids[e] for e in edits if e not in direct}, universe, edges, absent)
    retained = {e: ("restored unresolved compiled-inventory module group; individual necessity unproved"
                    if e in direct else "retained source dependency of an unresolved compiled-inventory group")
                for e in edits if ids[e] not in safe}
    return retained, dict(previous=str(previous.resolve()), groups=groups,
                         previous_result_sha256=sha(previous / "reference-results.json"),
                         previous_plan_sha256=sha(previous / "plan.json"),
                         reference_sha256=reference_sha,
                         directly_retained_commands=len(direct), retained_commands=len(retained),
                         retry_commands=len(edits) - len(retained),
                         individual_necessity_proved=False)


def frozen_input(ref, accepted, mapping, finishing):
    """Revalidate the original graph; a verified descendant adds exact cuts only."""
    original = Path(ref["inputs"]["accepted"])
    if sha(original / "plan.json") != ref["inputs"]["accepted_plan_sha256"]:
        raise ValueError("frozen reference ancestor changed")
    prior = json.loads((accepted / "plan.json").read_text())
    fixed = edits_from(ref["inputs"]["fixed"])
    if sha(accepted / "plan.json") == ref["inputs"]["accepted_plan_sha256"]:
        return fixed
    if not finishing:
        raise ValueError("reference accepted input changed; descendant requires finish mode")
    if prior.get("original_classification_sha256") != ref["inputs"]["original_sha256"]:
        raise ValueError("descendant uses another original classification")
    old = json.loads((original / "plan.json").read_text())
    current = set(edits_from(prior["edits"]))
    original_edits = set(edits_from(old["edits"]))
    allowed = set(edits_from(mapping["edits"]))
    if not original_edits <= current or not current - original_edits <= allowed:
        raise ValueError("descendant is not an exact extension of the frozen source plan")
    # prepare() independently verifies the completed gate, provenance, every
    # source byte and all retained hint edits. Bind the intervening graph too.
    binding = json.loads((accepted / "reference-input.json").read_text())
    graph_path = Path(binding["path"]) / "references.json.gz"
    if sha(graph_path) != binding["sha256"] or prior.get("reference_input_sha256") != binding["sha256"]:
        raise ValueError("descendant reference binding changed")
    return fixed


def setup_snapshot(root, modules):
    """Freeze setup state for an exact-path private retry; never erase it."""
    result = {}
    for module in modules:
        path = root / '.lake/build/ir' / (module.replace('.', '/') + '.setup.json')
        if not path.is_file() or path.is_symlink():
            raise ValueError('warm retry has no regular setup state: ' + module)
        value = json.loads(path.read_text())
        if (set(value) != {'plugins', 'package', 'options', 'name', 'isModule', 'importArts', 'dynlibs'}
                or value['name'] != module):
            raise ValueError('unsupported warm setup state: ' + module)
        result[module] = sha(path)
    return result


class BatchPlanner:
    def __init__(self, index, root, paths, runner=None, *, seed_root=None, reuse_setup=False):
        self.root, self.paths, self.runner = root, paths, runner
        self.seed_root, self.reuse_setup = seed_root, reuse_setup
        self.reverse, self.aliases = defaultdict(set), defaultdict(set)
        self.index = index
        for row in index:
            for imported in row["imports"]:
                self.reverse[imported].add(row["module"])
        for module, path in paths.items():
            self.aliases[path].add(module)
        self.footprints = {}
        self.refresh()

    def refresh(self):
        self.invalidated = set()
        for row in self.index:
            module = row["module"]
            files = set()
            for folder in ("lib/lean", "ir"):
                stem = self.root / ".lake/build" / folder / module.replace(".", "/")
                files.update(p for p in stem.parent.glob(stem.name + ".*") if p.is_file())
            if any(p.is_symlink() for p in files):
                raise ValueError("prospective root artifact is a symlink")
            required = [self.root / ".lake/build/lib/lean" / (module.replace(".", "/") + ".olean"),
                        self.root / ".lake/build/ir" / (module.replace(".", "/") + ".setup.json")]
            if not all(p in files for p in required) and self.seed_root is not None:
                # The verified input supplies a complete conservative size
                # basis for payload removed by failed-candidate cleanup.
                files = set()
                for folder in ('lib/lean', 'ir'):
                    stem = self.seed_root / '.lake/build' / folder / module.replace('.', '/')
                    files.update(p for p in stem.parent.glob(stem.name + '.*') if p.is_file())
                if any(p.is_symlink() for p in files):
                    raise ValueError('warm footprint seed contains a symlink')
                required = [self.seed_root / '.lake/build/lib/lean' / (module.replace('.', '/') + '.olean'),
                            self.seed_root / '.lake/build/ir' / (module.replace('.', '/') + '.setup.json')]
                self.invalidated.add(module)
            if all(p in files for p in required):
                self.footprints[module] = sum(p.stat().st_size for p in files
                                             if not self.reuse_setup or not p.name.endswith('.setup.json'))
            else:
                # A known failed trial can invalidate its generated artifacts.
                # Retain the last measured complete basis for their rewrite;
                # missing artifacts on first admission never acquire a budget.
                if self.footprints.get(module) is not None:
                    self.invalidated.add(module)
                self.footprints.setdefault(module, None)

    def estimate(self, edits):
        changed = {self.paths[e.module] for e in edits}
        affected = {m for p in changed for m in self.aliases[p]} | self.invalidated
        pending = list(affected)
        while pending:
            for module in self.reverse[pending.pop()] - affected:
                affected.add(module)
                pending.append(module)
        missing = sorted(m for m in affected if self.footprints[m] is None)
        logical = None if missing else sum(self.footprints[m] for m in affected) + sum(p.stat().st_size for p in changed | {self.paths[m] for m in self.invalidated})
        return dict(directly_edited_modules=len(changed), invalidated_modules_requiring_rebuild=len(self.invalidated), affected_modules_upper_bound=len(affected),
                    missing_budget_basis_modules=missing, existing_artifact_and_source_logical_bytes=logical,
                    prospective_growth_bytes=None if logical is None else logical * 5 // 4 + 64 * 1024**2 + len(affected) * 65536)

    def choose(self, edits, ids, edges, growth, affected_limit, *, excluded=(), absent=()):
        universe = {ids[e] for e in edits}
        # A sweep can examine thousands of module prefixes against hundreds of
        # thousands of frozen edges. Their dependency relation is invariant
        # throughout this choose() call; index it once, not once per prefix.
        absent = set(absent)
        dependencies = defaultdict(set)
        for edge in edges:
            if edge["consumer"] not in absent and edge["producer"] in universe:
                dependencies[edge["consumer"]].add(edge["producer"])

        def closed_prefix(proposed):
            kept = universe - proposed
            queue = deque(kept)
            while queue:
                for dependency in dependencies[queue.popleft()] - kept:
                    kept.add(dependency)
                    queue.append(dependency)
            return proposed - kept

        requested, chosen, skipped = set(), [], []
        excluded = set(excluded)
        for number, group in enumerate(leaves_first(self.index, edits)):
            if self.runner and number % 64 == 0:
                self.runner.check(self.root)
            additions = {ids[e] for e in group if e not in excluded}
            trial = requested | additions
            closed = closed_prefix(trial)
            candidate = [e for e in edits if ids[e] in closed]
            estimate = self.estimate(candidate)
            if (estimate["prospective_growth_bytes"] is None or
                    estimate["prospective_growth_bytes"] > growth or
                    estimate["affected_modules_upper_bound"] > affected_limit):
                skipped.append(dict(module=group[0].module, **estimate))
                continue
            requested, chosen = trial, candidate
        return chosen, dict(**self.estimate(chosen), selected_commands=len({ids[e] for e in chosen}),
                            growth_allowance_bytes=growth, affected_module_limit=affected_limit,
                            skipped_module_groups=skipped, source_dependencies_closed=True,
                            reused_setup_state=getattr(self,'reuse_setup',False),
                            footprint_seed=str(self.seed_root) if getattr(self,'seed_root',None) else None,
                            basis=("same-path private retry: setup state hash-checked unchanged before/after build; verified-input non-setup payload/source bytes +25%, 64 KiB/module and 64 MiB fixed metadata"
                                   if getattr(self,'reuse_setup',False) else "affected existing root artifact/source logical bytes +25%, 64 KiB/module and 64 MiB fixed metadata; not allocated size or exclusive physical growth"))


def artifact_snapshot(candidate):
    """Only root-package build payload; never packages, setup, trace or records."""
    result = {}
    root = candidate / ".lake/build"
    if root.is_symlink():
        raise ValueError("root build is a symlink")
    for folder in ("lib/lean", "ir", "bin"):
        base = root / folder
        if not base.exists():
            continue
        if base.resolve() != base:
            raise ValueError("root artifact folder has a symlink ancestor")
        for p in base.rglob("*"):
            if p.is_symlink() or not p.is_file():
                continue
            rel = p.relative_to(candidate)
            if (p.name.endswith((".setup.json", ".trace", ".log")) or
                    any(any(word in part.lower() for word in ("cache", "receipt", "provenance", "evidence", "log")) for part in rel.parts)):
                continue
            if p.suffix not in {".olean", ".ilean", ".c", ".o", ".hash"}:
                continue
            s = p.stat()
            result[str(rel)] = (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    return result


def cleanup_failed_changes(candidate, before, evidence, trial):
    """Reap only changed/new root artifacts of a stopped failed private trial."""
    if candidate.name != "candidate" or candidate.is_symlink() or candidate.resolve() != candidate:
        raise ValueError("not a private real candidate")
    if (candidate.parent / "published-workspace.json").exists():
        raise ValueError("cannot clean published output")
    import os
    if os.getenv('PROOF_REDUCER_NO_ERASE')=='1':
        row=dict(candidate=str(candidate),trial=trial,erased_files=0,reason='explicit erase authorization required')
        atomic(evidence/f'failed-artifact-cleanup-{trial:04d}.json',row)
        return row
    free_before = shutil.disk_usage(candidate).free
    after = artifact_snapshot(candidate)
    removed = []
    for rel, m in after.items():
        if before.get(rel) == m:
            continue
        p = candidate / rel
        if p.resolve() != p:
            raise ValueError("failed artifact has a symlink ancestor")
        p.unlink()
        removed.append(dict(path=rel, metadata=m))
    row = dict(candidate=str(candidate), trial=trial, at=time.time(), files=removed,
               erased_files=len(removed), free_before_bytes=free_before,
               free_after_bytes=shutil.disk_usage(candidate).free,
               scope="changed/new root artifacts of failed unpublished trial; setup, trace/logs, dependency caches and records retained")
    atomic(evidence / f"failed-artifact-cleanup-{trial:04d}.json", row)
    return row
