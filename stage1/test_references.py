"""Reference fixpoint, hint boundaries and hard disk-admission regressions."""

from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from .references import fixed_point, hint_lists, transform, replay_hint_plan
from .runtime import BudgetExceeded, Runner, STOP_RESERVE


class ReferenceMechanics(unittest.TestCase):
    def test_lexical_probe_never_drops_resolved_source_edges_or_other_producers(self):
        from .reference_relax import relax
        rows = [dict(command_id=i, classification='C', already_removed=False,
                     lines=1, leanlean_tokens=1, compiled_records=1) for i in (1, 2, 3)]
        mapping = dict(commands=[dict(id=i, aliases=['M'], start=i*10, end=i*10+5,
                                     bucket='deletable', cone_keys=[], records=[]) for i in (1, 2, 3)], records=[])
        edges = [dict(producer=1, consumer=None, kind='unresolved_lexical_reference', strippable=False),
                 dict(producer=2, consumer=9, kind='term', strippable=False),
                 dict(producer=3, consumer=None, kind='unresolved_lexical_reference', strippable=False)]
        ref = dict(commands=rows, references=edges)
        fresh, selected, report = relax(ref, mapping, [], allowed_ids=[1, 2], retry_lexical=True)
        self.assertEqual(selected, {1})
        self.assertEqual(fresh['references'], edges[1:])
        self.assertEqual(report['lexical_retry_command_ids'], [1, 2])
        self.assertEqual(relax(ref, mapping, [], allowed_ids=[1, 2])[1], set())
        with self.assertRaisesRegex(ValueError, 'explicit bound proposal subset'):
            relax(ref, mapping, [], retry_lexical=True)

    def test_explicit_relaxed_subset_keeps_excluded_consumers_as_anchors(self):
        from .reference_relax import relax
        rows = [dict(command_id=i, classification='C', already_removed=False,
                     lines=1, leanlean_tokens=1, compiled_records=1) for i in (1, 2)]
        mapping = dict(commands=[dict(id=i, aliases=['M'], start=i*10, end=i*10+5,
                                     bucket='deletable', cone_keys=[], records=[]) for i in (1, 2)], records=[])
        ref = dict(commands=rows, references=[dict(producer=1, consumer=2, kind='term', strippable=False)])
        self.assertEqual(relax(ref, mapping, [], allowed_ids=[1])[1], set())
        self.assertEqual(relax(ref, mapping, [], allowed_ids=[2])[1], {2})
        self.assertEqual(relax(ref, mapping, [], allowed_ids=[1, 2])[1], {1, 2})
        for invalid in ([1, 1], [True], [3], '1', None):
            if invalid is None:
                self.assertEqual(relax(ref, mapping, [])[1], {1, 2})
            else:
                with self.assertRaisesRegex(ValueError, 'unique live command IDs'):
                    relax(ref, mapping, [], allowed_ids=invalid)

    def test_inventory_rejection_cache_is_exact_and_never_accepts_or_caches_resource_failure(self):
        from dataclasses import asdict
        from .core import Edit
        from .reference_prune import prior_inventory_rejection
        a = Edit('M', 0, 5, (('a',),))
        b = Edit('M', 5, 10, (('b',),))
        row = dict(number=1, build_passed=True, passed=False,
                   inventory_difference='retained-diff', edits=[asdict(a), asdict(b)])
        self.assertIs(prior_inventory_rejection([row], [b, a]), row)
        self.assertIsNone(prior_inventory_rejection([row], [a]))
        self.assertIsNone(prior_inventory_rejection([row], [Edit('M', 0, 5, (('different',),)), b]))
        for change in (dict(passed=True), dict(build_passed=False),
                       dict(inventory_difference=None), dict(inventory_passed=True)):
            self.assertIsNone(prior_inventory_rejection([{**row, **change}], [a, b]))

    def test_generated_relaxation_keeps_source_anchors_and_drops_only_named_guards(self):
        from .reference_relax import relax
        rows = [dict(command_id=i, classification='C', already_removed=False,
                     lines=3, leanlean_tokens=5, compiled_records=2) for i in range(1, 7)]
        mapping = dict(commands=[dict(id=i, aliases=['M'], start=i*10, end=i*10+5,
                                     bucket='deletable', cone_keys=[], records=[]) for i in range(1, 7)], records=[])
        def edge(p, c, kind):
            return dict(producer=p, consumer=c, kind=kind, strippable=False)
        edges = [edge(1, 90, 'other:potential_generated_realization'),
                 edge(2, 1, 'term'), edge(3, 90, 'term'),
                 edge(4, 90, 'attribute'), edge(5, None, 'unresolved_lexical_reference'),
                 edge(6, None, 'other:future_guard')]
        fresh, selected, report = relax(dict(commands=rows, references=edges), mapping, [])
        self.assertEqual(selected, {1, 2})
        self.assertEqual(fresh['references'], edges[1:])
        self.assertEqual(report['proposed']['lines'], 6)
        self.assertEqual(report['canonical_live_classes']['C']['commands'], 4)
        self.assertEqual(edges[0]['kind'], 'other:potential_generated_realization')

    def test_generated_relaxation_separates_withdrawn_a_and_source_closed_new_a(self):
        from .core import Edit
        from .reference_relax import relax
        rows = [dict(command_id=i, classification='A' if i == 1 else 'C',
                     already_removed=False, lines=1, leanlean_tokens=1, compiled_records=1)
                for i in range(1, 4)]
        mapping = dict(commands=[dict(id=i, aliases=['M'], start=i*10, end=i*10+5,
                                     bucket='deletable', cone_keys=[], records=[]) for i in range(1, 4)], records=[])
        ref = dict(commands=rows, references=[dict(producer=2, consumer=1, kind='term', strippable=False)])
        _, selected, report = relax(ref, mapping, [])
        self.assertEqual(selected, {3})
        self.assertEqual(report['canonical_live_classes']['A']['commands'], 3)
        self.assertEqual(relax(ref, mapping, [], retry_retained_a=True)[1], {1})
        self.assertEqual(relax(ref, mapping, [], all_relaxed_a=True)[1], {1, 2, 3})
        with self.assertRaisesRegex(ValueError, 'separate cohort'):
            relax(ref, mapping, [], all_relaxed_a=True, retry_retained_a=True)
        self.assertEqual(relax(ref, mapping, [Edit('M', 10, 15, ())])[1], {2, 3})

    def test_generated_relaxation_never_removes_a_cone_owned_family_or_other_bucket(self):
        from .reference_relax import relax
        ref = dict(commands=[dict(command_id=1, classification='C', already_removed=False,
                                 lines=1, leanlean_tokens=1, compiled_records=1)], references=[])
        c = dict(id=1, aliases=['M'], start=0, end=5, bucket='deletable', cone_keys=[], records=[])
        for change in (dict(cone_keys=[['helper']]), dict(bucket='instance'), dict(records=[0])):
            mapping = dict(commands=[{**c, **change}], records=[dict(in_cone=True)])
            with self.assertRaisesRegex(ValueError, 'cone|eligibility'):
                relax(ref, mapping, [])

    def test_batch_index_matches_reference_fixpoint_for_each_prefix(self):
        from .core import Edit
        from .reference_batches import BatchPlanner
        from .references import closed_removals
        import random
        rng = random.Random(1203)
        edits = [Edit('M' + str(i), 0, 5, ((str(i),),)) for i in range(12)]
        ids = {e: i for i, e in enumerate(edits)}
        edges = [dict(producer=rng.randrange(12), consumer=rng.choice([None, *range(12)]))
                 for _ in range(45)]
        class FakePlanner(BatchPlanner):
            def __init__(self):
                self.index = [dict(module=e.module, imports=[]) for e in edits]
                self.runner = None
            def estimate(self, es):
                return dict(prospective_growth_bytes=1, affected_modules_upper_bound=1)
        for absent in (set(), {0, 3}):
            observed = []
            class Capture(FakePlanner):
                def estimate(self, es):
                    observed.append({ids[e] for e in es})
                    return super().estimate(es)
            Capture().choose(edits, ids, edges, 10, 10, absent=absent)
            from .sweep import leaves_first
            requested = set()
            expected = []
            for group in leaves_first(FakePlanner().index, edits):
                requested.update(ids[e] for e in group)
                expected.append(closed_removals(requested, ids.values(), edges, absent))
            self.assertEqual(observed[:-1], expected)

    def test_inventory_recovery_binds_input_and_closes_restored_dependencies(self):
        import json
        from dataclasses import asdict
        from .core import Edit
        from .reference_batches import inventory_recovery
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'evidence').mkdir()
            edits = [Edit(m, 0, 10, ((m,),)) for m in ('Dependency', 'Unstable', 'Safe')]
            ids = dict(zip(edits, [1, 2, 3]))
            plan = dict(edits=[], hint_edits=[])
            files = {
                'checkpoint.json': dict(complete=True),
                'identity.json': dict(baseline='verified'),
                'reference-input.json': dict(sha256='graph'),
                'reference-results.json': dict(phases=dict(A=dict(accepted_commands=0))),
                'plan.json': plan,
                'evidence/trial-0001.json': dict(number=1, phase='A', passed=False,
                    build_passed=True, reason='compiled inventory differs', edits=[asdict(e) for e in edits]),
                'evidence/inventory-diff-0001.json': dict(Unstable=dict(extra=['generated']))}
            for name, data in files.items():
                (root / name).write_text(json.dumps(data))
            args = (root, dict(baseline='verified'), 'graph', plan, edits, ids,
                    [dict(producer=1, consumer=2)], set())
            kept, receipt = inventory_recovery(*args)
            self.assertEqual(set(kept), set(edits[:2]))
            self.assertEqual(receipt['retry_commands'], 1)
            self.assertFalse(receipt['individual_necessity_proved'])
            (root / 'reference-input.json').write_text(json.dumps(dict(sha256='other')))
            with self.assertRaisesRegex(ValueError, 'unchanged run'):
                inventory_recovery(*args)
            (root / 'reference-input.json').write_text(json.dumps(dict(sha256='graph')))
            files['evidence/trial-0001.json']['build_passed'] = False
            (root / 'evidence/trial-0001.json').write_text(json.dumps(files['evidence/trial-0001.json']))
            with self.assertRaisesRegex(ValueError, 'built inventory failure'):
                inventory_recovery(*args)

    def test_failed_artifacts_are_budgeted_when_the_next_batch_edits_another_module(self):
        from .core import Edit
        from .reference_batches import BatchPlanner
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            names = ('Failed', 'FailedUser', 'Next', 'NextUser')
            paths = {m: root / (m + '.lean') for m in names}
            for name, path in paths.items():
                path.write_text('theorem dead : True := True.intro\n')
                for folder, suffix in [('ir', '.setup.json'), ('lib/lean', '.olean')]:
                    p = root / '.lake/build' / folder / (name + suffix)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(b'x' * 1024)
            index = [dict(module='Failed', imports=[]), dict(module='FailedUser', imports=['Failed']),
                     dict(module='Next', imports=[]), dict(module='NextUser', imports=['Next'])]
            planner = BatchPlanner(index, root, paths)
            # Immediate failed-output cleanup removes its new compiled artifact.
            # A later independent edit still has to rebuild that invalidated group.
            (root / '.lake/build/lib/lean/Failed.olean').unlink()
            planner.refresh()
            edit = Edit('Next', 0, 10, (('next',),))
            estimate = planner.estimate([edit])
            self.assertEqual(estimate['invalidated_modules_requiring_rebuild'], 1)
            self.assertEqual(estimate['affected_modules_upper_bound'], 4)
            chosen, _ = planner.choose([edit], {edit: 1}, [], 128 * 1024**2, 2)
            self.assertEqual(chosen, [])
            self.assertIsNotNone(estimate['prospective_growth_bytes'])

    def test_same_path_retry_seeds_missing_payload_and_preserves_setup(self):
        import json
        from .reference_batches import BatchPlanner, setup_snapshot
        from .core import Edit
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); candidate=root/'candidate'; seed=root/'verified'
            for base in (candidate,seed):
                (base/'.lake/build/ir').mkdir(parents=True)
                (base/'.lake/build/lib/lean').mkdir(parents=True)
                (base/'M.lean').write_text('theorem dead : True := True.intro\n')
                value=dict(plugins=[],package='p',options={},name='M',isModule=False,importArts={},dynlibs=[])
                (base/'.lake/build/ir/M.setup.json').write_text(json.dumps(value))
            (seed/'.lake/build/lib/lean/M.olean').write_bytes(b'x'*1024)
            paths={'M':candidate/'M.lean'};index=[dict(module='M',imports=[])]
            frozen=setup_snapshot(candidate,indexed_modules:=paths)
            planner=BatchPlanner(index,candidate,paths,seed_root=seed,reuse_setup=True)
            edit=Edit('M',0,10,(('dead',),));estimate=planner.estimate([edit])
            self.assertEqual(estimate['invalidated_modules_requiring_rebuild'],1)
            self.assertEqual(estimate['existing_artifact_and_source_logical_bytes'],1024+paths['M'].stat().st_size)
            self.assertEqual(setup_snapshot(candidate,indexed_modules),frozen)
            (candidate/'.lake/build/ir/M.setup.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'unsupported warm setup'):
                setup_snapshot(candidate,indexed_modules)

    def test_finalization_margin_cannot_lower_the_hard_floor_or_go_negative(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from .reference_prune import main
        from .runtime import MIN_FREE

        argv = ["--resume-verified", "baseline", "--accepted-run", "verified",
                "--reuse-cone-from", "cone", "--references", "references",
                "--targets", "Target", "--out", "fresh", "--only-class", "A",
                "--finish-class-a", "--build-growth-bytes", "17500000000",
                "--minimum-free-bytes", "15000000000",
                "--a-finalization-growth-bytes", "536870912"]
        with patch("stage1.reference_prune.run") as execute:
            main(argv)
            args = execute.call_args.args[0]
            self.assertEqual(args.minimum_free_bytes, 15_000_000_000)
            self.assertEqual(args.a_finalization_growth_bytes, 512 * 1024**2)
            self.assertEqual(args.build_growth_bytes, 17_500_000_000)
            with redirect_stderr(StringIO()):
                for bad in ("-1",):
                    with self.assertRaises(SystemExit):
                        main([*argv[:-1], bad])
                low_floor = list(argv)
                low_floor[low_floor.index("--minimum-free-bytes") + 1] = str(MIN_FREE - 1)
                with self.assertRaises(SystemExit):
                    main(low_floor)
                with self.assertRaises(SystemExit):
                    main([a for a in argv if a != "--finish-class-a"])
            self.assertEqual(execute.call_count, 1)

    def test_descendant_requires_exact_frozen_ancestor_and_mapped_monotone_cuts(self):
        import json
        from .reference_batches import frozen_input
        from .runtime import sha
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ancestor=root/'ancestor';ancestor.mkdir()
            current=root/'current';current.mkdir()
            refs=root/'refs';refs.mkdir()
            (refs/'references.json.gz').write_bytes(b'frozen graph')
            edit=dict(module='M',start=0,end=5,keys=[['d']],whole=False)
            (ancestor/'plan.json').write_text(json.dumps(dict(edits=[])))
            ref=dict(inputs=dict(accepted=str(ancestor),accepted_plan_sha256=sha(ancestor/'plan.json'),
                                 original_sha256='classification',fixed=[]))
            plan=dict(edits=[edit],original_classification_sha256='classification',
                      reference_input_sha256=sha(refs/'references.json.gz'))
            (current/'plan.json').write_text(json.dumps(plan))
            (current/'reference-input.json').write_text(json.dumps(dict(path=str(refs),sha256=sha(refs/'references.json.gz'))))
            self.assertEqual(frozen_input(ref,current,dict(edits=[edit]),True),[])
            with self.assertRaisesRegex(ValueError,'finish mode'):
                frozen_input(ref,current,dict(edits=[edit]),False)
            with self.assertRaisesRegex(ValueError,'exact extension'):
                frozen_input(ref,current,dict(edits=[]),True)
            (refs/'references.json.gz').write_bytes(b'tampered graph')
            with self.assertRaisesRegex(ValueError,'binding changed'):
                frozen_input(ref,current,dict(edits=[edit]),True)

    def test_batch_planner_skips_large_fanout_without_deleting_a_kept_dependency(self):
        from .core import Edit
        from .reference_batches import BatchPlanner
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            paths={}
            for name in ('Defs','Use','Root','Independent'):
                paths[name]=root/(name+'.lean')
                paths[name].write_text('theorem value : True := True.intro\n')
                for folder,suffix in [('ir','.setup.json'),('lib/lean','.olean')]:
                    p=root/'.lake/build'/folder/(name+suffix)
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(b'x'*100)
            index=[dict(module='Defs',imports=[]),dict(module='Use',imports=['Defs']),
                   dict(module='Root',imports=['Use']),dict(module='Independent',imports=[])]
            edits=[Edit(m,0,10,((m,),)) for m in ('Defs','Use','Independent')]
            ids=dict(zip(edits,[1,2,3]))
            planner=BatchPlanner(index,root,paths)
            chosen,forecast=planner.choose(edits,ids,[dict(producer=1,consumer=2)],
                128*1024**2,1)
            self.assertEqual(chosen,[edits[2]])
            self.assertEqual(forecast['affected_modules_upper_bound'],1)
            # A failed/restored caller continues to retain its producer. It is
            # still in the universe even when excluded from proposed batches.
            chosen,_=planner.choose(edits,ids,[dict(producer=1,consumer=2)],
                128*1024**2,4,excluded={edits[1]})
            self.assertNotIn(edits[0],chosen)
            chosen,_=planner.choose(edits[:1],ids,[dict(producer=1,consumer=2)],
                128*1024**2,4,absent={2})
            self.assertEqual(chosen,edits[:1])
            original_basis=planner.footprints['Use']
            (root/'.lake/build/lib/lean/Use.olean').unlink()
            planner.refresh()
            self.assertEqual(planner.footprints['Use'],original_basis)

    def test_failed_batch_cleanup_keeps_setup_logs_cache_and_unchanged_artifacts(self):
        from .reference_batches import artifact_snapshot,cleanup_failed_changes
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            candidate=root/'A/candidate';evidence=root/'evidence';evidence.mkdir()
            files=['.lake/build/lib/lean/Old.olean','.lake/build/lib/lean/Changed.olean',
                   '.lake/build/ir/Changed.setup.json','.lake/build/lib/lean/Changed.trace',
                   '.lake/packages/P/.lake/build/lib/lean/Changed.olean',
                   '.lake/build/ir/cache/helper.c','.lake/build/ir/evidence/source.c']
            for name in files:
                p=candidate/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('original')
            before=artifact_snapshot(candidate)
            (candidate/files[1]).write_text('failed changed artifact')
            new=candidate/'.lake/build/lib/lean/New.ilean';new.write_text('failed new artifact')
            receipt=cleanup_failed_changes(candidate,before,evidence,1)
            self.assertEqual(receipt['erased_files'],2)
            self.assertFalse(new.exists());self.assertFalse((candidate/files[1]).exists())
            for name in [files[0],*files[2:]]:self.assertEqual((candidate/name).read_text(),'original')
            (candidate.parent/'published-workspace.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'published'):
                cleanup_failed_changes(candidate,{},evidence,2)

    def test_space_prefix_closes_source_dependencies_and_bounds_import_fanout(self):
        from .core import Edit
        from .reference_resources import bounded_prefix
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = {}
            for name in ("Defs", "Use", "Root"):
                paths[name] = root / (name + ".lean")
                paths[name].write_text("theorem example : True := True.intro\n")
                p = root / ".lake/build/ir" / (name + ".setup.json")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x" * 100)
                p = root / ".lake/build/lib/lean" / (name + ".olean")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x" * 10)
            index = [dict(module="Defs", imports=[]), dict(module="Use", imports=["Defs"]),
                     dict(module="Root", imports=["Use"])]
            defs = Edit("Defs", 0, 10, (("defs",),))
            use = Edit("Use", 0, 10, (("use",),))
            args = (index, [defs, use], {defs: 1, use: 2},
                    [dict(producer=1, consumer=2)], root, paths)
            selected, plan = bounded_prefix(*args, 128 * 1024**2, 2, 2)
            self.assertEqual(selected, [use])
            self.assertEqual(plan["selection"]["affected_modules_upper_bound"], 2)
            self.assertLess(plan["selection"]["prospective_growth_bytes"], 128 * 1024**2)
            self.assertEqual(bounded_prefix(*args, 64 * 1024**2, 2, 2)[0], [])
            # Restoring the source caller retains its dependency, regardless of
            # a prospective space estimate that could accommodate the producer.
            self.assertNotIn(defs, selected)
            (root / ".lake/build/ir/Use.setup.json").unlink()
            self.assertEqual(bounded_prefix(*args, 128 * 1024**2, 2, 2)[0], [])

    def test_resource_fallback_requires_same_completed_space_refusal(self):
        import json
        from .reference_resources import validate_refusal
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = {"checkpoint.json": dict(complete=True), "identity.json": {"id": 1},
                    "reference-input.json": dict(sha256="frozen"), "plan.json": dict(edits=[]),
                    "reference-results.json": dict(phases={"A": dict(
                        proposed_commands=2, accepted_commands=0, reason="refused build-closure: space")})}
            for name, row in rows.items(): (root / name).write_text(json.dumps(row))
            self.assertEqual(validate_refusal(root, {"id": 1}, "frozen", dict(edits=[]), 2)["previous"], str(root.resolve()))
            for identity, reference, plan, count in [({"id": 2}, "frozen", dict(edits=[]), 2),
                    ({"id": 1}, "changed", dict(edits=[]), 2),
                    ({"id": 1}, "frozen", dict(edits=[1]), 2),
                    ({"id": 1}, "frozen", dict(edits=[]), 1)]:
                with self.assertRaises(ValueError): validate_refusal(root, identity, reference, plan, count)
            (root / "received-signal.json").write_text("{}")
            with self.assertRaises(ValueError): validate_refusal(root, {"id": 1}, "frozen", dict(edits=[]), 2)

    def test_b_retains_nonhint_references_from_restored_a_callers(self):
        from .reference_resources import nonhint_survivors
        edges = [dict(producer=1, consumer=2, strippable=False),
                 dict(producer=3, consumer=2, strippable=True),
                 dict(producer=4, consumer=None, strippable=False)]
        self.assertEqual(nonhint_survivors(edges, {1, 3, 4}, set()), {1: [0], 4: [2]})
        self.assertEqual(nonhint_survivors(edges, {1, 3, 4}, {2}), {4: [2]})

    def test_restoring_a_caller_restores_its_transitive_a_dependencies(self):
        from .references import closed_removals

        edges = [
            dict(producer=1, consumer=2),
            dict(producer=2, consumer=3),
            dict(producer=4, consumer=4),
        ]
        self.assertEqual(closed_removals({1, 2, 4}, {1, 2, 3, 4}, edges), {4})
        self.assertEqual(
            closed_removals({1, 2, 3, 4}, {1, 2, 3, 4}, edges), {1, 2, 3, 4}
        )

    def test_frozen_helper_owner_protects_its_possible_source_creator(self):
        import json
        from .generation import potential_realizers
        from .references import fixed_point
        from .runtime import sha

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = b"theorem unused : base = 0 := by simp [base]\n"
            (root / "Use.lean").write_bytes(text)
            p = root / ".lake/build/lib/lean/Use.ilean"
            p.parent.mkdir(parents=True)
            a = text.index(b"base")
            p.write_text(
                json.dumps(
                    dict(
                        version=5, module="Use",
                        references={
                            json.dumps(dict(c=dict(m="Defs", n="base"))): dict(
                                usages=[[0, a, 0, a + 4, "unused"]]
                            )
                        }
                    )
                )
            )
            commands = [
                dict(
                    id=0,
                    module="Defs",
                    aliases=["Defs"],
                    path="Defs.lean",
                    start=0,
                    end=20,
                    anchors=["base"],
                    cone_keys=[["base"]],
                ),
                dict(
                    id=1,
                    module="Use",
                    aliases=["Use"],
                    path="Use.lean",
                    start=0,
                    end=len(text),
                    anchors=["unused"],
                    cone_keys=[],
                ),
            ]
            mapping = dict(
                commands=commands,
                records=[
                    dict(
                        command_id=0,
                        module="Use",
                        canonical_module="Use",
                        key=["base", "eq_1"],
                        name="base.eq_1",
                        in_cone=True,
                    )
                ],
                ilean_evidence=dict(Use=dict(sha256=sha(p))),
            )
            edges = potential_realizers(mapping, root, {1})
            self.assertEqual(len(edges), 1)
            self.assertEqual(edges[0]["producer"], 1)
            self.assertEqual(fixed_point({1}, edges), {1: "C"})
            # A creator may disappear together with the entire owning family.
            # The edge is conditional on the source owner surviving.
            self.assertEqual(fixed_point({0, 1}, edges), {0: "A", 1: "A"})
            self.assertEqual(potential_realizers(mapping, root, {1}, {1}), [])

    def test_private_warm_workspace_rejects_published_or_changed_source(self):
        import json
        from .reference_prune import validate_working_candidate
        from .runtime import manifest

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = root / "baseline"
            baseline.mkdir()
            (baseline / "a").write_text("verified")
            current = root / "published"
            shutil.copytree(baseline, current)
            old = root / "old"
            candidate = old / "A/candidate"
            candidate.mkdir(parents=True)
            (candidate / "a").write_text("A proposal")
            identity = dict(files=manifest(baseline))
            ctx = dict(identity=identity, baseline=baseline, current=current)
            for name, value in [
                ("identity.json", identity),
                ("checkpoint.json", dict(complete=True)),
                ("reference-input.json", dict(sha256="reference")),
            ]:
                (old / name).write_text(json.dumps(value))
            (old / "result").symlink_to(current, target_is_directory=True)
            expected = manifest(candidate)
            self.assertEqual(
                validate_working_candidate(candidate, ctx, expected, "reference")[
                    "proof_trust"
                ],
                "none; complete rebuild/inventory/fresh kernel gate required",
            )
            marker = candidate.parent / "published-workspace.json"
            marker.write_text("{}")
            with self.assertRaisesRegex(ValueError, "published"):
                validate_working_candidate(candidate, ctx, expected, "reference")
            marker.unlink()
            (candidate / "a").write_text("tampered")
            with self.assertRaisesRegex(ValueError, "exact all-A"):
                validate_working_candidate(candidate, ctx, expected, "reference")
            (candidate / "a").write_text("A proposal")
            (old / "result").unlink()
            (old / "result").symlink_to(candidate, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "published"):
                validate_working_candidate(candidate, ctx, expected, "reference")

    def test_inventory_partition_is_a_group_not_individual_blame(self):
        from .core import Edit
        from .reference_prune import inventory_partition

        a, b, c = [Edit(m, i, i + 1, ()) for i, m in enumerate(["A", "A", "B"])]
        self.assertEqual(
            inventory_partition(
                [a, b, c], {"A": dict(missing=["generated"], extra=[])}
            ),
            ([c], [a, b]),
        )
        self.assertIsNone(
            inventory_partition([a, b], {"A": dict(missing=["generated"])})
        )

    def test_host_delta_at_44978925568_bytes_is_not_an_allocation_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch(
                    "stage1.runtime.shutil.disk_usage",
                    return_value=shutil._ntuple_diskusage(
                        100 * 10**9, 0, 44_978_925_568
                    ),
                ),
                patch("stage1.runtime.process_tree_rss", return_value=0),
            ):
                runner = Runner(root, 60, minimum_free=15_000_000_000)
                runner.active_space = dict(
                    free_bytes=57_985_675_264, growth_budget_bytes=2_000_000_000
                )
                runner.check(root)
                self.assertEqual(runner.minimum_free_bytes, 44_978_925_568)

    def test_reference_backstop_respects_compiled_binding_and_import_visibility(self):
        import json
        from .fastmap import classify
        from .references import graph

        sources = {
            "A": b"theorem dead : True := True.intro\n",
            "B": b"theorem use : True := dead\n",
            "C": b"theorem unrelated : True := by let dead := True.intro; exact dead\n",
        }
        imports = {"A": [], "B": ["A", "Other"], "C": []}
        names = {"A": "dead", "B": "use", "C": "unrelated"}
        index = [
            dict(
                module=m,
                imports=imports[m],
                declarations=[dict(name=names[m], key=[names[m]], canonical_module=m)],
            )
            for m in sources
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = {m: root / (m + ".lean") for m in sources}
            for m, data in sources.items():
                paths[m].write_bytes(data)
                artifact = root / ".lake/build/lib/lean" / (m + ".ilean")
                artifact.parent.mkdir(parents=True, exist_ok=True)
                refs = {}
                if m == "B":
                    start = data.index(b"dead")
                    refs[json.dumps({"c": {"m": "Other", "n": "Other.dead"}})] = {
                        "usages": [[0, start, 0, start + 4, "use"]]
                    }
                artifact.write_text(
                    json.dumps(
                        dict(
                            version=5,
                            module=m,
                            directImports=[
                                [n, False, False, False] for n in imports[m]
                            ],
                            decls={
                                names[m]: [
                                    0,
                                    0,
                                    0,
                                    len(data) - 1,
                                    0,
                                    8,
                                    0,
                                    8 + len(names[m]),
                                ]
                            },
                            references=refs,
                        )
                    )
                )
            mapping = classify(index, [["use"], ["unrelated"]], sources, paths, root)
            result = graph(mapping, sources, paths, root, imports=imports)
            self.assertEqual(result["classes"]["A"]["commands"], 1)
            self.assertEqual(result["classes"]["C"]["commands"], 0)

    def test_fixpoint_ignores_dead_cycles_but_propagates_surviving_anchors(self):
        def edge(p, c, hint=False):
            return dict(producer=p, consumer=c, strippable=hint)

        edges = [
            edge(1, 2),
            edge(2, 1),
            edge(3, 4),
            edge(4, 99),
            edge(5, 99, True),
            edge(6, 88),
            edge(7, None),
        ]
        self.assertEqual(
            fixed_point(range(1, 8), edges, absent=[88]),
            {1: "A", 2: "A", 3: "C", 4: "C", 5: "B", 6: "A", 7: "C"},
        )

    def test_hint_stripping_never_touches_statement_or_compound_term(self):
        source = (
            "theorem keep : (by simp [foo] : True) := by\n"
            "  simp only [a, ← foo, b]\n  simp [foo]\n  simp [foo x, a]\n"
        ).encode()
        cmd = dict(id=1, module="M", start=0, end=len(source))
        hs = hint_lists(source, cmd)
        self.assertEqual(len(hs), 3)
        self.assertIsNone(hs[-1]["entries"][0]["name"])
        refs = []
        for n, h in enumerate(hs):
            h["id"] = str(n)
            for k, e in enumerate(h["entries"]):
                if e["name"] == "foo":
                    refs.append(
                        dict(
                            producer=2,
                            module="M",
                            start=e["start"],
                            strippable=True,
                            hint_id=str(n),
                            entry=k,
                        )
                    )
        out, provenance = transform(
            source, "M", [], [2], dict(references=refs, hints=hs)
        )
        self.assertIn(b": (by simp [foo] : True)", out)
        self.assertIn(b"simp only [a, b]", out)
        self.assertIn(b"simp [foo x, a]", out)
        self.assertEqual(len(provenance), 2)
        self.assertIn(b"  simp \n", out)
        for h in provenance:
            h.update(command_start=0, command_end=len(source))
        self.assertEqual(replay_hint_plan(source, "M", [], provenance), out)
        bad = [dict(h) for h in provenance]
        bad[0]["after"] = "[different]"
        with self.assertRaisesRegex(ValueError, "more than hint"):
            replay_hint_plan(source, "M", [], bad)

    def test_empty_only_list_preserves_only_and_comments_unicode_offsets(self):
        source = "/- α 😀 -/ theorem x : True := by simp only [foo]\n".encode()
        c = dict(id=1, module="M", start=0, end=len(source))
        h = hint_lists(source, c)[0]
        h["id"] = "h"
        e = h["entries"][0]
        self.assertEqual(source[e["start"] : e["end"]], b"foo")
        out, _ = transform(
            source,
            "M",
            [],
            [2],
            dict(
                hints=[h],
                references=[
                    dict(
                        producer=2,
                        module="M",
                        start=e["start"],
                        strippable=True,
                        hint_id="h",
                        entry=0,
                    )
                ],
            ),
        )
        self.assertIn(b"simp only []", out)

    def test_quoted_templates_and_non_hint_lists_are_untouched(self):
        for text in [
            "def x := [foo]",
            "def x := `(by simp [foo])",
            "theorem x : True := by exact foo",
            "theorem x : True := by exact simp [foo]",
            "theorem x : True := by exact\n  simp [foo]",
            "theorem x : True := by have h :=\n  simp [foo]",
        ]:
            self.assertEqual(
                hint_lists(
                    text.encode(),
                    dict(id=1, module="M", start=0, end=len(text.encode())),
                ),
                [],
            )

    def test_compound_hint_and_aesop_add_are_whole_atomic_hint_entries(self):
        for text, expected in [
            ("theorem x : True := by simp only [foo x, b]", "[b]"),
            ("theorem x : True := by aesop (add safe apply foo)", ""),
            ("theorem x : True := by rw [foo]", "[]"),
        ]:
            source = text.encode()
            c = dict(id=1, module="M", start=0, end=len(source))
            h = hint_lists(source, c)[0]
            h["id"] = "h"
            e = h["entries"][0]
            out, provenance = transform(
                source,
                "M",
                [],
                [2],
                dict(
                    hints=[h],
                    references=[
                        dict(
                            producer=2,
                            module="M",
                            start=e["start"],
                            strippable=True,
                            hint_id="h",
                            entry=0,
                        )
                    ],
                ),
            )
            self.assertEqual(provenance[0]["after"], expected)
            for p in provenance:
                p.update(command_start=0, command_end=len(source))
            self.assertEqual(replay_hint_plan(source, "M", [], provenance), out)

    def test_copy_refuses_before_creating_destination_at_observed_low(self):
        from .__main__ import clone_baseline

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "baseline"
            source.mkdir()
            candidate = root / "candidate"
            (source / "keep").write_text("verified source")
            with (
                patch(
                    "stage1.runtime.shutil.disk_usage",
                    return_value=shutil._ntuple_diskusage(
                        100 * 10**9, 0, 9_255_538_688
                    ),
                ),
                patch("stage1.runtime.subprocess.Popen") as child,
            ):
                runner = Runner(root, 60, minimum_free=15_000_000_000)
                with self.assertRaises(BudgetExceeded):
                    clone_baseline(source, candidate, runner, None)
                child.assert_not_called()
            self.assertFalse(candidate.exists())
            self.assertEqual((source / "keep").read_text(), "verified source")

    def test_disk_regression_9255538688_bytes_refuses_every_next_step(self):
        # The exact observed post-stop breach must be recorded, never hidden by
        # the exception and never followed by another copy/build/export child.
        low = 9_255_538_688
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch(
                "stage1.runtime.shutil.disk_usage",
                return_value=shutil._ntuple_diskusage(100 * 10**9, 0, 19_108_560_896),
            ):
                runner = Runner(root, 60, minimum_free=15_000_000_000)
                with (
                    patch("stage1.runtime.STOP_RESERVE", 11_000_000_000),
                    patch("stage1.runtime.subprocess.Popen") as child,
                ):
                    # At the old pre-breach sample, reserve the observed later
                    # swap decline. The next build must already be refused.
                    with self.assertRaises(BudgetExceeded):
                        runner.run("build-modules", ["must-not-run"], root)
                    child.assert_not_called()
            with (
                patch(
                    "stage1.runtime.shutil.disk_usage",
                    return_value=shutil._ntuple_diskusage(100 * 10**9, 0, low),
                ),
                patch("stage1.runtime.subprocess.Popen") as child,
            ):
                for step in ["clone-candidate", "build-modules", "kernel-export"]:
                    with self.assertRaises(BudgetExceeded):
                        runner.run(step, ["must-not-run"], root)
                child.assert_not_called()
            self.assertEqual(runner.minimum_free_bytes, low)

    def test_failed_clone_cannot_fall_back_to_unadmitted_full_copy(self):
        from .__main__ import copy_file
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.write_text("verified")
            dest = root / "candidate"
            with (
                patch(
                    "stage1.runtime.shutil.disk_usage",
                    return_value=shutil._ntuple_diskusage(
                        100 * 10**9, 0, 27_000_000_000
                    ),
                ),
                patch("stage1.runtime.STOP_RESERVE", 11_000_000_000),
                patch("stage1.runtime.process_tree_rss", return_value=0),
                # The clone path is simulated on Linux too; no native macOS
                # process API belongs to this disk-admission unit test.
                patch("stage1.runtime.darwin_footprint", return_value=0),
                patch("stage1.__main__.sys.platform", "darwin"),
                patch(
                    "stage1.__main__.copy_budget",
                    side_effect=[
                        (64 * 1024**2, "clone metadata"),
                        (2_000_000_000, "full bytes"),
                    ],
                ),
                patch(
                    "stage1.__main__.subprocess.run",
                    return_value=SimpleNamespace(returncode=1),
                ),
                patch("stage1.__main__.shutil.copy2") as full_copy,
            ):
                runner = Runner(root, 60, minimum_free=15_000_000_000)
                with self.assertRaisesRegex(BudgetExceeded, "refused copy-file"):
                    copy_file(source, dest, runner)
                full_copy.assert_not_called()
                self.assertFalse(dest.exists())

    def test_admission_reserves_growth_and_shutdown_before_child_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            free = 15_000_000_000 + STOP_RESERVE + 1_000_000_000
            with (
                patch(
                    "stage1.runtime.shutil.disk_usage",
                    return_value=shutil._ntuple_diskusage(100 * 10**9, 0, free),
                ),
                patch("stage1.runtime.subprocess.Popen") as child,
            ):
                runner = Runner(root, 60, minimum_free=15_000_000_000)
                runner.space_estimates.update(build=2_000_000_000, export=5_500_000_000)
                for step in ["build-modules", "kernel-export"]:
                    with self.assertRaisesRegex(BudgetExceeded, "refused"):
                        runner.run(step, ["must-not-run"], root)
                with self.assertRaises(BudgetExceeded):
                    runner.admit("copy", root, 2_000_000_000, basis="full copy")
                child.assert_not_called()
                runner.active_space = dict(
                    free_bytes=free + STOP_RESERVE + 3_000_000_000,
                    growth_budget_bytes=2_000_000_000,
                )
                # A host-volume delta is not an extra allocation cap. Keep
                # enforcing the actual floor + shutdown reserve at this sample.
                with patch("stage1.runtime.process_tree_rss", return_value=0):
                    runner.check(root)


if __name__ == "__main__":
    unittest.main()
