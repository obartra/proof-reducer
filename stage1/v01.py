"""Unattended orchestration of the existing Stage 1 passes (kernel tier)."""
from __future__ import annotations
from . import messages
import copy
import gzip
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request

from .adapter import challenge_modules, covering_modules, chosen_targets, needed_paths, solution_targets, PIN, PIN433, PIN433RC2, PIN4330, PIN434, COMPILERS, adapter_for, target_spec
from .runtime import clone_folder, Runner, BudgetExceeded, MemoryExceeded, CommandFailed, atomic, copy_budget, manifest, sha, tree_sha

SUPPORTED = {pin: spec.commit for pin, spec in COMPILERS.items()}
PASS_ORDER=('baseline','compiled-plan','merged-candidate','module-closure','closure-baseline','cone','inventories',
            'classify','sweep','references','reference-A-generated-audit','patches','emit')


def emission_inventory_plan(index, mapping, aggregator):
    """Freeze the existing generated-audit policy before the output build.

    The only planned module addition is an empty import-only library. Authored
    anchors and unknown records retain the same exactness as declaration passes.
    """
    from .generated_inventory import prepare
    if aggregator in {row['module'] for row in index}:
        raise ValueError('output library already exists in retained inventory')
    baseline = [*index, {'module': aggregator, 'declarations': []}]
    return baseline, prepare(baseline, [], mapping)


def emitted_artifacts(root, modules, receipt):
    """Require materialized compiler outputs before any emitted-project gate."""
    rows=[]; missing=[]
    for module in sorted(modules):
        outputs={}
        for suffix in ('.olean','.ilean'):
            path=root/'.lake/build/lib/lean'/Path(*module.split('.')).with_suffix(suffix)
            if not path.is_file():
                missing.append(str(path.relative_to(root)))
            else:
                outputs[suffix]={'path':str(path.relative_to(root)),'sha256':sha(path)}
        rows.append({'module':module,'outputs':outputs})
    data={'passed':not missing,'before_gate':True,'modules':rows,'missing':missing}
    atomic(receipt,data)
    if missing:
        raise ValueError('Emitted compiler artifacts missing before gate: '+', '.join(missing))
    return data


def measured_rows(rows):
    """Present sequential deltas, preserving immutable original pass reports."""
    rows=sorted(copy.deepcopy(rows),key=lambda row:PASS_ORDER.index(row['pass']))
    module=next((row for row in rows if row['pass']=='module-closure'),None)
    previous={}
    for row in rows:
        scopes=row.get('scopes') or {}
        if row['pass']=='baseline' and module:
            # The bootstrap's historical baseline report includes unbuilt root
            # sources. The compiled module pass supplies the exact target scope.
            value=module['scopes']['closure']['before']
            scopes['closure']={'before':copy.deepcopy(value),'after':copy.deepcopy(value)}
        for scope,counts in scopes.items():
            if scope in previous:counts['before']=copy.deepcopy(previous[scope])
            previous[scope]=copy.deepcopy(counts['after'])
            before,after=counts['before'],counts['after']
            scopes[scope]={'before':before,'after':after,'reduction':{
                key:before.get(key)-after.get(key) if isinstance(before.get(key),int) and isinstance(after.get(key),int) else None
                for key in ('files','lines','leanlean_tokens','declarations')}}
        if 'whole_package' in scopes:
            row['total']={k:scopes['whole_package'][k] for k in ('before','after')}
    return rows


def preserve_git_context(source, root, state, runner):
    """Private Git identity for content-addressed project caches; input stays read-only.

    Mathlib-based projects can cache their own outputs only when HEAD, tracked
    source and lockfiles agree. Copying source without Git silently loses that
    identity. A private clone supplies objects and index without sharing mutable
    Git state or changing the source working tree.
    """
    if (root/'.git').exists() or not (source/'.git').exists():
        return
    # An unborn branch has no commit or tracked tree to reproduce.
    head = subprocess.run(['git','rev-parse','--verify','HEAD'],cwd=source,capture_output=True)
    if head.returncode and subprocess.run(['git','symbolic-ref','-q','HEAD'],cwd=source,
                                         capture_output=True).returncode == 0:
        refs = subprocess.run(['git','show-ref','--head'],cwd=source,capture_output=True)
        if refs.returncode == 1:
            return
    context=state/'baseline-git-context'
    if not (context/'.git').exists():
        runner.run('private-git-context',['git','clone','--no-checkout','--no-hardlinks',
                   str(source),str(context)],state)
    runner.admit('private-git-context-export',root,65536,basis='rename private Git metadata')
    (context/'.git').rename(root/'.git')
    runner.run('private-git-index',['git','reset','--mixed','--quiet','HEAD'],root)


def reuse_project_build(source, root, runner, *, own_build=False):
    """Start from a copy of the project's own dependencies. Lake rebuilds what is out of date.

    Only quick runs also copy the project's own compiled files. The copy keeps
    file times and never writes to the input. The packages folder can be a link,
    as it is in a project that `trim` made.
    """
    origin,place=source/'.lake',root/'.lake'
    if not origin.is_dir() or origin.is_symlink() or place.exists():return
    copies=[]
    if own_build:
        copies=[(p,place/p.name) for p in sorted(origin.iterdir()) if p.name!='packages' and p.is_dir() and not p.is_symlink()]
    packages=origin/'packages'
    if packages.is_dir():copies.append((packages.resolve(),place/'packages'))
    if not copies:return
    place.mkdir()
    if sys.platform=='darwin':
        for here,there in copies:
            need,basis=copy_budget(here,clone=True)
            runner.admit('copy-project-build',root,need,basis=basis)
            if clone_folder(here,there):continue
            try:runner.run('copy-project-build',['/bin/cp','-c','-R','-P','-p',str(here),str(there)],root)
            except CommandFailed as exc:
                if exc.receipt['exit_code']<0:raise
                shutil.rmtree(there,ignore_errors=True)
        return
    # Lean writes a new .olean and renames it over the old one. It never changes
    # one in place, so the copy can share those of the dependencies.
    tree=[]
    need=0
    for origin,place_at in copies:
        for folder,dirs,names in os.walk(origin):
            files=[(name,place_at.name=='packages' and '.olean' in name) for name in names]
            links=[name for name in dirs if os.path.islink(os.path.join(folder,name))]
            need+=sum(os.lstat(os.path.join(folder,name)).st_size for name,linked in files if not linked)
            tree.append((folder,os.path.join(place_at,os.path.relpath(folder,origin)),files,links))
    runner.admit('copy-project-build',root,need+2**28,basis='logical bytes of files that are not shared')
    for folder,target,files,links in tree:
        os.makedirs(target,exist_ok=True)
        for name in links:
            os.symlink(os.readlink(os.path.join(folder,name)),os.path.join(target,name))
        for name,linked in files:
            here,there=os.path.join(folder,name),os.path.join(target,name)
            if linked and not os.path.islink(here):
                try:
                    os.link(here,there)
                    continue
                except OSError:pass
            shutil.copy2(here,there,follow_symlinks=False)


def compiled_module_paths(adapter, root, paths, candidates):
    """All explicitly built root modules already form the complete local scope."""
    candidates=set(candidates)
    if not candidates <= paths.keys():raise ValueError('unknown baseline build module')
    if candidates==set(paths):
        return dict(paths)
    closure=set()
    covered=covering_modules(candidates,paths)
    for module in sorted(candidates,key=lambda m:(m in covered,m)):
        # The compiled closure that lists a module also lists all its imports.
        if module in closure:continue
        request=adapter.new_path('build-root','.txt');request.write_text(module)
        imported,_=adapter.native(root,'build-root-closure',['closure',str(request)])
        closure.update(imported)
    return {m:p for m,p in paths.items() if m in closure}


def python_shims(state, runner):
    """Build hooks must see the supported interpreter that runs this CLI."""
    directory=state/'cache/python-bin'
    runner.admit('python-build-hook-path',state,65536,basis='two interpreter aliases in the owned run cache')
    directory.mkdir(exist_ok=True)
    interpreter=Path(sys.executable).resolve()
    for name in ('python3','python'):
        link=directory/name
        if link.is_symlink():
            if link.resolve()!=interpreter:
                raise ValueError('Resume requires the original Python interpreter')
        elif link.exists():
            raise ValueError('Interpreter alias path is not an owned symlink')
        else:link.symlink_to(interpreter)
    return directory


def compiler_pin(project):
    pin = (project / 'lean-toolchain').read_text().strip()
    if pin not in SUPPORTED:
        raise messages.Problem(messages.Message('unsupported-lean',f'Lean {pin.split(":v")[-1]} isn’t supported.',
            messages.version_hint(pin,SUPPORTED)),f'Unsupported Lean toolchain {pin}. Supported: ' + ', '.join(SUPPORTED))
    return pin


def lake_package_directory_name(encoded):
    """Lake PackageEntry.dirName is Name.toString(escape := false).

    Decode serialized quoted Name components, then require a single safe path
    component. No guessed alias, missing-directory fallback or dependency fetch.
    Unknown/malformed encodings stay rejected before Lake can resolve packages.
    """
    if not isinstance(encoded, str) or not encoded or encoded == '[anonymous]':
        raise ValueError('invalid Lake package name')
    parts, i = [], 0
    while i < len(encoded):
        if encoded[i] == '«':
            end = encoded.find('»', i + 1)
            if end < 0:raise ValueError('invalid quoted Lake package name')
            part = encoded[i + 1:end];i = end + 1
            if '«' in part:raise ValueError('invalid quoted Lake package name')
        else:
            end = encoded.find('.', i)
            if end < 0:end = len(encoded)
            part = encoded[i:end];i = end
            if any(c.isspace() or c in '«»' for c in part):
                raise ValueError('invalid Lake package name')
        if not part:raise ValueError('empty Lake package name component')
        parts.append(part)
        if i < len(encoded):
            if encoded[i] != '.' or i + 1 == len(encoded):
                raise ValueError('invalid Lake package name separator')
            i += 1
    value = '.'.join(parts)
    if value in {'.','..'} or any(c in '/\\' or ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('Lake package name is not a safe directory component')
    return value


def compiled_input_ready(project):
    """Refuse fast analysis before Lake can fetch missing project dependencies."""
    library=project/'.lake/build/lib/lean'
    if not library.is_dir() or next(library.rglob('*.olean'),None) is None:
        raise ValueError('report --fast requires a locally compiled project; run lake build first')
    lock=project/'lake-manifest.json'
    if lock.is_file():
        data=json_read(lock);directory=Path(data.get('packagesDir') or '.lake/packages')
        if directory.is_absolute() or '..' in directory.parts:
            raise ValueError('fast-analysis package directory must stay inside the project')
        for package in data.get('packages',[]):
            path=(project/package['dir']) if package.get('type')=='path' and package.get('dir') else project/directory/lake_package_directory_name(package['name'])
            if not path.is_dir():
                raise ValueError('report --fast will not fetch missing dependency '+package['name'])


def validate_local_dependencies(project):
    """Apply the existing trimmer's copied-workspace boundary before Lake."""
    import tomllib
    for filename in ('lake-manifest.json','lakefile.toml'):
        path=project/filename
        if not path.exists():continue
        try:
            data=json_read(path) if filename.endswith('.json') else tomllib.loads(path.read_text())
        except (tomllib.TOMLDecodeError,json.JSONDecodeError) as exc:
            raise messages.Problem(messages.Message('lake-setup',f'Lake can’t read {filename}.',
                f'Correct the syntax in {filename} and retry.',str(exc)),str(exc)) from exc
        for dependency in data.get('packages',[]) if filename.endswith('.json') else data.get('require',[]):
            value=dependency.get('dir') or dependency.get('path')
            if value and not (project/value).resolve().is_relative_to(project.resolve()):
                raise ValueError('Local dependency escapes the copied project: '+str(value))


def defaults(memory=None, cpus=None):
    if memory is None:
        if sys.platform == 'darwin':
            try:
                memory = int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'],stderr=subprocess.DEVNULL))
            except (OSError, subprocess.CalledProcessError):
                memory = 5 * 2**30  # One worker when the OS hides the physical memory size.
        else:
            memory = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
    # Use the whole machine, less a margin for the system. Allow 4 GiB for each
    # job, because a build that runs out of memory loses more time than it saves.
    gib = max(1, int(memory / 2**30 * .8))
    return min(cpus or os.cpu_count() or 1, max(1, gib // 4)), gib


def json_read(p):
    return json.loads(p.read_text())


def find_targets(paths, targets, config, solutions):
    """Where to look for the targets.

    A Comparator file says which module proves its results. Another file can
    declare the same names, and Lean can't load both.
    """
    from .adapter import needed_paths
    result=set();rest=set(targets)
    for module,names in sorted(solutions.items()):
        if module not in paths:
            continue
        result.add(module)
        try:
            result|=target_candidates(needed_paths({module},paths),sorted(names),config)
        except ValueError:
            continue
        rest-=names
    if rest or not result:
        result|=target_candidates(paths,[t for t in targets if t in rest] or targets,config)
    return result


def target_candidates(paths, targets, config=None):
    """Source hints select build roots; compiled ownership remains authoritative.

    This never authorizes a deletion. Ambiguous hints build all matching roots;
    missing/incorrect hints fail before any output is accepted.
    """
    if config:
        return {config['solution_module']}
    from .leanlean_tokens import remove_lean_comments
    result=set()
    for target in targets:
        # Inside namespace A, theorem B.t introduces A.B.t. Suffixes are
        # build hints only. Compiled ownership still uses the entire target.
        parts=target.split('.')
        spellings={'.'.join(parts[i:]): '.'.join(parts[:i]) for i in range(len(parts))}
        head=re.compile(r"\b(?:theorem|lemma|def|abbrev|structure|class|inductive|instance|opaque)\s+(" +
                        '|'.join(map(re.escape, spellings)) + r")(?![\w'.])")
        matches=[]; qualified=[]
        for mod,path in paths.items():
            raw=path.read_text()
            if parts[-1] not in raw:
                continue
            source=remove_lean_comments(raw,mask_strings=True)
            for declaration in head.finditer(source):
                parent=spellings[declaration[1]]
                matches.append(mod)
                if not parent or re.search(r"\bnamespace\s+"+re.escape(parent)+r"(?![\w'.])",source):
                    qualified.append(mod)
                    break
        chosen=qualified or matches
        # Comparator challenges deliberately repeat the same names with sorry.
        # Prefer proof-bearing source roots, then authenticate with the compiled
        # target inventory and axiom audit. A sorry-only target still fails.
        proved=[]
        for mod in chosen:
            source=remove_lean_comments(paths[mod].read_text(),mask_strings=True)
            marker=head.search(source)
            tail=source[marker.end():] if marker else ''
            body=re.split(r'(?m)^\s*(?:theorem|lemma|def|end)\b',tail,maxsplit=1)[0]
            if not re.search(r'\bsorry\b',body):proved.append(mod)
        chosen=proved or chosen
        if not chosen:
            raise ValueError(f'Cannot find {target} in the project. Use its full name, including the namespace')
        result.update(chosen)
    if not result <= paths.keys():
        raise ValueError('Target module is absent from the Lake source roots')
    return result


def configure_output(root, owners, evidence):
    """Make bare `lake build` select a generated import-only result library.

    Keep dependency hooks, package options and custom facets. Existing source
    commands are never rewritten here; the config delta is separately planned.
    """
    import tomllib
    from .leanlean_tokens import remove_lean_comments
    lean=root/'lakefile.lean';toml=root/'lakefile.toml'
    original_config=(lean if lean.exists() else toml).read_text()
    name='ProofReducerTrimmed'
    for suffix in range(1000):
        name='ProofReducerTrimmed'+(str(suffix) if suffix else '')
        if not (root/(name+'.lean')).exists() and name not in original_config:break
    if lean.exists():
        before=lean.read_text();masked=remove_lean_comments(before,mask_strings=True)
        edits=[]
        for match in re.finditer(r'@\[([^\]]*)\]',masked):
            if re.search(r'\bdefault_target\b',match.group(1)):
                entries=[s.strip() for s in before[match.start()+2:match.end()-1].split(',') if s.strip()!='default_target']
                edits.append((match.start(),match.end(),'@['+', '.join(entries)+']' if entries else ''))
        after=before
        for start,end,replacement in reversed(edits):after=after[:start]+replacement+after[end:]
        after+=f'\n-- proof-reducer: default build covers the emitted result.\n@[default_target]\nlean_lib {name} where\n  roots := #[`{name}]\n  globs := #[.one `{name}]\n'
        lean.write_text(after);path=lean
        # Lean packages can use a non-default srcDir. The resolved config is
        # queried below by the caller before the aggregator is materialized.
    else:
        before=toml.read_text();data=tomllib.loads(before)
        after=re.sub(r'(?m)^defaultTargets\s*=\s*\[[^\]]*\]',f'defaultTargets = ["{name}"]',before,count=1)
        if 'defaultTargets' not in data:after=f'defaultTargets = ["{name}"]\n'+after
        after+=f'\n[[lean_lib]]\nname = "{name}"\nroots = ["{name}"]\nglobs = ["{name}"]\n'
        expected=copy.deepcopy(data);expected['defaultTargets']=[name]
        expected.setdefault('lean_lib',[]).append({'name':name,'roots':[name],'globs':[name]})
        if tomllib.loads(after)!=expected:raise ValueError('Output Lake configuration edit was not exact')
        toml.write_text(after);path=toml
    atomic(evidence/'output-config-provenance.json',{'path':path.name,'before':before,'after':after,
            'aggregator':name,'imports':sorted(set(owners.values()))})
    return name


def external_environment(path):
    """Bind the actual mount identity before creating any run state."""
    path=path.expanduser().resolve()
    parent = path
    while not parent.exists():
        parent = parent.parent
    if sys.platform == 'darwin' and str(path).startswith('/Volumes/') and not os.getenv('STAGE1_EXTERNAL_VOLUME'):
        import plistlib
        mount=Path('/Volumes')/path.parts[2]
        if (not mount.is_dir() or mount.is_symlink() or
                mount.stat().st_dev==mount.parent.stat().st_dev):
            raise ValueError('External volume is absent; refusing internal fallback')
        info = plistlib.loads(subprocess.check_output(['/usr/sbin/diskutil', 'info', '-plist', str(mount)]))
        if info.get('MountPoint')!=str(mount):
            raise ValueError('External mount point differs from the requested volume')
        if not info.get('GlobalPermissionsEnabled'):
            raise ValueError('External volume must have Owners Enabled')
        os.environ['STAGE1_EXTERNAL_VOLUME'] = info['MountPoint']
        os.environ['STAGE1_EXTERNAL_UUID'] = info['VolumeUUID']
    from .volume_guard import active
    guard = active()
    if guard:
        guard.check(path)


def check_resume_identity(stored, expected):
    if stored.get('gate_policy') != expected.get('gate_policy'):
        raise ValueError('--resume gate policy differs from the original run; use its frozen runtime or a fresh output, never upgrade an old receipt')
    # Resource limits don't change the result, so a run that ran out of memory
    # can resume with fewer jobs or on a larger budget.
    same = lambda identity: {k: v for k, v in identity.items() if k not in ('jobs', 'memory_gib')}
    if same(stored) != same(expected):
        raise ValueError('--resume arguments differ from the original run')


def earlier_build(cache, identity, check, evidence):
    """An earlier run's build of the same project, or None if it has changed since.

    It only saves time. The build, replay, audit and comparison all run again,
    so without it the run starts from scratch.
    """
    from .storage import cached_baseline
    try:
        return cached_baseline(cache, identity, check=check)
    except (OSError, ValueError, KeyError) as exc:
        atomic(evidence / 'baseline-cache-miss.json', dict(reason=str(exc), cloned=False))
        return None


def reuse_cached_build(seed, root, identity, runner, out, evidence):
    from .__main__ import clone_baseline_seed, UnsafeBuildLink
    from .storage import writable_clone
    previous = out / 'preseed-lake'
    try:
        clone_baseline_seed(seed, root, identity, runner, preserve_lake=previous)
    except UnsafeBuildLink as exc:
        atomic(evidence / 'baseline-cache-miss.json', dict(reason=str(exc), cloned=False))
        return
    writable_clone(root / '.lake', runner)
    atomic(evidence / 'warm-baseline.json',
           dict(seed=str(seed), identity_sha256=sha(seed / 'identity.json'),
                cloned=True, all_baseline_gates_rerun=True, previous_lake_preserved=str(previous)))


class Pipeline:
    compiled_data=None  # What the baseline read from the compiled files, for planning.
    ahead={}  # Work on the result that was done while the original was checked.
    original_running=False  # Whether Lean is still checking the original.
    def __init__(self, args):
        self.args = args
        self.progress = getattr(args, 'progress', messages.Progress(True))
        requested=args.out.expanduser().absolute()
        # Resolve parent aliases such as ~/stage1-runs, but preserve our output
        # leaf symlink so --resume still finds its original sibling checkpoint.
        self.out = requested.parent.resolve()/requested.name
        self.state = self.out.with_name(self.out.name + '.proof-reducer')
        local=Path(args.project).expanduser()
        if local.is_dir():
            local=local.resolve()
            if getattr(args,'cache_dir',None) and args.cache_dir.expanduser().resolve().is_relative_to(local):
                raise ValueError('Shared cache must stay outside the input project')
            for destination in (self.out.resolve(),self.state.resolve()):
                if local==destination or destination.is_relative_to(local) or local.is_relative_to(destination):
                    raise ValueError('Input and output/state must be disjoint')
        previous=getattr(args,'baseline_from',None)
        if previous:
            for protected in (previous.resolve(),(previous/'work').resolve(),(previous/'result').resolve()):
                for destination in (self.out.resolve(),self.state.resolve()):
                    if (protected==destination or destination.is_relative_to(protected) or
                            protected.is_relative_to(destination)):
                        raise ValueError('Retained baseline and output/state must be disjoint')
        external_environment(self.state)
        if not args.resume and (os.path.lexists(self.out) or os.path.lexists(self.state)):
            raise messages.Problem(messages.occupied(args,self.state,self.out))
        if args.resume and (self.state.is_symlink() or not (self.state / 'checkpoint.json').is_file()):
            raise messages.Problem(messages.Message('nothing-to-resume',
                f'There’s no run to resume at {self.state}.',
                'Start a new run:\n' + (messages.fresh(args) if os.path.lexists(self.out) or os.path.lexists(self.state)
                                      else messages.command(args,args.out))))
        from .review import read_keep
        self.keep_names = read_keep(getattr(args, 'keep', None))
        self.state.mkdir(parents=True, exist_ok=args.resume)
        for name in ('evidence', 'tmp', 'cache', 'passes'):
            (self.state / name).mkdir(exist_ok=True)
        os.environ['TMPDIR'] = str(self.state / 'tmp')
        os.environ['XDG_CACHE_HOME'] = str(self.state / 'cache')
        os.environ['MATHLIB_CACHE_DIR'] = str(self.state / 'cache/mathlib')
        os.environ['LAKE_CACHE_DIR'] = str(self.state / 'cache/lake')
        # Lake's leanArts cache may return cached artifacts without copying an
        # unimported root's outputs into build/lib/lean. Stock replay/indexing
        # uses the filesystem search path, so materialization is mandatory.
        os.environ['LAKE_RESTORE_ARTIFACTS'] = 'true'
        os.environ['CLANG_MODULE_CACHE_PATH'] = str(self.state / 'cache/clang')
        self.previous_elan_home=Path(os.getenv('ELAN_HOME',str(Path.home()/'.elan')))
        os.environ['ELAN_HOME']=str(self.state/'cache/elan')
        os.environ['STAGE1_STREAM_CACHE'] = str(self.state / 'cache/native-helpers')
        os.environ['LEAN_NUM_THREADS'] = str(args.jobs)
        os.environ['PROOF_REDUCER_RSS_KIB'] = str(args.memory_gib * 1024**2)
        os.environ['PROOF_REDUCER_ATTEMPT_ID'] = self.state.name
        os.environ['PROOF_REDUCER_JOB_RECORD'] = str(self.state / 'checkpoint.json')
        os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
        os.environ['PYTHONPATH'] = str(Path(__file__).resolve().parent.parent) + os.pathsep + os.environ.get('PYTHONPATH','')
        self.minimum_free=getattr(args,'min_free_gib',5)*2**30
        os.environ['STAGE1_MIN_FREE_BYTES']=str(self.minimum_free)
        self.runner = Runner(self.state / 'evidence', args.max_seconds, minimum_free=self.minimum_free)
        # Child pass supervisors have their own 45-second stop transaction.
        # Keep this outer owner alive until they have reaped their native jobs.
        self.runner.shutdown_grace_seconds = 120
        import fcntl
        lockpath=Path(os.getenv('PROOF_REDUCER_HEAVY_LOCK',str(self.state.parent/'.proof-reducer-heavy.lock')))
        self.heavy_lock=lockpath.open('a')
        try:
            fcntl.flock(self.heavy_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('Another proof-reducer heavy job holds '+str(lockpath)) from exc
        # An absolute CLI Python path need not be the ambient `python3` (macOS
        # can still expose 3.9). Project cache hooks often invoke python3 -I.
        from .storage import create_budget, VolumeBudget
        cap=getattr(args,'max_run_bytes',100_000_000_000)
        budget_path=self.state/'volume-budget.json'
        create_budget(budget_path,self.state,cap)
        os.environ['PROOF_REDUCER_VOLUME_BUDGET']=str(budget_path)
        self.runner.volume_budget=VolumeBudget(budget_path)
        os.environ['PROOF_REDUCER_NO_ERASE']='1'  # only the terminal, payload-only cleanup may erase
        os.environ['PATH']=str(python_shims(self.state,self.runner))+os.pathsep+os.environ['PATH']
        self.started = time.time()
        self.active_runner = self.runner
        def stop(*args):
            self.runner.stop()
            self.active_runner.stop()
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        keep_path=self.state/'keep.json'
        self.review_scope=(getattr(args,'selection','extract')=='cleanup' or getattr(args,'command','trim')=='report' or
                           bool(getattr(args,'emit_patches',None)) or bool(getattr(args,'only',None)))
        from .dependency_audit import POLICY
        identity = {'selection':getattr(args,'selection','extract'),'include':getattr(args,'include',[]),
                    'input': args.project, 'targets': args.target, 'subdir': args.subdir,
                    'jobs': args.jobs, 'memory_gib': args.memory_gib,
                    'gate_policy':'analysis-only-no-gate' if getattr(args,'fast',False) else POLICY}
        if self.keep_names or self.review_scope:
            if getattr(args,'selection','extract')=='cleanup':
                identity['cleanup_policy']='numbered-review-v3'
            identity.update(command=getattr(args,'command','trim'),keep=self.keep_names,
                            emit_patches=str(getattr(args,'emit_patches',None)))
        if getattr(args,'merged',False) or getattr(args,'fast',False):
            from .decorated import POLICY as DECORATED_POLICY
            from .wrappers import POLICY as WRAPPER_POLICY
            if getattr(args,'trim_imports',False):
                from .import_trim import POLICY as IMPORT_POLICY
                identity['trim_imports']=IMPORT_POLICY
            identity['wrapper_policy'] = WRAPPER_POLICY
            identity['compiler_attribute_policy'] = DECORATED_POLICY
            identity.update(strategy='merged',analysis_only=getattr(args,'fast',False),
                            stream_threshold=getattr(args,'stream_threshold',64))
        if getattr(args,'only',None):
            from .categories import POLICY as CATEGORY_POLICY
            identity.update(only=args.only,category_policy=CATEGORY_POLICY)
        if getattr(args,'profile',False):
            identity['profile']='phase-cpu-memory-v1'
        if getattr(args,'aggressive',False):
            from .aggressive import POLICY as AGGRESSIVE_POLICY
            identity['aggressive']=AGGRESSIVE_POLICY
        if getattr(args,'analysis_batch_commit',False):
            identity['analysis_batch_commit']='verified-batch-transaction-v1'
        if getattr(args,'root_analysis',False):
            from .root_analysis import POLICY as ROOT_ANALYSIS_POLICY, HELPER as ROOT_HELPER
            identity['root_analysis'] = ROOT_ANALYSIS_POLICY
            identity['root_analysis_helper_sha256'] = sha(ROOT_HELPER)
            identity['root_analysis_planner_sha256'] = sha(Path(__file__).with_name('root_analysis.py'))
        if getattr(args,'baseline_from',None):
            identity['baseline_from']=str(args.baseline_from.resolve())
        if getattr(args,'quick',False):identity['quick']=True
        if getattr(args,'lake_update',False):
            from .dependency_setup import POLICY as SETUP_POLICY
            identity['lake_update']=SETUP_POLICY
        self.checkpoint = json_read(self.state / 'checkpoint.json') if args.resume else {
            'schema': 1, 'identity': identity, 'passes': {}, 'attempts': {}, 'complete': False,
            'started_at': self.started, 'interventions': []}
        self.runner.deadline -= max(0,time.time()-self.checkpoint['started_at'])
        if 'free_before' not in self.checkpoint:
            self.checkpoint['free_before']={'internal':shutil.disk_usage(Path.home()).free,
                                           'workspace':shutil.disk_usage(self.state).free}
        check_resume_identity(self.checkpoint['identity'], identity)
        if args.resume:
            # Keep the previous summaries before updating the live records.
            import tempfile
            backup = Path(tempfile.mkdtemp(prefix='previous-',dir=self.state))
            for name in ('checkpoint.json','status.json','report.json','report.md','keep.json','provenance-map.json'):
                if (self.state/name).is_file():
                    shutil.copy2(self.state/name,backup/name)
        atomic(keep_path,self.keep_names)
        os.environ['PROOF_REDUCER_KEEP_FILE']=str(keep_path)
        self.save('starting',error=None)

    def save(self, phase, **kw):
        self.checkpoint.update(phase=phase, updated_at=time.time(), pid=os.getpid(), **kw)
        atomic(self.state / 'checkpoint.json', self.checkpoint)
        atomic(self.state / 'status.json', {k: self.checkpoint.get(k) for k in
               ('phase', 'updated_at', 'pid', 'complete', 'error', 'passes')})

    def overall_remaining(self):
        seconds = int(self.runner.deadline - time.monotonic())
        if seconds < 30:
            raise BudgetExceeded('overall wall budget exhausted')
        return seconds

    def remaining(self):
        # The earlier passes accept at most 27,000 seconds each.
        return min(27000, self.overall_remaining())

    def phase(self, name, action):
        previous = self.checkpoint['passes'].get(name)
        if previous:
            for path, digest in previous.get('artifacts', {}).items():
                if sha(Path(path)) != digest:
                    raise ValueError(f'checkpoint artifact changed: {path}')
            return Path(previous['path'])
        number = self.checkpoint['attempts'].get(name, 0) + 1
        self.checkpoint['attempts'][name] = number
        out = self.state / 'passes' / f'{name}-{number:02d}'
        label = {'compiled-plan':'Finding unused declarations', 'merged-candidate':'Building the trimmed project',
                 'patches':'Checking the patches', 'emit':'Preparing the result', 'module-closure':'Finding required files',
                 'closure-baseline':'Checking required files', 'cone':'Finding dependencies', 'inventories':'Listing declarations',
                 'classify':'Classifying declarations', 'sweep':'Removing unused declarations',
                 'references':'Checking references','reference-A-generated-audit':'Checking generated declarations'}.get(name)
        if label and not (name=='compiled-plan' and 'plan' in self.ahead or name=='merged-candidate' and 'result' in self.ahead):
            getattr(self,'progress',lambda _:None)(label)
        self.save(name)
        began = time.time()
        if name=='baseline' and 'baseline_started_at' not in self.checkpoint:
            self.checkpoint['baseline_started_at']=began
            self.save(name)
        atomic(self.state/'evidence'/f'{name}-{number:02d}-engine.json',
               {'modules':{p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
                'at':began})
        from contextlib import nullcontext
        from .profiling import PhaseProfile
        profile = PhaseProfile() if getattr(getattr(self, 'args', None), 'profile', False) else None
        profile_path = self.state/'evidence'/f'{name}-{number:02d}-profile.json'
        try:
            with profile if profile else nullcontext():
                result = action(out)
        except BaseException:
            if profile: atomic(profile_path, dict(phase=name, **profile.result))
            self.clean_failed_scratch(out)
            raise
        if profile: atomic(profile_path, dict(phase=name, **profile.result))
        artifacts = {str(p): sha(p) for p in result.iterdir() if p.name in {
            'gate.json', 'identity.json', 'size.json', 'provenance.json', 'plan.json', 'selection.json', 'category-summary.json',
            'empty-cleanup.json', 'import-plan.json', 'import-headers.json', 'import-request.json', 'checkpoint.json', 'classification.json.gz', 'references.json.gz', 'sample-validation.json', 'patch-summary.json'}}
        artifacts.update({str(p):sha(p) for p in result.glob('emission-*') if p.is_file()})
        if profile: artifacts[str(profile_path)] = sha(profile_path)
        for artifact_name in ('mapping.json.gz','references.json.gz','index.json.gz','compiled-edges.json.gz',
                     'compiled-inventory.json.gz','compiled-inventory-cache.json',
                     'generated-inventory-expected.json','source-build-trials.json',
                     'syntax-request.json','syntax-output.json',
                     'root-analysis-skipped.json'):
            if (result/artifact_name).is_file():artifacts[str(result/artifact_name)]=sha(result/artifact_name)
        if (result/'emitted-artifacts.json').is_file():
            artifacts[str(result/'emitted-artifacts.json')]=sha(result/'emitted-artifacts.json')
        if (result/'source-manifest.json').is_file():
            artifacts[str(result/'source-manifest.json')]=sha(result/'source-manifest.json')
        self.checkpoint['passes'][name] = {'path': str(result), 'wall_seconds': time.time()-began,
                                         'artifacts': artifacts}
        self.save(name + ':complete')
        return result

    def clean_failed_scratch(self, out):
        # Internal erases require the maintainer's explicit erase; this block's automatic
        # cleanup is limited to our failed generated scratch on the drive.
        if os.getenv('PROOF_REDUCER_NO_ERASE')=='1' or not self.runner.external or not out.exists():
            return
        from .__main__ import cleanup_candidate
        protected={(p.parent/p.readlink()).resolve() for p in self.state.glob('passes/**/result') if p.is_symlink()}
        for name in ('candidate','module-candidate'):
            for path in out.rglob(name):
                if path.is_dir() and not path.is_symlink() and path.resolve() not in protected:
                    (path.parent/'evidence').mkdir(exist_ok=True)
                    cleanup_candidate(path,path.parent,self.state/'baseline-work')

    def command(self, label, module, argv, *, cwd=None):
        return self.runner.run(label, [sys.executable, '-B', '-m', module, *map(str, argv)],
                               cwd or self.state)

    def source(self):
        if Path(self.args.subdir).is_absolute() or '..' in Path(self.args.subdir).parts:
            raise ValueError('--subdir must stay inside the input project')
        source = Path(self.args.project).expanduser()
        if source.is_dir():
            source = source.resolve()
        else:
            match = re.fullmatch(r'(https://[^\s]+|git@[^\s]+)@([0-9a-fA-F]{7,40})', self.args.project)
            if not match:
                if self.args.project.startswith(('https://','git@')):
                    raise messages.Problem(messages.Message('git-source','The Git address needs a commit.',
                        'Append @ followed by 7 to 40 hexadecimal characters.'))
                raise messages.Problem(messages.Message('project-not-found',
                    f'The project folder {self.args.project} doesn’t exist or isn’t a directory.',
                    'Check the folder path and try again.'))
            url, rev = match.groups()
            source = self.state / 'checkout'
            if not source.exists():
                self.runner.run('git-clone', ['git', 'clone', '--no-checkout', '--filter=blob:none', url, str(source)], self.state)
            self.runner.run('git-checkout', ['git', 'checkout', '--detach', rev], source)
            actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip()
            if not actual.startswith(rev.lower()):
                raise ValueError('Git checkout does not match the requested commit')
            atomic(self.state / 'input-pin.json', {'url': url, 'requested': rev, 'commit': actual})
        if self.args.subdir:
            selected=(source/self.args.subdir).resolve()
            if not selected.is_relative_to(source):
                raise ValueError('--subdir link escapes the input project')
            source=selected
        if source == self.out or self.out.is_relative_to(source) or source.is_relative_to(self.out):
            raise ValueError('Input and output must be disjoint')
        if not source.is_dir():
            raise messages.Problem(messages.Message('project-not-found',f'Cannot find {source}.','Check --subdir.'))
        if not (source/'lean-toolchain').is_file():
            raise messages.Problem(messages.missing_lake(source))
        pin=compiler_pin(source)
        files = manifest(source,allow_internal_file_links=True)
        validate_local_dependencies(source)
        links=[{'path':name,'target':(source/name).resolve().relative_to(source).as_posix(),
                'sha256':digest} for name,digest in files.items() if (source/name).is_symlink()]
        if links:
            atomic(self.state/'input-file-links.json',{'policy':'dereference internal regular files only',
                                                      'links':links,'input_edited':False})
        old = self.checkpoint.get('source_manifest_sha256')
        digest = tree_sha(files)
        if old and old != digest:
            raise ValueError('Input source changed since the checkpoint')
        rev=subprocess.run(['git','rev-parse','HEAD'],cwd=source,capture_output=True,text=True)
        commit=rev.stdout.strip() if rev.returncode==0 else None
        if self.checkpoint.get('input_commit') and commit!=self.checkpoint['input_commit']:
            raise ValueError('Input git revision changed since the checkpoint')
        self.input_files = files
        self.save('source', source_manifest_sha256=digest, source=str(source),
                  pin=pin,input_commit=commit)
        return source

    def toolchain(self, pin):
        version = pin.split(':v', 1)[1]
        candidates = [self.args.toolchain_dir] if self.args.toolchain_dir else []
        found = shutil.which('lean')
        if found:
            candidates.append(Path(found).resolve().parent.parent)
        candidates += [getattr(self,'previous_elan_home',Path.home()/'.elan')/'toolchains'/pin.replace('/', '--').replace(':', '---')]
        candidates += list((self.state / 'cache').glob(f'lean-{version}-*'))
        toolchain_cache=getattr(self,'shared_cache',self.state/'cache')
        candidates += list(toolchain_cache.glob(f'lean-{version}-*'))
        for root in candidates:
            # Do not execute an ambient elan shim: it can select/download the
            # caller's default compiler rather than this project's pin.
            if root and (root/'bin/lean').is_file() and (root/'lib/lean/Init.olean').is_file():
                try:
                    text = subprocess.check_output([str(root/'bin/lean'), '--version'], text=True,stderr=subprocess.STDOUT,timeout=30)
                except (OSError,subprocess.SubprocessError):
                    continue
                if f'version {version},' in text and SUPPORTED[pin] in text:
                    self.set_toolchain(root)
                    return root
        system = {'Darwin': 'darwin', 'Linux': 'linux'}.get(platform.system())
        arch = 'aarch64' if platform.machine() in {'arm64', 'aarch64'} else ''
        if system is None:
            raise ValueError('Automatic Lean installation supports macOS and Linux')
        suffix = system + ('_'+arch if arch else '')
        name = f'lean-{version}-{suffix}.tar.zst'
        self.runner.admit('download-toolchain', self.state, 7_000_000_000, basis='compiler archive + expanded distribution')
        req = urllib.request.Request(f'https://api.github.com/repos/leanprover/lean4/releases/tags/v{version}', headers={'User-Agent':'proof-reducer/0.1'})
        with urllib.request.urlopen(req, timeout=60) as response:
            release = json.load(response)
        asset = next((a for a in release['assets'] if a['name'] == name), None)
        if not asset or not re.fullmatch('sha256:[0-9a-f]{64}', asset.get('digest', '')):
            raise ValueError('Official Lean release has no SHA-256 for this platform')
        archive = toolchain_cache / name
        if not archive.exists() or sha(archive) != asset['digest'][7:]:
            self.runner.run('download-toolchain', ['curl','--fail','--location','--retry','2','--max-time','900',asset['browser_download_url'],'-o',str(archive)], self.state)
        if sha(archive) != asset['digest'][7:]:
            raise ValueError('Lean archive SHA-256 mismatch')
        root = toolchain_cache/name.removesuffix('.tar.zst')
        self.runner.run('extract-toolchain', ['tar','--zstd','-xf',str(archive),'-C',str(toolchain_cache)], self.state)
        atomic(self.state/'compiler-download.json', {'asset':asset, 'archive_sha256':sha(archive), 'pin':pin})
        self.set_toolchain(root)
        return root

    def set_toolchain(self, root):
        os.environ['PATH'] = str(root/'bin') + os.pathsep + os.environ['PATH']
        os.environ['LEAN_SYSROOT'] = str(root)
        for key in ('ELAN_TOOLCHAIN','LEAN_PATH'):
            os.environ.pop(key, None)

    def use_checked_modules(self, adapter):
        """Let gates share one replay of the same dependency files."""
        if getattr(self,'shared_cache',None):
            adapter.checked_folder=self.shared_cache/'checked-modules'
        adapter.recheck_dependencies=bool(getattr(self.args,'recheck_dependencies',False))
        adapter.trust_dependencies=bool(getattr(self.args,'quick',False)) and not adapter.recheck_dependencies

    def baseline(self, source, out):
        from .__main__ import copy_source, git_rev, report, target_owners
        # Baseline is uniquely owned by this run. An interrupted build resumes
        # the same Lake workspace rather than discarding its compiled prefix.
        root = self.state/'baseline-work'
        files = manifest(source,allow_internal_file_links=True)
        if not root.exists():
            self.progress('Copying the project')
            copy_source(source, root, files, self.runner,allow_internal_file_links=True)
        quick=getattr(self.args,'quick',False)
        reuse_project_build(source,root,self.runner,own_build=quick)
        for rel, digest in files.items():
            if rel != 'lake-manifest.json' and sha(root/rel) != digest:
                raise ValueError('Baseline source changed: '+rel)
        preserve_git_context(source,root,self.state,self.runner)
        out.mkdir(parents=True)
        ev = out/'evidence'; ev.mkdir()
        runner = Runner(ev, min(self.overall_remaining(),getattr(self.args,'baseline_seconds',21600)), minimum_free=getattr(self,'minimum_free',5*2**30))
        runner.deadline-=max(0,time.time()-self.checkpoint.get('baseline_started_at',time.time()))
        self.active_runner = runner
        targets, config = target_spec(','.join(self.args.target), root)
        adapter = adapter_for(root, runner, config, targets, 'kernel', 'v0.1 kernel-tier command')
        adapter.kernel_batch=getattr(self.args,'merged',False)
        adapter.kernel_max_workers=self.args.jobs
        self.use_checked_modules(adapter)
        setup=None
        if getattr(self.args,'lake_update',False):
            from .dependency_setup import prepare, verify
            setup=prepare(root,source,files,adapter,self.state/'dependency-setup.json')
            atomic(ev/'dependency-setup.json',setup)
        elif not (root/'lake-manifest.json').exists():
            adapter.run(root, 'dependencies', '--keep-toolchain', 'update')
        # Lake fetches pinned dependencies automatically; cache failure is an
        # automatic source-build fallback and is retained as a report finding.
        versions = adapter.preflight(root)
        # Loading the project must not change the dependencies again. Check before the long build.
        if setup:verify(root,dict(dependency_setup=setup['sha256']))
        package, paths, roots, packages_dir = adapter.discover(root)
        challenges = challenge_modules(root, config)
        resolved = json_read(root/'lake-manifest.json')
        # Preserve newly resolved metadata, then reuse the exact built workspace
        # with APFS COW. This is an accelerator: build/replay/audit/diff all rerun.
        seed_files=manifest(root)
        seed_identity=dict(files=seed_files,source_tree_sha256=tree_sha(seed_files),git_revision=git_rev(root),
                           toolchain=compiler_pin(root),manifest_sha256=seed_files.get('lake-manifest.json'),targets=targets)
        # A cached build made without the same dependency changes must not match.
        if setup:seed_identity['dependency_setup']=setup['sha256']
        seed=earlier_build(self.shared_cache,seed_identity,lambda:runner.check(root),ev) if sys.platform=='darwin' else None
        if seed is not None and seed.resolve()!=out.resolve():
            self.runner.check(seed)
            if (seed/'work/.lake').stat().st_dev==root.stat().st_dev:
                reuse_cached_build(seed, root, seed_identity, runner, out, ev)
        if any(p['name'] == 'mathlib' for p in resolved.get('packages', [])) and not (
                (root/packages_dir/'mathlib/.lake/build/lib/lean/Mathlib.olean').is_file()):
            try:
                adapter.run(root, 'mathlib-cache', 'exe', 'cache', 'get')
            except CommandFailed as exc:
                atomic(ev/'cache-fallback.json', {'reason':str(exc), 'automatic':True})
        build_paths = {m:p for m,p in paths.items() if m not in challenges}
        candidates=find_targets(build_paths, targets, config, solution_targets(root,targets))
        if self.keep_names or self.review_scope:
            # Review complete source ownership; keep names may belong to otherwise
            # unimported modules, including definitions rather than theorems.
            candidates=set(build_paths)
        adapter.closure_build=True
        self.progress('Building the original')
        builds = adapter.build(root, {m:build_paths[m] for m in candidates})
        if getattr(self.args,'emit_patches',None):
            # Patches keep the project's own default target. Find out now if it can't build even without them.
            try:
                adapter.run(root, 'default-build', 'build')
            except CommandFailed as exc:
                if exc.receipt['exit_code'] < 0:raise
                atomic(ev/'default-build.json',dict(passed=False,receipt=exc.receipt))
                self.progress('The default build of the original fails, so the patches are checked module by module')
        merged=getattr(self.args,'merged',False) and not self.review_scope
        challenge_builds=sorted(challenges.intersection(paths)) if not quick else []
        for challenge in challenge_builds:
            adapter.run(root, 'challenge-build', 'build', '+'+challenge)
        # Planning needs the same compiled data, so read it once for both.
        self.compiled_data=None
        if merged or quick:
            from .root_analysis import collect
            compiled_paths=needed_paths(candidates,build_paths)
            try:
                self.compiled_data=collect(adapter,root,compiled_paths,out,separate=challenge_builds,
                    targets=list(dict.fromkeys([*targets,*self.keep_names])))
                if self.compiled_data.rows.keys() & build_paths.keys() != compiled_paths.keys():
                    raise ValueError('the compiled imports differ from the source imports')
            except (ValueError,CommandFailed) as exc:
                self.compiled_data=None
                atomic(out/'root-analysis-skipped.json',dict(reason=str(exc)))
        if self.compiled_data is None:
            compiled_paths=compiled_module_paths(adapter,root,build_paths,candidates)
        atomic(ev/'baseline-root-scope.json',dict(
            explicitly_built_modules=sorted(candidates),indexed_modules=sorted(compiled_paths),
            repeated_imports_skipped=set(candidates)==set(build_paths),
            reason='Every registered root-package module was explicitly built' if set(candidates)==set(build_paths) else 'Native import closure of the selected roots'))
        index = self.compiled_data.index() if self.compiled_data else adapter.index(root, compiled_paths)
        owners = target_owners(index, targets, challenges)
        from .review import keep_owners
        keep_owners(index,self.keep_names)
        identity_files = manifest(root)
        identity = dict(files=identity_files, source_tree_sha256=tree_sha(identity_files),
                        git_revision=git_rev(root), toolchain=compiler_pin(root),
                        manifest_sha256=identity_files.get('lake-manifest.json'), targets=targets)
        if setup:
            identity['dependency_setup']=setup['sha256']
        # Include challenge inventories for the historical retained format only.
        for challenge in challenge_builds:
            index.extend(self.compiled_data.separate[challenge].index() if self.compiled_data else adapter.index(root, [challenge]))
        self.progress('Reading the original statements' if quick else 'Checking the original with Lean')
        if quick:
            gate = adapter.quick_original(root, owners, versions, builds, index)
            if gate['quick_exports'] is None:
                # This version of Lean can't judge the exports. Our own comparison lists every module, so include the challenges.
                for challenge in sorted(challenges.intersection(paths)):
                    adapter.run(root, 'challenge-build', 'build', '+'+challenge)
                    index.extend(adapter.index(root, [challenge]))
        else:
            axioms = self.compiled_data.certificate['axioms'] if self.compiled_data and merged else None
            check = lambda: adapter.gate(root, compiled_paths, owners, versions, builds=builds, axioms=axioms)
            if self.can_start_result(runner):
                from .runtime import together
                atomic(out/'identity.json', identity)
                gate, _ = together(self.while_running(check), lambda: self.start_result(out, root, identity, index))
            else:
                gate = check()
            if self.review_scope or not getattr(self.args,'merged',False):
                gate = adapter.compare(root, root, owners, gate, gate)
            else:
                # The final comparison reads the same facts from these files again.
                gate = dict(gate, comparator=dict(status='not run',reason='the result is compared with the original at the end'))
        if manifest(root)!=identity_files:
            raise ValueError('the copy of the original changed while it was checked')
        if setup:gate['dependency_setup']=verify(root,identity)
        atomic(out/'identity.json', identity)
        atomic(ev/'baseline.json', gate)
        (out/'work').symlink_to(os.path.relpath(root, out), target_is_directory=True)
        sources = {m:p.read_bytes() for m,p in paths.items()}
        from .core import import_closure
        report(out, package, index, sources, [], {}, {}, gate, None, [], source_paths=paths,
               closure=import_closure(index,owners.values()))
        atomic(out/'plan.json', {'edits':[]})
        atomic(out/'checkpoint.json', {'complete':True,'baseline_passed':True,'phase':'done'})
        (out/'result').symlink_to('work', target_is_directory=True)
        from .storage import remember_baseline
        if not getattr(self.args,'quick',False):
            remember_baseline(self.shared_cache,out,check=lambda:runner.check(root))
        self.active_runner = self.runner
        return out

    def while_running(self, check):
        """Note when the original's check ends. After that, the result's check and comparison can share the time."""
        self.original_running=True
        def run():
            try:return check()
            finally:self.original_running=False
        return run

    def can_start_result(self, runner):
        """Whether to plan and build the result while Lean checks the original."""
        if self.compiled_data is None or self.review_scope or getattr(self.args,'trim_imports',False) or (os.cpu_count() or 1)<2:
            return False
        from .runtime import peaks,room_beside
        largest,own=peaks(runner.evidence)
        return room_beside(self.runner.rss_limit_kib,largest+own)

    def start_result(self, baseline, root, identity, index):
        """Plan and build the result. Nothing accepts it before the original passes.

        A problem here waits for its own phase, so the original's result comes first.
        """
        from .merged import analyze, candidate_steps
        def folder(name):
            number=self.checkpoint['attempts'].get(name,0)+1
            self.checkpoint['attempts'][name]=number
            self.save('baseline')
            return self.state/'passes'/f'{name}-{number:02d}'
        self.ahead={}
        try:
            self.progress('Finding unused declarations')
            plan=folder('compiled-plan')
            analyze(self,baseline,plan,known=(root,identity,index))
            self.ahead['plan']=plan
            self.progress('Building the trimmed project')
            out=folder('merged-candidate')
            steps=candidate_steps(self,baseline,plan,out,ahead=True)
            next(steps)
            self.ahead['result']=(steps,out)
        except MemoryExceeded:
            raise
        except Exception as exc:
            self.ahead['error']=exc

    def started_plan(self, make):
        """The plan made during the baseline, or a new one."""
        if 'plan' in self.ahead:return self.ahead['plan']
        if 'error' in self.ahead:raise self.ahead.pop('error')
        return make()

    def started_result(self, analysis):
        if self.ahead.get('plan')!=analysis:return None
        if 'error' in self.ahead:raise self.ahead.pop('error')
        return self.ahead.pop('result',None)

    def baseline_seconds(self):
        known=self.checkpoint['passes'].get('baseline')
        return known['wall_seconds'] if known else time.time()-self.checkpoint['baseline_started_at']

    def reserved_seconds(self, baseline):
        """Time to keep for the final checks and the report."""
        if (baseline/'gate.json').is_file():
            replays=json_read(baseline/'gate.json').get('kernel_replay',[])
            seconds=sum(r.get('replay',{}).get('wall_seconds',0)/r.get('processes',1) for r in replays)
        else:seconds=self.baseline_seconds()
        return max(120,seconds*1.5+120)

    @property
    def comparator_judges(self):
        if not getattr(self.args,'quick',False):return False
        baseline=Path(self.checkpoint['passes']['baseline']['path'])
        return json_read(baseline/'gate.json').get('quick_exports') is not None

    def legacy_trim(self, baseline, out, flag):
        self.command(flag, 'stage1', ['trim','--project',baseline/'work', '--targets',','.join(self.args.target),
            '--out',out,'--resume-verified',baseline,flag,'--cone','stream','--tier','kernel',
            '--isolate-packages','--closure-copy','--max-seconds',self.remaining(),
            '--baseline-seconds',1200,'--module-seconds',7200,'--cone-seconds',7200,
            '--cleanup-failed-candidates',*(['--no-module-cut'] if self.review_scope else [])])
        if not json_read(out/'checkpoint.json').get('complete'):
            raise ValueError('Stage 1 pass did not complete')
        return out

    def promote(self, previous, out):
        """Rebase the already gated module result; no source/build/proof changes."""
        from .__main__ import git_rev, report
        root = (previous/'result').resolve()
        out.mkdir(); (out/'evidence').mkdir()
        targets, config = target_spec(','.join(self.args.target), root)
        adapter = adapter_for(root, self.runner, config, targets, 'kernel')
        package, paths, _, _ = adapter.discover(root)
        rows = json_read(previous/'provenance.json')['modules']
        index = [{**r, 'declarations':[{k:v for k,v in d.items() if k not in {'status','reason'}} for d in r['declarations']]}
                 for r in rows if r['status'] != 'outside-closure']
        index = [{k:v for k,v in r.items() if k not in {'status','reason'}} for r in index]
        gate = copy.deepcopy(json_read(previous/'gate.json'))
        for ref in gate.get('solution_exports', {}).values():
            origin = previous/'evidence'/ref['path']
            dest = out/'evidence'/origin.name
            shutil.copy2(origin, dest)
            if sha(dest) != ref['sha256']:
                raise ValueError('Promoted gate export differs')
            ref['path'] = dest.name
        files = manifest(root)
        identity = dict(files=files, source_tree_sha256=tree_sha(files), git_revision=git_rev(root),
                        toolchain=compiler_pin(root),manifest_sha256=files.get('lake-manifest.json'),targets=targets)
        atomic(out/'identity.json',identity); atomic(out/'evidence/baseline.json',gate)
        (out/'work').symlink_to(os.path.relpath(root,out),target_is_directory=True)
        (out/'result').symlink_to('work',target_is_directory=True)
        report(out,package,index,{m:p.read_bytes() for m,p in paths.items()},[],{},{},gate,None,[],source_paths=paths)
        atomic(out/'plan.json',{'edits':[]})
        atomic(out/'checkpoint.json',{'complete':True,'baseline_passed':True,'phase':'done',
             'promoted_gate_sha256':sha(previous/'gate.json'),'source_manifest_sha256':tree_sha(files)})
        return out

    def inventory(self, baseline, out):
        out.mkdir(); (out/'evidence').mkdir()
        for rel in ('identity.json','evidence/baseline.json'):
            shutil.copy2(baseline/rel,out/rel)
        runner = Runner(out/'evidence',self.remaining())
        self.active_runner = runner
        root=(baseline/'work').resolve()
        adapter=adapter_for(root,runner,None,self.args.target,'kernel')
        _,paths,_,_=adapter.discover(root)
        for mod,path in sorted(paths.items()):
            adapter.inspect(root,mod,path)
        atomic(out/'checkpoint.json',{'complete':True})
        self.active_runner = self.runner
        return out

    def retained_args(self, baseline, accepted, cone, out):
        return ['--resume-verified',baseline,'--accepted-run',accepted,'--reuse-cone-from',cone,
                '--targets',','.join(self.args.target),'--out',out,'--max-seconds',self.remaining()]

    def run(self):
        self.preparing = not self.args.resume and not re.match(r'^(https://|git@)',self.args.project)
        self.progress('Checking the project')
        source=self.source()
        if not any((source/f).is_file() for f in ('lakefile.toml','lakefile.lean')):
            raise messages.Problem(messages.missing_lake(source))
        from .profiles import project_keep
        self.keep_names=project_keep(source,self.keep_names)
        atomic(self.state/'keep.json',self.keep_names)
        if getattr(self.args,'fast',False):compiled_input_ready(source)
        if getattr(self.args,'emit_patches',None):
            from .review import validate_patch_input
            validate_patch_input(source)
            if not self.args.resume and os.path.lexists(self.args.emit_patches):
                raise messages.Problem(messages.Message('patch-exists',
                    f'{self.args.emit_patches} already exists.', 'Choose a new --emit-patches path.'))
        # Source spellings are advisory. Lake can generate files and declarations.
        paths = [source/name for name in self.input_files if name.endswith('.lean')]
        targets, config = target_spec(','.join(self.args.target), source)
        self.names = messages.check_names(source, paths, targets, self.keep_names, self.progress,
            advisory=bool(config or self.args.baseline_from or getattr(self.args,'fast',False)))
        if not (getattr(self.args,'fast',False) or self.args.baseline_from or self.args.resume):
            self.overall_remaining()
        self.progress('Preparing Lean')
        from .storage import cache_layout
        pin=compiler_pin(source)
        cache_base=getattr(self.args,'cache_dir',None) or self.state.parent/'.proof-reducer-cache'
        cache_base=cache_base.expanduser().resolve()
        if cache_base.is_relative_to(self.state) or self.state.is_relative_to(cache_base):
            raise ValueError('Shared cache and run state must be disjoint')
        from .review import destination_parent
        self.runner.admit('shared-cache',destination_parent(cache_base),65536,basis='compiler-isolated cache directories')
        self.shared_cache,cache_paths=cache_layout(cache_base,pin,SUPPORTED[pin])
        os.environ.update({key:str(path) for key,path in cache_paths.items()})
        atomic(self.state/'cache-layout.json',dict(root=str(self.shared_cache),pin=pin,paths={key:str(path) for key,path in cache_paths.items()},mutable_build_trees_shared=False))
        self.preparing = False
        self.toolchain(pin)
        if getattr(self.args,'fast',False):
            from .merged import analyze, write_review
            analysis=self.phase('compiled-plan',lambda out:analyze(self,None,out,root=source,fast_report=True))
            return write_review(self,analysis,baseline_verified=False)
        if getattr(self.args,'baseline_from',None):
            baseline=self.phase('baseline',lambda out:self.reuse_baseline(source,self.args.baseline_from))
        else:
            baseline=self.phase('baseline',lambda out:self.baseline(source,out))
        if getattr(self.args,'merged',False):
            from .merged import analyze,execute,write_review
            analysis=self.phase('compiled-plan',lambda out:self.started_plan(lambda:analyze(self,baseline,out)))
            if getattr(self.args,'command','trim')=='report':
                return write_review(self,analysis,baseline_verified=True)
            cleanup=getattr(self.args,'selection',None)=='cleanup'
            imports=getattr(self.args,'trim_imports',False)
            if cleanup and not imports and not json_read(analysis/'plan.json')['command_ids']:
                return write_review(self,analysis,baseline_verified=True,empty_cleanup=True)
            emitted=self.phase('merged-candidate',lambda out:execute(self,baseline,analysis,out))
            if cleanup and imports and (emitted/'empty-cleanup.json').is_file():
                return write_review(self,analysis,baseline_verified=True,empty_cleanup=True,
                                    empty_imports=json_read(emitted/'empty-cleanup.json'))
            if getattr(self.args,'emit_patches',None):
                from .review import emit_patches,destination_parent
                patches=self.phase('patches',lambda out:emit_patches(self,source,baseline,emitted,out))
                summary=json_read(patches/'patch-summary.json')
                if not self.args.emit_patches.exists():
                    self.runner.check(destination_parent(self.args.emit_patches))
                    self.args.emit_patches.parent.mkdir(parents=True,exist_ok=True)
                    self.args.emit_patches.symlink_to(os.path.relpath(patches/'series',self.args.emit_patches.parent),target_is_directory=True)
                if self.args.emit_patches.resolve()!=(patches/'series').resolve():
                    raise ValueError('Patch output path changed after its gate')
                for row in summary['patches']:
                    if sha(self.args.emit_patches/row['file'])!=row['sha256']:
                        raise ValueError('Published patch bytes changed after their gate')
                if json_read(self.args.emit_patches/'summary.json')!=summary:
                    raise ValueError('Patch summary changed after its gate')
            return self.publish_emission(emitted)
        if getattr(self.args,'command','trim')=='report':
            return self.run_review(baseline)
        module=self.phase('module-closure',lambda out:self.legacy_trim(baseline,out,'--module-only'))
        closed=self.phase('closure-baseline',lambda out:self.promote(module,out))
        cone=self.phase('cone',lambda out:self.legacy_trim(closed,out,'--cone-only'))
        inventories=self.phase('inventories',lambda out:self.inventory(closed,out))
        def classify(out):
            self.command('classify','stage1.classify',self.retained_args(closed,cone,cone,out)+['--inventory-from',inventories])
            return out
        classification=self.phase('classify',classify)
        def sweep(out):
            self.command('sweep','stage1.sweep',self.retained_args(closed,cone,cone,out)+
                ['--classification',classification,'--max-rebuilds',48,'--gate-seconds',3600,'--rebuild-seconds',7200,'--final-rebuild-seconds',7200])
            return out
        swept=self.phase('sweep',sweep)
        def references(out):
            self.command('references','stage1.reference_classify',self.retained_args(closed,swept,cone,out)+
                ['--original-classification',classification,'--sweep-run',swept])
            return out
        refs=self.phase('references',references)
        def reference(out):
            self.command('reference-A','stage1.reference_prune',self.retained_args(closed,swept,cone,out)+
                ['--references',refs,'--only-class','A','--finish-class-a','--relax-generated-family',
                 '--all-relaxed-a','--audit-generated-inventory','--build-growth-bytes',str(self.args.build_growth_bytes),
                 '--max-rebuilds',48,'--rebuild-seconds',7200,'--final-rebuild-seconds',7200,'--gate-seconds',3600])
            return out
        final=self.phase('reference-A-generated-audit',reference)
        gate=json_read(final/'gate.json')
        if not gate.get('passed') or gate.get('tier')!='kernel':
            raise ValueError('Final result has no passing mandatory kernel gate')
        if getattr(self.args,'emit_patches',None):
            from .review import emit_patches,destination_parent
            patches=self.phase('patches',lambda out:emit_patches(self,source,baseline,final,out))
            summary=json_read(patches/'patch-summary.json')
            if not self.args.emit_patches.exists():
                self.runner.check(destination_parent(self.args.emit_patches))
                self.args.emit_patches.parent.mkdir(parents=True,exist_ok=True)
                self.args.emit_patches.symlink_to(os.path.relpath(patches/'series',self.args.emit_patches.parent),target_is_directory=True)
            if self.args.emit_patches.resolve()!=(patches/'series').resolve():
                raise ValueError('Patch output path changed after its gate')
            for row in summary['patches']:
                if sha(self.args.emit_patches/row['file'])!=row['sha256']:
                    raise ValueError('Published patch bytes changed after their gate')
            if json_read(self.args.emit_patches/'summary.json')!=summary:
                raise ValueError('Patch summary changed after its gate')
        self.phase('emit', lambda out:self.emit(final, out))
        emitted=Path(self.checkpoint['passes']['emit']['path'])
        return self.publish_emission(emitted)

    def reuse_baseline(self, source, previous):
        """Explicit warm run from an unchanged, already kernel-gated baseline."""
        from .retained import load_retained
        root,identity,_,trusted=load_retained(previous,self.args.target,quick=getattr(self.args,'quick',False))
        original=manifest(source,allow_internal_file_links=True)
        if original!=identity['files']:
            raise ValueError('--baseline-from requires the exact source and dependency manifest of its verified baseline')
        if compiler_pin(source)!=identity['toolchain']:
            raise ValueError('warm baseline compiler differs')
        if getattr(self.args,'lake_update',False)!=('dependency_setup' in identity):
            raise ValueError('--lake-update must match the run that produced --baseline-from')
        from .dependency_setup import verify
        verify(root,identity)
        atomic(self.state/'evidence/reused-baseline.json',dict(
            path=str(previous.resolve()),identity_sha256=sha(previous/'identity.json'),
            gate_sha256=sha(previous/'gate.json'),tier=trusted['tier'],
            source_tree_sha256=tree_sha(original),baseline_rebuild=False,
            policy='explicit retained-baseline reuse; final source build and all final gates mandatory'))
        return previous.resolve()

    def publish_emission(self, emitted):
        destination=(emitted/'result').resolve()
        if not self.out.exists():
            self.out.symlink_to(os.path.relpath(destination,self.out.parent),target_is_directory=True)
        if self.out.resolve()!=destination:
            raise ValueError('Output path changed since emission')
        expected=json_read(emitted/'source-manifest.json')
        actual=manifest(self.out)
        for name in ('report.md','report.json'):
            actual.pop(name,None)
        if actual!=expected:
            raise ValueError('Emitted source changed after its kernel gate')
        from .dependency_audit import POLICY
        final_gate=json_read(emitted/'gate.json')
        quick=getattr(self.args,'quick',False)
        judged=bool(final_gate.get('kernel_replay')) or 'pass' in (final_gate.get(c,{}).get('status') for c in ('comparator','nanoda')) if final_gate.get('tier')=='quick' else (
            final_gate.get('gate_policy')==POLICY and final_gate.get('dependency_identity',{}).get('passed'))
        if not judged or final_gate.get('tier')=='quick' and not quick:
            raise ValueError('Emitted result lacks the current dependency identity gate; no old receipt upgrade')
        # The result links this run's dependencies. A full path still works in a copy of the result.
        packages=destination/'.lake/packages'
        if packages.is_symlink() and not os.path.isabs(os.readlink(packages)):
            shared=packages.resolve()
            packages.unlink()
            packages.symlink_to(shared,target_is_directory=True)
        self.save('done',complete=True,result=str(self.out),gate_tier='quick' if quick else 'kernel',gate_policy=None if quick else POLICY)
        from .storage import finished_scratch
        finished_scratch(self.state,erase=getattr(self.args,'erase_finished_scratch',False))
        rows = self.report()
        for name in ('report.md','report.json'):
            shutil.copy2(self.state/name,self.out/name)
        print(messages.display(('Quick checks passed. The original project’s own proofs were not checked' if quick else 'kernel tier passed')+f': {self.out}\nReport: {self.state / "report.md"}'))
        if rows:
            generated=[p for p in self.out.rglob('ProofReducerTrimmed*.lean') if '.lake' not in p.relative_to(self.out).parts
                       and not (self.state/'baseline-work'/p.relative_to(self.out)).exists()]
            print(messages.size_summary(rows,generated))

    def run_review(self, baseline):
        from .review import write_review
        cone=self.phase('cone',lambda out:self.legacy_trim(baseline,out,'--cone-only'))
        inventories=self.phase('inventories',lambda out:self.inventory(baseline,out))
        def classify(out):
            self.command('classify','stage1.classify',self.retained_args(baseline,cone,cone,out)+['--inventory-from',inventories])
            return out
        classification=self.phase('classify',classify)
        def references(out):
            self.command('references','stage1.reference_classify',self.retained_args(baseline,cone,cone,out)+['--original-classification',classification])
            return out
        refs=self.phase('references',references)
        write_review(self,baseline,classification,refs)

    def emit(self, final, receipt_dir):
        from .__main__ import clone_baseline, target_owners
        receipt_dir.mkdir(); (receipt_dir/'evidence').mkdir()
        root=(final/'result').resolve()
        targets,config=target_spec(','.join(self.args.target),root)
        adapter=adapter_for(root,self.runner,config,targets,'kernel')
        _,paths,_,packages=adapter.discover(root)
        before=manifest(root)
        candidate=receipt_dir/'candidate'
        clone_baseline(root,candidate,self.runner,root/packages,isolate_shared=True)
        if manifest(candidate)!=before:
            raise ValueError('Emitted project differs from the gated source')
        original_index=adapter.index(root,paths)
        owners=target_owners(original_index,targets,challenge_modules(root, config))
        name=configure_output(candidate,owners,receipt_dir/'evidence')
        # Freeze source ownership from the retained compiled data and .ilean
        # ranges before building. Reuse PR G's audited generated-family rule;
        # a name that merely looks generated is never a source-anchor exception.
        from .fastmap import classify
        from .generated_inventory import check as check_generated
        mapping=classify(original_index,set(),{m:p.read_bytes() for m,p in paths.items()},
                         paths,root,runner=self.runner)
        inventory_before,expected=emission_inventory_plan(original_index,mapping,name)
        atomic(receipt_dir/'emission-inventory-expected.json',expected)
        for filename, data in [('emission-source-map.json.gz',mapping),
                               ('emission-inventory-before.json.gz',inventory_before)]:
            with gzip.open(receipt_dir/filename,'wt') as stream:
                json.dump(data,stream,sort_keys=True)
        adapter=adapter_for(candidate,self.runner,config,targets,'kernel')
        _,modules,_,_=adapter.discover(candidate)
        # Find the resolved package srcDir via the generated library path.
        package_config=adapter.resolved_config
        aggregator=candidate/package_config.get('srcDir','.')/(name+'.lean')
        aggregator.parent.mkdir(parents=True,exist_ok=True)
        aggregator.write_text(''.join('import '+m+'\n' for m in sorted(set(owners.values()))))
        _,modules,_,_=adapter.discover(candidate)
        # This explicitly checks the command users run, including default targets.
        builds=adapter.build(candidate,modules)
        artifacts=emitted_artifacts(candidate,modules,receipt_dir/'emitted-artifacts.json')
        index=adapter.index(candidate,modules)
        with gzip.open(receipt_dir/'emission-inventory-after.json.gz','wt') as stream:
            json.dump(index,stream,sort_keys=True)
        audit=check_generated(inventory_before,index,[],expected)
        binding={p.name:sha(p) for p in receipt_dir.glob('emission-*')}
        atomic(receipt_dir/'provenance.json',{'generated_inventory_audit':audit,
               'inventory_artifacts':binding,'source_plan':'unchanged retained commands; empty import-only library',
               'output_config_provenance':str(receipt_dir/'evidence/output-config-provenance.json')})
        trusted=json_read(final/'gate.json')
        owners=target_owners(index,targets,challenge_modules(root, config))
        gate=adapter.gate(candidate,modules,owners,trusted['versions'],baseline=trusted,builds=builds,inventory_audit=audit)
        gate=adapter.compare(candidate,root,owners,trusted,gate)
        gate['emission_inventory']={'rule':audit['rule'],'passed':True,
            'provenance_sha256':sha(receipt_dir/'provenance.json'),
            'artifacts':binding,'change_counts':audit['change_counts']}
        gate['emitted_artifacts']={'passed':True,'before_gate':True,
            'modules':len(artifacts['modules']),'sha256':sha(receipt_dir/'emitted-artifacts.json')}
        atomic(receipt_dir/'gate.json',gate)
        from .sizes import size_scopes
        from .core import import_closure
        before_scopes=size_scopes(original_index,{m:p.read_bytes() for m,p in paths.items()},
                                 import_closure(original_index,owners.values()),[],[],source_paths=paths)
        after_scopes=size_scopes(index,{m:p.read_bytes() for m,p in modules.items()},
                                import_closure(index,owners.values()),[],[],source_paths=modules)
        scopes={scope:{'before':before_scopes[scope]['before'],'after':after_scopes[scope]['after']}
                for scope in ('closure','whole_package')}
        atomic(receipt_dir/'size.json',{'scopes':scopes,'total':scopes['whole_package']})
        files=manifest(candidate)
        for reserved in ('report.md','report.json'):
            files.pop(reserved,None)
        atomic(receipt_dir/'source-manifest.json',files)
        (receipt_dir/'result').symlink_to('candidate',target_is_directory=True)
        return receipt_dir

    def report(self):
        old=json_read(self.state/'report.json') if (self.state/'report.json').is_file() else {}
        rows=[]; peak=max(self.runner.peak*1024,old.get('peak_rss_bytes',0)); restores=[]
        footprint=max(self.runner.peak_footprint_bytes,old.get('peak_memory_footprint_bytes',0))
        minimum_free=min(self.runner.minimum_free_bytes,old.get('minimum_free_bytes',self.runner.minimum_free_bytes))
        minimum_internal=self.runner.external.minimum_internal_free if self.runner.external else self.runner.minimum_free_bytes
        if old.get('minimum_internal_free_bytes') is not None:
            minimum_internal=min(minimum_internal,old['minimum_internal_free_bytes'])
        for name in PASS_ORDER:
            if name not in self.checkpoint['passes']:continue
            record=self.checkpoint['passes'][name]
            path=Path(record['path'])
            if (path/'size.json').is_file():
                size=json_read(path/'size.json'); gate=json_read(path/'gate.json')
                rows.append({'pass':name,'scopes':size.get('scopes'), 'total':size['total'],
                             'wall_seconds':record['wall_seconds'],'gate_tier':gate['tier'],
                             'gate_path':str(path/'gate.json'),
                             'gate_sha256':sha(path/'gate.json'),
                             'gate_results':{key:gate.get(key) for key in ('passed','tier','exact_statement_diff','comparator','nanoda') if key in gate or key!='nanoda'},
                             'mandatory_receipts':{'build':len(gate.get('build',[])),
                                                   'stock_kernel_replay':len(gate.get('kernel_replay',[])),
                                                   'axiom_audit':gate.get('axiom_audit')},
                             'provenance_path':str(path/'provenance.json') if (path/'provenance.json').exists() else str(path/'evidence/output-config-provenance.json')})
                peak=max(peak,gate.get('peak_rss_bytes',0))
                if (path/'provenance.json').is_file():
                    restores.extend(json_read(path/'provenance.json').get('restored_commands',[]))
        for receipt in (self.state/'passes').glob('*/evidence/*.json'):
            try:
                data=json_read(receipt)
                peak=max(peak,data.get('peak_rss_bytes',0))
                footprint=max(footprint,data.get('peak_memory_footprint_bytes',0))
                minimum_free=min(minimum_free,data.get('minimum_free_bytes',minimum_free))
            except (ValueError,TypeError,AttributeError):pass
        rows=measured_rows(rows)
        provenance_map={'schema':1,'input_commit':self.checkpoint.get('input_commit'),
                        'passes':[{'pass':row['pass'],'path':row['provenance_path'],
                                   'sha256':sha(Path(row['provenance_path']))} for row in rows]}
        atomic(self.state/'provenance-map.json',provenance_map)
        value={'schema':1,'complete':self.checkpoint['complete'],'status':self.checkpoint['phase'],
               'error':self.checkpoint.get('error'),'target':self.args.target,'toolchain':self.checkpoint.get('pin'),
               'passes':rows,'wall_seconds':time.time()-self.checkpoint['started_at'],'peak_rss_bytes':peak,
               'peak_memory_footprint_bytes':footprint,
               'memory_footprint_metric':'macOS ri_phys_footprint' if sys.platform=='darwin' else 'not measured',
               'baseline_mode':('not run; analysis only' if getattr(self.args,'fast',False) else
                                'explicit retained kernel baseline' if getattr(self.args,'baseline_from',None) else 'fresh baseline phase'),
               'restores':restores,'gate_tier':self.checkpoint.get('gate_tier'),
               'gate_policy':self.checkpoint.get('gate_policy'),
               'provenance_map_path':str(self.state/'provenance-map.json'),
               'interventions':self.checkpoint['interventions'],'resume_command':self.resume_command(),
               'minimum_free_bytes':minimum_free,
               'minimum_internal_free_bytes':minimum_internal,
               'storage':{'cap':self.runner.volume_budget.sample(enforce=False) if self.runner.volume_budget else None,
                          'shared_cache':json_read(self.state/'cache-layout.json') if (self.state/'cache-layout.json').exists() else None,
                          'scratch_cleanup':{'receipt_path':str(self.state/'finished-scratch.json'), 'erase_authorized':getattr(self.args,'erase_finished_scratch',False), 'policy':'sources, setup, caches and every pass result retained; unpublished build payload only'}},
               'free_before':self.checkpoint.get('free_before'),
               'free_after':{'internal':shutil.disk_usage(Path.home()).free,'workspace':shutil.disk_usage(self.state).free}}
        patch_record=self.checkpoint['passes'].get('patches')
        if patch_record:
            value['patches']=json_read(Path(patch_record['path'])/'patch-summary.json')
        value['only']=getattr(self.args,'only',None)
        value['profile']=getattr(self.args,'selection','extract')
        value['keep']=getattr(self,'keep_names',[])
        compiled=self.checkpoint['passes'].get('compiled-plan')
        if compiled:
            policy=Path(compiled['path'])/'selection.json'
            if policy.exists():value.update(json_read(policy))
        merged_record=self.checkpoint['passes'].get('merged-candidate')
        if merged_record:
            summary=Path(merged_record['path'])/'category-summary.json'
            if summary.is_file():value['removal_categories']=json_read(summary)
            if summary.with_name('gate.json').is_file():
                checked = json_read(summary.with_name('gate.json'))
                value['dependency_helpers'] = checked.get('dependency_helpers', [])
                value['dependencies'] = checked.get('dependencies')
            recovery=summary.with_name('restorations.json')
            if recovery.is_file():value['build_restorations']=json_read(recovery)
            if getattr(self.args,'trim_imports',False):
                gate_path=summary.with_name('gate.json')
                if gate_path.is_file():
                    value['import_trimming']=json_read(gate_path)['import_trimming']
        failure = getattr(self,'failure',None)
        if failure:
            value.update(failure.fields(self.state))
        atomic(self.state/'report.json',value)
        text=['# proof-reducer trim report','',f'Status: {value["status"]}; gate tier: {value["gate_tier"] or "pending"}.','',
              '| Pass | Files before → after | Lines before → after | Tokens before → after | Wall seconds | Tier |',
              '|---|---:|---:|---:|---:|---|']
        for row in rows:
            b,a=row['total']['before'],row['total']['after']
            text.append(f'| {row["pass"]} | {b["files"]} → {a["files"]} | {b["lines"]} → {a["lines"]} | {b["leanlean_tokens"]} → {a["leanlean_tokens"]} | {row["wall_seconds"]:.2f} | {row["gate_tier"]} |')
        text += ['',f'Peak RSS: {peak} bytes. Restored commands: {len(restores)}.',
                 f'Provenance: {value["provenance_map_path"]}',f'Error: {value["error"] or "none"}','',
                 ]
        if failure:
            text.extend([failure.render(),''])
            if failure.code in ('network','interrupted','disk-space') and not getattr(self,'preparing',False):
                text.extend(['```sh',messages.command(self.args,self.args.out,True),'```',''])
        if value['gate_tier']=='quick':
            text.extend(['This was a quick run. Lean checked that the result proves the same statements, with no new axioms. '
                         'It didn’t check the original project’s proofs or compare everything else that stayed.',''])
            if value.get('dependencies'):text.extend([messages.dependencies(value['dependencies']),''])
        from .dependency_helpers import helper_lines
        text.extend(helper_lines(value.get('dependency_helpers', [])))
        text.insert(1, f"Profile `{value['profile']}`")
        if value.get('selection_rows'):
            from .profiles import markdown
            text.extend(markdown(value['selection_rows'],value['profile']))
        if value.get('build_restorations'):
            from .build_recovery import restoration_markdown
            text.extend(restoration_markdown(value['build_restorations']))
        (self.state/'report.md').write_text(messages.display('\n'.join(text)))
        return rows

    def resume_command(self):
        import shlex
        argv=['proof-reducer',getattr(self.args,'command','trim'),self.args.project]
        for target in self.args.target:argv+=['--target',target]
        argv+=['--out',str(self.out),'--resume','--jobs',str(self.args.jobs),'--memory-gib',str(self.args.memory_gib),
               '--max-seconds',str(self.args.max_seconds),'--build-growth-bytes',str(self.args.build_growth_bytes)]
        if getattr(self.args,'keep',None):argv+=['--keep',str(self.args.keep)]
        if getattr(self.args,'only',None):argv+=['--only',self.args.only]
        argv+=['--profile',getattr(self.args,'selection','extract')]
        for item in getattr(self.args,'include',[]):argv+=['--include',item]
        if getattr(self.args,'profile',False):argv+=['--timings']
        if getattr(self.args,'aggressive',False):argv+=['--aggressive']
        if getattr(self.args,'analysis_batch_commit',False):argv+=['--analysis-batch-commit']
        if getattr(self.args,'root_analysis',False):argv+=['--root-analysis']
        elif getattr(self.args,'command',None)=='report' and getattr(self.args,'fast',False):argv+=['--no-root-analysis']
        if getattr(self.args,'emit_patches',None):argv+=['--emit-patches',str(self.args.emit_patches)]
        argv+=['--max-run-bytes',str(getattr(self.args,'max_run_bytes',100_000_000_000)), '--baseline-seconds',str(getattr(self.args,'baseline_seconds',21600))]
        if getattr(self.args,'min_free_gib',5)!=5:argv+=['--min-free-gib',str(self.args.min_free_gib)]
        if getattr(self.args,'cache_dir',None):argv+=['--cache-dir',str(self.args.cache_dir)]
        if getattr(self.args,'erase_finished_scratch',False):argv+=['--erase-finished-scratch']
        if self.args.subdir:argv+=['--subdir',self.args.subdir]
        if self.args.toolchain_dir:argv+=['--toolchain-dir',str(self.args.toolchain_dir)]
        if getattr(self.args,'merged',False):argv+=['--merged']
        if getattr(self.args,'trim_imports',False):argv+=['--trim-imports']
        if getattr(self.args,'lake_update',False):argv+=['--lake-update']
        if getattr(self.args,'recheck_dependencies',False):argv+=['--recheck-dependencies']
        if getattr(self.args,'quick',False):argv+=['--quick']
        if getattr(self.args,'slow',False):argv+=['--slow']
        if getattr(self.args,'fast',False):argv+=['--fast']
        if getattr(self.args,'baseline_from',None):argv+=['--baseline-from',str(self.args.baseline_from)]
        if getattr(self.args,'merged',False) or getattr(self.args,'fast',False):
            argv+=['--stream-threshold',str(self.args.stream_threshold)]
        return shlex.join(argv)


@messages.boundary
def main(argv=None):
    p=messages.Parser(prog='proof-reducer')
    sub=p.add_subparsers(dest='command',required=True)
    jobs,memory=defaults()
    for command in ('trim','report'):
        parser=sub.add_parser(command,help='kernel-gated trim' if command=='trim' else 'read-only declaration review')
        parser.add_argument('project',nargs='?',help='folder of the Lake project, or a Git address (default: the current folder)')
        parser.add_argument('--target',action='append',help='full name of a result to keep, or a Comparator file that lists them (default: the only Comparator file in the project)')
        parser.add_argument('--comparator',action='append',metavar='FILE',help='Comparator file that lists the results to keep')
        parser.add_argument('--out',type=Path,help='new folder for the result (default: next to the project)')
        parser.add_argument('--quiet',action='store_true',help='hide progress on stderr')
        parser.add_argument('--resume',action='store_true')
        parser.add_argument('--profile', dest='selection', choices=['extract','cleanup'],
                            help='select unused declarations (default cleanup for patches, extract otherwise)')
        parser.add_argument('--include',action='append',default=[],metavar='NAME_OR_MODULE',
                            help='opt an exact declaration or module into cleanup, subject to protections')
        parser.add_argument('--timings',dest='profile',action='store_true',help='record phase CPU and sampled aggregate memory; observations never replace proof gates')
        parser.add_argument('--aggressive',action='store_true',help='experimental report --fast public API proposals only; trim unavailable pending gate validation')
        parser.add_argument('--analysis-batch-commit',action='store_true',help='experimental report --fast ingestion: commit complete verified batches, roll back partial batches')
        analysis=parser.add_mutually_exclusive_group()
        analysis.add_argument('--root-analysis',dest='root_analysis',action='store_true',default=None,help='root-only compiled metadata (default for report --fast); unsupported ownership overlaps fail closed')
        analysis.add_argument('--no-root-analysis',dest='root_analysis',action='store_false',help='use the original collector for report --fast; preserved in resume commands')
        parser.add_argument('--jobs',type=int,default=jobs);parser.add_argument('--memory-gib',type=int,default=memory)
        parser.add_argument('--max-seconds',type=int,default=43200)
        parser.add_argument('--baseline-seconds',type=int,default=21600,help='cumulative baseline phase limit; a stopped run can resume with a higher one')
        parser.add_argument('--build-growth-bytes',type=int,default=4_000_000_000)
        parser.add_argument('--min-free-gib',type=int,default=5,help='free disk space to leave, in GiB; the run stops before it uses more')
        parser.add_argument('--max-run-bytes',type=int,default=100_000_000_000,help='hard cap on maximum observed volume free-space decline, including shared caches and other writers')
        parser.add_argument('--cache-dir',type=Path,help='shared compiler-isolated downloads/readers (default: output parent/.proof-reducer-cache)')
        parser.add_argument('--erase-finished-scratch',action='store_true',help='explicitly erase unreferenced finished candidate build payload; retain sources, setup, logs and records')
        parser.add_argument('--subdir',default='');parser.add_argument('--toolchain-dir',type=Path)
        parser.add_argument('--keep',type=Path,help='UTF-8 file of fully qualified declaration names, one per line')
        parser.add_argument('--only',choices=['internal'],help='restrict removals to explicit private source commands; preserve other commands and whole modules')
        strategy=parser.add_mutually_exclusive_group()
        strategy.add_argument('--merged',action='store_true',help='merged candidate (trim default); final kernel gate unchanged')
        strategy.add_argument('--slow',action='store_true',help='original sweep then reference-A pipeline')
        parser.add_argument('--baseline-from',type=Path,help='explicit warm reuse of the identical retained kernel-gated baseline')
        parser.add_argument('--lake-update',action='store_true',help='run lake update in the private copy before building, for projects whose update hook changes dependencies; locked revisions must stay the same')
        parser.add_argument('--recheck-dependencies',action='store_true',help='replay every imported module for the original and for the result, without using saved records')
        parser.add_argument('--stream-threshold',type=int,default=64,help='merged/fast analysis streams the cone above this root-package module count')
        if command=='report':parser.add_argument('--fast',action='store_true',help='compiled-data analysis only; no project build, cache fetch or gate; candidates not verified')
        if command=='trim':parser.add_argument('--trim-imports',action='store_true',
            help='remove redundant direct imports after declaration selection under the full gate')
        if command=='trim':parser.add_argument('--quick',action='store_true',help='check only the result: same statements, no new axioms, proofs accepted by the kernel; skips checking the original project')
        if command=='trim':parser.add_argument('--emit-patches',type=Path,help='kernel-gated patches against the clean input commit')
    # Preserve the original bare --profile timing switch, even before PROJECT.
    raw = list(sys.argv[1:] if argv is None else argv)
    args = p.parse_args(['--timings' if flag == '--profile' and
                         raw[i+1:i+2] not in (['cleanup'], ['extract']) else flag
                         for i,flag in enumerate(raw)])
    try:
        implied = args.project is None
        args.project = args.project or '.'
        args.target = chosen_targets(args)
    except (ValueError,OSError) as error:
        p.error(str(error))
    args.selection = args.selection or ('cleanup' if getattr(args,'emit_patches',None) else 'extract')
    args.include = sorted({v.removeprefix('_root_.') for v in args.include})
    if args.selection == 'cleanup':
        if args.slow or args.aggressive:
            p.error('cleanup needs merged analysis. Use --profile extract for --slow or --aggressive')
        args.merged = True
    elif args.include:
        p.error('--include requires cleanup. Extract already selects all eligible declarations')
    if args.root_analysis is None:
        args.root_analysis=bool(args.command=='report' and args.fast and not args.analysis_batch_commit)
    if getattr(args,'trim_imports',False) and (args.slow or args.only):
        p.error('--trim-imports cannot use --slow or --only')
    if getattr(args,'quick',False) and (args.slow or args.emit_patches or args.trim_imports or args.only or args.selection=='cleanup'):
        p.error('--quick cannot use --slow, --emit-patches, --trim-imports, --only or --profile cleanup')
    if args.command=='trim' and not args.slow:
        args.merged=True
    if args.aggressive and (not (args.command=='report' and args.fast) or args.only):
        p.error('--aggressive currently requires report --fast without --only; gated trim is not validated')
    if args.analysis_batch_commit and not (args.command=='report' and args.fast):
        p.error('--analysis-batch-commit is experimental and requires report --fast')
    if args.root_analysis and (not (args.command=='report' and args.fast) or args.analysis_batch_commit):
        p.error('--root-analysis requires report --fast without --analysis-batch-commit')
    if args.only:
        if args.slow:p.error('--only internal cannot use --slow')
        args.merged=True
    if args.out is None:
        local=Path(args.project).expanduser()
        kind='-report' if args.command=='report' else '-trimmed'
        name=re.sub(r'(\.git)?(@[^/@]*)?/?$','',args.project).rsplit('/',1)[-1] or 'proof-reducer'
        args.out=(local.resolve().with_name(local.resolve().name+kind)
                  if local.is_dir() else Path.cwd()/(name+kind))
    if getattr(args,'emit_patches',None):
        requested=args.emit_patches.expanduser().absolute()
        args.emit_patches=requested.parent.resolve()/requested.name
    if args.keep:args.keep=args.keep.expanduser().resolve()
    if args.toolchain_dir:
        args.toolchain_dir=args.toolchain_dir.expanduser().resolve()
    if args.baseline_from:args.baseline_from=args.baseline_from.expanduser().resolve()
    if getattr(args,'fast',False) and (args.slow or args.baseline_from):
        p.error('--fast is analysis only and cannot use --slow or --baseline-from')
    if args.lake_update and (args.slow or getattr(args,'fast',False)):
        p.error('--lake-update cannot use --slow or --fast')
    if getattr(args,'fast',False) and not Path(args.project).expanduser().is_dir():
        p.error('report --fast requires a local compiled checkout; git URLs need a full run first')
    for option in ('jobs','memory-gib','max-seconds','build-growth-bytes','max-run-bytes',
                   'min-free-gib','stream-threshold','baseline-seconds'):
        minimum={'min-free-gib':5,'stream-threshold':0}.get(option,1)
        value=getattr(args,option.replace('-','_'))
        if value < minimum:
            p.error(f'--{option} {value} is too small. Use --{option} {minimum} or higher.')
    pipeline=None
    # Commands in messages must also work from another folder.
    args.invocation = raw[:1]+[str(Path.cwd())]+raw[1:] if implied else raw
    if getattr(args,'found_targets',None) and not args.quiet:
        print(messages.found_targets(*args.found_targets),file=sys.stderr)
    with messages.Progress(args.quiet) as args.progress:
        try:
            pipeline=Pipeline(args)
            pipeline.run()
        except Exception as exc:
            failure = messages.diagnose(exc,args,pipeline)
            if pipeline:
                try:
                    pipeline.failure = failure
                    if failure.code not in messages.SELF_EXPLANATORY:
                        failure.prompt = messages.agent_prompt(failure,args)
                    pipeline.save('stopped',error=str(exc),complete=False,gate_tier=None)
                    from .storage import finished_scratch
                    finished_scratch(pipeline.state,erase=getattr(args,'erase_finished_scratch',False))
                    pipeline.report()
                    if getattr(pipeline,'preparing',False) and failure.kind!='bug' and not failure.log:
                        # Only this process's fresh local preflight, before any copy or build.
                        import tempfile
                        archive = Path(tempfile.mkdtemp(prefix=pipeline.state.name+'.attempt-',dir=pipeline.state.parent))
                        pipeline.state.rename(archive/'records')
                except Exception as reporting:
                    print(messages.bug(reporting,'saving the report',pipeline.state).render(),file=sys.stderr)
            print(failure.render(),file=sys.stderr)
            return 1
        finally:
            if pipeline:
                pipeline.heavy_lock.close()
    return 0

if __name__=='__main__':raise SystemExit(main())
