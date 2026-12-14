"""CPU telemetry for completed, waited process trees; never proof authority."""
import resource
import sys
import threading
import time


def snapshot():
    own = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(monotonic=time.monotonic(), self_user=own.ru_utime,
                self_system=own.ru_stime, children_user=children.ru_utime,
                children_system=children.ru_stime)


def elapsed(before):
    after = snapshot()
    fields = {key + '_seconds': max(0.0, after[key] - before[key])
              for key in ('self_user', 'self_system', 'children_user', 'children_system')}
    return dict(wall_seconds=after['monotonic'] - before['monotonic'],
                cpu_seconds=sum(fields.values()), **fields,
                cpu_scope='driver plus waited children, POSIX getrusage deltas; '
                          'includes descendants accounted to those children; '
                          'overlapping outer/inner measurements must not be summed')


class PhaseProfile:
    """Opt-in observation of this process and its descendants, no gate decisions."""
    def __init__(self):
        self.stop = threading.Event()
        self.rss = 0
        self.footprint = 0
        self.samples = 0
        self.errors = []

    def sample(self):
        import os
        from .runtime import process_tree_rss, darwin_footprint
        try:
            self.rss = max(self.rss, process_tree_rss(os.getpid()) * 1024)
            if sys.platform == 'darwin':
                self.footprint = max(self.footprint, darwin_footprint(os.getpid()))
            self.samples += 1
        except (OSError, ValueError) as exc:
            if not self.errors:
                self.errors.append(str(exc))

    def observe(self):
        while not self.stop.wait(.2):
            self.sample()

    def __enter__(self):
        self.before = snapshot()
        self.sample()
        self.thread = threading.Thread(target=self.observe, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, kind, value, traceback):
        self.stop.set()
        self.thread.join()
        self.sample()
        self.result = dict(**elapsed(self.before),
                           peak_rss_bytes=self.rss if self.samples else None,
                           peak_memory_footprint_bytes=(self.footprint if self.samples and
                                                       sys.platform == 'darwin' else None),
                           memory_samples=self.samples, memory_errors=self.errors,
                           memory_scope='sampled aggregate process tree, 200ms plus boundaries; '
                                        'brief peaks may be missed',
                           status='failed' if kind else 'completed')
        return False
