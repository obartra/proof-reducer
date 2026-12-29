"""Compile the Lean helpers once for each Lean version, and run the native program.

`lean --run` interprets a helper and elaborates it again on every start. The
compiled program has the same source and gives the same output.
"""
import os
from pathlib import Path
import platform
import shutil
import threading

from .runtime import CommandFailed, sha


BUILDING = threading.Lock()


def command(adapter, root, helper):
    """Arguments that run this helper, after `lake env`."""
    known = adapter.__dict__.setdefault('_native_helpers', {})
    with BUILDING:
        if helper not in known:
            known[helper] = build(adapter, root, helper)
    return known[helper]


def build(adapter, root, helper):
    interpreted = ['lean', '--run', str(helper)]
    cache = os.getenv('STAGE1_STREAM_CACHE')
    if not cache or os.getenv('PROOF_REDUCER_INTERPRET') == '1':
        return interpreted
    cached = Path(cache)/f'helper-{helper.stem}-{adapter.commit}-{platform.system()}-{platform.machine()}-{sha(helper)}'
    if works(adapter, root, cached):
        return [str(cached)]
    source = adapter.new_path('native-helper', '.c')
    binary = source.with_suffix('.bin')
    try:
        adapter.run(root, 'compile-helper', 'env', 'lean', '--root=' + str(helper.parent), '--c=' + str(source), str(helper))
    except CommandFailed as exc:
        return unless_stopped(exc, interpreted)
    # Lean's shared libraries keep the program under a megabyte. The static one
    # is over 200 MB. Project extensions can run interpreted code, which looks up
    # symbols in the program, so that one has to export them.
    for flags in (shared_libraries(adapter, root), ['-rdynamic']):
        if not flags:
            continue
        try:
            adapter.run(root, 'link-helper', 'env', 'leanc', '-O2', str(source), '-o', str(binary), *flags)
        except CommandFailed as exc:
            unless_stopped(exc, None)
            continue
        if works(adapter, root, binary):
            break
    else:
        return interpreted
    cached.parent.mkdir(parents=True, exist_ok=True)
    adapter.runner.admit('copy-native-helper', cached.parent, binary.stat().st_size + 65536, basis='compiled helper')
    staging = cached.with_name(cached.name + '-' + str(os.getpid()))
    shutil.move(binary, staging)
    staging.replace(cached)
    return [str(cached)]


def unless_stopped(exc, value):
    if exc.receipt['exit_code'] < 0:
        raise exc
    return value


def works(adapter, root, binary):
    """Every helper refuses to run without arguments. A broken program fails differently."""
    if not binary.is_file():
        return False
    try:
        adapter.run(root, 'try-helper', 'env', str(binary))
    except CommandFailed as exc:
        log = adapter.evidence/exc.receipt['log']
        return exc.receipt['exit_code'] == 1 and 'uncaught exception: expected' in log.read_text(errors='replace')
    return False


def shared_libraries(adapter, root):
    prefix = adapter.new_path('lean-prefix', '.txt')
    adapter.run(root, 'lean-prefix', 'env', 'lean', '--print-prefix', output=prefix)
    folder = Path(prefix.read_text().strip())/'lib/lean'
    names = sorted(p.stem[3:] for p in folder.glob('lib*shared*') if p.suffix in ('.so', '.dylib') and 'Lake' not in p.name)
    return ['-L' + str(folder), *('-l' + n for n in names), '-Wl,-rpath,' + str(folder)] if names else []
