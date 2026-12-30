"""Conservative measured admission for stock replay tasks; no kernel cache."""
import math
from pathlib import Path

def choose_workers(samples, observed_pipeline_peak, requested, limit_bytes=36*2**30):
    if not samples or any(type(x) is not int or x<=0 for x in samples):
        raise ValueError('stock replay needs positive measured one-worker footprint samples')
    # Each pilot measures the current owned tree, including the driver. Count
    # that overhead once per worker as a conservative projection. A historical
    # build/index peak is telemetry, not a measurement of one replay worker:
    # retaining it here needlessly serialized replay after memory was released.
    # Unmeasured modules can need more, so plan for two thirds of the memory
    # budget. The live memory guard still stops the run at the whole budget.
    bound=max(samples)
    if bound>=limit_bytes:
        raise ValueError(f'one replay worker needs more than the {limit_bytes/2**30:g} GiB memory budget')
    target=limit_bytes*2//3
    per_worker=math.ceil(bound*1.25)
    workers=max(1,min(max(1,requested),(target-1)//per_worker))
    return dict(workers=workers,target_bytes=target,
                one_worker_samples_bytes=samples,observed_pipeline_peak_bytes=observed_pipeline_peak,
                per_worker_projection_bytes=per_worker,projected_footprint_bytes=workers*per_worker,
                margin=1.25,scope='current sampled one-worker owned tree; historical pipeline peak is telemetry only')


def mostly_one_module(root, modules):
    """Whether one module holds at least half of the compiled code to replay.

    More workers then save little time, and a pilot would replay that module
    twice only to measure its memory. One worker needs no measurement.
    """
    base=Path(root)/'.lake/build/lib/lean'
    sizes=[]
    for module in modules:
        file=base.joinpath(*module.split('.'))
        parts=[Path(str(file)+suffix) for suffix in ('.olean','.olean.server','.olean.private')]
        if not parts[0].is_file():return False
        sizes.append(sum(p.stat().st_size for p in parts if p.is_file()))
    return bool(sizes) and max(sizes)*2>=sum(sizes)


def replay_processes(pilots, workers, limit_bytes):
    """How many checkers can run at once. macOS counts the files they share in each one."""
    resident = max(p['peak_rss_bytes'] for p in pilots)
    return max(1, min(workers, int(.9 * limit_bytes // resident)))


def one_replay_is_faster(pilots, modules, processes=1):
    """Whether to replay a project together with its dependencies, not module by module.

    A separate replay of a small module is mostly the time to load what it
    imports. One replay of everything takes time in proportion to what it loads,
    which a pilot's resident memory shows. With separate replays, Lean checks the
    dependencies once more, and the original and the result share that check. So
    one replay is faster if a gate's separate replays take longer than half of it.
    The project's own proofs aren't in that estimate, so ask for a margin.

    Measured: 870 s for the 10,489 dependency modules of a project whose pilot
    used 5.6 GiB, and 152 s for the core library, where one used 1.3 GiB. Four
    processes replayed 12 modules in 89 s, and one process took 211 s.
    """
    if not pilots:
        return False
    separate = modules * sum(p['wall_seconds'] for p in pilots) / len(pilots)
    if processes > 1:
        separate /= SPEEDUP * processes
    together = SECONDS_PER_GIB * max(p['peak_rss_bytes'] for p in pilots) / 2**30
    return separate > SHARE * together


SECONDS_PER_GIB = 150
SPEEDUP = .6
SHARE = .75


def split(sizes, parts):
    """Spread modules over the checkers, by compiled size plus the same loading time for each."""
    load = sum(sizes.values()) / len(sizes) + 1
    groups = [[0, []] for _ in range(min(parts, len(sizes)))]
    for module in sorted(sizes, key=lambda m: (-sizes[m], m)):
        group = min(groups, key=lambda g: g[0])
        group[0] += sizes[module] + load
        group[1].append(module)
    return [sorted(modules) for _, modules in groups]
