"""Stock replay costs and failure reporting."""
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch

from .adapter import COMBINED, DEPENDENCIES, RECORDED, fresh_command, Lean433, Lean434, Lean435, PIN, PIN434, challenge_modules, covering_modules, named_targets, fresh_replay_cost, require_fresh_coverage, solution_modules
from .runtime import BudgetExceeded, CommandFailed, sha


def closure(module, *imports):
    names = [*imports, module]
    raw = json.dumps(names)
    return set(names), raw, dict(module=module, exit_code=0,
                                 evidence_sha256=hashlib.sha256(raw.encode()).hexdigest())


class FreshReplayTests(unittest.TestCase):
    def adapter(self, cls, runner):
        instance = cls(runner, None, [])
        instance.compiled_closure = lambda root, m, path=(): closure(m, "Init")
        instance.combine_roots = lambda *_: None  # Lean can't import these together.
        return instance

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
            rows = self.adapter(cls, runner).fresh_replays("project", ["B", "A", "A"])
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
                self.adapter(Lean434, runner).fresh_replays("project", ["B"])

    def test_stop_is_not_a_resource_failure(self):
        runner = Mock()
        runner.run.side_effect = BudgetExceeded("SIGTERM received")
        with self.assertRaisesRegex(BudgetExceeded, "^SIGTERM received$"):
            self.adapter(Lean433, runner).fresh_replays("project", ["A"])

    def test_old_and_incomplete_evidence(self):
        rows = [dict(module="A", replay=dict(exit_code=0))]
        gate = dict(statements={"t": {"module": "A"}, "s": {"module": "B"}}, kernel_replay=rows)
        for m in "AB":
            with self.assertRaisesRegex(ValueError, "missing stock fresh replay"):
                require_fresh_coverage(gate, PIN434, ["t", "s"])
            _, raw, witness = closure(m)
            rows.append(dict(module=m, closure_json=raw, closure_receipt=witness, protocol="stock leanchecker --fresh",
                             marker=f"replaying {m} with --fresh",
                             replay=dict(exit_code=0, argv=["lake","env","leanchecker","-v","--fresh",m])))
        require_fresh_coverage(gate, PIN434, ["t", "s"])
        rows[-1]["marker"] = rows[-2]["marker"]
        with self.assertRaisesRegex(ValueError, "missing stock fresh replay for B"):
            require_fresh_coverage(gate, PIN434, ["t", "s"])

    def test_transitive_target_and_missing_owner(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            runner = Mock(evidence=root)
            adapter = Lean434(runner, None, [])
            def native(project, label, args, path=()):
                module = Path(args[-1]).read_text()
                names = {"A": ["A"], "C": ["A", "B", "C"]}[module]
                output = project / (module + ".json")
                output.write_text(json.dumps(names))
                return names, dict(exit_code=0, evidence=output.name, evidence_sha256=sha(output))
            adapter.native = native
            log = root / "fresh.log"
            log.write_text("replaying C with --fresh\n")
            runner.run.return_value = dict(exit_code=0, log=log.name, log_sha256=sha(log),
                                          argv=["lake", "env", "leanchecker", "-v", "--fresh", "C"])
            rows = adapter.fresh_replays(root, ["A", "C"])
            self.assertEqual([r["module"] for r in rows], ["C"])
            runner.run.assert_called_once()
            gate = dict(statements={"t": {"module": "A"}, "s": {"module": "C"}}, kernel_replay=rows)
            require_fresh_coverage(gate, PIN434, ["t", "s"])
            rows[0]["closure_json"] = '["C"]'
            with self.assertRaisesRegex(ValueError, "invalid compiled closure receipt"):
                require_fresh_coverage(gate, PIN434, ["t", "s"])
            _, rows[0]["closure_json"], rows[0]["closure_receipt"] = closure("C", "B")
            with self.assertRaisesRegex(ValueError, "missing stock fresh replay for A"):
                require_fresh_coverage(gate, PIN434, ["t", "s"])

    def test_targets_that_import_together_share_one_replay(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            runner = Mock(evidence=root)
            adapter = Lean434(runner, None, [])
            names = {"A": ["Init", "A"], "B": ["Init", "B"], COMBINED: ["Init", "A", "B", COMBINED]}
            def native(project, label, args, path=()):
                module = Path(args[-1]).read_text()
                self.assertEqual(bool(path), module == COMBINED)
                output = root / (module + ".json")
                output.write_text(json.dumps(names[module]))
                return names[module], dict(exit_code=0, evidence=output.name, evidence_sha256=sha(output))
            adapter.native = native
            log = root / "fresh.log"
            log.write_text(f"replaying {COMBINED} with --fresh\n")
            def run(label, argv, cwd, output=None):
                if output:
                    output.write_text("/project/lib\n")
                return dict(exit_code=0, log=log.name, log_sha256=sha(log), argv=argv)
            runner.run.side_effect = run
            rows = adapter.fresh_replays(root, ["A", "B"])
            self.assertEqual([c.args[0] for c in runner.run.call_args_list], ["combine-targets", "lean-path", "kernel-replay"])
            self.assertEqual((rows[0]["module"], rows[0]["combines"]), (COMBINED, ["A", "B"]))
            self.assertTrue(rows[0]["replay"]["argv"][3].endswith(":/project/lib"))
            gate = dict(statements={"t": {"module": "A"}, "s": {"module": "B"}}, kernel_replay=rows)
            require_fresh_coverage(gate, PIN434, ["t", "s"])
            # The closure that Lean reported decides, not the list of names.
            _, rows[0]["closure_json"], rows[0]["closure_receipt"] = closure(COMBINED, "A")
            with self.assertRaisesRegex(ValueError, "missing stock fresh replay for B"):
                require_fresh_coverage(gate, PIN434, ["t", "s"])
            # A module of another name can't use the extra search path.
            self.assertFalse(fresh_command(rows[0]["replay"]["argv"][:-1] + ["A"], "A", ["A"]))
            self.assertFalse(fresh_command(rows[0]["replay"]["argv"], COMBINED))
            names[COMBINED] = ["Init", "A", COMBINED]
            with self.assertRaisesRegex(ValueError, "omitted an import"):
                adapter.fresh_replays(root, ["A", "B"])
            def clash(label, argv, cwd, output=None):
                if label == "combine-targets":
                    raise CommandFailed(dict(step=label, log="x", exit_code=1))
                module = argv[-1]
                log.write_text(f"replaying {module} with --fresh\n")
                (root / (module + ".log")).write_text(log.read_text())
                return dict(exit_code=0, log=module + ".log", log_sha256=sha(log), argv=argv)
            runner.run.side_effect = clash
            self.assertEqual([r["module"] for r in adapter.fresh_replays(root, ["A", "B"])], ["A", "B"])

    def one_replay(self, root, different, names=("Init", "Dep", "Dep.Sub", "A", "B")):
        adapter = Lean434(Mock(evidence=root), None, [])
        _, raw, witness = closure(COMBINED, *names)
        adapter.combine_roots = lambda root, roots, closures: dict(
            roots=roots, path=("env", "LEAN_PATH=/x"), closure=({*names, COMBINED}, raw, witness), source_sha256="0")
        ran = []
        def run(root_, label, *args, output=None):
            log = root / f"{label}-{len(ran)}.log"
            fresh = "--fresh" in args
            asked = args[args.index("-v") + 1:]
            ran.append(list(asked))
            log.write_text(f"replaying {COMBINED} with --fresh\n" if fresh else "".join(f"replaying {m}\n" for m in self.answer(asked)))
            return dict(exit_code=0, log=log.name, log_sha256=sha(log), argv=["lake", *args], wall_seconds=1)
        adapter.run = run
        found = ({name: name for name in [*names, COMBINED]}, [], different)
        with patch("stage1.checked_modules.inspect", return_value=found):
            return adapter.one_replay(root, ["A", "B"]), ran

    def test_one_replay_is_for_projects_with_many_modules(self):
        from .replay_budget import one_replay_is_faster
        def pilots(*rows):
            return [dict(wall_seconds=s, peak_rss_bytes=int(gib * 2**30)) for s, gib in rows]
        large, small = pilots((21.31, 5.6), (9.81, 3.22)), pilots((22.7, 5.42), (21.62, 5.42))
        self.assertTrue(one_replay_is_faster(large, 190))   # Took 2,608 s apart. The dependencies alone took 870 s.
        self.assertFalse(one_replay_is_faster(small, 12))   # Took 299 s apart. The dependencies alone took 898 s.
        self.assertFalse(one_replay_is_faster([], 500))
        self.assertTrue(one_replay_is_faster(large, 190, 4))
        self.assertFalse(one_replay_is_faster(small, 12, 4))  # Took 89 s in four processes.

    def test_replay_processes_fit_in_memory(self):
        from .replay_budget import replay_processes, split
        pilot = [dict(wall_seconds=20, peak_rss_bytes=int(5.4 * 2**30))]
        self.assertEqual(replay_processes(pilot, 4, 40 * 2**30), 4)
        self.assertEqual(replay_processes(pilot, 10, 40 * 2**30), 6)
        self.assertEqual(replay_processes(pilot, 10, 4 * 2**30), 1)
        self.assertEqual(split(dict(A=100, B=10, C=10, D=10), 2), [["A"], ["B", "C", "D"]])
        self.assertEqual(split(dict(A=0, B=0), 8), [["A"], ["B"]])

    def test_separate_replays_cover_every_module_once(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            lib = root / "lib"
            (lib / "A").mkdir(parents=True)
            for name in ("A.olean", "A.olean.private", "A/B.olean", "A/C.olean"):
                (lib / name).write_text(name)
            adapter = Lean434(Mock(evidence=root), None, [])
            asked, drop = [], []
            def run(_, label, *args, output=None):
                if output:
                    output.write_text(f"{root}/none:{lib}\n")
                    return {}
                names = args[args.index("-v") + 1:]
                asked.append((label, args[3].split(":")[0].removeprefix("LEAN_PATH="), names))
                log = root / (label + ".log")
                log.write_text("".join(f"replaying {m}\n" for m in names if m not in drop))
                return dict(exit_code=0, log=log.name, log_sha256=sha(log), argv=["lake", *args])
            adapter.run = run
            rows = adapter.separate_replays(root, ["A", "A.B", "A.C"], 3)
            # leanchecker A would replay the other two again, so it gets a copy of A.
            self.assertEqual(sorted(n for _, _, names in asked for n in names), ["A.B", "A.C", "ProofReducerModule0"])
            self.assertEqual(len({label for label, _, _ in asked}), 3)
            self.assertEqual(sorted(m for r in rows for m in r["checked_modules"]), ["A", "A.B", "A.C"])
            copy = Path(asked[0][1])
            row, = (r for r in rows if r["renamed"])
            self.assertEqual(row["renamed"]["A"]["files_sha256"], {".olean": sha(lib / "A.olean"), ".olean.private": sha(lib / "A.olean.private")})
            self.assertEqual((copy / "ProofReducerModule0.olean.private").read_text(), "A.olean.private")
            for missing in ("ProofReducerModule0", "A.C"):
                drop[:] = [missing]
                with self.assertRaisesRegex(ValueError, "omitted a required module"):
                    adapter.separate_replays(root, ["A", "A.B", "A.C"], 2)
            (lib / "A/C.olean").unlink()
            with self.assertRaisesRegex(ValueError, "compiled module missing: A.C"):
                adapter.separate_replays(root, ["A", "A.B", "A.C"], 2)

    def test_one_replay_covers_every_project_module(self):
        self.answer = lambda asked: asked
        with TemporaryDirectory() as folder:
            root = Path(folder)
            rows, ran = self.one_replay(root, [])
            self.assertEqual(ran, [["--fresh", COMBINED]])
            gate = dict(statements={"t": {"module": "A"}, "s": {"module": "B"}}, kernel_replay=rows)
            require_fresh_coverage(gate, PIN434, ["t", "s"])
            # Lean keeps one copy of a theorem. Another proof of it needs its own check.
            rows, ran = self.one_replay(root, [(["A", "B"], ["A"])])
            self.assertEqual(ran, [["--fresh", COMBINED], ["A"]])
            self.assertEqual(rows[1]["checked_modules"], ["A"])
            rows, ran = self.one_replay(root, [(["Dep", "B"], ["Dep"])])
            self.assertEqual(ran[1:], [["Dep"]])
            # The separate way doesn't check these copies in a dependency either.
            self.assertEqual(self.one_replay(root, [(["Init", "Dep"], ["Init"])])[1], [["--fresh", COMBINED]])
            self.answer = lambda asked: []
            with self.assertRaisesRegex(ValueError, "omitted a module"):
                self.one_replay(root, [(["A", "B"], ["A"])])
            many = ["Dep", "A", "B", *(f"Dep.M{i}" for i in range(60))]
            self.assertEqual(self.one_replay(root, [(["Dep", "B"], ["Dep"])], many), (None, []))

    def test_the_result_can_be_replayed_before_its_gate(self):
        from .runtime import MemoryExceeded
        with TemporaryDirectory() as folder:
            root = Path(folder)
            compiled = root / ".lake/build/lib/lean/A.olean"
            compiled.parent.mkdir(parents=True)
            compiled.write_text("one")
            (root / "lean-toolchain").write_text(PIN)
            adapter = Lean435(Mock(evidence=root), None, ["t"])
            adapter.kernel_replay = Mock(return_value=({}, [dict(module="A")]))
            modules, owners = {"A": root / "A.lean"}, {"t": "A"}
            adapter.replay_ahead(root, owners, modules)
            self.assertEqual(adapter.started_replay(root, owners, modules), ({}, [dict(module="A")]))
            self.assertIsNone(adapter.started_replay(root, owners, modules))
            # A changed file or another target needs a new replay.
            adapter.replay_ahead(root, owners, modules)
            compiled.write_text("two")
            self.assertIsNone(adapter.started_replay(root, owners, modules))
            adapter.replay_ahead(root, owners, modules)
            self.assertIsNone(adapter.started_replay(root, {"t": "A", "u": "A"}, modules))
            adapter.kernel_replay.side_effect = MemoryExceeded("memory")
            adapter.replay_ahead(root, owners, modules)
            self.assertIsNone(adapter.started_replay(root, owners, modules))
            adapter.kernel_replay.side_effect = CommandFailed(dict(step="replay", exit_code=1, log="x"))
            with self.assertRaises(CommandFailed):
                adapter.replay_ahead(root, owners, modules)

    def test_one_export_when_a_target_module_imports_another(self):
        with TemporaryDirectory() as tmp:
            paths = {}
            for module, text in (('A', '/- import C -/\ntheorem a : True := .intro'), ('B', 'module\npublic import A'),
                                 ('Top', 'import B -- last\nimport «A»'), ('C', 'import Mathlib')):
                paths[module] = Path(tmp)/(module + '.lean')
                paths[module].write_text(text)
            self.assertEqual(covering_modules({'A', 'Top', 'C'}, paths), {'A': 'Top'})
            self.assertEqual(covering_modules({'A', 'C'}, paths), {})
            self.assertEqual(covering_modules({'A', 'B', 'Top'}, paths), {'A': 'Top', 'B': 'Top'})

    def test_comparator_files_in_subfolders(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def write(path, value):
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                (root/path).write_text(value if isinstance(value, str) else json.dumps(value))
            write('entries/A/comparator.json', dict(challenge_module='A.Challenge', solution_module='A.Solution',
                                                    theorem_names=['a.b'], definition_names=['c']))
            write('entries/B/comparator.json', dict(challenge_module='A.Solution', solution_module='B.Solution', theorem_names=['d']))
            write('entries/C/comparator.json', 'not JSON')
            write('.lake/packages/x/comparator.json', dict(challenge_module='X', solution_module='Y', theorem_names=['e']))
            self.assertEqual(challenge_modules(root), {'A.Challenge'})
            self.assertEqual(solution_modules(root, ['a.b', 'c']), {'A.Solution'})
            self.assertEqual(solution_modules(root, ['a.b']), set())
            self.assertEqual(named_targets('entries/A/comparator.json', root), ['a.b', 'c'])
            self.assertEqual(named_targets('Name.json', root), ['Name.json'])
            for path in ('entries/C/comparator.json', 'missing/comparator.json'):
                with self.assertRaises(ValueError):
                    named_targets(path, root)

    def test_recorded_dependencies_need_the_same_files_and_the_projects_own_replay(self):
        from .checked_modules import find, fingerprint, store
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("Init", "Dep"):
                (root / (name + ".olean")).write_text(name)
            files = {name: root / (name + ".olean") for name in ("Init", "Dep")}
            digests = fingerprint(files)
            row = dict(marker=f"replaying {DEPENDENCIES} with --fresh",
                       replay=dict(exit_code=0, argv=["lake", "env", "env", "LEAN_PATH=/x", "leanchecker", "-v", "--fresh", DEPENDENCIES]))
            store(root / "records", "Lean A", digests, [["Dep", "Init"]], row)
            self.assertEqual(find(root / "records", "Lean A", digests)[1]["replay"], row["replay"])
            self.assertIsNone(find(root / "records", "Lean B", digests)[1])
            # A replay checks one copy of a shared theorem, so half of a pair isn't covered.
            self.assertIsNone(find(root / "records", "Lean A", {"Init": digests["Init"]})[1])
            (root / "Dep.olean.private").write_text("more")
            self.assertNotEqual(fingerprint(files)["Dep"], digests["Dep"])
            self.assertIsNone(find(root / "records", "Lean A", fingerprint(files))[1])
            record, = (root / "records").iterdir()
            record.write_text(record.read_text().replace("Lean A", "Lean B"))
            self.assertIsNone(find(root / "records", "Lean B", digests)[1])

            _, raw, witness = closure(DEPENDENCIES, "Init", "Dep")
            _, target, target_witness = closure("App.Main", "Init", "Dep", "App.Lib")
            fresh = dict(row, module=DEPENDENCIES, combines=2, closure_json=raw, closure_receipt=witness, protocol=RECORDED,
                         targets=[dict(module="App.Main", closure_json=target, closure_receipt=target_witness)])
            own = dict(replay=dict(exit_code=0), checked_modules=["App.Main", "App.Lib"])
            gate = dict(statements={"t": {"module": "App.Main"}}, kernel_replay=[own, fresh])
            require_fresh_coverage(gate, PIN434, ["t"])
            for change in (dict(checked_modules=["App.Main"]), dict(replay=dict(exit_code=1)), dict(replay=dict(exit_code=0, stopped="memory"))):
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "missing stock fresh replay for App.Main"):
                    require_fresh_coverage(dict(gate, kernel_replay=[{**own, **change}, fresh]), PIN434, ["t"])
            _, short, short_witness = closure(DEPENDENCIES, "Init")
            with self.assertRaisesRegex(ValueError, "missing stock fresh replay"):
                require_fresh_coverage(dict(gate, kernel_replay=[own, dict(fresh, closure_json=short, closure_receipt=short_witness)]), PIN434, ["t"])

    def test_the_published_records_are_intact(self):
        from .adapter import COMPILERS
        from .checked_modules import PUBLISHED, published
        found = {path.name: record for pin, spec in COMPILERS.items() for path, record in published(f"{pin} {spec.commit}")}
        self.assertEqual(set(found), {p.name for p in PUBLISHED.glob("*.json.gz")})
        for name, record in found.items():
            with self.subTest(name=name):
                version = record["source"]["mathlib"]
                self.assertEqual(name, f"mathlib-{version}.json.gz")
                self.assertTrue(record["compiler"].startswith(f"leanprover/lean4:{version} "))
                self.assertTrue(record["source"]["run"].startswith("https://github.com/obartra/proof-reducer/actions/runs/"))
                self.assertGreater(len(record["modules"]), 5000)
                self.assertTrue({"Init", "Lean", "Std", "Mathlib", "Batteries", "Aesop"} <= record["modules"].keys())

    def test_a_published_record_covers_only_the_same_files(self):
        import gzip
        from . import messages
        from .checked_modules import POLICY, body_digest, coverage, published
        source = dict(mathlib="v4.0.0", run="https://example.org/run")
        def write(folder, **change):
            record = dict(policy=POLICY, compiler="Lean A", modules={"Init": "1", "Mathlib.A": "2"}, shared=[], source=source)
            record.update(change)
            record.setdefault("sha256", body_digest(record))
            (Path(folder) / "a.json.gz").write_bytes(gzip.compress(json.dumps(record).encode()))
        with TemporaryDirectory() as folder:
            write(folder)
            records = list(published("Lean A", folder))
            self.assertEqual((len(records), list(published("Lean B", folder))), (1, []))
            row = coverage({"Init": "1", "Mathlib.A": "changed", "Dep.B": "3"}, records)
            self.assertEqual((row["modules"], row["checked"], row["trusted"]), (3, 1, {"Dep": 1, "Mathlib": 1}))
            self.assertIn("Dep (1), Mathlib (1)", messages.dependencies(row))
            row = coverage({"Init": "1", "Mathlib.A": "2"}, records)
            self.assertEqual((row["checked"], row["trusted"]), (2, {}))
            self.assertIn("All of them match", messages.dependencies(row))
            self.assertNotIn("trusted", messages.dependencies(row))
            self.assertEqual(coverage({"Init": "1"}, [])["trusted"], {"Init": 1})
            for change in (dict(shared=[["A", "B"]]), dict(policy="other"), dict(sha256="0")):
                write(folder, **change)
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "damaged"):
                    list(published("Lean A", folder))

    def test_a_deferred_original_and_its_comparison_reject_bad_axioms(self):
        gate = self.adapter(Lean434, Mock())
        with self.assertRaisesRegex(ValueError, "forbidden axioms on the targets"):
            gate.gate("root", {}, {"t": "App"}, {}, builds=[], axioms=["propext", "sorryAx"])
        row = dict(name="t", module="App", type="True", axioms=["propext"])
        self.assertEqual(gate.compared_statements(dict(statements=dict(before=[row], after=[row])), {"t": "App"}), {"t": row})
        for bad, problem in ((dict(row, axioms=["sorryAx"]), "forbidden axioms on t"),
                             (dict(row, module="Other"), "omitted a target or changed its module")):
            for sides in (dict(before=[bad], after=[row]), dict(before=[row], after=[bad])):
                with self.subTest(problem), self.assertRaisesRegex(ValueError, problem):
                    gate.compared_statements(dict(statements=sides), {"t": "App"})
        with self.assertRaisesRegex(ValueError, "omitted a target"):
            gate.compared_statements(dict(statements=dict(before=[row], after=[])), {"t": "App"})
