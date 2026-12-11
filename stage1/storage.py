"""Shared, compiler-isolated caches and a resumable real-volume growth budget."""
import json
import os
from pathlib import Path
import platform
import shutil
import hashlib


def cache_layout(base, pin, commit):
    """Share downloads/readers, never a mutable project's Lake build tree."""
    root = Path(base).resolve() / (pin.split(':v', 1)[1] + '-' + commit[:12]) / (
        platform.system() + '-' + platform.machine())
    identity = dict(pin=pin, compiler_commit=commit, system=platform.system(), machine=platform.machine())
    marker = root / 'identity.json'
    if marker.exists() and json.loads(marker.read_text()) != identity:
        raise ValueError('Shared cache compiler identity differs')
    from .runtime import atomic
    root.mkdir(parents=True, exist_ok=True)
    atomic(marker, identity)
    paths = {key: root / leaf for key, leaf in {
        'MATHLIB_CACHE_DIR': 'mathlib', 'LAKE_CACHE_DIR': 'lake',
        'STAGE1_STREAM_CACHE': 'native-helpers', 'ELAN_HOME': 'elan'}.items()}
    for path in paths.values():
        path.mkdir(exist_ok=True)
    return root, paths


def create_budget(path, volume, cap_bytes):
    """The starting sample survives --resume; replenishing space adds no budget.

    The maximum observed volume-free decline includes other writers, shared
    caches and APFS metadata. It is deliberately conservative, not an assertion
    of exclusive directory ownership. Clone folder sizes are never summed.
    """
    from .runtime import atomic
    volume = Path(volume).resolve()
    if path.exists():
        value = json.loads(path.read_text())
        if value['cap_bytes'] != cap_bytes or value['volume'] != str(volume):
            raise ValueError('Resume storage budget differs from the original run')
        if value['device'] != volume.stat().st_dev:
            raise ValueError('Run budget volume device changed')
    else:
        value = dict(schema=1, volume=str(volume), device=volume.stat().st_dev,
                     cap_bytes=cap_bytes, start_free_bytes=shutil.disk_usage(volume).free,
                     accounting='maximum observed real volume-free decline; includes other writers and shared caches')
        atomic(path, value)
    return value


class VolumeBudget:
    def __init__(self, path):
        self.path = Path(path)
        self.config = json.loads(self.path.read_text())
        self.volume = Path(self.config['volume'])
        self.status_path = self.path.with_name('volume-budget-status.json')
        self.peak = 0
        if self.status_path.exists():
            self.peak = json.loads(self.status_path.read_text())['peak_volume_growth_bytes']

    def sample(self, *, need=0, reserve=0, enforce=True):
        from .runtime import BudgetExceeded
        if self.volume.stat().st_dev != self.config['device']:
            raise BudgetExceeded('Run budget volume disappeared or changed')
        if self.status_path.exists():
            self.peak = max(self.peak, json.loads(self.status_path.read_text())['peak_volume_growth_bytes'])
        free = shutil.disk_usage(self.volume).free
        growth = max(0, self.config['start_free_bytes'] - free)
        self.peak = max(self.peak, growth)
        cap = self.config['cap_bytes']
        row = dict(**self.config, current_free_bytes=free,
                   observed_volume_growth_bytes=growth, peak_volume_growth_bytes=self.peak,
                   estimated_next_step_bytes=need, shutdown_reserve_bytes=reserve,
                   admitted=self.peak + need + reserve < cap)
        if not row['admitted'] and enforce:
            self.save(row)
            raise BudgetExceeded(f'run volume-growth cap: {self.peak:,} observed + {need:,} step + '
                                 f'{reserve:,} reserve >= {cap:,} bytes')
        # Persist the high-water mark for nested pass supervisors and --resume.
        self.save(row)
        return row

    def save(self, row):
        from .runtime import atomic
        import fcntl
        # All supervisors share this high-water mark. Never replace a larger
        # already-written measurement with an older parent's smaller sample.
        with self.path.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if self.status_path.exists():
                self.peak = max(self.peak, json.loads(self.status_path.read_text())['peak_volume_growth_bytes'])
                row['peak_volume_growth_bytes'] = self.peak
            atomic(self.status_path, row)


def active_budget():
    path = os.environ.get('PROOF_REDUCER_VOLUME_BUDGET')
    return VolumeBudget(path) if path else None


def baseline_slot(cache, identity):
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    return Path(cache) / 'baselines' / (key + '.json')


def remember_baseline(cache, seed, check=lambda: None):
    """A verified workspace is a COW seed, never a writable shared build tree."""
    from .runtime import atomic, sha, manifest
    seed = Path(seed).resolve()
    identity = json.loads((seed / 'identity.json').read_text())
    gate = json.loads((seed / 'gate.json').read_text())
    checkpoint = json.loads((seed / 'checkpoint.json').read_text())
    if (not gate.get('passed') or gate.get('tier') != 'kernel' or not checkpoint.get('complete')
            or not checkpoint.get('baseline_passed')):
        raise ValueError('Only a completed kernel baseline can seed the cache')
    work = (seed / 'work').resolve()
    if manifest(work) != identity['files']:
        raise ValueError('Shared baseline source differs from its exact identity')
    artifacts = {}
    for number,path in enumerate((work / '.lake/build/lib/lean').rglob('*')):
        if number % 64 == 0:check()
        if path.is_file() and path.name.endswith(('.olean', '.olean.server', '.olean.private', '.ilean')):
            if path.is_symlink():
                raise ValueError('Baseline artifact is a symlink')
            artifacts[path.relative_to(work).as_posix()] = sha(path)
    entry = dict(seed=str(seed), identity=identity, identity_sha256=sha(seed / 'identity.json'),
                 gate_sha256=sha(seed / 'gate.json'), root_artifacts=artifacts,
                 policy='COW clone only; complete new baseline build and kernel gate remain mandatory')
    slot = baseline_slot(cache, identity)
    slot.parent.mkdir(exist_ok=True)
    atomic(slot, entry)
    return slot


def cached_baseline(cache, identity, check=lambda: None):
    from .runtime import sha
    slot = baseline_slot(cache, identity)
    if not slot.is_file():
        return None
    value = json.loads(slot.read_text())
    seed = Path(value['seed'])
    if not seed.exists():
        return None
    if (value['identity'] != identity or sha(seed / 'identity.json') != value['identity_sha256']
            or sha(seed / 'gate.json') != value['gate_sha256']):
        raise ValueError('Shared baseline identity/gate changed')
    checkpoint=json.loads((seed / 'checkpoint.json').read_text())
    if not checkpoint.get('complete') or not checkpoint.get('baseline_passed'):
        raise ValueError('Shared baseline checkpoint is incomplete')
    work = (seed / 'work').resolve()
    actual={p.relative_to(work).as_posix() for p in (work/'.lake/build/lib/lean').rglob('*')
            if p.is_file() and p.name.endswith(('.olean','.olean.server','.olean.private','.ilean'))}
    if actual!=set(value['root_artifacts']):
        raise ValueError('Shared baseline compiled artifact set changed')
    for number,(relative, digest) in enumerate(value['root_artifacts'].items()):
        if number % 64 == 0:check()
        path = work / relative
        if not path.is_file() or path.is_symlink() or sha(path) != digest:
            raise ValueError('Shared baseline compiled artifact changed: ' + relative)
    return seed


def writable_clone(root, runner):
    """Unseal only copied inodes; the retained baseline remains read-only."""
    changed = 0
    for number, (folder, dirs, files) in enumerate(os.walk(root, followlinks=False)):
        if number % 64 == 0:
            runner.check(root)
        for path in [Path(folder), *(Path(folder) / name for name in dirs + files)]:
            if path.is_symlink():
                continue
            mode = path.stat().st_mode
            if not mode & 0o200:
                path.chmod(mode | 0o200)
                changed += 1
    return changed


def finished_scratch(state, *, erase=False):
    """Record/reap only unpublished root build payload after the command stops.

    Every pass result and baseline stays resumable. Setup/trace, dependency
    caches, sources and audit records are never cleanup candidates. Erasure is
    opt-in; the default writes only the proposal and observed free space.
    """
    from .reference_batches import artifact_snapshot
    from .runtime import atomic
    state = Path(state).resolve()
    protected = {(state / 'baseline-work').resolve()}
    links = []
    candidates = []
    for folder, dirs, files in os.walk(state / 'passes', followlinks=False):
        root = Path(folder)
        for name in list(dirs) + files:
            path = root / name
            if path.is_symlink():
                links.append(path.resolve())
        dirs[:] = [name for name in dirs if name not in {'.lake', '.git', 'evidence', 'preseed-lake', 'packages', 'cache', 'caches'}
                   and not (root / name).is_symlink()]
        if root.name in {'candidate', 'module-candidate'}:
            candidates.append(root)
    protected.update(links)
    proposals = []
    for root in candidates:
        if any(root == keep or keep.is_relative_to(root) for keep in protected):
            continue
        if (root.parent / 'published-workspace.json').exists():
            continue
        entries = artifact_snapshot(root)
        proposals.append(dict(workspace=str(root), files=entries,
                              logical_bytes=sum(row[2] for row in entries.values())))
    before = shutil.disk_usage(state).free
    erased = 0
    if erase:
        # A kept setup file may name an unpublished workspace. Refuse the
        # entire cleanup, rather than turning a warm result into a rebuild.
        for keep in protected:
            for path in (keep / '.lake/build/ir').rglob('*.setup.json'):
                text = path.read_text()
                if any(proposal['workspace'] in text for proposal in proposals):
                    raise ValueError('Kept setup state references finished scratch: ' + str(path))
        for proposal in proposals:
            root = Path(proposal['workspace'])
            for relative, expected in proposal['files'].items():
                path = root / relative
                st = path.lstat()
                if path.is_symlink() or (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns) != expected:
                    raise ValueError('Finished scratch changed during cleanup')
                path.unlink()
                erased += 1
    value = dict(schema=1, erase_authorized=erase, erased_files=erased, proposals=proposals,
                 protected_workspaces=sorted(map(str, protected)),
                 free_before_bytes=before, free_after_bytes=shutil.disk_usage(state).free,
                 gain_is_real_volume_delta=True,
                 preserved='sources, setup, traces, logs, receipts, provenance, evidence, dependency caches and every result link')
    atomic(state / 'finished-scratch.json', value)
    return value
