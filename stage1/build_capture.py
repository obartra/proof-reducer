"""Stop independent Lake work after a definite build failure; never certify it.

Successful commands run to completion. An error-triggered stop exits1. External
signals propagate as signals after cleaning the owned child group, so callers
can distinguish compiler rejection from an unexplained termination.
"""
import json
import os
import re
import selectors
import signal
import subprocess
import sys


ANSI = re.compile(rb"\x1b\[[0-9;]*[A-Za-z]")
FATAL = re.compile(rb"^(?:\xe2\x9c\x96\s+\[|error: [^\n]+\.lean:\d+:\d+:)")


def signal_group(pgid, signum):
    try:
        os.killpg(pgid, signum)
    except ProcessLookupError:
        return
    except PermissionError as denied:
        # Darwin can deny a post-exit group signal. Suppress that only when
        # ps confirms no living member; a live/unknown group remains an error.
        try:
            listing = subprocess.check_output(["ps", "-axo", "pgid=,stat="], text=True)
        except (OSError, subprocess.CalledProcessError):
            raise denied
        states = []
        for line in listing.splitlines():
            fields = line.split()
            if fields and fields[0] == str(pgid):
                if len(fields) < 2 or not fields[1].startswith("Z"):
                    raise denied
                states.append(fields[1])
        print(json.dumps({"stage1_build_control": {"already_stopped_group": pgid,
              "signal": signum, "member_states": states}}), file=sys.stderr, flush=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    child = None
    received = None
    def terminate():
        if child is None:
            return
        signal_group(child.pid, signal.SIGTERM)
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            signal_group(child.pid, signal.SIGKILL)
            child.wait()
        # A terminated root can leave a grandchild holding stdout open. Reap
        # the root and stop the rest of its group before returning failure.
        signal_group(child.pid, signal.SIGKILL)
    def stopped(signum, frame):
        nonlocal received
        if received is not None:
            return
        received = signum
        terminate()
    signal.signal(signal.SIGTERM, stopped)
    signal.signal(signal.SIGINT, stopped)
    child = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    if received:
        terminate()
    controlled = None
    pending = b""
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ)
            while selector.get_map():
                for key, _ in selector.select(.1):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    sys.stdout.buffer.write(chunk);sys.stdout.buffer.flush()
                    lines = (pending + chunk).split(b"\n")
                    pending = lines.pop()
                    for line in [*lines, pending]:
                        if not controlled and FATAL.match(ANSI.sub(b"", line)):
                            controlled = line.decode(errors="replace").strip()
                            terminate()
                    pending = pending[-65536:]
                if child.poll() is not None and child.returncode < 0:
                    terminate()
        code = child.wait()
    finally:
        if child.poll() is None:
            terminate()
    print(json.dumps({"stage1_build_control": {"fatal_compiler_error": controlled,
          "child_exit_code": code, "received_signal": received}}), file=sys.stderr, flush=True)
    signum = received or (-code if code < 0 and not controlled else None)
    if signum:
        if signum not in (signal.SIGKILL, signal.SIGSTOP):
            signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)
        return 128 + signum
    return 1 if controlled else code


if __name__ == "__main__":
    raise SystemExit(main())
