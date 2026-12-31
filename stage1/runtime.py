"""Durable receipts and bounded subprocess supervision for Stage 1."""

from contextlib import contextmanager, nullcontext
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time


# The disposable Linux fixture uses smaller growth estimates.
FIXTURE_SPACE = (sys.platform == "linux" and os.environ.get("STAGE1_DISPOSABLE_FIXTURE") == "1")
HARD_FREE = 5_000_000_000
MIN_FREE = max(HARD_FREE, int(os.environ.get("STAGE1_MIN_FREE_BYTES", str(HARD_FREE))))
# Stop before the hard floor so a child has room to checkpoint after SIGTERM.
# macOS also grows its swap files on the internal disk.
STOP_RESERVE = 5_000_000_000 if sys.platform == "darwin" else 512 * 1024 * 1024
# Default for direct module use. The CLI passes its --memory-gib value.
RSS_KIB = 36 * 1024 * 1024


class BudgetExceeded(RuntimeError):
    pass


class CommandFailed(RuntimeError):
    def __init__(self, receipt):
        self.receipt = receipt
        super().__init__(f"{receipt['step']} failed, see {receipt['log']}")


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def atomic(path, value):
    from .volume_guard import active
    external=active()
    if external:external.check(path,need=1024**2)
    tmp = path.with_suffix(path.suffix + ".pending")
    with tmp.open("w") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def disk(path, need=0):
    from .volume_guard import active
    external=active()
    if external:
        external.check(path,need=need)
        return
    if shutil.disk_usage(path).free < MIN_FREE + STOP_RESERVE + need:
        raise BudgetExceeded(f"insufficient free working space at {path}")


def manifest(root, *, allow_internal_file_links=False):
    root = root.resolve()
    result = {}
    for directory, dirs, files in os.walk(root):
        parent = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in {".git", ".lake"}
                         and not (parent / d).is_symlink())
        for fname in sorted(files + [d for d in os.listdir(parent)
                                     if (parent / d).is_symlink() and d not in files]):
            path = parent / fname
            if fname in {".git", ".lake"}:
                continue
            if path.is_symlink() and allow_internal_file_links:
                target=path.resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    raise ValueError(f"source link must target a regular file inside the input: {path.relative_to(root)}")
            elif path.is_symlink() or not path.is_file():
                raise ValueError(f"source tree contains non-regular path {path.relative_to(root)}")
            result[path.relative_to(root).as_posix()] = sha(path)
    return result


def tree_sha(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def darwin_rss(pid):
    """Use libproc for the owned process tree, without scanning other users' tasks."""
    lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    lib.proc_listchildpids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                               ctypes.c_void_p, ctypes.c_int]
    seen, pending, rss = set(), [pid], 0
    while pending:
        process = pending.pop()
        if process in seen:
            continue
        seen.add(process)
        info = (ctypes.c_uint64 * 12)()
        # PROC_PIDTASKINFO begins with virtual and resident sizes in bytes.
        if lib.proc_pidinfo(process, 4, 0, info, ctypes.sizeof(info)) >= 16:
            rss += info[1]
        children = (ctypes.c_int * 256)()
        count = lib.proc_listchildpids(process, children, ctypes.sizeof(children))
        while count >= len(children):
            children = (ctypes.c_int * (len(children) * 2))()
            count = lib.proc_listchildpids(process, children, ctypes.sizeof(children))
        pending.extend(children[index] for index in range(count) if children[index] > 0)
    return rss // 1024


def process_tree_rss(pid):
    return process_tree_memory(pid)[0]


def process_tree_memory(pid):
    """Resident KiB of the process tree, and the part that only it can use.

    Checks that run side by side map the same Mathlib files. On Linux those
    pages count once, because the system also keeps them only once.
    """
    if sys.platform == "darwin":
        return darwin_rss(pid), 0
    if sys.platform == "linux":
        rows = []
        for entry in Path("/proc").iterdir():
            if not entry.name.isdecimal():
                continue
            try:
                lines = (entry / "status").read_text().splitlines()
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            fields = dict(line.split(":", 1) for line in lines if ":" in line)
            if "PPid" in fields:
                size = lambda name: int(fields.get(name, "0").split()[0])
                files = size("RssFile")
                rows.append((int(entry.name), int(fields["PPid"]), size("VmRSS") - files, files))
    else:
        output = subprocess.check_output(["ps", "-axo", "pid=,ppid=,rss="], text=True)
        rows = [(*map(int, row.split()), 0) for row in output.splitlines() if row.strip()]
    children = {pid}
    while True:
        before = len(children)
        children.update(p for p, pp, *_ in rows if pp in children)
        if before == len(children):
            private = sum(rss for p, _, rss, _ in rows if p in children)
            return private + max((files for p, *_, files in rows if p in children), default=0), private


def darwin_footprint(pid):
    """Owned-tree committed footprint, including pages compressed/swapped out.

    rusage_info_v0 is the public macOS sys/resource.h layout: ri_uuid[16],
    followed by ten uint64 fields; ri_phys_footprint is at byte offset 72.
    Unlike resident size this detects the stock export checker's paged heap.
    """
    lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
    lib.proc_pid_rusage.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
    lib.proc_listchildpids.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_int]
    seen=set();pending=[pid];total=0
    while pending:
        current=pending.pop()
        if current in seen:continue
        seen.add(current)
        info=(ctypes.c_uint64*12)()
        if lib.proc_pid_rusage(current,0,info)==0:total+=info[9]
        children=(ctypes.c_int*256)()
        count=lib.proc_listchildpids(current,children,ctypes.sizeof(children))
        while count>=len(children):
            children=(ctypes.c_int*(len(children)*2))()
            count=lib.proc_listchildpids(current,children,ctypes.sizeof(children))
        pending.extend(children[i] for i in range(max(0,count)) if children[i]>0)
    return total


def clone_folder(source, target):
    """Clone a folder in one APFS operation. False if this system can't do that.

    `cp -c` makes one clone for every file, and Mathlib has 150,000.
    """
    if sys.platform != "darwin" or os.path.lexists(target):
        return False
    try:
        clone = ctypes.CDLL(None, use_errno=True).clonefile
    except (AttributeError, OSError):
        return False
    clone.argtypes, clone.restype = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int
    without_following_links = 1
    if clone(os.fsencode(source), os.fsencode(target), without_following_links) == 0:
        return True
    shutil.rmtree(target, ignore_errors=True)
    return False


class MemoryExceeded(BudgetExceeded):
    pass


def room_beside(limit_kib, bytes_needed):
    """Whether a build can overlap a check without reading Mathlib from disk again and again.

    The run's own limit isn't enough: the system also has to keep the shared
    files in memory, or overlapping makes both slower.
    """
    try:
        physical = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (OSError, ValueError):
        return False
    return 0 < bytes_needed <= min(.9 * limit_kib * 1024, .7 * physical)


def peaks(evidence):
    """The most memory that a step used so far, in all and without shared files."""
    largest = own = 0
    for path in evidence.glob("1*.json"):
        receipt = json.loads(path.read_text())
        if isinstance(receipt, dict) and "peak_rss_bytes" in receipt:
            largest = max(largest, receipt["peak_rss_bytes"])
            own = max(own, receipt["peak_private_bytes"] or receipt["peak_rss_bytes"])
    return largest, own


def together(*jobs):
    """Run independent checks at the same time. Every one of them must pass.

    If memory runs out, the checks that were stopped run again one by one.
    """
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(len(jobs)) as pool:
        pending = [pool.submit(job) for job in jobs]
    results = []
    for job, future in zip(jobs, pending):
        try:
            results.append(future.result())
        except MemoryExceeded:
            results.append(job())
    return results


def lake_environment(root):
    """Stop Lake from writing to a package's Git settings each time that it starts.

    Lake compares a package's address with the manifest and corrects it. With a
    rule such as `url.git@github.com:.insteadOf https://github.com/`, Git reports
    another address every time, so Lake writes the setting again. Two Lake
    processes then fail on Git's lock. Git uses the longest rule that matches, so
    map each address to itself. A package that Lake still has to fetch keeps the
    user's rules.
    """
    try:
        manifest = json.loads((Path(root) / "lake-manifest.json").read_text())
        folder = Path(root) / (manifest.get("packagesDir") or ".lake/packages")
        packages = [(p["url"], p["rev"], folder / p["name"]) for p in manifest["packages"] if p.get("type") == "git"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    urls = [url for url, rev, path in packages if head(path) == rev]
    if not urls:
        return None
    env = dict(os.environ)
    try:
        count = int(env.get("GIT_CONFIG_COUNT") or 0)
    except ValueError:
        return None
    for i, url in enumerate(urls, count):
        env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"] = f"url.{url}.insteadOf", url
    env["GIT_CONFIG_COUNT"] = str(count + len(urls))
    return env


LAKE_SETTINGS = {}


def without_lake(argv, root):
    """Run `lake env X` as X, with the settings that Lake gave for this project before.

    `lake env` only sets environment variables. With Mathlib, that takes about a
    second each time. Ask Lake again if the project's configuration changes. A
    project whose packages aren't all in place still goes through Lake.
    """
    if argv[0] != "lake":
        return argv, None
    env = lake_environment(root)
    if argv[1:2] != ["env"] or len(argv) < 3 or not packages_ready(root):
        return argv, env
    root = Path(root).resolve()
    names = ("lean-toolchain", "lakefile.toml", "lakefile.lean", "lake-manifest.json")
    inputs = [(root / n).read_bytes() if (root / n).is_file() else None for n in names]
    outer = {k: v for k, v in os.environ.items() if k == "PATH" or k.startswith(("LAKE", "LEAN_", "ELAN", "LD_", "DYLD_"))
             and k != "LEAN_NUM_THREADS"}
    key = str(root), repr((inputs, sorted(outer.items())))
    if key not in LAKE_SETTINGS:
        try:
            shown = subprocess.run(["lake", "env"], cwd=root, env=env, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError):
            return argv, env
        settings = dict(line.split("=", 1) for line in shown.stdout.splitlines() if "=" in line)
        LAKE_SETTINGS[key] = settings if shown.returncode == 0 and settings.get("LEAN_PATH") and settings.get("PATH") else None
    settings = LAKE_SETTINGS[key]
    if settings is None:
        return argv, env
    env = dict(env or os.environ)
    for name, value in settings.items():
        # Lake shows a variable that it removes as an empty one.
        if value:
            env[name] = value
        else:
            env.pop(name, None)
    return argv[2:], env


def packages_ready(root):
    """Whether every Git package in the manifest is at its commit, so that Lake has nothing to fetch."""
    try:
        manifest = json.loads((Path(root) / "lake-manifest.json").read_text())
        folder = Path(root) / (manifest.get("packagesDir") or ".lake/packages")
        return all(p.get("type") != "git" or head(folder / p["name"]) == p["rev"] for p in manifest["packages"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def head(package):
    """The commit that a package is at, or None. Lake leaves its copies on a commit, not a branch."""
    try:
        return (package / ".git/HEAD").read_text().strip()
    except OSError:
        return None


class Runner:
    def __init__(self, evidence, wall_seconds, *, minimum_free=MIN_FREE,
                 workspace=None, workspace_cap=None):
        self.evidence = evidence
        self.deadline = time.monotonic() + wall_seconds
        self.interrupted = False
        self.peak = 0
        self.rss_limit_kib = int(os.environ.get("PROOF_REDUCER_RSS_KIB", RSS_KIB))
        self.peak_footprint_bytes=0
        self.footprint_limit_bytes=self.rss_limit_kib*1024
        self.minimum_free_bytes = shutil.disk_usage(evidence).free
        self.phase_deadline = self.deadline
        self.phase_name = "run"
        self.minimum_free = max(MIN_FREE, minimum_free)
        from .volume_guard import active
        self.external=active()
        if self.external:self.minimum_free=max(self.minimum_free,self.external.external_floor)
        self.space_estimates = {}
        self.active_space = None
        self.workspace = workspace
        self.workspace_cap = workspace_cap
        self.workspace_bytes = 0
        self.workspace_checked = 0
        from .storage import active_budget
        self.volume_budget = active_budget()

    def workspace_check(self, *, need=0, force=False):
        if self.workspace is None or self.workspace_cap is None:
            return
        if force or need or time.monotonic() - self.workspace_checked > 20:
            self.workspace_bytes = int(subprocess.check_output(
                ["du", "-sk", str(self.workspace)], text=True).split()[0]) * 1024
            self.workspace_checked = time.monotonic()
        if self.workspace_bytes + need >= self.workspace_cap:
            raise BudgetExceeded("run workspace allocation cap reached")

    @contextmanager
    def phase(self, name, seconds):
        """A phase cannot spend the time reserved for subsequent phases."""
        previous = self.phase_deadline, self.phase_name
        self.phase_deadline = min(self.phase_deadline, self.deadline, time.monotonic() + seconds)
        self.phase_name = name
        try:
            yield
        finally:
            self.phase_deadline, self.phase_name = previous

    def stop(self, *_):
        self.interrupted = True

    def free(self, cwd):
        free = self.external.check(cwd) if self.external else min(shutil.disk_usage(cwd).free, shutil.disk_usage(Path.home()).free)
        # Record the violating sample as well, rather than concealing the low.
        self.minimum_free_bytes = min(self.minimum_free_bytes, free)
        return free

    def admit(self, step, cwd, need, *, basis):
        """Refuse an operation before it starts, reserving growth AND shutdown.

        Estimates are recorded budgets, not APFS allocated-size measurements.
        The live supervisor enforces the actual free floor plus shutdown reserve.
        Unrelated host writers remain outside this process's control; their volume
        deltas must not introduce an additional allocation cap.
        """
        if need < 0:
            raise ValueError("negative space budget")
        free = self.free(cwd)
        if getattr(self,'volume_budget',None):
            self.volume_budget.sample(need=need, reserve=STOP_RESERVE)
        required = self.minimum_free + STOP_RESERVE + need
        row = dict(step=step, free_bytes=free, growth_budget_bytes=need,
                   hard_floor_bytes=self.minimum_free, shutdown_reserve_bytes=STOP_RESERVE,
                   required_bytes=required, basis=basis, admitted=free > required)
        atomic(self.evidence / f"{time.time_ns()}-space-admission.json", row)
        if not row["admitted"]:
            raise BudgetExceeded(f"refused {step}: {free/1e9:.1f} GB free, but it needs {required/1e9:.1f} GB. "
                                 "Free some disk space or use another disk for --out and --cache-dir")
        self.check(cwd)
        return row

    def operation_space(self, step, argv, cwd):
        if "clone" in step and "cp" in Path(str(argv[0])).name:
            source = Path(argv[-2])
            return copy_budget(source, clone="-c" in argv)
        if step.startswith("build") or step.startswith("compile-"):
            return self.space_estimates.get("build", 512*1024*1024 if FIXTURE_SPACE else 2_000_000_000), "bounded incremental build growth"
        if "export" in step:
            return self.space_estimates.get("export", 64*1024*1024 if FIXTURE_SPACE else 5_500_000_000), "bounded proof export growth"
        if step in {'comparator','comparator-434'}:
            return self.space_estimates.get('comparator',2*self.space_estimates.get('export',64*1024*1024 if FIXTURE_SPACE else 5_500_000_000)), 'two internal Comparator exports'
        return None

    def check(self, cwd):
        if self.interrupted or time.monotonic() >= self.deadline:
            raise BudgetExceeded("SIGTERM received" if self.interrupted else "wall budget exhausted")
        if time.monotonic() >= self.phase_deadline:
            raise BudgetExceeded(f"{self.phase_name} time budget exhausted")
        free = self.free(cwd)
        if free <= self.minimum_free + STOP_RESERVE:
            raise BudgetExceeded(f"free space below {self.minimum_free:,}-byte floor plus shutdown reserve")
        # Admission estimates are not an additional volume-allocation cap.
        # Host deltas include unrelated writers; the absolute floor + shutdown
        # reserve above remains the live stop condition even if an estimate was low.
        self.workspace_check()
        if getattr(self,'volume_budget',None):
            self.volume_budget.sample(reserve=STOP_RESERVE)
        resident = process_tree_rss(os.getpid())
        self.peak = max(self.peak, resident)
        rss_limit=getattr(self,'rss_limit_kib',RSS_KIB)
        if resident > rss_limit:
            raise MemoryExceeded(f"{rss_limit / 1024**2:g} GiB aggregate RSS exceeded. Resume with a lower --jobs or a higher --memory-gib")
        if sys.platform=='darwin':
            footprint=darwin_footprint(os.getpid())
            self.current_footprint_bytes=footprint
            self.peak_footprint_bytes=max(self.peak_footprint_bytes,footprint)
            if footprint>self.footprint_limit_bytes:
                raise MemoryExceeded(f'{self.footprint_limit_bytes/2**30:g} GiB aggregate memory footprint exceeded (includes paged memory). Resume with a lower --jobs or a higher --memory-gib')

    def run(self, step, argv, cwd, *, output=None):
        from .profiling import snapshot, elapsed
        from .worker_policy import apply as apply_worker_policy
        workers = apply_worker_policy()
        estimate = self.operation_space(step, argv, cwd)
        admission = self.admit(step, cwd, estimate[0], basis=estimate[1]) if estimate else None
        if not estimate: self.check(cwd)
        prefix = self.evidence / f"{time.time_ns()}-{step}"
        if workers is not None:
            atomic(prefix.with_name(prefix.name + "-workers.json"), workers)
        log = prefix.with_suffix(".log")
        began = time.monotonic()
        cpu_began = snapshot()
        peak = peak_private = 0
        command_footprint = 0
        reason = None
        failure = None
        with log.open("wb") as stream:
            with (output.open("xb") if output else nullcontext(stream)) as stdout:
                command, env = without_lake(argv, cwd)
                process = subprocess.Popen(command, cwd=cwd, stdout=stdout, stderr=stream, start_new_session=True, env=env)
                self.active_space = admission
                try:
                    while process.poll() is None:
                        self.check(cwd)
                        command_footprint=max(command_footprint,getattr(self,'current_footprint_bytes',0))
                        # Include the Python driver and its in-memory source/index
                        # data, as well as the owned child process group.
                        total, private = process_tree_memory(os.getpid())
                        peak, peak_private = max(peak, total), max(peak_private, private)
                        rss_limit=getattr(self,'rss_limit_kib',RSS_KIB)
                        if peak > rss_limit:
                            raise MemoryExceeded(f"{rss_limit / 1024**2:g} GiB aggregate RSS exceeded. Resume with a lower --jobs or a higher --memory-gib")
                        # Wake when the child exits or the next resource check is due.
                        try:
                            process.wait(timeout=0.2)
                        except subprocess.TimeoutExpired:
                            pass
                except BaseException as exc:
                    command_footprint=max(command_footprint,getattr(self,'current_footprint_bytes',0))
                    reason = str(exc)
                    failure = exc
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                        process.wait(timeout=getattr(self, 'shutdown_grace_seconds', 45))
                    except ProcessLookupError:
                        process.wait()
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()
                finally:
                    self.active_space = None
                if failure is None:
                    try:
                        self.active_space = admission
                        self.check(cwd)
                    except BudgetExceeded as exc:
                        reason, failure = str(exc), exc
                    finally:
                        self.active_space = None
            stream.flush()
            os.fsync(stream.fileno())
        self.peak = max(self.peak, peak)
        receipt = dict(step=step, argv=argv, exit_code=process.returncode,
                       log=log.name, log_sha256=sha(log), peak_rss_bytes=peak * 1024, peak_private_bytes=peak_private * 1024,
                       minimum_free_bytes=self.minimum_free_bytes,
                       wall_seconds=time.monotonic() - began, stopped=reason)
        receipt['process_cpu'] = elapsed(cpu_began)
        if command is not argv:
            receipt['lake_env'] = 'run directly, with the settings that lake env gave earlier in this run'
        if workers is not None: receipt['worker_policy'] = workers
        receipt['rss_stop_bytes']=getattr(self,'rss_limit_kib',RSS_KIB)*1024
        receipt['peak_memory_footprint_bytes']=self.peak_footprint_bytes
        receipt['command_peak_memory_footprint_bytes']=command_footprint
        if self.external and getattr(self.external,'last_identity_attempts',None):
            receipt['external_identity_query_attempts']=list(self.external.last_identity_attempts)
        if admission:
            receipt["space_admission"] = admission
        atomic(prefix.with_suffix(".json"), receipt)
        if failure is not None:
            failure.log_path = log
            raise failure
        if process.returncode:
            error = CommandFailed(receipt)
            error.log_path = log
            raise error
        return receipt


def copy_budget(source, *, clone=False, skip=None):
    """Budget real writes: clone metadata, or full logical data for a real copy.

    cp -c failure never silently falls back under the metadata budget.
    A normal-copy fallback must obtain its own full-data admission.
    """
    size, entries = 0, 0
    if source.is_dir():
        for folder, dirs, files in os.walk(source, followlinks=False):
            dirs[:] = [d for d in dirs if Path(folder) / d != skip]
            entries += 1 + len(files)
            if not clone:
                for name in files:
                    path = Path(folder) / name
                    if not path.is_symlink():
                        size += path.stat().st_size
    else:
        entries = 1
        size = source.stat().st_size if not clone else 0
    return size + entries * 16_384 + 64 * 1024 * 1024, (
        "APFS clone metadata budget (16 KiB/entry + 64 MiB)" if clone else
        "full logical copy bytes + metadata reserve")
