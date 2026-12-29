"""Compile the Lean helpers once for each Lean version, and run the native program.

`lean --run` interprets a helper and elaborates it again on every start. The
compiled program has the same source and gives the same output.
"""
import os
from pathlib import Path
import platform
import shutil
import signal
import threading

from .runtime import CommandFailed, sha


BUILDING = threading.Lock()
CRASHES = {signal.SIGILL, signal.SIGTRAP, signal.SIGABRT, signal.SIGBUS, signal.SIGFPE, signal.SIGSEGV}


def command(adapter, root, helper):
    """Arguments that run this helper, after `lake env`."""
    known = adapter.__dict__.setdefault('_native_helpers', {})
    with BUILDING:
        if helper not in known:
            known[helper] = build(adapter, root, helper)
    return known[helper]


def run(adapter, root, helper, start):
    """Call `start` with the program. If the compiled one crashes, Lean interprets the same source.

    A program that stops with an error, or that something else stopped, does not run again.
    """
    program = command(adapter, root, helper)
    try:
        return start(program)
    except CommandFailed as exc:
        if program == interpreted(helper) or not crashed(exc.receipt['exit_code']):
            raise
    with BUILDING:
        adapter._native_helpers[helper] = interpreted(helper)
    return start(interpreted(helper))


def crashed(code):
    """`lake env` reports a signal as 128 plus its number."""
    return (-code if code < 0 else code - 128) in CRASHES


def interpreted(helper):
    return ['lean', '--run', str(helper)]


def build(adapter, root, helper):
    cache = os.getenv('STAGE1_STREAM_CACHE')
    if not cache or os.getenv('PROOF_REDUCER_INTERPRET') == '1':
        return interpreted(helper)
    # On macOS, helpers that used Lean's shared libraries crashed on bad memory addresses.
    # A static program is what Lake builds, and it didn't crash with the same input. The
    # name keeps the two apart, because an earlier version may have left a shared one here.
    static = platform.system() == 'Darwin'
    cached = Path(cache)/f'helper-{"static-" if static else ""}{helper.stem}-{adapter.commit}-{platform.system()}-{platform.machine()}-{sha(helper)}'
    if works(adapter, root, cached):
        return [str(cached)]
    source = adapter.new_path('native-helper', '.c')
    binary = source.with_suffix('.bin')
    try:
        adapter.run(root, 'compile-helper', 'env', 'lean', '--root=' + str(helper.parent), '--c=' + str(source), str(helper))
    except CommandFailed as exc:
        return unless_stopped(exc, interpreted(helper))
    # Lean's shared libraries keep the program under a megabyte. The static one
    # is over 100 MB. Project extensions can run interpreted code, which looks up
    # symbols in the program, so that one has to export them.
    for flags in ([] if static else shared_libraries(adapter, root), ['-rdynamic']):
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
        return interpreted(helper)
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
