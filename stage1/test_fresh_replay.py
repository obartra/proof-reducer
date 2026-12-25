"""Stock replay costs and failure reporting."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call

from .adapter import Lean433, Lean434, PIN434, fresh_replay_cost, require_fresh_coverage
from .runtime import BudgetExceeded, sha


class FreshReplayTests(unittest.TestCase):
    def test_costs_are_per_distinct_module(self):
        for cls in (Lean433, Lean434):
            runner = Mock()
            costs = [
                dict(wall_seconds=4, peak_rss_bytes=14, command_peak_memory_footprint_bytes=12),
                dict(wall_seconds=6, peak_rss_bytes=13, command_peak_memory_footprint_bytes=10),
            ]
            directory = TemporaryDirectory()
            self.addCleanup(directory.cleanup)
            runner.evidence = Path(directory.name)
            def receipt(module):
                f = runner.evidence / module
                f.write_text(f"replaying {module} with --fresh\n")
                return dict(log=module, log_sha256=sha(f))
            runner.run.side_effect = [dict(r, **receipt(m)) for m,r in zip("AB", costs)]
            rows = cls(runner, None, []).fresh_replays("project", ["B", "A", "A"])
            self.assertEqual(runner.run.call_args_list, [
                call("kernel-replay", ["lake", "env", "leanchecker", "-v", "--fresh", m],
                     "project", output=None) for m in ("A", "B")])
            self.assertIsNone(fresh_replay_cost([{"replay": {}}]))
            self.assertEqual(fresh_replay_cost(rows), dict(
                modules=2, wall_seconds=10, peak_rss_bytes=14, peak_footprint_bytes=12))
            self.assertEqual([r["module"] for r in rows], ["A", "B"])
            self.assertEqual([r["replay"]["wall_seconds"] for r in rows], [4, 6])
            self.assertEqual([r["replay"]["peak_rss_bytes"] for r in rows], [14, 13])
            self.assertEqual([r["replay"]["command_peak_memory_footprint_bytes"]
                              for r in rows], [12, 10])

    def test_budget_messages_preserve_resource_and_module(self):
        for reason, advice in (("wall budget exhausted", "more time"),
                               ("baseline time budget exhausted", "more time"),
                               ("8 GiB aggregate RSS exceeded", "available memory"),
                               ("8 GiB aggregate memory footprint exceeded", "available memory")):
            runner = Mock()
            runner.run.side_effect = BudgetExceeded(reason)
            with self.assertRaisesRegex(BudgetExceeded, f"B incomplete after 0 .*{reason}.*{advice}"):
                Lean434(runner, None, []).fresh_replays("project", ["B"])

    def test_stop_is_not_a_resource_failure(self):
        runner = Mock()
        runner.run.side_effect = BudgetExceeded("SIGTERM received")
        with self.assertRaisesRegex(BudgetExceeded, "^SIGTERM received$"):
            Lean433(runner, None, []).fresh_replays("project", ["A"])

    def test_old_and_incomplete_evidence(self):
        rows = [dict(module="A", replay=dict(exit_code=0))]
        gate = dict(statements={"t": {"module": "A"}, "s": {"module": "B"}}, kernel_replay=rows)
        for m in "AB":
            with self.assertRaisesRegex(ValueError, "missing stock fresh replay"):
                require_fresh_coverage(gate, PIN434, ["t", "s"])
            rows.append(dict(module=m, protocol="stock leanchecker --fresh",
                             marker=f"replaying {m} with --fresh",
                             replay=dict(exit_code=0, argv=["lake","env","leanchecker","-v","--fresh",m])))
        require_fresh_coverage(gate, PIN434, ["t", "s"])
        rows[-1]["marker"] = rows[-2]["marker"]
        with self.assertRaisesRegex(ValueError, "missing stock fresh replay for B"):
            require_fresh_coverage(gate, PIN434, ["t", "s"])
