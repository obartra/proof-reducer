"""Capture fresh exporter bytes using a copy-on-write seed, never cached proof output.

Every stdout byte is read and hashed. Only differing blocks are written to the
new file; a successful child must produce exactly its final file's SHA-256.
The ordinary stock checker still runs afterwards, unchanged.
"""

import hashlib
import ctypes
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stage1.runtime import Runner, atomic, copy_budget, sha


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    seed, output, expected, *command = args
    seed, output = Path(seed).resolve(), Path(output).absolute()
    if not command or seed == output or output.exists() or output.is_symlink():
        raise ValueError("fresh output, distinct immutable seed and exporter required")
    if sha(seed) != expected:
        raise ValueError("verified export seed changed")
    runner = Runner(output.parent, 27000)
    need, basis = copy_budget(seed, clone=sys.platform == "darwin")
    admission = runner.admit("copy-export-seed", output.parent, need, basis=basis)
    if sys.platform == "darwin":
        # clonefile is exclusive: unlike cp it cannot replace an existing file
        # if another writer wins the name between the check and this operation.
        libc = ctypes.CDLL(None, use_errno=True)
        libc.clonefile.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
        libc.clonefile.restype = ctypes.c_int
        if libc.clonefile(os.fsencode(seed), os.fsencode(output), 0):
            raise OSError(ctypes.get_errno(), "exclusive APFS export clone failed")
    else:
        # Disposable Linux fixtures exercise the same byte verifier with a real
        # copy. Production APFS uses clonefile, not a later evidence erasure.
        with seed.open("rb") as source, output.open("xb") as dest:
            shutil.copyfileobj(source, dest, 1024 * 1024)
    os.chmod(output, stat.S_IMODE(output.stat().st_mode) | stat.S_IWUSR)
    child, received = None, None

    def stopped(signum, frame):
        nonlocal received
        if received is not None:
            return
        received = signum
        if child is not None and child.poll() is None:
            child.terminate()

    signal.signal(signal.SIGTERM, stopped)
    signal.signal(signal.SIGINT, stopped)
    digest, count, changed = hashlib.sha256(), 0, 0
    began, next_check = time.monotonic(), time.monotonic()
    code, error = None, None
    try:
        # Inherit this owned process group so the outer supervisor also controls
        # the actual exporter. Stderr remains the ordinary evidence log.
        child = subprocess.Popen(command, stdout=subprocess.PIPE)
        if received:
            child.terminate()
        with output.open("r+b") as dest:
            while chunk := child.stdout.read(1024 * 1024):
                if time.monotonic() >= next_check:
                    runner.check(output.parent)
                    next_check = time.monotonic() + 0.5
                digest.update(chunk)
                old = dest.read(len(chunk))
                if chunk != old:
                    dest.seek(count)
                    dest.write(chunk)
                    changed += len(chunk)
                count += len(chunk)
            if dest.tell() != count:
                raise ValueError("capture offset differs from fresh stdout length")
            if output.stat().st_size != count:
                dest.truncate(count)
            dest.flush()
            os.fsync(dest.fileno())
        code = child.wait()
        if not code and sha(output) != digest.hexdigest():
            raise ValueError("captured export differs from fresh exporter stdout")
    except BaseException as exc:
        error = str(exc)
        raise
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        atomic(
            Path(str(output) + ".capture.json"),
            dict(
                seed=str(seed),
                seed_sha256=expected,
                output=str(output),
                exporter_argv=command,
                exit_code=child.returncode if child else None,
                received_signal=received,
                fresh_stdout_bytes=count,
                fresh_stdout_sha256=digest.hexdigest(),
                changed_block_bytes=changed,
                source=sys.platform,
                copy_admission=admission,
                error=error,
                complete=code == 0 and error is None and received is None,
                wall_seconds=time.monotonic() - began,
                note="New evidence created from a seed; every fresh exporter byte is verified. No prior evidence is replaced or erased.",
            ),
        )
    if received:
        signal.signal(received, signal.SIG_DFL)
        os.kill(os.getpid(), received)
    if code is not None and code < 0:
        signum = -code
        if signum not in (signal.SIGKILL, signal.SIGSTOP):
            signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
    return code or 0


if __name__ == "__main__":
    raise SystemExit(main())
