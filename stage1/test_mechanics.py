"""Small deterministic checks for graph cuts, accounting and budget isolation."""

import json
from pathlib import Path
import tempfile
import unittest
import shutil
import sqlite3
import zlib
from unittest.mock import patch

from .core import Edit, import_closure, metrics, module_plan, near_target_order
from .runtime import BudgetExceeded, CommandFailed, Runner, atomic, manifest, sha
from .retained import load_cone
from .sizes import size_scopes
from .stream import key, load_batch, resolve, resolve_many
from .accounting import account, affected_counts, probe_plan, PROBE_ORDER


class MechanicsFixtures(unittest.TestCase):
    def test_standalone_comparison_restores_trusted_source_only_for_check(self):
        from .__main__ import compare_with_trusted_challenge
        from .adapter import PIN434
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);baseline=root/'baseline';candidate=root/'candidate'
            baseline.mkdir();candidate.mkdir()
            challenge=baseline/'Challenge.lean';challenge.write_text('theorem proof : True := by sorry\n')
            original=challenge.read_bytes();calls=[]
            def compare(result,*args):
                self.assertEqual((result/'Challenge.lean').read_bytes(),original)
                calls.append(True)
                if len(calls)==2:raise ValueError('comparison rejected')
                return {'passed':True}
            adapter=SimpleNamespace(pin=PIN434,compare=compare)
            runner=SimpleNamespace(admit=lambda *a,**k:None,check=lambda *a,**k:None)
            kwargs=dict(challenge='Challenge',index=[{'module':'Challenge','imports':[]}],
                        paths={'Challenge':challenge},out=root,runner=runner,tier='full')
            self.assertTrue(compare_with_trusted_challenge(adapter,candidate,baseline,{}, {},{},**kwargs)['passed'])
            self.assertFalse((candidate/'Challenge.lean').exists())
            with self.assertRaisesRegex(ValueError,'comparison rejected'):
                compare_with_trusted_challenge(adapter,candidate,baseline,{}, {},{},**kwargs)
            self.assertFalse((candidate/'Challenge.lean').exists())
            self.assertEqual(challenge.read_bytes(),original)
            copies=list((root/'comparator-challenge-source').rglob('Challenge.lean'))
            self.assertEqual(len(copies),2)
            self.assertTrue(all(p.read_bytes()==original for p in copies))

    def test_unchanged_baseline_report_does_not_invent_a_comparator_or_policy(self):
        from .__main__ import report
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);gate={'tier':'kernel','passed':True}
            report(out,'Fixture',[],{},[],{},{},gate,'No new candidate gate passed',[])
            saved=json.loads((out/'gate.json').read_text())
            self.assertEqual(saved,gate)
            self.assertNotIn('gate_policy',saved)
            self.assertIn('Comparator: not run (retained baseline; no new candidate comparison)',(out/'REPORT.md').read_text())

    def test_idle_aware_workers_are_opt_in_and_conservative_for_unknown_state(self):
        import os
        from unittest.mock import patch
        from .worker_policy import apply, choose
        self.assertEqual(choose(idle_seconds=599,maximum=5,cpu_count=8)['workers'],1)
        self.assertEqual(choose(idle_seconds=600,maximum=5,cpu_count=8)['workers'],5)
        self.assertEqual(choose(idle_seconds=None,maximum=5,cpu_count=8)['workers'],1)
        self.assertEqual(choose(idle_seconds=600,maximum=5,cpu_count=2)['workers'],2)
        with patch.dict(os.environ,{'LEAN_NUM_THREADS':'7'}),patch('stage1.worker_policy.sample_idle',return_value=0):
            os.environ.pop('PROOF_REDUCER_IDLE_AWARE',None)
            self.assertIsNone(apply());self.assertEqual(os.environ['LEAN_NUM_THREADS'],'7')
            os.environ['PROOF_REDUCER_IDLE_AWARE']='1'
            self.assertEqual(apply()['workers'],1);self.assertEqual(os.environ['LEAN_NUM_THREADS'],'1')

    def test_probe_cli_preserves_configured_floor_and_fifteen_gb_default(self):
        import contextlib
        import io
        from .probe import main
        args = ["--resume-verified", "/baseline", "--accepted-run", "/accepted",
                "--reuse-cone-from", "/cone", "--inventory-from", "/inventory",
                "--targets", "proof", "--out", "/output", "--max-seconds", "120"]
        with patch("stage1.probe.MIN_FREE", 15_000_000_000), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as stopped:
                main([*args, "--minimum-free-bytes", "8000000000"])
            self.assertEqual(stopped.exception.code, 2)
        with patch("stage1.probe.MIN_FREE", 8_000_000_000), patch("stage1.probe.run") as run:
            main([*args, "--minimum-free-bytes", "8000000000"])
            self.assertEqual(run.call_args.args[0].minimum_free_bytes, 8_000_000_000)
            main(args)
            self.assertEqual(run.call_args.args[0].minimum_free_bytes, 15_000_000_000)

    def test_resumed_bucket_selection_keeps_instances_last_and_rejects_unknown_names(self):
        from argparse import ArgumentTypeError
        from .probe import bucket_selection
        self.assertEqual(bucket_selection("instance, other"), ("other", "instance"))
        with self.assertRaises(ArgumentTypeError):
            bucket_selection("removed")
        with self.assertRaises(ArgumentTypeError):
            bucket_selection("")

    def test_audit_and_probe_refuse_nested_output_before_writing_a_verified_input(self):
        from argparse import Namespace
        from .audit import audit
        from .probe import run
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            baseline, accepted, cone = root / "baseline", root / "accepted", root / "cone"
            (baseline / "work").mkdir(parents=True)
            accepted.mkdir()
            cone.mkdir()
            (accepted / "result").symlink_to(baseline / "work", target_is_directory=True)
            nested = baseline / "work" / "must-not-be-created"
            args = Namespace(out=nested, resume_verified=baseline, accepted_run=accepted,
                             reuse_cone_from=cone, inventory_from=cone)
            with self.assertRaisesRegex(ValueError, "disjoint"):
                run(args)
            with self.assertRaisesRegex(ValueError, "disjoint"):
                audit(baseline, cone, accepted, cone, nested)
            self.assertFalse(nested.exists())
            self.assertEqual(list((baseline / "work").iterdir()), [])
            previous = root / "previous-audit"
            previous.mkdir()
            receipt = previous / "receipt.json"
            receipt.write_text("preserve this evidence")
            with self.assertRaisesRegex(ValueError, "prior evidence"):
                audit(baseline, cone, accepted, cone, previous)
            self.assertEqual(receipt.read_text(), "preserve this evidence")
            args.out = root / "unsupported-full-probe"
            args.tier = "full"
            with self.assertRaisesRegex(ValueError, "kernel tier only"):
                run(args)
            self.assertFalse(args.out.exists())

    def test_probe_rebuild_budget_counts_transitive_dependents_and_import_cycles(self):
        rows = [{"module": "Hub", "imports": []}, {"module": "Low", "imports": ["Hub", "Cycle"]},
                {"module": "Cycle", "imports": ["Low"]}, {"module": "Target", "imports": ["Low"]}]
        self.assertEqual(affected_counts(rows, ["Hub", "Low", "Target"]), {"Hub": 4, "Low": 3, "Target": 1})

    def test_outside_cone_auxiliary_in_a_live_command_has_generated_family_reason(self):
        rows = [{"module": "M", "imports": [], "declarations": [{"key": ["live"]}, {"key": ["aux"]}]}]
        commands = {"M": [{"start": 0, "end": 1, "kind": "Lean.Parser.Command.theorem",
                            "keys": [["live"], ["aux"]], "idents": []}]}
        result = account(rows, [["live"]], commands, {"M": b"x"})
        self.assertEqual(result["buckets"]["generated_family_or_ownership_mismatch"]["count"], 1)
        self.assertIn("same source command", result["records"][0]["reason"])

    def test_profiled_reader_changes_only_the_two_bounds_and_preserves_retained_helper(self):
        from .adapter import HELPER
        from .reader import source, MODULES, BYTES
        from .stream import BATCH
        original = HELPER.read_text()
        derived = source(original)
        self.assertEqual(MODULES, BATCH)
        self.assertEqual(MODULES, 256)
        self.assertEqual(BYTES, 384 * 1024 * 1024)
        self.assertEqual(derived.replace(f"completed < {MODULES}", "completed < 128").replace(
            f"bytes + size > {BYTES}", "bytes + size > 192 * 1024 * 1024"), original)
        with self.assertRaisesRegex(ValueError, "template differs"):
            source(original.replace("completed < 128", "completed < 999"))

    def test_accounting_partitions_actual_retention_without_guessing_uninspected_syntax(self):
        rows = [{"module": "M", "declarations": [{"key": [k]} for k in ("live", "dead", "inst", "attr")], "imports": []},
                {"module": "Uninspected", "declarations": [{"key": ["maybeInstance"]}], "imports": []}]
        commands = {"M": [{"keys": [[k]], "kind": "Lean.Parser.Command." + kind,
                            "start": start, "end": end, "idents": []}
                           for k, kind, start, end in [("live", "theorem", 0, 1), ("dead", "theorem", 1, 2),
                                                      ("inst", "instance", 2, 3), ("attr", "theorem", 3, 5)]]}
        result = account(rows, [["live"]], commands, {"M": b"xxx@["}, [Edit("M", 1, 2, (("dead",),))],
                         {"Uninspected": "module limit reached"})
        self.assertEqual(result["target_cone_declarations"], 1)
        self.assertEqual(result["outside_cone_kept"], 3)
        self.assertEqual(sum(b["count"] for b in result["buckets"].values()), 4)
        for bucket in ("removed", "instance", "decorated_or_attribute_referenced", "other"):
            self.assertEqual(result["buckets"][bucket]["count"], 1)
        self.assertEqual(result["buckets"]["other"]["examples"][0]["reason"], "module limit reached")

    def test_probe_maps_original_compiled_family_and_instances_last_but_never_touches_cone(self):
        rows = [{"module": "M", "imports": [], "declarations": [
            {"key": k} for k in [["dead"], ["dead", "_proof_1_2"], ["inst"], ["live"], ["live", "aux"]]]}]
        commands = {"M": [
            {"keys": [["dead"], ["dead", "_proof_2"]], "kind": "Lean.Parser.Command.theorem", "start": 0, "end": 1, "idents": []},
            {"keys": [["inst"]], "kind": "Lean.Parser.Command.instance", "start": 1, "end": 2, "idents": []},
            {"keys": [["live"], ["live", "aux"]], "kind": "Lean.Parser.Command.theorem", "start": 2, "end": 3, "idents": []}]}
        audit = account(rows, [["live", "aux"]], commands, {"M": b"xxx"})
        buckets, _ = probe_plan(rows, [["live", "aux"]], commands, {"M": b"xxx"}, audit)
        self.assertEqual(PROBE_ORDER[-1], "instance")
        self.assertEqual(set(buckets["generated_family_or_ownership_mismatch"][0].keys),
                         {("dead",), ("dead", "_proof_1_2")})
        self.assertEqual(buckets["instance"][0].keys, (("inst",),))
        self.assertFalse(any(("live",) in e.keys for values in buckets.values() for e in values))

    def test_bounded_pilot_prefers_target_dependents_over_foundational_imports(self):
        rows = [{"module": "ZTarget", "imports": ["YMiddle"]},
                {"module": "YMiddle", "imports": ["AFoundation"]},
                {"module": "AFoundation", "imports": []}]
        self.assertEqual(near_target_order(rows, {"AFoundation", "YMiddle", "ZTarget"}, {"ZTarget"}),
                         ["ZTarget", "YMiddle", "AFoundation"])

    def test_reused_cone_refuses_changed_source_helper_cut_and_artifact(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            source, previous = base / "source", base / "previous"
            source.mkdir(); (previous / "evidence").mkdir(parents=True)
            text = source / "Fixture.lean"
            text.write_text("theorem kept : True := True.intro\n")
            identity = {"files": manifest(source), "targets": ["kept"]}
            versions = {"native_helper_sha256": "helper", "leanlean_counter_sha256": "counter",
                        "lean": "Lean test compiler", "pin": "test pin"}
            artifact = previous / "evidence/cone.json"
            reach = {"cone": [["kept"]], "owners": [{"key": ["kept"], "module": "Fixture"}]}
            atomic(artifact, reach)
            atomic(previous / "identity.json", identity)
            atomic(previous / "evidence/baseline.json", {"passed": True, "versions": versions})
            atomic(previous / "module-pass.json", {"passed": True, "removed_modules": 0})
            atomic(previous / "checkpoint.json", {"phase": "plan", "mode": "stream", "cone_receipt": {
                "evidence": "cone.json", "evidence_sha256": sha(artifact)}})
            self.assertEqual(load_cone(previous, identity, source, "stream", versions)[0], reach)
            with self.assertRaisesRegex(ValueError, "different mode"):
                load_cone(previous, identity, source, "import", versions)
            with self.assertRaisesRegex(ValueError, "helper"):
                load_cone(previous, identity, source, "stream", {**versions, "native_helper_sha256": "changed"})
            atomic(previous / "module-pass.json", {"passed": True, "removed_modules": 1})
            with self.assertRaisesRegex(ValueError, "identical source"):
                load_cone(previous, identity, source, "stream", versions)
            atomic(previous / "module-pass.json", {"passed": True, "removed_modules": 0})
            text.write_text("changed source\n")
            with self.assertRaisesRegex(ValueError, "identical source"):
                load_cone(previous, identity, source, "stream", versions)
            text.write_text("theorem kept : True := True.intro\n")
            atomic(artifact, {**reach, "cone": []})
            with self.assertRaisesRegex(ValueError, "artifact differs"):
                load_cone(previous, identity, source, "stream", versions)

    def database(self):
        db = sqlite3.connect(":memory:")
        db.executescript("""
            CREATE TABLE modules(name TEXT PRIMARY KEY, indexed INTEGER, imports TEXT);
            CREATE TABLE declarations(id TEXT, owner TEXT, edges TEXT, kind TEXT, type_hash TEXT,
                                      PRIMARY KEY(id, owner));
            INSERT INTO modules VALUES ('A', 0, NULL), ('B', 0, NULL);
        """)
        return db

    def test_stream_bulk_ingestion_keeps_only_completed_modules_after_interruption(self):
        db = self.database()
        rows = [{"module": "A", "count": 1, "imports": []},
                {"key": ["a"], "edges": [], "kind": "theorem", "typeHash": 1},
                {"complete": "A"}, {"module": "B", "count": 601, "imports": ["A"]}]
        rows.extend({"key": ["b", n], "edges": [["a"]], "kind": "theorem", "typeHash": n}
                    for n in range(600))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            with db:
                load_batch(db, map(json.dumps, rows), ["A", "B"], lambda: None, compact=True)
        self.assertEqual(db.execute("SELECT name FROM modules WHERE indexed=1").fetchall(), [("A",)])
        self.assertEqual(db.execute("SELECT owner FROM declarations").fetchall(), [("A",)])
        self.assertEqual(json.loads(zlib.decompress(db.execute("SELECT edges FROM declarations").fetchone()[0])), [])
        db.close()

    def test_bulk_frontier_preserves_canonical_owner_and_later_theorem_proof(self):
        db = self.database()
        entries = [(key(["shared"]), "A", key([["first"]]), "theorem", "1"),
                   (key(["shared"]), "B", key([["last"]]), "theorem", "1"),
                   (key(["single"]), "B", key([]), "other", "2")]
        db.executemany("INSERT INTO declarations VALUES (?, ?, ?, ?, ?)", entries)
        order = {"A": 0, "B": 1}
        names = [key(["shared"]), key(["single"])]
        self.assertEqual(resolve_many(db, names, order), {name: resolve(db, name, order) for name in names})
        self.assertEqual(resolve_many(db, names, order)[names[0]], ("A", key([["last"]])))
        with self.assertRaisesRegex(ValueError, "missing"):
            resolve_many(db, [key(["absent"])], order)
        db.execute("UPDATE declarations SET type_hash='different' WHERE owner='B'")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            resolve_many(db, names, order)
        db.close()

    def graph(self):
        return [
            {"module": "Root", "imports": ["Shared", "Dependency"], "declarations": [{"key": ["proof"]}]},
            {"module": "Shared", "imports": [], "declarations": [{"key": ["used"]}]},
            {"module": "Other", "imports": ["Shared"], "declarations": [{"key": ["other"]}]},
        ]

    def test_removing_challenge_module_does_not_remove_solution_with_same_name(self):
        from .__main__ import check_inventory
        before = [{"module": module, "imports": [], "declarations": [
            {"key": ["proof"], "canonical_module": module}
        ]} for module in ("Solution", "Challenge")]
        check_inventory(before, before[:1], [Edit("Challenge", 0, 1, (("proof",),), True)])

    def test_trusted_challenge_is_not_a_second_solution_owner(self):
        from .__main__ import target_owners
        rows = [{"module": module, "declarations": [
            {"name": "proof", "theorem": True}
        ]} for module in ("Solution", "Challenge")]
        self.assertEqual(target_owners(rows, ["proof"], "Challenge"), {"proof": "Solution"})
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            target_owners(rows, ["proof"])

    def test_closure_copy_preserves_build_state_without_copying_unrelated_source(self):
        from .__main__ import clone_baseline
        root = Path(tempfile.mkdtemp(prefix="stage1-copy-mechanics-"))
        source, dest = root / "input", root / "output"
        source.mkdir()
        (source / "Used.lean").write_text("theorem proof : True := True.intro\n")
        omitted = source / "Other.lean"
        omitted.write_text("unrelated source\n")
        (source / ".lake/build").mkdir(parents=True)
        setup = source / ".lake/build/Used.setup.json"
        setup.write_text('{"warm": true}\n')
        packages = source / ".lake/packages/P"
        packages.mkdir(parents=True)
        (packages / "P.lean").write_text("-- dependency\n")
        (packages / "absent-link").symlink_to(root / "absent")
        class CopyRunner:
            def check(self, *_): pass
            def workspace_check(self, **_): pass
            def admit(self, *_, **__): pass
            def run(self, step, argv, cwd):
                import subprocess
                subprocess.run(argv, cwd=cwd, check=True)
        with patch("stage1.__main__.sys.platform", "linux"), patch("stage1.__main__.disk"):
            stats = clone_baseline(source, dest, CopyRunner(), packages.parent,
                                   omitted={omitted}, isolate_shared=True)
        self.assertFalse((dest / "Other.lean").exists())
        self.assertTrue(omitted.exists())
        self.assertEqual((dest / ".lake/build/Used.setup.json").read_bytes(), setup.read_bytes())
        self.assertTrue((packages / "absent-link").is_symlink())
        self.assertFalse((dest / ".lake/packages/P/absent-link").is_symlink())
        (dest / ".lake/packages/P/P.lean").write_text("changed copy\n")
        self.assertEqual((packages / "P.lean").read_text(), "-- dependency\n")
        self.assertEqual(stats["outside_closure_not_copied"], 1)

    def test_scratch_cleanup_preserves_setup_state_and_evidence_subtrees(self):
        from .__main__ import cleanup_candidate
        root = Path(tempfile.mkdtemp(prefix="stage1-cleanup-mechanics-"))
        (root / "evidence").mkdir()
        candidate = root / "candidate"
        candidate.mkdir()
        keep=("evidence/raw.txt", "logs/output.txt", "M.setup.json", "M.trace",
              ".lake/packages/P/.lake/build/lib/lean/P.olean", ".lake/config/lakefile.olean",
              ".git/HEAD", "helper-cache/reader")
        for name in (*keep, "M.olean"):
            p = candidate / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("keep" if name != "M.olean" else "generated scratch")
        cleanup_candidate(candidate, root, root / "work")
        self.assertFalse((candidate / "M.olean").exists())
        for name in keep:
            self.assertEqual((candidate / name).read_text(), "keep")

    def test_module_cut_ignores_outside_importers_and_needs_no_cone(self):
        sources = {name: b"theorem x : True := True.intro\n" for name in ("Root", "Shared", "Other", "Unbuilt")}
        edits, closure = module_plan(self.graph(), sources, ["Root"])
        self.assertEqual(closure, {"Root", "Shared", "Dependency"})
        self.assertEqual({e.module for e in edits}, {"Other", "Unbuilt"})
        self.assertTrue(all(e.whole for e in edits))
        self.assertEqual(next(e.keys for e in edits if e.module == "Unbuilt"), ())

    def test_import_graph_cycles_terminate(self):
        self.assertEqual(import_closure([{"module": "A", "imports": ["B"]},
                                         {"module": "B", "imports": ["A"]}], ["A"]), {"A", "B"})

    def test_scope_and_pass_counts_do_not_label_unbuilt_declarations_as_known(self):
        sources = {"Root": b"theorem x : True := True.intro\n", "Shared": b"", "Other": b"theorem z : True := True.intro\n", "Unbuilt": b"-- unrelated\n"}
        modules, closure = module_plan(self.graph(), sources, ["Root"])
        dead = Edit("Root", 0, len(sources["Root"]), (("proof",),))
        size = size_scopes(self.graph(), sources, closure, modules, [dead])
        whole = size["whole_package"]
        self.assertIsNone(whole["before"]["declarations"])
        self.assertEqual(whole["before"]["known_compiled_declarations"], 3)
        self.assertEqual(whole["after_module_pass"]["declarations"], 2)
        self.assertEqual(whole["after"]["declarations"], 1)
        self.assertEqual(whole["reductions"]["module_pass"]["files"], 2)
        self.assertEqual(size["closure"]["reductions"]["module_pass"]["files"], 0)
        self.assertEqual(size["closure"]["reductions"]["declaration_pass"]["declarations"], 1)
        for scope in size.values():
            for key in ("files", "lines", "leanlean_tokens"):
                self.assertEqual(scope["before"][key] - scope["after"][key],
                                 sum(row[key] for row in scope["reductions"].values()))

    def test_incomplete_retained_source_scope_cannot_supply_whole_package_totals(self):
        sources = {"Root": b"theorem x : True := True.intro\n", "Challenge": b"axiom x : True\n"}
        rows = [{"module": "Root", "imports": [], "declarations": [{"key": ["x"]}]}]
        edits, closure = module_plan(rows, sources, ["Root"])
        partial = metrics(sources["Root"])
        actual = size_scopes(rows, sources, closure, edits, [], whole_before=partial,
                             source_paths={name: name for name in sources})
        self.assertEqual(actual, size_scopes(rows, sources, closure, edits, []))
        self.assertEqual(actual["whole_package"]["before"]["files"], 2)

    def test_module_aliases_count_one_source_file(self):
        sources = {"AliasA": b"axiom x : True\n", "AliasB": b"axiom x : True\n"}
        edits, closure = module_plan([], sources, [])
        scopes = size_scopes([], sources, closure, edits, [],
                             source_paths={name: "same/file.lean" for name in sources})
        before = scopes["whole_package"]["before"]
        self.assertEqual(before["files"], 1)
        self.assertEqual(before["lines"], 1)
        self.assertEqual(before["leanlean_tokens"], metrics(sources["AliasA"])["leanlean_tokens"])
        self.assertEqual(scopes["whole_package"]["after"]["files"], 0)

    def test_verified_whole_package_totals_match_recount_and_fallback(self):
        sources = {name: ("theorem " + name.lower() + " : True := True.intro\n").encode()
                   for name in ("Root", "Shared", "Other", "Unbuilt")}
        cached = {key: sum(metrics(source)[key] for source in sources.values())
                  for key in ("files", "lines", "leanlean_tokens")}
        modules, closure = module_plan(self.graph(), sources, ["Root"])
        for active in (modules, []):
            expected = size_scopes(self.graph(), sources, closure, active, [])
            actual = size_scopes(self.graph(), sources, closure, active, [], whole_before=cached)
            self.assertEqual(actual, expected)

    def test_nested_phase_budget_cannot_escape_outer_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("stage1.runtime.time.monotonic", return_value=0):
                runner = Runner(Path(folder), 100)
            with patch("stage1.runtime.disk"), patch("stage1.runtime.time.monotonic", return_value=1):
                with runner.phase("search", 5):
                    with runner.phase("slow rebuild", 50):
                        self.assertEqual(runner.phase_deadline, 6)
                self.assertEqual(runner.phase_deadline, 100)
                with runner.phase("cone", 2):
                    with patch("stage1.runtime.time.monotonic", return_value=4):
                        with self.assertRaisesRegex(BudgetExceeded, "cone time budget"):
                            runner.check(Path(folder))
                runner.check(Path(folder))

    def test_failed_declaration_trial_preserves_verified_module_cut(self):
        """Simulate a rejection after the first cut; this is not a Lean gate test."""
        from .__main__ import main
        root = Path(tempfile.mkdtemp(prefix="stage1-simulated-rollback-")).resolve()
        source, out = root / "input", root / "output"
        source.mkdir()
        (source / "lean-toolchain").write_text("leanprover/lean4:v4.35.0\n")
        (source / "Solution.lean").write_text("proof\ndead\n")
        (source / "Noise.lean").write_text("noise\n")

        class Adapter:
            pin = "leanprover/lean4:v4.35.0"

            def preflight(self, _): return {"simulated": True}

            def discover(self, project):
                return "test", {n: project / (n + ".lean") for n in ("Solution", "Noise")}, {"Solution", "Noise"}, Path(".lake/packages")

            def build(self, project, modules=()):
                if project.name == "candidate" and "dead" not in (project / "Solution.lean").read_text():
                    raise CommandFailed({"step": "simulated-build", "log": "simulated-rejection.log"})
                return []

            def index(self, project, modules):
                return [{"module": module, "imports": [], "declarations": [
                    {"name": word, "key": [word], "theorem": True}
                    for word in (project / (module + ".lean")).read_text().split()
                ]} for module in modules]

            def gate(self, *_, baseline=None, **__):
                return {"passed": True, "tier": "kernel", "simulated": True,
                        "statements": {"proof": {"name": "proof", "module": "Solution"}}}

            def cone(self, *args): return {"cone": [["proof"]]}, {"simulated": True}

            def inspect(self, *_):
                return [{"keys": [[word]], "start": start, "end": end, "idents": [],
                         "kind": "Lean.Parser.Command.theorem"}
                        for word, start, end in (("proof", 0, 5), ("dead", 6, 10))]

            def compare(self, *args): return {**args[-1], "comparator": {"status": "not run"}}

        def clone(baseline, candidate, *_, **__):
            shutil.copytree(baseline, candidate)
            return {"simulated_copy": True}

        argv = ["stage1", "trim", "--project", str(source), "--out", str(out), "--targets", "proof", "--tier", "kernel"]
        with patch("sys.argv", argv), patch("stage1.__main__.adapter_for", return_value=Adapter()), \
             patch("stage1.__main__.clone_baseline", clone), patch("stage1.__main__.disk"), \
             patch("stage1.runtime.disk"), patch("stage1.__main__.workspace_policy"):
            self.assertEqual(main(), 0)
        self.assertEqual((out / "result").resolve().name, "module-candidate")
        self.assertFalse((out / "result/Noise.lean").exists())
        self.assertIn("dead", (out / "result/Solution.lean").read_text())
        scopes = json.loads((out / "size.json").read_text())["scopes"]
        self.assertEqual(scopes["whole_package"]["reductions"]["module_pass"]["files"], 1)
        self.assertEqual(scopes["whole_package"]["reductions"]["declaration_pass"]["declarations"], 0)


if __name__ == "__main__":
    unittest.main()
