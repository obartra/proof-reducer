"""Merged planning retains source/compiled anchors and all final gates."""
import gzip
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys
import tempfile
import unittest

from .merged import candidate_ids, compiled_edges, reference_clusters, local_compiled_edges
from .shared_replay import V01, is_shared


class MergedTests(unittest.TestCase):
    def test_challenges_come_from_every_comparator_config(self):
        from .adapter import challenge_modules
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for suffix, module in [('', 'Stub'), ('-other', 'Stub2')]:
                (root/f'comparator{suffix}.json').write_text(json.dumps(
                    dict(challenge_module=module, solution_module='One')))
            self.assertEqual(challenge_modules(root), {'Stub','Stub2'})
            (root/'comparator-bad.json').write_text(json.dumps(
                dict(challenge_module='One', solution_module='Two')))
            with self.assertRaisesRegex(ValueError, 'also registered as a solution'):
                challenge_modules(root)

    def test_only_project_errors_can_guide_recovery(self):
        from .build_recovery import build_errors
        from .runtime import sha
        from .references import closed_removals
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            log = root / 'build.log'
            log.write_text('error: A.lean:1:0: The current module only contains private declarations.\n'
                           f'error: {root}/B.lean:2:0: example\n'
                           'error: .lake/packages/other/C.lean:1:2: unknown name\nerror: build failed\n')
            files = build_errors(root, dict(log=log.name, log_sha256=sha(log)), root,
                                 ['A.lean', 'B.lean', 'C.lean'])
            self.assertEqual(sorted(files), ['A.lean', 'B.lean'])
            self.assertIn('private declarations',files['A.lean'])

    def simulate(self, paths, failure, *, lines=None, graph=None, edges=(), fallback=None):
        from .build_recovery import recover
        from .references import closed_removals
        universe = set(range(len(paths)))
        commands = [dict(id=i,path=f,anchors=[str(i)]) for i,f in enumerate(paths)]
        trials = []
        def attempt(ids):
            files = failure(ids)
            trials.append(dict(command_ids=sorted(ids),number=len(trials)+1,passed=files is None,
                               failed_files=files or [],errors={f:'bad '+f for f in files or []}))
            return files is None
        self.assertFalse(attempt(universe))
        result,stats,reasons = recover(
            commands,universe,lambda ids:closed_removals(ids,universe,edges),trials,attempt,
            graph or {},lines or [1]*len(paths),fallback or self.fail,reference_clusters(universe,edges))
        return result,stats,reasons,trials

    def refinement_fixture(self, remaining, failure=None):
        from .build_recovery import recover, refine_with_budget
        from .merged import ensure_final_build
        from .runtime import Runner, BudgetExceeded
        from unittest.mock import patch
        runner = Runner.__new__(Runner)
        runner.deadline = runner.phase_deadline = remaining
        runner.phase_name, runner.interrupted = 'ordinary', False
        commands = [dict(id=i, path=f) for i,f in enumerate('AAB')]
        trials = []
        def attempt(ids):
            row = dict(command_ids=sorted(ids), number=len(trials)+1, passed=False,
                       wall_seconds=40, failed_files=['A'], errors={'A':'bad A'})
            trials.append(row)
            if runner.phase_name != 'ordinary':
                self.assertGreaterEqual(remaining-runner.phase_deadline, 120+50+45)
                if failure in ('inventory', 'slow inventory'):
                    from .merged import check_trial_inventory
                    def audit():
                        if failure == 'inventory':
                            raise ValueError('unknown declaration')
                        return dict(candidate_sha256='ok')
                    runner.check = (lambda cwd: None) if failure == 'inventory' else runner.check
                    with patch('time.monotonic', side_effect=[0] + [runner.phase_deadline] * 3):
                        if not check_trial_inventory(row, True, runner, Path.cwd(), audit):
                            return None
                if failure == 'timeout':
                    with patch('time.monotonic', return_value=runner.phase_deadline):
                        runner.check(Path.cwd())
                if failure:
                    raise BudgetExceeded(failure)
                self.fail('Optional build started without sufficient time')
            row['passed'] = ids == {2}
            return row['passed']
        universe = {0,1,2}
        self.assertFalse(attempt(universe))
        with patch('time.monotonic', return_value=0):
            accepted,stats,_ = recover(
                commands,universe,set,trials,attempt,{},[1]*3,self.fail,[{0},{1},{2}],
                refine_attempt=lambda ids: refine_with_budget(
                    runner,trials,120,False,lambda:attempt(ids)))
        self.assertEqual(accepted,{2})
        self.assertEqual(stats['refinement_budget_exhausted'], failure != 'inventory')
        if failure in ('inventory', 'slow inventory'):
            self.assertFalse(trials[-1]['inventory_passed'])
            self.assertIn('unknown declaration' if failure == 'inventory' else 'time budget exhausted',
                          stats['refinement_stop'])
            if failure == 'slow inventory':
                self.assertGreater(trials[-1]['inventory_seconds'], 0)
        self.assertEqual(runner.phase_name,'ordinary')
        self.assertEqual(runner.phase_deadline,remaining)
        ensure_final_build(trials,accepted,attempt)
        self.assertTrue(trials[-1]['passed'])
        return [t['command_ids'] for t in trials]

    def test_inventory_rejection_rebuilds_passing_selection(self):
        self.assertEqual(self.refinement_fixture(600, 'inventory')[-2:], [[0,2],[2]])

    def test_inventory_elapsed_counts_toward_optional_deadline(self):
        self.assertEqual(self.refinement_fixture(600, 'slow inventory')[-2:], [[0,2],[2]])

    def test_required_inventory_rejection_and_timeout_abort(self):
        from .merged import check_trial_inventory
        from .runtime import BudgetExceeded
        from unittest.mock import Mock
        for exc in (ValueError('unexpected helper'), BudgetExceeded('time budget exhausted')):
            with self.assertRaises(type(exc)):
                check_trial_inventory({}, False, Mock(), Path.cwd(), Mock(side_effect=exc))

    def test_unexplained_helpers_put_code_back(self):
        """The check itself never changes. Only the selection does."""
        from .build_recovery import recover
        from .generated_inventory import UnexplainedChanges
        from .merged import check_trial_inventory
        from unittest.mock import Mock
        def run(needed, certain):
            commands = [dict(id=i, path='A') for i in range(8)]
            trials = []
            def attempt(ids):
                row = dict(command_ids=sorted(ids), number=len(trials)+1, passed=False, wall_seconds=1)
                trials.append(row)
                def audit():
                    if needed in ids:
                        raise UnexplainedChanges({'A': 'missing'}, {'A': {('f', '_helper')}})
                    return dict(candidate_sha256='ok')
                row['passed'] = check_trial_inventory(row, False, Mock(), Path.cwd(), audit,
                    lambda keys: ({needed}, set()) if certain else (set(), set(ids)))
                return row['passed']
            universe = set(range(8))
            self.assertFalse(attempt(universe))
            accepted, stats, reasons = recover(commands, universe, set, trials, attempt, {}, [1]*8, self.fail,
                                               [{i} for i in universe])
            self.assertEqual(accepted, universe - {needed})
            self.assertIn('hidden declaration' if certain else 'inventory', reasons[needed])
            self.assertEqual(len(trials), len({tuple(t['command_ids']) for t in trials}))
            return len(trials)
        self.assertEqual(run(5, True), 2)
        self.assertLess(run(5, False), 12)

    def test_one_build_tests_an_edit_in_every_file(self):
        from .build_recovery import recover
        # Ten files with three edits each. The first edit of each file is needed there.
        commands = [dict(id=3*f+k, path=f'F{f}') for f in range(10) for k in range(3)]
        universe, needed = {c['id'] for c in commands}, {3*f for f in range(10)}
        def run(graph):
            trials = []
            def attempt(ids):
                broken = {f'F{i//3}' for i in needed & set(ids)}
                # Lake doesn't build a file when one that it imports failed.
                failed = sorted(f for f in broken if not graph.get(f, set()) & broken)
                trials.append(dict(command_ids=sorted(ids), number=len(trials)+1, passed=not failed,
                                   wall_seconds=1, failed_files=failed, errors={f: f'bad {f}' for f in failed}))
                return not failed
            self.assertFalse(attempt(universe))
            accepted, stats, reasons = recover(commands, universe, set, trials, attempt, graph, [1]*30, self.fail,
                                               [{i} for i in sorted(universe)])
            self.assertEqual(accepted, universe - needed)
            self.assertIn('bad F4', reasons[12])
            return stats['refinement_builds']
        self.assertLessEqual(run({}), 4)
        self.assertLessEqual(run({f'F{i}': {'F0'} for i in range(1, 10)}), 8)

    def test_optional_removals_stop_at_the_time_limit(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from .build_recovery import try_optional
        commands = [dict(id=i, path=f'F{i//4}', start=i) for i in range(12)]
        optional, needed = set(range(1, 12)), {2, 5, 9}
        runner = SimpleNamespace(deadline=float('inf'), phase_deadline=float('inf'), phase=lambda *a: nullcontext())
        def run(seconds):
            # The first build failed on an edit that isn't optional, so it says nothing about the others.
            trials = [dict(command_ids=[0, 99], number=1, passed=False, wall_seconds=10, failed_files=['F0']),
                      dict(command_ids=[0], number=2, passed=True, wall_seconds=10)]
            def attempt(ids, optional=False):
                failed = sorted({f'F{i//4}' for i in needed & ids})
                trials.append(dict(command_ids=sorted(ids), number=len(trials)+1, passed=not failed, wall_seconds=10,
                                   failed_files=failed, errors={}))
                return not failed
            accepted, stats = try_optional(commands, optional, {0}, set, trials, attempt, seconds=seconds,
                                           gate_seconds=0, runner=runner, graph={})
            self.assertTrue(trials[-1]['passed'])
            self.assertEqual(trials[-1]['command_ids'], sorted(accepted))
            self.assertLessEqual(stats['wall_seconds'], seconds)
            return accepted, stats['builds']
        accepted, builds = run(300)
        self.assertEqual(accepted, set(range(12)) - needed)
        self.assertLessEqual(builds, 6)
        self.assertEqual(run(20)[1], 2)

    def test_unexplained_change_without_a_cause_still_stops(self):
        from .generated_inventory import UnexplainedChanges
        from .merged import check_trial_inventory
        from unittest.mock import Mock
        error = UnexplainedChanges({}, {'A': {('f',)}})
        with self.assertRaises(UnexplainedChanges):
            check_trial_inventory({}, False, Mock(), Path.cwd(), Mock(side_effect=error), lambda keys: (set(), set()))

    def test_finding_the_code_behind_a_helper(self):
        import json, sqlite3, zlib
        from contextlib import closing
        from .build_recovery import behind_helpers
        text = {1: 'def foo := 1', 2: 'theorem uses : True := x', 3: 'theorem big : True := y',
                4: 'theorem simp1 : a := by simp [isOdd?]', 5: 'theorem other : isOdd = 1 := z'}
        names = {1: 'foo', 2: 'uses', 3: 'big', 4: 'simp1', 5: 'other'}
        mapping = dict(records=[], commands=[dict(id=i, module='M', anchors=[n]) for i, n in names.items()])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'edges'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE declarations(id, owner, edges)')
                for name, edges in ((['big'], [['h', 'match_1']]), (['uses'], [['h', '_aux']]),
                                    (['h', '_aux'], [['h', 'match_1']])):
                    db.execute('INSERT INTO declarations VALUES (?,?,?)',
                               (json.dumps(name), 'M', zlib.compress(json.dumps(edges).encode())))
            def find(*key):
                return behind_helpers({'M': {key}}, mapping, set(names), {1: 1, 2: 1, 3: 9, 4: 1, 5: 1},
                                      text.__getitem__, path)
            self.assertEqual(find('foo', '_sparseCasesOn_1'), ({1}, set()))
            self.assertEqual(find('_private', 'M', 0, 'foo', 'match_1'), ({1}, set()))
            self.assertEqual(find('h', 'match_1'), ({2}, set()))  # through h._aux, and shorter than big
            self.assertEqual(find('List', 'isOdd?', 'eq_1'), ({4}, set()))
            self.assertEqual(find('Nat', 'gone', 'eq_1'), (set(), set(names)))
            # Lean can say which command made it. Another command may still be in the project.
            makers = {('Nat', 'gone', 'eq_1'): {5}, ('Nat', 'kept', 'eq_1'): {6}}
            def ask(key):
                return behind_helpers({'M': {key}}, mapping, set(names), {}, text.__getitem__, path, lambda module: makers)
            self.assertEqual(ask(('Nat', 'gone', 'eq_1')), ({5}, set()))
            self.assertEqual(ask(('Nat', 'kept', 'eq_1')), (set(), set(names)))
            self.assertEqual(ask(('Nat', 'gone', 'eq_1', '_aux_7')), ({5}, set()))
            # Another file had it before.
            mapping['records'].append(dict(key=['Nat', 'gone', 'eq_1'], module='N'))
            here = behind_helpers({'M': {('Nat', 'gone', 'eq_1')}}, mapping, set(names), {}, text.__getitem__, path,
                                  lambda module: makers if module == 'N' else {})
            self.assertEqual(here, ({5}, set()))

    def test_optional_refinement_reserves_rebuild_and_final_gate(self):
        self.assertEqual(self.refinement_fixture(260),[[0,1,2],[2]])

    def test_optional_timeout_rebuilds_last_passing_selection(self):
        self.assertEqual(self.refinement_fixture(600,'timeout'),[[0,1,2],[2],[0,2],[2]])

    def test_optional_refinement_keeps_other_guards_fatal(self):
        from .runtime import BudgetExceeded
        for reason in ('wall budget exhausted','SIGTERM received','aggregate RSS exceeded'):
            with self.assertRaisesRegex(BudgetExceeded, reason):
                self.refinement_fixture(600,reason)

    def test_one_failure_in_large_file(self):
        accepted,stats,reasons,trials = self.simulate(['M']*501, lambda s:['M'] if 229 in s else None)
        self.assertEqual(accepted,set(range(501))-{229})
        self.assertLess(len(trials),30)
        self.assertEqual(stats['recovered_commands'],500)
        self.assertIn('bad M',reasons[229])
        from .build_recovery import restoration_rows, restoration_markdown
        items=restoration_rows([dict(id=i,path='M',anchors=['item'+str(i)]) for i in range(501)],
                               accepted,reasons)
        text='\n'.join(restoration_markdown(items))
        self.assertIn('item229` — Build',text)
        self.assertEqual(text.count('bad M'),501)
        self.assertEqual(sum(r['status']=='kept' for r in items),1)

    def test_three_files_progress_and_line_threshold(self):
        result,stats,_,trials = self.simulate('ABCD',lambda s:next(
            ([f] for i,f in enumerate('ABC') if i in s),None),lines=[1,1,1,400])
        self.assertEqual(result,{3})
        self.assertEqual(stats['file_guided_rebuilds'],3)
        self.assertEqual(len(trials),4)

    def test_imported_failure_restores_nearest_edits_and_dependencies(self):
        from .build_recovery import import_graph
        graph=import_graph([dict(module=m,imports=list(v)) for m,v in
                            [('A','B'),('B','C'),('C','D')]],{k:k for k in 'ABCD'})
        result,stats,_,trials=self.simulate('BCD',lambda s:['A'] if 0 in s else None,
            graph=graph,edges=[dict(consumer=0,producer=2)],lines=[1,400,1])
        self.assertEqual(result,{1})
        self.assertEqual(len(trials),2)

    def test_unknown_repeated_or_eight_failures_split_narrowed_selection(self):
        for limit in (0,1,8):
            splits=[]
            def split(ids):
                splits.append(set(ids))
                return set(),{}
            def failure(ids):
                if not limit:
                    return []
                return [str(min(limit-1,min(ids)))]
            _,stats,_,_=self.simulate([str(i) for i in range(9)],failure,
                lines=[1]*8+[1000],fallback=split)
            self.assertEqual(splits,[set(range(limit,9))])
            self.assertEqual(stats['file_guided_rebuilds'],limit)

    def test_exact_one_percent_refines_on_passing_base(self):
        result,_,_,trials=self.simulate('AAB',lambda s:['A'] if 0 in s else None,lines=[1,1,198])
        self.assertEqual(result,{1,2})
        self.assertTrue(all(2 in t['command_ids'] for t in trials))

    def test_private_only_prediction_preserves_one_export_and_dependencies(self):
        from .build_recovery import module_guards, preserve_exports
        names = ['a', 'b', '_private.M.0.h']
        mapping = dict(commands=[dict(id=i, module='M', records=[i], anchors=[n])
                                 for i,n in enumerate(names)],
                       records=[dict(name=n, canonical_module='M') for n in names])
        self.assertFalse(module_guards(mapping, {'M': b'-- module\ntheorem t : True := trivial'}))
        guards = module_guards(mapping, {'M': b'/- doc -/\nmodule\n'})
        ids = {0,1,2,3}
        edges = [dict(consumer=0,producer=3)]
        self.assertEqual(preserve_exports(ids, ids, edges, guards), ids)
        self.assertEqual(preserve_exports({0,1,3}, ids, edges, guards), {1})
        self.assertEqual(preserve_exports({0,3}, ids, edges, guards), {0,3})

    def test_private_selector_requires_local_definition_and_no_overlap(self):
        from .fastmap import module_ranges
        name = '_private.M.0.helper'
        key = json.dumps(dict(c=dict(m='M',n=name)))
        data = b'private theorem helper : True := trivial\nend M\n'
        il = dict(module='M',decls={},references={key:dict(definition=[0,16,0,22])})
        groups = module_ranges(data, il, private_names={name})[0]
        self.assertEqual(len(groups), 1)
        self.assertTrue(groups[0]['private_selector'])
        self.assertEqual(data[:groups[0]['end']], data.splitlines()[0])
        self.assertFalse(module_ranges(data, il, private_names={'other'})[0])
        decorated = dict(il, references={key:dict(definition=[1,16,1,22])})
        self.assertFalse(module_ranges(b'@[simp]\n'+data, decorated, private_names={name})[0])
        il['decls']['outer'] = [0,0,0,40,0,16,0,22]
        self.assertEqual(module_ranges(data, il, private_names={name})[0][0]['anchors'], ['outer'])


    def test_final_build_restores_source_after_failed_probe(self):
        from .merged import ensure_final_build
        trials = [dict(command_ids=[1], passed=True), dict(command_ids=[1, 2], passed=False)]
        disk = {1, 2}
        def build(ids):
            disk.clear()
            disk.update(ids)
            return True
        ensure_final_build(trials, {1}, build)
        self.assertEqual(disk, {1})
        with self.assertRaisesRegex(ValueError, 'final source selection'):
            ensure_final_build(trials, {1}, lambda ids: False)
        ensure_final_build(trials[:1], {1}, lambda ids: self.fail('unnecessary rebuild'))


    def test_deletion_compacts_only_adjacent_gaps(self):
        from .core import Edit, overlay
        from .references import replay_hint_plan
        for nl in (b"\n", b"\r\n"):
            left = b"def a := 1" + nl
            right = b"def b := 2" + nl
            gone = [b"def x := 3", b"def y := 4"]
            data = nl.join([left, b"  ", b"  " + gone[0], b"", gone[1], b"", b"", right])
            edits = [Edit("M", data.index(x), data.index(x)+len(x), ()) for x in gone]
            result = overlay(data, reversed(edits))
            self.assertEqual(result, left + nl + right)
            self.assertEqual(replay_hint_plan(data, "M", edits, []), result)
            self.assertNotIn(nl*3, result)
            original = iter(data.splitlines(keepends=True))
            for line in result.splitlines(keepends=True):
                self.assertIn(line, original)
            self.assertEqual(overlay(data, []), data)
            self.assertEqual(overlay(data, [Edit("M", 0, len(left), ()), *edits]), right)
            self.assertEqual(overlay(data, [*edits, Edit("M", data.index(right), len(data), ())]), left)

    def check_untouched_blank_lines(self, kept):
        from .core import Edit, overlay
        gone = b"def gone := 1"
        source = kept + b"\n\n\n" + gone + b"\n\n\ndef last := 2\n"
        start = source.index(gone)
        edit = Edit("M", start, start + len(gone), ())
        self.assertEqual(overlay(source, [edit]), kept + b"\n\ndef last := 2\n")

    def test_a_definition_can_stay_on_its_line(self):
        from .core import Edit, overlay
        source = b"import A\n\ntheorem x : a := b\n\n-- note\n\ntheorem y : a :=\n  b\n\ndef first := 1\n\ntheorem z : a := b\n\ndef last := 2\n"
        def cut(text, line=False):
            start = source.index(text)
            return Edit("M", start, start if line else source.index(b"\n\n", start), (), line=line)
        xyz = [cut(b"theorem x"), cut(b"theorem y"), cut(b"theorem z")]
        line = lambda text, name: text[:text.index(name)].count(b"\n")
        for held in ([b"def first"], [b"def last"], [b"def first", b"def last"]):
            result = overlay(source, [*xyz, *(cut(name, line=True) for name in held)])
            self.assertNotIn(b"theorem", result)
            self.assertIn(b"-- note", result)
            for name in held:
                self.assertEqual(line(result, name), line(source, name))
        self.assertEqual(overlay(source, [cut(b"def last", line=True)]), source)
        # A longer import line can only move a definition down.
        moved = overlay(source, [Edit("M", 0, 8, (), text="import B\nimport C"), cut(b"def first", line=True)])
        self.assertEqual(line(moved, b"def first"), line(source, b"def first") + 1)

    def test_blank_gap_between_survivors(self):
        self.check_untouched_blank_lines(b"def a := 0\n\n \t\n\n\ndef b := 3")

    def test_blank_lines_in_surviving_comment(self):
        self.check_untouched_blank_lines(b"def a := 0\n/- one\n\n \t\n\n two -/")

    def test_blank_lines_in_surviving_string(self):
        self.check_untouched_blank_lines(b'def a := "one\n\n \t\n\n two"')

    def test_repeated_proofs_emit_deletion_only_patch(self):
        from .core import Edit, overlay
        from .review import PATCH_DIFF
        blocks = [f"theorem t{i} : True := by\n  trivial\n".encode() for i in range(64)]
        source = b"\n\n".join(blocks)
        edits = [Edit("M", source.index(b), source.index(b)+len(b)-1, ())
                 for b in blocks[1::2]]
        result = overlay(source, edits)
        self.assertEqual(result, b"\n".join(blocks[::2]))
        with tempfile.TemporaryDirectory() as directory:
            for name, data in (("before", source), ("after", result)):
                (Path(directory)/name).write_bytes(data)
            diff = subprocess.run(["git", "diff", "--no-index", *PATCH_DIFF, "before", "after"],
                                  cwd=directory, capture_output=True)
            self.assertEqual(diff.returncode, 1, diff.stderr)
            self.assertIn(b"@@ ", diff.stdout)
            self.assertFalse(any(line.startswith(b"+") for line in
                                 diff.stdout.split(b"@@ ", 1)[1].splitlines()))

    def test_deletion_preserves_comments_and_unrelated_whitespace(self):
        from .core import Edit, overlay
        data = b'/- keep\n\n\nthis -/\n\ndef gone := 0\n\n\n-- keep\n'
        start = data.index(b'def')
        self.assertEqual(overlay(data, [Edit("M", start, data.index(b"\n", start), ())]),
                         b'/- keep\n\n\nthis -/\n\n-- keep\n')
        inline = b'def gone := 0 -- keep\n'
        self.assertEqual(overlay(inline, [Edit("M", 0, 13, ())]), b' -- keep\n')

    def test_failed_batch_splits_only_failing_halves(self):
        from .merged import recover_failed_batches
        universe=set(range(16));calls=[]
        def attempt(ids):
            calls.append(set(ids));return 15 not in ids
        accepted,stats=recover_failed_batches(
            [[i] for i in range(16)],universe,attempt,set,lambda ids:ids,
            lambda ids:[[i] for i in sorted(ids)])
        self.assertEqual(accepted,universe-{15})
        self.assertEqual(calls[0],set(range(8)))
        self.assertNotIn(universe,calls)  # initial failed batch is not rebuilt
        self.assertTrue(stats['avoided_identical_parent_rebuilds'])
        # A passing half is accepted as a half, never retried at its leaves.
        self.assertNotIn({0},calls)

    def test_failed_module_refines_only_at_the_leaf(self):
        from .merged import recover_failed_batches
        calls=[]
        def attempt(ids):
            calls.append(set(ids));return 3 not in ids
        accepted,stats=recover_failed_batches(
            [[0,1,2,3]],set(range(4)),attempt,set,lambda ids:ids,
            lambda ids:[[i] for i in sorted(ids)])
        self.assertEqual(accepted,{0,1,2})
        self.assertEqual(calls[0],{0,1})
        self.assertEqual(stats['refined_failed_leaves'],2)

    def test_compiler_attributes_require_exact_lean_declaration_and_ranges(self):
        from .decorated import certify
        import copy, hashlib
        raw=b'@[inline] def unused : Nat := 0\n'
        c=dict(id=0,module='M',start=0,end=len(raw),source_sha256=hashlib.sha256(raw).hexdigest())
        row=dict(id=0,parsed=True,nodes=[
            dict(kind='Lean.Parser.Command.declaration',start=0,end=len(raw.rstrip())),
            dict(kind='Lean.Parser.Command.definition',start=10,end=len(raw.rstrip())),
            dict(kind='Lean.Parser.Term.attributes',start=0,end=9)])
        self.assertTrue(certify(c,raw,row))
        for mutate in [lambda r:r.update(parsed=False),lambda r:r.update(id=1),
                       lambda r:r['nodes'][0].update(start=1),
                       lambda r:r['nodes'].append(copy.deepcopy(r['nodes'][0])),
                       lambda r:r['nodes'][1].update(kind='Lean.Parser.Command.instance'),
                       lambda r:r['nodes'][2].update(end=8),
                       lambda r:r.update(nodes=r['nodes'][:2])]:
            bad=copy.deepcopy(row);mutate(bad)
            self.assertFalse(certify(c,raw,bad))
        with self.assertRaisesRegex(ValueError,'source differs'):
            certify(c,raw+b' ',row)

    def test_compiler_attribute_doc_comment_needs_native_doc_extent(self):
        from .decorated import certify
        import hashlib, copy
        prefix=b'/-- A documented definition. --/\n'
        raw=prefix+b'@[inline] def unused : Nat := 0\n';a=len(prefix)
        c=dict(id=0,start=0,end=len(raw),source_sha256=hashlib.sha256(raw).hexdigest())
        row=dict(id=0,parsed=True,nodes=[
            dict(kind='Lean.Parser.Command.declaration',start=0,end=len(raw.rstrip())),
            dict(kind='Lean.Parser.Command.docComment',start=0,end=a-1),
            dict(kind='Lean.Parser.Command.definition',start=a+10,end=len(raw.rstrip())),
            dict(kind='Lean.Parser.Term.attributes',start=a,end=a+9)])
        self.assertTrue(certify(c,raw,row))
        for mutate in [lambda r:r['nodes'].pop(1),
                       lambda r:r['nodes'][1].update(start=1),
                       lambda r:r['nodes'][1].update(end=a+1)]:
            bad=copy.deepcopy(row);mutate(bad);self.assertFalse(certify(c,raw,bad))

    def test_compiler_attribute_shortlist_does_not_lift_registered_or_cone_protections(self):
        from .decorated import potential
        import copy
        c=dict(id=0,bucket='syntax_attribute_scoped_initialize',attribute_or_wrapper=True,
               records=[0],cone_keys=[])
        m=dict(commands=[c],records=[dict(in_cone=False,already_removed=False)])
        self.assertEqual(potential(m),{0})
        for key,value in [('attribute_reference',True),('invalid_metadata',True),
                          ('deriving',True),('cone_keys',[['live']]),('bucket','instance')]:
            bad=copy.deepcopy(m);bad['commands'][0][key]=value
            self.assertFalse(potential(bad))
        for key in ['in_cone','already_removed']:
            bad=copy.deepcopy(m);bad['records'][0][key]=True
            self.assertFalse(potential(bad))

    def test_compiler_attribute_promotion_still_obeys_all_retained_references(self):
        from .decorated import promote, potential
        import hashlib
        for attr,allowed in [('inline',True),('expose',True),('specialize',True),
                             ('inline, expose',True),('csimp',False),('simp',False),
                             ('extern "x"',False),('local inline',False),
                             ('specialize n',False),('custom',False)]:
            raw=('@['+attr+'] def unused : Nat := 0\n').encode();end=len(('@['+attr+']').encode())
            c=dict(id=0,module='M',start=0,end=len(raw),source_sha256=hashlib.sha256(raw).hexdigest(),
                   records=[0],cone_keys=[],aliases=['M'],attribute_or_wrapper=True,
                   bucket='syntax_attribute_scoped_initialize',reason='blanket protection')
            m=dict(commands=[c],records=[dict(in_cone=False,already_removed=False,key=['unused'])],edits=[])
            row=dict(id=0,parsed=True,nodes=[
                dict(kind='Lean.Parser.Command.declaration',start=0,end=len(raw.rstrip())),
                dict(kind='Lean.Parser.Command.definition',start=end+1,end=len(raw.rstrip())),
                dict(kind='Lean.Parser.Term.attributes',start=0,end=end)])
            result=promote(m,{'M':raw},{0:row},potential(m))
            self.assertEqual(result['parser_certified'],[0] if allowed else [],attr)
            if allowed:
                self.assertEqual(len(m['edits']),1)
                self.assertEqual(candidate_ids(m,{'references':[]})[0],{0})
                for kind in ['source','compiled_term','unresolved_lexical_reference']:
                    self.assertFalse(candidate_ids(m,{'references':[dict(consumer=None,producer=0,kind=kind)]})[0])
            else:self.assertFalse(m['edits'])

    def test_inventory_analysis_cache_binds_source_dependency_artifacts_and_gate(self):
        from .compiled_cache import save,load
        from unittest.mock import Mock
        import shutil
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);root=base/'after';root.mkdir();out=base/'records';out.mkdir()
            (root/'M.lean').write_text('def x := 0\n')
            art=root/'.lake/build/lib/lean/M.olean';art.parent.mkdir(parents=True);art.write_bytes(b'root artifact')
            dependency=root/'.lake/packages/P/.lake/build/lib/lean/P.olean';dependency.parent.mkdir(parents=True);dependency.write_bytes(b'dependency')
            (out/'gate.json').write_text('{"passed": true}')
            index=[dict(module='M',declarations=[dict(key=['x'])])];runner=Mock()
            save(root,index,out,runner)
            candidate=base/'candidate';shutil.copytree(root,candidate)
            self.assertEqual(load(candidate,root,out,runner),index)
            changed=candidate/dependency.relative_to(root);changed.write_bytes(b'changed dependency')
            self.assertIsNone(load(candidate,root,out,runner))
            changed.write_bytes(dependency.read_bytes());(candidate/'M.lean').write_text('def x := 1\n')
            self.assertIsNone(load(candidate,root,out,runner))
            (candidate/'M.lean').write_bytes((root/'M.lean').read_bytes())
            (out/'gate.json').write_text('{"passed": false}')
            with self.assertRaisesRegex(ValueError,'cache evidence changed'):load(candidate,root,out,runner)

    def test_parser_scopes_come_from_source_prefix_not_comments_or_wrappers(self):
        from .reference_syntax import parser_scopes
        source=b'-- open Forged\nopen scoped A B.C\nopen MeasureTheory\nnamespace N\nopen Inline in\ndef x := 0\nopen Future\n'
        self.assertEqual(parser_scopes(source,source.index(b'def x')),['A','B.C','MeasureTheory','N'])

    def test_missing_where_range_requires_exact_local_definition_and_parent(self):
        from .fastmap import classify
        source=b'def parent : Nat := go where\n  pop : Nat := 0\n  go : Nat := pop\n'
        name='_private.M.0.parent.pop'
        index=[dict(module='M',imports=[],declarations=[
            dict(name='parent',key=['parent']),
            dict(name=name,key=['_private','M',0,'parent','pop'])])]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'M.lean';path.write_bytes(source)
            artifact=root/'.lake/build/lib/lean/M.ilean';artifact.parent.mkdir(parents=True)
            raw=dict(version=5,module='M',directImports=[],
                decls=dict(parent=[0,0,2,15,0,4,0,10]),references={
                    json.dumps(dict(c=dict(m='M',n=name))):
                        dict(definition=[1,2,1,5,'parent'],usages=[[2,14,2,17,'parent']])})
            # Use a valid use coordinate inside the enclosing command.
            raw['decls']['parent'][3]=len(source.decode().splitlines()[2])
            artifact.write_text(json.dumps(raw))
            def mapped(cone=(),**kwargs):
                return classify(index,cone,dict(M=source),dict(M=path),root,**kwargs)
            legacy=mapped()
            self.assertIsNone(legacy['records'][1]['command_id'])
            exact=mapped(reference_definitions=True)
            self.assertEqual(exact['records'][1]['command_id'],0)
            self.assertIn(name,exact['commands'][0]['anchors'])
            self.assertIn(tuple(index[0]['declarations'][1]['key']),exact['edits'][0]['keys'])
            self.assertEqual(len(exact['reference_definition_anchors']),1)
            retained=mapped([index[0]['declarations'][1]['key']],reference_definitions=True)
            self.assertEqual(retained['edits'],[])
            self.assertEqual(retained['commands'][0]['bucket'],'generated_helper_of_in_cone_command')
            reference=next(iter(raw['references'].values()))
            for loc in [[1,2,1,5,'forged'],[0,0,0,3,'parent'],[3,0,3,3,'parent']]:
                reference['definition']=loc;artifact.write_text(json.dumps(raw))
                self.assertIsNone(mapped(reference_definitions=True)['records'][1]['command_id'])
            reference['definition']=[1,2,1,5,'parent']
            raw['references']={json.dumps(dict(c=dict(m='Foreign',n=name))):reference}
            artifact.write_text(json.dumps(raw))
            self.assertIsNone(mapped(reference_definitions=True)['records'][1]['command_id'])

    def test_explicit_baseline_is_protected_before_any_state_write(self):
        from .v01 import Pipeline
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'baseline';base.mkdir();work=base/'work';work.mkdir()
            with self.assertRaisesRegex(ValueError,'Retained baseline'):
                Pipeline(Namespace(project='https://example.invalid/repo.git@abcd1234',
                    out=work/'result',baseline_from=base))
            self.assertEqual(list(work.iterdir()),[])

    def test_local_compiled_reader_does_not_stream_external_package_and_checks_inventory(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);index=[dict(module='M',imports=['Foreign'],declarations=[dict(key=['a']),dict(key=['b'])])]
            mapping=dict(records=[dict(module='M',key=['a'],command_id=1),dict(module='M',key=['b'],command_id=2)])
            rows=[dict(module='M',imports=['Foreign'],count=2),dict(key=['a'],edges=[],kind='other',typeHash=1),
                  dict(key=['b'],edges=[['a']],kind='theorem',typeHash=2),dict(complete='M')]
            def run(step,argv,cwd):
                self.assertEqual(json.loads(Path(argv[-2]).read_text())['indexed'],['Foreign'])
                Path(argv[-1]).write_text(''.join(json.dumps(r)+'\n' for r in rows))
                return dict(step=step,exit_code=0)
            adapter=Mock();adapter.runner.run=run;adapter.compile_stream_reader.return_value=Path('reader')
            edges,receipt=local_compiled_edges(adapter,root,index,mapping,root)
            self.assertEqual([(e['producer'],e['consumer']) for e in edges],[(1,2)])
            self.assertFalse(receipt['external_data_read'])
    def test_stock_batched_replay_requires_and_records_every_required_module(self):
        from .adapter import Lean434
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={m:root/(m+'.lean') for m in ['A','A.B']}
            for p in paths.values():p.write_text('')
            runner=Mock(evidence=root,peak_footprint_bytes=11*2**30,rss_limit_kib=36*2**20);adapter=Lean434(runner,None,['t'],'kernel')
            adapter.kernel_batch=True
            (root/'replay.log').write_text('replaying A\nreplaying A.B\n')
            adapter.run=Mock(return_value=dict(log='replay.log',exit_code=0,
                wall_seconds=1,peak_rss_bytes=2**30,command_peak_memory_footprint_bytes=10*2**30))
            _,rows=adapter.kernel_replay(root,dict(t='A.B'),paths)
            self.assertEqual(adapter.run.call_args.args,
                (root,'kernel-replay','env','env','LEAN_NUM_THREADS=1','leanchecker','-v','A'))
            self.assertEqual(adapter.run.call_args_list[0].args,
                (root,'kernel-replay-pilot','env','env','LEAN_NUM_THREADS=1','leanchecker','-v','A.B'))
            self.assertLess(rows[0]['parallelism']['projected_footprint_bytes'],24*2**30)
            self.assertEqual(rows[0]['checked_modules'],['A','A.B'])
            (root/'replay.log').write_text('replaying A\n')
            with self.assertRaisesRegex(ValueError,'omitted required module'):
                adapter.kernel_replay(root,dict(t='A.B'),paths)

    def test_replay_names_each_module_once(self):
        from .adapter import covering_prefixes
        self.assertEqual(covering_prefixes(['A','A.B','A.B.C','AB','D.E','D.E.F','D.G']),['A','AB','D.E','D.G'])
        self.assertEqual(covering_prefixes(['A.B']),['A.B'])

    def test_replay_checks_one_large_module_once(self):
        from .adapter import Lean434
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={m:root/(m+'.lean') for m in ['A','A.B','A.C']}
            for p in paths.values():p.write_text('')
            compiled=root/'.lake/build/lib/lean';(compiled/'A').mkdir(parents=True)
            sizes={'A':10,'A/B':600,'A/C':500}
            for name,size in sizes.items():(compiled/(name+'.olean')).write_bytes(b'x'*size)
            runner=Mock(evidence=root,peak_footprint_bytes=0,rss_limit_kib=36*2**20)
            adapter=Lean434(runner,None,['t'],'kernel');adapter.kernel_batch=True;adapter.kernel_max_workers=4
            (root/'replay.log').write_text('replaying A\nreplaying A.B\nreplaying A.C\n')
            adapter.run=Mock(return_value=dict(log='replay.log',exit_code=0,
                wall_seconds=1,peak_rss_bytes=2**30,command_peak_memory_footprint_bytes=2**30))
            _,rows=adapter.kernel_replay(root,dict(t='A.B'),paths)
            self.assertEqual([c.args[1:] for c in adapter.run.call_args_list],
                [('kernel-replay','env','env','LEAN_NUM_THREADS=1','leanchecker','-v','A')])
            self.assertEqual((rows[0]['parallelism']['workers'],rows[0]['pilots']),(1,[]))
            # Two halves are worth more workers, so their memory is measured.
            (compiled/'A/C.olean').write_bytes(b'x'*700);(compiled/'A/B.olean').write_bytes(b'x'*690);(compiled/'A.olean').write_bytes(b'x'*30)
            adapter.run.reset_mock();adapter.separate_replays=Mock(return_value=[{}])
            adapter.kernel_replay(root,dict(t='A.B'),paths)
            self.assertIn('kernel-replay-pilot',[c.args[1] for c in adapter.run.call_args_list])
            adapter.separate_replays.assert_called_once_with(root,['A','A.B','A.C'],3)
            (compiled/'A/B.olean').write_bytes(b'x'*9000);(root/'replay.log').write_text('replaying A\n')
            with self.assertRaisesRegex(ValueError,'omitted required module'):
                adapter.kernel_replay(root,dict(t='A.B'),paths)

    def test_replay_workers_follow_jobs_unless_idle_awareness_is_on(self):
        from .adapter import Lean433
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'A.lean').write_text('')
            adapter=Lean433.__new__(Lean433);adapter.kernel_batch=True;adapter.fresh_kernel_replay=False
            adapter.evidence=root;adapter.serial=0
            adapter.runner=Mock(peak_footprint_bytes=2**30,rss_limit_kib=96*2**20)
            (root/'replay.log').write_text('replaying A\n')
            adapter.run=Mock(return_value=dict(log='replay.log',exit_code=0,
                wall_seconds=1,peak_rss_bytes=2**30,command_peak_memory_footprint_bytes=2**30))
            for jobs,idle_aware,idle,expected in [(12,'',0,12),(1,'',0,1),(12,'1',1000,5),(12,'1',0,1),(1,'1',1000,1)]:
                with self.subTest(jobs=jobs,idle_aware=idle_aware,idle=idle):
                    adapter.kernel_max_workers=jobs
                    with patch.dict(os.environ,{'PROOF_REDUCER_IDLE_AWARE':idle_aware}), \
                            patch('stage1.worker_policy.os.cpu_count',return_value=16), \
                            patch('stage1.worker_policy.sample_idle',return_value=idle):
                        _,rows=adapter.kernel_replay(root,dict(t='A'),{'A':root/'A.lean'})
                    self.assertEqual(rows[0]['parallelism']['workers'],expected)
                    self.assertEqual(rows[0]['parallelism']['requested_maximum_workers'],jobs)
                    self.assertIn(f'LEAN_NUM_THREADS={expected}',adapter.run.call_args.args)

    def test_replay_worker_admission_refuses_unmeasured_or_oversized_worker(self):
        from .replay_budget import choose_workers
        for samples in [[],[0],[36*2**30]]:
            with self.assertRaises(ValueError):choose_workers(samples,0,5)
        # One large worker that still fits the budget runs alone.
        self.assertEqual(choose_workers([25*2**30],0,5)['workers'],1)
        self.assertEqual(choose_workers([10*2**30],11*2**30,5)['workers'],1)
        self.assertEqual(choose_workers([2**30],2**30,1)['workers'],1)

    def test_replay_admission_uses_current_samples_after_build_memory_is_released(self):
        from .replay_budget import choose_workers
        samples=[930_000_000,600_000_000]
        decision=choose_workers(samples,11*2**30,5)
        self.assertEqual(decision['workers'],5)
        self.assertEqual(decision['observed_pipeline_peak_bytes'],11*2**30)
        self.assertLess(decision['projected_footprint_bytes'],24*2**30)
        self.assertEqual(choose_workers(samples,11*2**30,1)['workers'],1)
        # A larger actual replay sample still reduces concurrency.
        self.assertEqual(choose_workers([8*2**30],0,5)['workers'],2)
        # The worker count follows the memory budget in both directions.
        self.assertEqual(choose_workers([2*2**30],0,32,166*2**30)['workers'],32)
        self.assertEqual(choose_workers([8*2**30],0,32,166*2**30)['workers'],11)
        self.assertEqual(choose_workers([2*2**30],0,5,10*2**30)['workers'],2)

    def test_artifact_hashing_preserves_the_requested_checkpoint_phase_name(self):
        from .v01 import Pipeline
        with tempfile.TemporaryDirectory() as d:
            pipeline=Pipeline.__new__(Pipeline);pipeline.state=Path(d)
            (pipeline.state/'evidence').mkdir();(pipeline.state/'passes').mkdir()
            pipeline.checkpoint=dict(passes={},attempts={});pipeline.save=lambda *a,**k:None
            def action(out):
                out.mkdir();(out/'mapping.json.gz').write_bytes(b'bound mapping');return out
            result=pipeline.phase('emit',action)
            self.assertEqual(set(pipeline.checkpoint['passes']),{'emit'})
            self.assertIn(str(result/'mapping.json.gz'),pipeline.checkpoint['passes']['emit']['artifacts'])

    def test_reference_cycle_is_an_indivisible_bisection_unit(self):
        edges=[dict(producer=1,consumer=2),dict(producer=2,consumer=1),
               dict(producer=2,consumer=3),dict(producer=4,consumer=5)]
        clusters=reference_clusters({1,2,3,4,5},edges)
        self.assertIn({1,2},clusters)
        self.assertEqual(set().union(*clusters),{1,2,3,4,5})
        self.assertEqual(sum(map(len,clusters)),5)

    def test_paged_memory_is_stopped_even_when_rss_is_small(self):
        from unittest.mock import patch
        from .runtime import Runner,BudgetExceeded
        with tempfile.TemporaryDirectory() as d:
            runner=Runner(Path(d),60);runner.footprint_limit_bytes=30*2**30
            with patch('stage1.runtime.sys.platform','darwin'),\
                 patch('stage1.runtime.process_tree_rss',return_value=1024),\
                 patch('stage1.runtime.darwin_footprint',return_value=31*2**30):
                with self.assertRaisesRegex(BudgetExceeded,'footprint exceeded'):
                    runner.check(Path(d))
            self.assertEqual(runner.peak_footprint_bytes,31*2**30)
    def test_compiled_consumer_outside_target_cone_is_still_an_anchor(self):
        mapping=dict(commands=[dict(id=i,bucket='deletable',records=[i],cone_keys=[]) for i in [1,2]])
        refs=dict(references=[])
        selected,_=candidate_ids(mapping,refs,[dict(producer=1,consumer=99),dict(producer=2,consumer=1)])
        self.assertEqual(selected,set())
        selected,_=candidate_ids(mapping,refs,[dict(producer=1,consumer=2),dict(producer=2,consumer=1)])
        self.assertEqual(selected,{1,2})

    def test_instance_or_cone_owner_never_becomes_eligible(self):
        m=dict(commands=[dict(id=1,bucket='instance',records=[1],cone_keys=[]),
                         dict(id=2,bucket='deletable',records=[2],cone_keys=[['target']])])
        self.assertEqual(candidate_ids(m,dict(references=[]))[0],set())

    def test_compiled_record_with_unknown_source_owner_retains_its_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            dbpath=Path(d)/'compiled.sqlite'
            with closing(sqlite3.connect(dbpath)) as db:
                db.execute('CREATE TABLE declarations(id TEXT, owner TEXT, edges TEXT)')
                db.execute('INSERT INTO declarations VALUES (?,?,?)',('["helper"]','M','[["dead"]]'))
                db.commit()
            m=dict(records=[dict(key=['helper'],module='M',command_id=None),
                            dict(key=['dead'],module='M',command_id=1)])
            edges=compiled_edges(m,dbpath)
            self.assertEqual(len(edges),1)
            self.assertEqual((edges[0]['producer'],edges[0]['consumer']),(1,None))

    def test_trim_default_selects_merged_and_slow_is_explicit(self):
        from unittest.mock import patch
        from .v01 import main
        for flags,expected in [([],True),(['--merged'],True),(['--slow'],False)]:
            with self.subTest(flags=flags),patch('stage1.v01.Pipeline') as pipeline:
                self.assertEqual(main(['trim','input','--target','t','--out','result',*flags]),0)
                self.assertEqual(pipeline.call_args.args[0].merged,expected)
        # Full report behaviour remains unchanged; --fast is still analysis only.
        with patch('stage1.v01.Pipeline') as pipeline:
            self.assertEqual(main(['report','input','--target','t','--out','result']),0)
            self.assertFalse(pipeline.call_args.args[0].merged)

    def test_cli_preserves_slow_and_requires_fast_report_to_be_analysis_only(self):
        from unittest.mock import patch
        from .v01 import main
        with patch('stage1.v01.Pipeline') as p:
            self.assertEqual(main(['trim','input','--target','t','--out','result','--slow']),0)
            self.assertTrue(p.call_args.args[0].slow)
        with patch('stage1.v01.Pipeline') as p:
            with tempfile.TemporaryDirectory() as source:
                self.assertEqual(main(['report',source,'--target','t','--out','result','--fast']),0)
            self.assertTrue(p.call_args.args[0].fast)

    def test_fast_analysis_refuses_missing_artifacts_and_dependencies_before_lake(self):
        from .v01 import compiled_input_ready
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaisesRegex(ValueError,'locally compiled'):compiled_input_ready(root)
            art=root/'.lake/build/lib/lean/M.olean';art.parent.mkdir(parents=True);art.write_bytes(b'compiled')
            (root/'lake-manifest.json').write_text(json.dumps(dict(packages=[dict(name='Missing',type='git')])))
            with self.assertRaisesRegex(ValueError,'will not fetch missing dependency Missing'):
                compiled_input_ready(root)
            (root/'.lake/packages/Missing').mkdir(parents=True)
            compiled_input_ready(root)

    def test_compiled_local_binder_is_not_a_reference_to_unrelated_private_go(self):
        from .references import graph
        from .runtime import sha
        text=b'def kept := let rec go := 0; go\ndef unused := let rec go := 0; go\n'
        boundary=text.index(b'\n')+1
        commands=[dict(id=i,module='M',aliases=['M'],path='M.lean',start=a,end=b,
                       anchors=[name],records=[i],cone_keys=[],kind='def',bucket='deletable')
                  for i,(name,a,b) in enumerate([('kept',0,boundary),('unused',boundary,len(text))])]
        commands[0]['bucket']='generated_helper_of_in_cone_command'
        records=[dict(command_id=0,module='M',name='kept',key=['kept']),
                 dict(command_id=1,module='M',name='_private.M.0.unused.go',key=['_private','M',0,'unused','go']),
                 dict(command_id=None,module='M',name='_private.M.0.kept.go',key=['_private','M',0,'kept','go'])]
        definition=text.index(b'go')
        use=text.index(b'go',definition+2)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'.lake/build/lib/lean/M.ilean';p.parent.mkdir(parents=True)
            raw=dict(version=5,module='M',decls={},directImports=[],references={
                json.dumps(dict(c=dict(m='M',n='_private.M.0.kept.go'))):
                    dict(definition=[0,definition,0,definition+2,'kept'],usages=[[0,use,0,use+2]])})
            p.write_text(json.dumps(raw))
            mapping=dict(commands=commands,records=records,edits=[dict(module='M',start=boundary,end=len(text))],
                         ilean_evidence=dict(M=dict(sha256=sha(p))))
            value=graph(mapping,dict(M=text),dict(M=root/'M.lean'),root)
            self.assertEqual(value['classes']['A']['commands'],1)
            # Unknown macro/elaboration spelling is still a surviving anchor.
            value=graph(mapping,dict(M=text+b'macro_use (x).go\n'),dict(M=root/'M.lean'),root)
            self.assertEqual(value['classes']['C']['commands'],1)
            # A forged enclosing-owner name does not authorize a binder exemption.
            next(iter(raw['references'].values()))['definition'][4]='different'
            p.write_text(json.dumps(raw));mapping['ilean_evidence']['M']['sha256']=sha(p)
            records[2]['command_id']=None
            value=graph(mapping,dict(M=text),dict(M=root/'M.lean'),root)
            self.assertEqual(value['classes']['C']['commands'],1)


@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1','opt-in native merged pipeline')
class NativeMergedTests(unittest.TestCase):
    def test_two_comparator_configs_and_extra_target_through_patch_gate(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='multi-challenge-')).resolve()
        source, patches, out = root/'input', root/'patches', root/'out'
        source.mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n')
        (source/'lakefile.toml').write_text('name="Fixture"\ndefaultTargets=["Fixture"]\n'
            '[[lean_lib]]\nname="Fixture"\n[[lean_lib]]\nname="Challenge"\n')
        (source/'Fixture').mkdir()
        (source/'Challenge').mkdir()
        (source/'Fixture.lean').write_text('import Fixture.A\nimport Fixture.B\n'
            'theorem extra : True := .intro\ntheorem unusedRoot : True := .intro\n')
        for letter, stub, suffix in [('A','Challenge',''), ('B','Challenge.XiPrime','-xiprime')]:
            shared = f'def value{letter} : Nat := 1\n'
            claim = f'theorem result{letter} : value{letter} = 1 := '
            (source/'Fixture'/f'{letter}.lean').write_text(shared+claim+'rfl\n')
            (source/(stub.replace('.', '/')+'.lean')).write_text(shared+claim+'by sorry\n')
            (source/f'comparator{suffix}.json').write_text(json.dumps(dict(
                challenge_module=stub, solution_module='Fixture.'+letter,
                theorem_names=['result'+letter], definition_names=[], permitted_axioms=[])))
        (source/'.gitignore').write_text('.lake/\n')
        for cmd in (['lake','update'], ['git','init','-q'], ['git','add','.'],
                    ['git','-c','user.name=Fixture','-c','user.email=test@example.org','commit','-qm','input']):
            subprocess.run(cmd, cwd=source, check=True)
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
            '--target','resultA','--target','resultB','--target','extra','--merged',
            '--profile','extract','--emit-patches',str(patches),'--jobs','1','--out',str(out)],
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assert_fresh_gates(out, patches=True)
        self.assertNotIn('unusedRoot', (out/'Fixture.lean').read_text())
        for path in ['Challenge.lean','Challenge/XiPrime.lean']:
            self.assertEqual((source/path).read_bytes(), (out/path).read_bytes())
        checkpoint = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
        for phase in ['merged-candidate','patches']:
            gate = json.loads((Path(checkpoint['passes'][phase]['path'])/'gate.json').read_text())
            self.assertTrue(gate['passed'] and gate['dependency_identity']['passed'])
            self.assertEqual(gate['exact_statement_diff'], 'pass')
            self.assertEqual({n:r['module'] for n,r in gate['statements'].items()},
                             dict(resultA='Fixture.A', resultB='Fixture.B', extra='Fixture'))

    def test_unrelated_modules_may_reuse_a_name_beside_a_challenge(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='reused-name-')).resolve()
        source, out = root/'input', root/'out'
        (source/'App').mkdir(parents=True)
        spare = ('def spare : Nat → Nat\n  | 0 => 1\n  | n + 1 => spare n + n\n'
                 'theorem spare_zero : spare 0 = 1 := by simp [spare]\n')
        for path, text in {
                'lean-toolchain': os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n',
                'lakefile.toml': 'name="app"\ndefaultTargets=["App"]\n[[lean_lib]]\nname="App"\nglobs=["App.+"]\n'
                                 '[[lean_lib]]\nname="Challenge"\n',
                'comparator.json': json.dumps(dict(challenge_module='Challenge', solution_module='App.Main',
                    theorem_names=['target'], definition_names=[], permitted_axioms=[])),
                # The challenge repeats definitions that the solution can lose.
                'Challenge.lean': spare + 'theorem target : 1 + 1 = 2 := by sorry\n',
                'App/Main.lean': 'theorem unused : True := .intro\n' + spare + 'theorem target : 1 + 1 = 2 := rfl\n',
                'App/Side.lean': 'theorem side : True := .intro\ntheorem spareSide : True := .intro\n',
                # Nothing imports these two together, so Lean accepts both.
                'App/X.lean': 'def reused : Nat := 1\n',
                'App/Y.lean': 'def reused : Nat := 2\n'}.items():
            (source/path).write_text(text)
        subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--target','side',
            '--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        for name in ('unused', 'spare'):
            self.assertNotIn(name, (out/'App/Main.lean').read_text())
        self.assertIn('spare', (out/'Challenge.lean').read_text())
        self.assertNotIn('spareSide', (out/'App/Side.lean').read_text())
        # Neither target imports the other. Each gate still checks them once, together.
        from .adapter import replays_fresh
        passes = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())['passes']
        for phase in ('baseline', 'merged-candidate'):
            gate = json.loads((Path(passes[phase]['path'])/'gate.json').read_text())
            if replays_fresh(gate['versions']['pin']):
                row = gate['kernel_replay'][-1]
                self.assertEqual([t['module'] for t in row['targets']], ['App.Main', 'App.Side'])
            else:
                row, = gate['kernel_replay']
                self.assertEqual(row['targets'], ['side', 'target'])

    def app_with_shared_theorem(self):
        from .adapter import PIN
        root = Path(tempfile.mkdtemp(prefix='replay-ways-')).resolve()
        source = root/'input'
        (source/'App').mkdir(parents=True)
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN', PIN)+'\n')
        (source/'lakefile.toml').write_text('name="App"\ndefaultTargets=["App"]\n[[lean_lib]]\nname="App"\n')
        # Both files declare the same theorem with a different proof. Lean keeps one.
        (source/'App/A.lean').write_text('theorem twice : True := trivial\ntheorem a : True := twice\n')
        (source/'App/B.lean').write_text('theorem twice : True := id trivial\ntheorem b : True := twice\ntheorem spare : True := .intro\n')
        (source/'App.lean').write_text('import App.A\nimport App.B\ntheorem target : True ∧ True := ⟨a, b⟩\n')
        (source/'.gitignore').write_text('.lake/\n')
        for cmd in (['lake','update'], ['git','init','-q'], ['git','add','.'],
                    ['git','-c','user.name=Fixture','-c','user.email=test@example.org','commit','-qm','input']):
            subprocess.run(cmd, cwd=source, check=True)
        return root, source

    def trimmed_app_replays(self, root, source, *start, jobs):
        """Trim the project and return the replays of the original and the result."""
        from .adapter import require_fresh_coverage
        out = root/'out'
        run = subprocess.run([sys.executable,'-B',*start,'trim',str(source),'--target','target','--jobs',jobs,'--out',str(out)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assertNotIn('spare', (out/'App/B.lean').read_text())
        passes = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())['passes']
        for phase in ('baseline', 'merged-candidate'):
            gate = json.loads((Path(passes[phase]['path'])/'gate.json').read_text())
            require_fresh_coverage(gate, gate['versions']['pin'], ['target'])
            yield gate['kernel_replay']

    def exports_only(self):
        from .adapter import PIN, replays_fresh
        return not replays_fresh(os.getenv('STAGE1_FIXTURE_PIN', PIN))

    def test_one_replay_of_a_whole_project(self):
        from .adapter import COMBINED
        start = ('import runpy; from stage1 import replay_budget; replay_budget.SHARE = 0; '
                 'runpy.run_module("stage1.v01", run_name="__main__")')
        for rows in self.trimmed_app_replays(*self.app_with_shared_theorem(), '-c', start, jobs='1'):
            if self.exports_only():  # These versions check an export of the target.
                self.assertEqual([row['targets'] for row in rows], [['target']])
                continue
            together, apart = rows
            self.assertEqual(together['module'], COMBINED)
            self.assertLessEqual({'App', 'App.A', 'App.B'}, set(together['combines']))
            self.assertEqual(len(apart['modules']), 1)
            self.assertIn(apart['modules'][0], ('App.A', 'App.B'))
            self.assertEqual(apart['checked_modules'], apart['modules'])

    def test_project_modules_replay_in_several_processes(self):
        for rows in self.trimmed_app_replays(*self.app_with_shared_theorem(), '-m', V01, jobs='2'):
            if self.exports_only():
                self.assertEqual([row['targets'] for row in rows], [['target']])
                continue
            own = [row for row in rows if 'processes' in row]
            self.assertEqual(len(own), 2)
            self.assertLessEqual({'App', 'App.A', 'App.B'}, {m for row in own for m in row['checked_modules']})
            # `leanchecker App` would also replay App.A and App.B.
            self.assertIn('App', {m for row in own for m in row['renamed']})

    def test_leftover_files_and_line_numbers(self):
        # `leanchecker App.A` also replays App.A.Old if its compiled file is still there.
        # `unreachable!` stores its line number, so `pick` changes if it moves.
        root, source = self.app_with_shared_theorem()
        (source/'App/B.lean').write_text('theorem b : True := trivial\ntheorem spare : True := b\n')
        (source/'App/A').mkdir()
        (source/'App/A/Old.lean').write_text('import App.B\nimport App.A\ntheorem old : True := spare\n')
        (source/'App.lean').write_text(
            'import App.A\nimport App.B\nimport App.A.Old\n\ntheorem first : True :=\n  old\n\n'
            'def pick (n : Nat) : Nat := if n = 0 then 1 else unreachable!\n\ntheorem second : pick 0 = 1 := rfl\n'
            'theorem target : (True ∧ True) ∧ pick 0 = 1 := ⟨⟨a, b⟩, rfl⟩\n')
        for command in (['git','add','.'], ['git','-c','user.name=Fixture','-c','user.email=test@example.org','commit','-qm','old'],
                        ['lake','build']):
            subprocess.run(command, cwd=source, check=True, capture_output=True)
        for quick in ([], ['--quick']):
            out = root/('quick' if quick else 'full')
            run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--jobs','1',
                                  *quick,'--out',str(out)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertFalse((out/'App/A/Old.lean').exists())
            self.assertNotIn('spare', (out/'App/B.lean').read_text())
            result = (out/'App.lean').read_text()
            self.assertNotIn('first', result)
            self.assertNotIn('second', result)
            self.assertIn('def pick', result.splitlines()[7])

    def assert_fresh_gates(self, out, patches=False, earlier_run=False):
        from .adapter import DEPENDENCIES, RECORDED, replays_fresh, require_fresh_coverage
        checkpoint = json.loads((out.parent/(out.name+'.proof-reducer')/'checkpoint.json').read_text())
        phases = ['baseline', 'merged-candidate'] + (['patches'] if patches else [])
        for phase in phases:
            gate = json.loads((Path(checkpoint['passes'][phase]['path'])/'gate.json').read_text())
            self.assertTrue(gate['passed'])
            identity = gate.get('dependency_identity')
            if phase == 'baseline' and not patches:
                # The comparison with the result covers the original too.
                self.assertIsNone(identity)
            else:
                self.assertTrue(identity['passed'])
            if phase == 'merged-candidate':
                listed = [{(r['name'], r['module']) for r in identity['statements'][side]} for side in ('before', 'after')]
                self.assertEqual(listed, [{(n, r['module']) for n, r in gate['statements'].items()}]*2)
            rows = [r for r in gate['kernel_replay'] if r.get('protocol') in ('stock leanchecker --fresh', RECORDED)]
            if not replays_fresh(gate['versions']['pin']):
                self.assertEqual(rows, [])
                continue
            require_fresh_coverage(gate, gate['versions']['pin'], list(gate['statements']))
            owners = {r['module'] for r in gate['statements'].values()}
            row, = rows
            self.assertEqual(row['module'], DEPENDENCIES)
            self.assertEqual({t['module'] for t in row['targets']}, owners)
            # The original replays the dependencies. The rest use that record.
            if phase != 'baseline':
                self.assertEqual((row['protocol'], row['files_sha256']), (RECORDED, original))
                self.assertNotIn('fresh_replay_cost', gate)
                continue
            original = row['files_sha256']
            if earlier_run or is_shared(row):
                # A run before this one checked the same dependency files.
                self.assertEqual(row['protocol'], RECORDED)
                continue
            self.assertEqual(row['marker'], 'replaying '+DEPENDENCIES+' with --fresh')
            self.assertEqual(row['replay']['exit_code'], 0)
            self.assertGreater(gate['fresh_replay_cost']['wall_seconds'], 0)

    def dependency_fixture(self):
        from .adapter import PIN
        pin=os.getenv('STAGE1_FIXTURE_PIN',PIN)
        root=Path(tempfile.mkdtemp(prefix='v06-dependency-helper-')).resolve()
        def git(cwd,*args):
            return subprocess.check_output(['git','-c','user.name=Fixture','-c','user.email=test@example.org',*args],
                                           cwd=cwd).decode().strip()
        dep=root/'dep';(dep/'Dep').mkdir(parents=True)
        (dep/'lean-toolchain').write_text(pin+'\n')
        (dep/'lakefile.toml').write_text('name="dep"\n[[lean_lib]]\nname="Dep"\n')
        (dep/'Dep.lean').write_text('import Dep.Basic\n')
        (dep/'Dep/Basic.lean').write_text('def Dep.f (n : Nat) (_h : 0 < n) : Nat := n + 1\n')
        git(dep,'init','-q');git(dep,'add','-A');git(dep,'commit','-qm','Fixture')
        source=root/'input';(source/'App').mkdir(parents=True)
        (source/'lean-toolchain').write_text(pin+'\n')
        (source/'lakefile.toml').write_text('name="app"\ndefaultTargets=["App"]\n[[require]]\nname="dep"\n'
            f'git="{dep.as_uri()}"\nrev="{git(dep,"rev-parse","HEAD")}"\n[[lean_lib]]\nname="App"\n')
        return root, source, git

    def test_dependency_copies_in_both_import_orders_through_patch_gate(self):
        observed = []
        for first, second in [('Drop','Keep'), ('Keep','Drop')]:
            with self.subTest(first=first):
                root, source, git = self.dependency_fixture()
                (source/'App.lean').write_text(f'import App.{first}\nimport App.{second}\nimport App.Third\n')
                for module, name in [('Drop','unused'), ('Keep','target'), ('Third','other')]:
                    (source/'App'/f'{module}.lean').write_text(
                        f'import Dep\n\ntheorem {name} (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
                        '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n')
                (source/'.gitignore').write_text('.lake/\n')
                subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
                git(source,'init','-q')
                git(source,'add','-A')
                git(source,'commit','-qm','Input')
                out = root/'out'
                run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
                    '--target','target','--target','other','--profile','extract',
                    '--emit-patches',str(root/'patches'),'--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
                    capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                self.assert_fresh_gates(out, patches=True)
                self.assertNotIn('unused', (out/'App/Drop.lean').read_text())
                self.assertEqual((out/'App/Keep.lean').read_bytes(), (source/'App/Keep.lean').read_bytes())
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                for phase in ['patches','merged-candidate']:
                    gate = json.loads((Path(ck['passes'][phase]['path'])/'gate.json').read_text())
                    self.assertTrue(gate['passed'] and gate['dependency_identity']['passed'])
                    self.assertEqual(gate['exact_statement_diff'], 'pass')
                events = gate['dependency_helpers']
                self.assertIn(('App.Drop','disappearance'), [(e['module'],e['kind']) for e in events])
                changes = [e for e in events if e['kind']=='owner_change']
                observed.append(len(changes))
                if changes:
                    # Every surviving copy reports the new owner and is replayed alone.
                    for change in changes:
                        self.assertEqual(change['before'], ['App.Drop', True])
                        self.assertEqual(change['after'], ['App.Keep', True])
                    proofs = [r['copy_check'] for r in gate['dependency_identity']['isolated_events']
                              if r['event']['kind'] == 'owner_change']
                    self.assertEqual([p['module'] for p in proofs], ['App.Keep','App.Third'])
                    for proof in proofs:
                        self.assertEqual(proof['keys'], [['Dep','f','congr_simp']])
                        self.assertTrue(proof['same_type_and_body'] and proof['kernel_propositions'])
        self.assertCountEqual(observed, [0,2])

    def test_dependency_copy_survives_removal_of_the_owner_module(self):
        root, source, _ = self.dependency_fixture()
        (source/'App.lean').write_text('import App.Drop\nimport App.Keep\n')
        for module, name in [('Drop','unused'), ('Keep','target')]:
            (source/'App'/f'{module}.lean').write_text(
                f'import Dep\n\ntheorem {name} (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
                '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n')
        subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
        # A keep file makes the inventory cover the whole package, so App.Drop
        # is indexed first and then cut as a file.
        keep, out = root/'keep.txt', root/'out'
        keep.write_text('target\n')
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
            '--keep',str(keep),'--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assert_fresh_gates(out)
        self.assertFalse((out/'App/Drop.lean').exists())
        events = json.loads((out/'report.json').read_text())['dependency_helpers']
        self.assertEqual([(e['module'],e['kind'],e['before'],e['after']) for e in events],
                         [('App.Keep','owner_change',['App.Drop',True],['App.Keep',True])])

    def test_import_order_moves_the_owner_between_surviving_copies(self):
        # App.Drop imports App.Second, so its copy is indexed first. Cutting
        # App.Drop puts another copy first: App.First, or one in a dependency.
        # The surviving copies never change.
        args = ' (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n    Dep.f a ha = Dep.f b hb := '
        proof = args + 'by\n  simp [h]\n'
        for case, first, new in [('local', 'App.First', 'App.First'), ('dependency', 'Dep.Other', 'Dep.Other')]:
            with self.subTest(case=case):
                root, source, git = self.dependency_fixture()
                if case == 'dependency':
                    dep = root/'dep'
                    (dep/'Dep/Other.lean').write_text('import Dep.Basic\ntheorem first' + proof)
                    git(dep, 'add', '-A')
                    git(dep, 'commit', '-qm', 'Independent copy')
                    lake = source/'lakefile.toml'
                    lake.write_text(lake.read_text().replace(git(dep,'rev-parse','HEAD^'), git(dep,'rev-parse','HEAD')))
                else:
                    (source/'App/First.lean').write_text('import Dep.Basic\ntheorem first' + proof)
                (source/'App.lean').write_text('import App.Drop\nimport App.Main\n')
                (source/'App/Drop.lean').write_text('import App.Second\ntheorem unused : True := trivial\n')
                (source/'App/Second.lean').write_text('import Dep.Basic\ntheorem second' + proof)
                (source/'App/Main.lean').write_text(
                    f'import {first}\nimport App.Second\ntheorem target' + args +
                    '\n  (first a b h ha hb).trans ((second a b h ha hb).symm.trans (first a b h ha hb))\n')
                subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
                # A keep file makes the inventory cover the whole package.
                keep, out = root/'keep.txt', root/'out'
                keep.write_text('target\n')
                run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
                    '--keep',str(keep),'--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
                    capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                self.assert_fresh_gates(out)
                self.assertFalse((out/'App/Drop.lean').exists())
                events = json.loads((out/'report.json').read_text())['dependency_helpers']
                self.assertEqual([(e['module'],e['kind'],e['before'],e['after']) for e in events],
                                 [(m,'owner_change',['App.Second',True],[new,True])
                                  for m in (['App.First'] if case == 'local' else []) + ['App.Second']])
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                gate = json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
                checks = {r['event']['module']: r['copy_check'] for r in gate['dependency_identity']['isolated_events']}
                self.assertEqual(set(checks), {e['module'] for e in events})
                self.assertTrue(all(c['same_type_and_body'] and c['kernel_propositions'] for c in checks.values()))

    def splitter_fixture(self, defs, main):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        source = root/'input'; (source/'App').mkdir(parents=True)
        (source/'lean-toolchain').write_text(os.environ['STAGE1_FIXTURE_PIN']+'\n')
        (source/'lakefile.toml').write_text(
            'name="app"\ndefaultTargets=["App"]\n[[lean_lib]]\nname="App"\n')
        (source/'App.lean').write_text('module\npublic import App.Main\n')
        (source/'App/Defs.lean').write_text(
            'module\n@[expose] public def word : List Nat → Nat → Nat\n  | [], _ => 1\n'
            '  | [a], n => a + n\n  | a :: b :: l, n => a + word (b :: l) n\n' + defs)
        (source/'App/Main.lean').write_text('module\npublic import App.Defs\n' + main)
        return root, source

    def test_private_splitter_can_change_while_its_definition_stays(self):
        # Splitting `word` by cases stores a matcher splitter, a definition,
        # under the private prefix of the module that did it.
        lemma = ' (l : List Nat) (n : Nat) : word l n = word l n := by\n  unfold word\n  split <;> rfl\n'
        simple = ' (n : Nat) : word [] n = 1 := by simp only [word]\n'
        target = 'public theorem target : word [2] 3 = 5 := rfl\n'
        for case, defs, main, changes in [
                ('other module', '', 'theorem unused' + lemma + target, [('App.Main', 'disappearance')]),
                ('same module', 'theorem unused' + lemma, target, [('App.Defs', 'disappearance')]),
                # The target's proof uses the equation lemma that App.Defs proved.
                ('used by the target', 'theorem unused' + lemma, 'public theorem target' + lemma,
                 [('App.Defs', 'disappearance')]),
                # Up to Lean 4.35 the splitter moves to App.Main. Later versions
                # don't store one for this proof.
                ('moves', 'theorem unused' + simple, 'public theorem target' + simple, None)]:
            with self.subTest(case=case):
                root, source = self.splitter_fixture(defs, main)
                out = root/'out'
                run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
                    '--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
                    capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                self.assert_fresh_gates(out)
                self.assertFalse(any('unused' in p.read_text() for p in (out/'App').glob('*.lean')))
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                gate = json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
                if changes is None:
                    continue
                audit = gate['dependency_identity']['auxiliary_changes']
                self.assertEqual(audit['private_splitter_changes'], len(changes))
                self.assertEqual(sorted((e['module'], e['kind'], e['key']) for e in audit['events']
                                        if e['authority'].startswith('private matcher splitter')),
                                 [(m, k, ['_private', *m.split('.'), 0, 'word', 'match_1', 'splitter']) for m, k in changes])

    def test_helpers_of_another_package_can_go_with_the_proof_that_made_them(self):
        # Unfolding `List.lookup` stores its equations and a splitter in this project.
        # `List.lookup` comes with Lean. Nothing else here needs them, except for `leak`.
        proof = ' (l : List (Nat × Nat)) : l.lookup 1 = l.lookup 1 := by\n  unfold List.lookup\n  split <;> rfl\n'
        for leak in (False, True):
            with self.subTest(leak=leak):
                root, source = self.splitter_fixture('', 'public theorem target : word [2] 3 = 5 := rfl\n')
                (source/'App/Defs.lean').write_text(
                    'public def word : List Nat → Nat → Nat\n  | [], _ => 1\n  | a :: _, n => a + n\n'
                    .replace('public ', '') + 'theorem unused' + proof + 'theorem other : True := trivial\n')
                (source/'App/Main.lean').write_text('import App.Defs\n' + (
                    'def leak := PLift.up @List.lookup.eq_def\ntheorem target : leak = leak ∧ word [2] 3 = 5 := ⟨rfl, rfl⟩\n'
                    if leak else 'theorem target : word [2] 3 = 5 := rfl\n'))
                (source/'App.lean').write_text('import App.Main\n')
                out = root/'out'
                run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--jobs','1',
                                      '--memory-gib','8','--out',str(out)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                text = (out/'App/Defs.lean').read_text()
                self.assertNotIn('other', text)
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                gate = json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
                changes = [e for e in gate['dependency_identity']['auxiliary_changes']['events']
                           if e['authority'].startswith('hidden helper of a definition')]
                self.assertEqual(('unused' in text, bool(changes)), (leak, not leak), changes)
                if not leak:
                    # Both modes have to give the same files.
                    quick = root/'quick'
                    run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--jobs','1',
                                          '--quick','--memory-gib','8','--out',str(quick)], capture_output=True, text=True)
                    self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                    files = lambda folder: {p.relative_to(folder): p.read_text() for p in folder.rglob('*.lean')
                                            if '.lake' not in p.relative_to(folder).parts}
                    self.assertEqual(files(quick), files(out))

    def test_lean_reports_a_definition_that_uses_a_private_splitter(self):
        lemma = ('theorem lemma (l : List Nat) (n : Nat) : word l n = word l n := by\n'
                 '  unfold word\n  split <;> rfl\n')
        key = ['_private', 'App', 'Defs', 0, 'word', 'match_1', 'splitter']
        modules = ['App', 'App.Defs', 'App.Main']
        for extra, expected in [('', []), ('public noncomputable def leak := @word.match_1.splitter\n',
                                           [dict(kept=['leak'], helper=key)])]:
            with self.subTest(expected=expected):
                root, source = self.splitter_fixture(lemma + extra, 'public theorem target : True := trivial\n')
                subprocess.run(['lake','build'], cwd=source, check=True, stdout=subprocess.DEVNULL)
                request, output = root/'request.json', root/'output.jsonl'
                request.write_text(json.dumps(dict(
                    root_modules=modules, modules=modules, targets=['target'], required_keys=[], inspect_keys=[key, ['word']],
                    value_keys=[], removed_owner_checks=[], planned_removed_keys=[],
                    splitter_checks=[dict(key=key, source_key=['word'], module='App.Defs')])))
                subprocess.run(['lake','env','lean','--run',str(Path(__file__).with_name('DependencyAudit.lean')),
                    str(request),str(output)], cwd=source, check=True, capture_output=True)
                cert = next(row['removed_owner_certificate'] for row in map(json.loads, output.read_text().splitlines())
                            if 'removed_owner_certificate' in row)
                self.assertEqual(cert['splitter_references'], expected)
                self.assertEqual([w['key'] for w in cert['splitters']], [key])

    def test_lean_checks_a_hidden_helper(self):
        # This asks the final audit directly, without the earlier look at the build.
        root, source = self.splitter_fixture('', '')
        (source/'App/Defs.lean').write_text(
            'theorem lemma (l : List (Nat × Nat)) : l.lookup 1 = l.lookup 1 := by\n  unfold List.lookup\n  split <;> rfl\n'
            'theorem Made.up.eq_1 : True := trivial\n')
        (source/'App/Main.lean').write_text('import App.Defs\ntheorem target : True := trivial\n')
        (source/'App.lean').write_text('import App.Main\n')
        modules = ['App', 'App.Defs', 'App.Main']
        eq_def = ['List', 'lookup', 'eq_def']
        def ask(name, key, parent, module='App.Defs', **extra):
            subprocess.run(['lake','build'], cwd=source, check=True, stdout=subprocess.DEVNULL)
            request, output = root/(name+'.json'), root/(name+'.jsonl')
            request.write_text(json.dumps(dict(
                root_modules=modules, modules=modules, targets=['target'], required_keys=[], inspect_keys=[], value_keys=[],
                removed_owner_checks=[], planned_removed_keys=[], **{'hidden_checks': [dict(key=key, source_key=parent, module=module)], **extra})))
            run = subprocess.run(['lake','env','lean','--run',str(Path(__file__).with_name('DependencyAudit.lean')),
                                  str(request),str(output)], cwd=source, capture_output=True, text=True)
            return run, output
        def certificate(result):
            run, output = result
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            return next(row['removed_owner_certificate'] for row in map(json.loads, output.read_text().splitlines())
                        if 'removed_owner_certificate' in row)
        cert = certificate(ask('good', eq_def, ['List', 'lookup']))
        self.assertEqual((cert['splitter_references'], [w['key'] for w in cert['hidden_helpers']]), ([], [eq_def]))
        for name, args, message in [
                ('nowhere', (['Made', 'up', 'eq_1'], ['Made', 'up']), 'no definition for hidden helper'),
                ('parent', (eq_def, ['Array']), 'invalid hidden helper'),
                ('module', (eq_def, ['List', 'lookup'], 'App.Main'), 'does not hold')]:
            with self.subTest(name=name):
                run, _ = ask(name, *args)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(message, run.stdout+run.stderr)
        with (source/'App/Main.lean').open('a') as stream:
            stream.write('def leak := PLift.up @List.lookup.eq_def\n')
        cert = certificate(ask('leak', eq_def, ['List', 'lookup']))
        self.assertEqual(cert['splitter_references'], [dict(kept=['leak'], helper=eq_def)])
        early = [dict(key=k, source_key=k[:2], module='App.Defs', hidden=True) for k in (eq_def, ['Made', 'up', 'eq_1'])]
        run, output = ask('early', eq_def, ['List', 'lookup'], unsupported_checks=early)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assertEqual(sorted(json.loads(output.read_text())['unsupported']), [eq_def, ['Made', 'up', 'eq_1']])

    def test_equation_lemmas_of_a_dependency_can_disappear(self):
        # Unfolding an imported definition stores its equation lemma in the
        # module that used it. The lemma is private after a private import.
        for case, header, key in [
                ('public', 'import Dep.Eqn\n', ['Dep', 'g', 'eq_1']),
                ('private', 'module\nimport Dep.Eqn\n',
                 ['_private', 'App', 'Main', 0, 'Dep', 'g', 'eq_1'])]:
            with self.subTest(case=case):
                root, source, git = self.dependency_fixture()
                dep = root/'dep'
                (dep/'Dep/Eqn.lean').write_text(
                    'module\n@[expose] public def Dep.g (n : Nat) : Nat := n + 1\n')
                (dep/'Dep.lean').write_text('import Dep.Eqn\n')
                git(dep, 'add', '-A')
                git(dep, 'commit', '-qm', 'Definition')
                lake = source/'lakefile.toml'
                lake.write_text(lake.read_text().replace(git(dep,'rev-parse','HEAD^'), git(dep,'rev-parse','HEAD')))
                public = 'public ' if case == 'private' else ''
                (source/'App.lean').write_text(header.split('import')[0] + 'import App.Main\n')
                (source/'App/Main.lean').write_text(
                    header + 'theorem unused (n : Nat) : Dep.g n = n + 1 := by simp only [Dep.g]\n'
                    + public + 'theorem target : 1 + 1 = 2 := rfl\n')
                subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
                out = root/'out'
                run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
                    '--merged','--jobs','1','--memory-gib','8','--max-seconds','900','--out',str(out)],
                    capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                self.assert_fresh_gates(out)
                self.assertNotIn('unused', (out/'App/Main.lean').read_text())
                events = json.loads((out/'report.json').read_text())['dependency_helpers']
                self.assertEqual([(e['module'],e['kind'],e['key'],e['family'],e['dependency_module']) for e in events],
                                 [('App.Main','disappearance',key,'eq_1','Dep.Eqn')])

    def test_dependency_module_masks_local_copy(self):
        # Dep.Other and App.Main each compile a congruence proof independently.
        # Importing Dep.Other first makes the combined owner external.
        for patches in (False, True):
            with self.subTest(patches=patches):
                root, source, git = self.dependency_fixture()
                dep = root/'dep'
                proof = (' (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
                         '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n')
                (dep/'Dep/Other.lean').write_text('import Dep.Basic\ntheorem depProof' + proof)
                (dep/'Dep.lean').write_text('import Dep.Other\n')
                git(dep, 'add', '-A')
                git(dep, 'commit', '-qm', 'Independent copy')
                lake = source/'lakefile.toml'
                lake.write_text(lake.read_text().replace(git(dep,'rev-parse','HEAD^'),git(dep,'rev-parse','HEAD')))
                (source/'App.lean').write_text('import Dep.Other\nimport App.Main\ntheorem target : True := retained\n')
                (source/'App/Main.lean').write_text('import Dep.Basic\ntheorem unused' + proof +
                                                    '\ntheorem retained : True := True.intro\n')
                (source/'.gitignore').write_text('.lake/\n')
                subprocess.run(['lake','update'], cwd=source, check=True)
                git(source,'init','-q')
                git(source,'add','-A')
                git(source,'commit','-qm','Input')
                out = root/'out'
                argv = [sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
                        '--merged','--profile','extract','--jobs','1','--memory-gib','8',
                        '--max-seconds','900','--out',str(out)]
                if patches:
                    argv += ['--emit-patches',str(root/'patches')]
                run = subprocess.run(argv,capture_output=True,text=True)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assert_fresh_gates(out, patches=patches)
                self.assertNotIn('theorem unused', (out/'App/Main.lean').read_text())
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                # The original-to-reduced comparison certifies the disappearance
                # in both output modes. Applying the patch compares two copies
                # of the reduced source, so no second disappearance is allowed.
                merged = Path(ck['passes']['merged-candidate']['path'])
                gate = json.loads((merged/'gate.json').read_text())
                copies = gate['dependency_identity']['isolated_events']
                self.assertEqual([(r['event']['before'], r['event']['module'], r['kernel_proposition'])
                                  for r in copies], [(['Dep.Other', True], 'App.Main', True)])
                if patches:
                    applied = Path(ck['passes']['patches']['path'])
                    audit = json.loads((applied/'provenance.json').read_text())['generated_inventory_audit']
                    self.assertTrue(audit['passed'])
                    self.assertEqual(audit['generated_changes'], [])
                    patched = json.loads((applied/'gate.json').read_text())
                    self.assertEqual(patched['exact_statement_diff'], 'pass')
                    self.assertEqual(patched['dependency_identity'].get('isolated_events', []), [])
                    summary = json.loads((applied/'patch-summary.json').read_text())
                    self.assertEqual([path for row in summary['patches'] for path in row['paths']],
                                     ['App/Main.lean'])

    def test_helper_owner_can_differ_between_inventory_and_target_context(self):
        # The inventory imports App first, which loads App.Drop before Dep.Other.
        # The target context starts at App.Core, which loads Dep.Other first.
        root, source, git = self.dependency_fixture()
        dep = root/'dep'
        proof = (' (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
                 '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n')
        (dep/'Dep/Other.lean').write_text('import Dep.Basic\ntheorem depProof' + proof)
        (dep/'Dep.lean').write_text('import Dep.Other\n')
        git(dep, 'add', '-A')
        git(dep, 'commit', '-qm', 'Independent copy')
        lake = source/'lakefile.toml'
        lake.write_text(lake.read_text().replace(git(dep,'rev-parse','HEAD^'), git(dep,'rev-parse','HEAD')))
        (source/'App.lean').write_text('import App.Drop\nimport App.Core\nimport App.Keep\n')
        (source/'App/Core.lean').write_text('import Dep.Other\ntheorem target : 1 + 1 = 2 := rfl\n')
        (source/'App/Drop.lean').write_text('import Dep.Basic\ntheorem unused' + proof + '\ntheorem other : True := trivial\n')
        (source/'App/Keep.lean').write_text('import Dep.Basic\ntheorem kept' + proof)
        (source/'.gitignore').write_text('.lake/\n')
        subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
        git(source, 'init', '-q')
        git(source, 'add', '-A')
        git(source, 'commit', '-qm', 'Input')
        out = root/'out'
        run = subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),
            '--target','target','--target','other','--target','kept','--profile','extract',
            '--emit-patches',str(root/'patches'),'--merged','--jobs','1','--memory-gib','8',
            '--max-seconds','900','--out',str(out)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assert_fresh_gates(out, patches=True)
        self.assertNotIn('unused', (out/'App/Drop.lean').read_text())
        ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
        gate = json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
        events = [r['event'] for r in gate['dependency_identity']['isolated_events']]
        self.assertIn(('App.Drop', 'disappearance', ['App.Drop', True]),
                      [(e['module'], e['kind'], e['before']) for e in events])
        self.assertIn(('App.Keep', 'owner_change'), [(e['module'], e['kind']) for e in events])

    def test_ownership_moves_between_dependency_and_local_copies(self):
        # A cut can remove the only import of the dependency's copy, or remove
        # the local copy that was imported before it. App.Keep never changes.
        proof = (' (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
                 '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n')
        cases = {
            'revealed': ('import App.Drop\nimport App.Keep\n',
                         'import Dep.Other\ntheorem unused : True := trivial\n',
                         ['Dep.Other', True], ['App.Keep', True]),
            'hidden': ('import App.Drop\nimport Dep.Other\nimport App.Keep\n',
                       'import Dep.Basic\ntheorem unused' + proof,
                       ['App.Drop', True], ['Dep.Other', True])}
        for case, (aggregator, dropped, before, after) in cases.items():
            with self.subTest(case=case):
                root, source, git = self.dependency_fixture()
                dep = root/'dep'
                (dep/'Dep/Other.lean').write_text('import Dep.Basic\ntheorem depProof' + proof)
                (dep/'Dep.lean').write_text('import Dep.Other\n')
                git(dep, 'add', '-A')
                git(dep, 'commit', '-qm', 'Independent copy')
                lake = source/'lakefile.toml'
                lake.write_text(lake.read_text().replace(git(dep,'rev-parse','HEAD^'), git(dep,'rev-parse','HEAD')))
                (source/'App.lean').write_text(aggregator)
                (source/'App/Drop.lean').write_text(dropped)
                (source/'App/Keep.lean').write_text('import Dep.Basic\ntheorem target' + proof)
                (source/'.gitignore').write_text('.lake/\n')
                subprocess.run(['lake','update'], cwd=source, check=True, stdout=subprocess.DEVNULL)
                git(source, 'init', '-q')
                git(source, 'add', '-A')
                git(source, 'commit', '-qm', 'Input')
                out, keep = root/'out', root/'keep.txt'
                keep.write_text('target\n')
                argv = [sys.executable,'-B','-m',V01,'trim',str(source),'--target','target',
                        '--merged','--profile','extract','--jobs','1','--memory-gib','8',
                        '--max-seconds','900','--out',str(out)]
                argv += ['--keep',str(keep)] if case == 'revealed' else ['--emit-patches',str(root/'patches')]
                run = subprocess.run(argv, capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
                self.assertEqual((out/'App/Drop.lean').exists(), case == 'hidden')
                ck = json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
                gate = json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
                receipts = {r['event']['module']: r for r in gate['dependency_identity']['isolated_events']}
                self.assertEqual({m: (r['event']['kind'], r['event']['before'], r['event']['after'])
                                  for m, r in receipts.items()},
                                 {'App.Keep': ('owner_change', before, after),
                                  # Only the hidden case removes a local copy.
                                  **({'App.Drop': ('disappearance', before, None)} if case == 'hidden' else {})})
                self.assertTrue(receipts['App.Keep']['copy_check']['same_type_and_body'])

    def order_sensitive_trim(self, main):
        """Trim a project whose syntax expands differently without `Optional`."""
        root, source, git = self.dependency_fixture()
        (source/'App.lean').write_text('module\npublic import App.Main\n')
        (source/'App/Tac.lean').write_text(
            'module\npublic import Lean\npublic meta section\nopen Lean Elab Tactic\nelab "late_proof" : tactic => do\n'
            '  if (← getEnv).contains `Optional then evalTactic (← `(tactic| decide))\n'
            '  else evalTactic (← `(tactic| as_aux_lemma => decide))\n'
            'elab "one_or_two" : term => do\n'
            '  Term.elabTerm (← if (← getEnv).contains `Optional then `(2) else `(1)) (some (mkConst ``Nat))\n')
        (source/'App/Main.lean').write_text(
            'module\npublic import Lean\npublic meta import App.Tac\n@[expose] public section\n'
            'theorem Optional : True := trivial\n'+main)
        (source/'.gitignore').write_text('.lake/\n')
        subprocess.run(['lake','update'],cwd=source,check=True,stdout=subprocess.DEVNULL)
        git(source,'init','-q');git(source,'add','-A');git(source,'commit','-qm','Input')
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--out',str(root/'out'),
                            '--merged','--profile','extract','--emit-patches',str(root/'patches'),
                            '--jobs','1','--memory-gib','8','--max-seconds','900'],capture_output=True,text=True)
        return root, run

    def test_removal_that_renumbers_generated_proofs_passes_the_whole_gate(self):
        # Creation order numbers these proofs. The tactic stores its proof
        # early once `Optional` is gone, which swaps the two numbers. The
        # target's statement contains one of them.
        root, p = self.order_sensitive_trim(
            'def pair : Fin 5 × Fin 7 := (⟨2, by decide⟩, ⟨3, by late_proof⟩)\n'
            'def reuse : Fin 7 := ⟨3, by decide⟩\n'
            'theorem target : pair.2 = ⟨3, by decide⟩ ∧ pair.2 = reuse := ⟨rfl, rfl⟩\n')
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertNotIn('theorem Optional',(root/'out/App/Main.lean').read_text())
        ck=json.loads((root/'out.proof-reducer/checkpoint.json').read_text())
        gate=json.loads((Path(ck['passes']['merged-candidate']['path'])/'gate.json').read_text())
        self.assertEqual(gate['dependency_identity']['renumbered_generated_proofs'],['pair','reuse','target'])

    def test_statement_change_that_lean_prints_as_an_ellipsis_fails_the_gate(self):
        # Lean's printer shortens deep terms, so both statements print alike.
        value='one_or_two'
        for _ in range(80):
            value=f'Nat.succ ({value})'
        root, p = self.order_sensitive_trim(f'theorem target : ∃ n : Nat, n = {value} := ⟨_, rfl⟩\n')
        self.assertNotEqual(p.returncode,0)
        self.assertIn('target statement changed: ["target"]',p.stdout+p.stderr)
        self.assertFalse((root/'out').exists())

    def test_disappearing_dependency_helper_passes_the_whole_gate(self):
        root, source, _ = self.dependency_fixture()
        (source/'App.lean').write_text('import App.Main\n')
        # simp creates App.Main's copy of Dep.f.congr_simp. Removing its only
        # user removes the copy, while the parent stays in the dependency.
        (source/'App/Main.lean').write_text('import Dep\n\ntheorem unused (a b : Nat) (h : a = b) (ha : 0 < a) (hb : 0 < b) :\n'
            '    Dep.f a ha = Dep.f b hb := by\n  simp [h]\n\ntheorem target (a : Nat) : a + 0 = a := by\n  simp\n')
        subprocess.run(['lake','update'],cwd=source,check=True,stdout=subprocess.DEVNULL)
        out=root/'out'
        p=subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--out',str(out),
                          '--merged','--jobs','1','--memory-gib','8','--max-seconds','900'],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assert_fresh_gates(out)
        report=json.loads((out/'report.json').read_text())
        self.assertEqual(report['gate_tier'],'kernel')
        self.assertEqual([(e['key'],e['module'],e['dependency_module']) for e in report['dependency_helpers']],
                         [(['Dep','f','congr_simp'],'App.Main','Dep.Basic')])
        self.assertNotIn('unused',(out/'App/Main.lean').read_text())

    def test_merged_matches_slow_and_fast_report_has_no_project_build_or_gate(self):
        from .adapter import PIN, replays_fresh
        from .runtime import manifest
        root=Path(tempfile.mkdtemp(prefix='v03-merged-'))
        source=root/'input';source.mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name="Fixture"\ndefaultTargets=["Fixture"]\n[[lean_lib]]\nname="Fixture"\nglobs=["Fixture.*"]\n')
        (source/'Fixture').mkdir()
        (source/'Fixture/A.lean').write_text('@[inline] def needed : Nat := 0\n/-- An unused compiler-decorated declaration. -/\n@[inline] def unusedInline : Nat := 17\ntheorem unusedA : True := .intro\n'
            'namespace FixtureNotation\nscoped notation "fixtureNat" => (0 : Nat)\nend FixtureNotation\n'
            'open scoped FixtureNotation\ntheorem unusedScoped : fixtureNat = 0 := rfl\n'
            'def unusedWithGo (n : Nat) : Nat := go n\nwhere\n'
            '  pop (n : Nat) : Nat := n\n  go (n : Nat) : Nat := pop n\n')
        (source/'Fixture/Unrelated.lean').write_text('theorem unrelated : True := .intro\n')
        (source/'Fixture.lean').write_text('import Fixture.A\ntheorem target : needed = 0 := by\n'
            '  have go : True := .intro\n  rfl\ntheorem unusedRoot : True := .intro\n')
        subprocess.run(['lake','update'],cwd=source,check=True,stdout=subprocess.DEVNULL)
        before=manifest(source)
        common=[str(source),'--target','target','--jobs','1','--memory-gib','8','--max-seconds','900']
        def run(*argv):
            p=subprocess.run([sys.executable,'-B','-m',V01,*argv],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        slow=root/'slow';run('trim',*common,'--out',str(slow),'--slow')
        state=slow.with_name(slow.name+'.proof-reducer')
        ck=json.loads((state/'checkpoint.json').read_text());baseline=Path(ck['passes']['baseline']['path'])
        merged=root/'merged';run('trim',*common,'--out',str(merged),'--merged','--baseline-from',str(baseline))
        report=json.loads((merged/'report.json').read_text())
        self.assertEqual(report['gate_tier'],'kernel')
        self.assertEqual(before,manifest(source))
        new=merged.with_name(merged.name+'.proof-reducer')
        c=json.loads((new/'checkpoint.json').read_text());final=Path(c['passes']['merged-candidate']['path'])
        admissions=list(new.rglob('*kernel-replay-admission.json'))
        if replays_fresh(os.getenv('STAGE1_FIXTURE_PIN',PIN)):
            self.assertTrue(admissions,'batched replay must record measured admission')
        for admission in admissions:
            measured=json.loads(admission.read_text())
            self.assertEqual(measured['requested_maximum_workers'],1)
            self.assertEqual(measured['workers'],1)
        self.assertEqual(len(json.loads((final/'source-build-trials.json').read_text())),1)
        inventory=json.loads((final/'emitted-artifacts.json').read_text())
        self.assertTrue(inventory['passed']);self.assertTrue(inventory['before_gate'])
        for row in inventory['modules']:
            self.assertIn('.olean',row['outputs']);self.assertIn('.ilean',row['outputs'])
        self.assertNotIn('unusedInline',(merged/'Fixture/A.lean').read_text())
        planned=json.loads((Path(c['passes']['compiled-plan']['path'])/'plan.json').read_text())
        self.assertTrue(planned['compiler_attributes']['parser_certified'])
        self.assertNotIn('unusedA',(merged/'Fixture/A.lean').read_text())
        self.assertNotIn('unusedWithGo',(merged/'Fixture/A.lean').read_text())
        self.assertNotIn('unusedScoped',(merged/'Fixture/A.lean').read_text())
        self.assertNotIn('unusedRoot',(merged/'Fixture.lean').read_text())
        oldfinal=Path(ck['passes']['reference-A-generated-audit']['path'])
        oldedits=json.loads((oldfinal/'plan.json').read_text())['edits']
        newedits=json.loads((final/'plan.json').read_text())['edits']
        spans=lambda rows:{(e['module'],e['start'],e['end']) for e in rows if not e['whole']}
        self.assertLessEqual(spans(oldedits),spans(newedits))
        # Fast analysis works from already compiled input without a baseline gate.
        fast=root/'fast';run('report',str(merged),'--target','target','--out',str(fast),'--fast','--jobs','1')
        value=json.loads((fast/'report.json').read_text())
        self.assertTrue(value['no_project_build_or_gate']);self.assertIsNone(value['baseline_gate_tier'])
        self.assertIsNone(value['proposal_gate_tier'])
        self.assertNotIn('unusedRoot', value.get('unused_theorems', []))
        before_trim=root/'before-trim'
        run('report',str(baseline/'work'),'--target','target','--out',str(before_trim),'--fast','--jobs','1')
        original_report=json.loads((before_trim/'report.json').read_text())
        self.assertIn('unusedRoot', original_report['unused_theorems'])
        self.assertNotIn('target', original_report['unused_theorems'])
        self.assertEqual(original_report['unused_theorem_count'], len(original_report['unused_theorems']))
        self.assertIn(original_report['result_warning'], (before_trim/'report.md').read_text())


if __name__=='__main__':unittest.main()
