"""Expected generated changes are finite and source-owner bounded."""

from copy import deepcopy
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from .core import Edit
from .expected_inventory import prepare, check, load_publication
from .runtime import sha


def fixture():
    def decl(key, owner):
        return dict(key=key.split('.'), name=key, canonical_module=owner, theorem=True)
    baseline = [dict(module='Base', declarations=[decl('foo', 'Base'), decl('proof', 'Base')]),
                dict(module='Left', declarations=[decl('foo.congr_simp', 'Left')]),
                dict(module='Right', declarations=[decl('foo.congr_simp', 'Left')])]
    commands = [dict(id=0, aliases=['Base'], start=0, end=5, anchors=['foo']),
                dict(id=1, aliases=['Base'], start=6, end=10, anchors=['proof'])]
    records = [dict(module=r['module'], key=d['key'], name=d['name'],
                    command_id=0 if d['name'].startswith('foo') else 1, in_cone=False)
               for r in baseline for d in r['declarations']]
    selected = [Edit('Base', 0, 5, (('foo',),))]
    return baseline, selected, dict(commands=commands, records=records)


class ExpectedInventory(unittest.TestCase):
    def test_accounting_uses_actual_surviving_copies(self):
        from .accounting import account
        before, selected, mapping = fixture()
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        after[1]['declarations'] = []
        after[2]['declarations'][0]['canonical_module'] = 'Right'
        # A global-key edit can name the helper while its allowed Right copy
        # survives. Accounting must count the two actual missing occurrences.
        selected = [Edit('Base', 0, 5, (('foo',), ('foo', 'congr_simp')))]
        result = account(before, [], {}, {r['module']: b'' for r in before}, selected,
                         global_families=True, actual_index=after)
        self.assertEqual(result['buckets']['removed']['count'], 2)
        self.assertEqual(result['outside_cone_kept'], 2)

    def test_disappearance_in_other_modules_and_owner_move(self):
        before, selected, mapping = fixture()
        expected = prepare(before, selected, mapping)
        self.assertEqual([x['key'] for x in expected['helpers']], [['foo', 'congr_simp']])
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        after[1]['declarations'] = []
        after[2]['declarations'][0]['canonical_module'] = 'Right'
        receipt = check(before, after, selected, expected)
        self.assertEqual(len(receipt['removed_helper_copies']), 1)
        self.assertEqual(len(receipt['canonical_owner_changes']), 1)
        after[2]['declarations'] = []
        self.assertEqual(len(check(before, after, selected, expected)['removed_helper_copies']), 2)

    def test_unexpected_changes_still_fail(self):
        before, selected, mapping = fixture()
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        for change in ('new_key', 'new_copy', 'missing_normal', 'kind', 'owner', 'module'):
            bad = deepcopy(after)
            if change == 'new_key':
                bad[1]['declarations'].append(dict(key=['foo', 'eq_999'], theorem=True))
            elif change == 'new_copy':
                bad[0]['declarations'].append(deepcopy(bad[1]['declarations'][0]))
            elif change == 'missing_normal':
                bad[0]['declarations'] = []
            elif change == 'kind':
                bad[1]['declarations'][0]['theorem'] = False
            elif change == 'owner':
                for r in bad[1:]:
                    r['declarations'][0]['canonical_module'] = 'Base'
            else:
                bad.append(dict(module='Unexpected', declarations=[]))
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(before, bad, selected, expected)

    def test_source_authored_generated_looking_name_is_exact(self):
        before, selected, mapping = fixture()
        mapping['commands'].append(dict(id=2, aliases=['Left'], start=0, end=9,
                                        anchors=['foo.congr_simp']))
        for row in mapping['records']:
            if row['name'] == 'foo.congr_simp':
                row['command_id'] = 2
        self.assertEqual(prepare(before, selected, mapping)['helpers'], [])
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        after[1]['declarations'] = []
        with self.assertRaises(ValueError):
            check(before, after, selected, prepare(before, selected, mapping))

    def test_retained_owner_cone_and_unrecognized_names_are_not_allowances(self):
        before, selected, mapping = fixture()
        self.assertEqual(prepare(before, [], mapping)['helpers'], [])
        mapping['records'][2]['in_cone'] = True
        self.assertEqual(prepare(before, selected, mapping)['helpers'], [])
        mapping['records'][2]['in_cone'] = False
        for row in mapping['records']:
            if row['name'] == 'foo.congr_simp':
                row.update(key=['foo', 'ordinary'], name='foo.ordinary')
        self.assertEqual(prepare(before, selected, mapping)['helpers'], [])

    def test_manifest_binds_edits_and_baseline(self):
        before, selected, mapping = fixture()
        expected = prepare(before, selected, mapping)
        for old, edits in ((before, []), (before[:-1], selected)):
            with self.assertRaisesRegex(ValueError, 'binding'):
                check(old, [], edits, expected)

    def test_publication_recomputes_allowance_and_checks_actual_hash(self):
        before, selected, mapping = fixture()
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root / 'evidence'
            evidence.mkdir()
            mapping_path = root / 'mapping.json.gz'
            with gzip.open(mapping_path, 'wt') as stream:
                json.dump(mapping, stream)
            paths = {k: evidence / (k + ('.json.gz' if k == 'actual' else '.json'))
                     for k in ('expected', 'actual', 'check')}
            paths['expected'].write_text(json.dumps(expected))
            with gzip.open(paths['actual'], 'wt') as stream:
                json.dump(after, stream)
            paths['check'].write_text(json.dumps(check(before, after, selected, expected)))
            binding = dict(mapping_path=str(mapping_path), **{k: dict(path=p.name, sha256=sha(p)) for k, p in paths.items()})
            plan = dict(original_classification_sha256=sha(mapping_path), expected_generated_inventory=binding)
            self.assertEqual(load_publication(root, before, selected, plan), after)
            paths['expected'].write_text(json.dumps({**expected, 'helpers': []}))
            binding['expected']['sha256'] = sha(paths['expected'])
            with self.assertRaisesRegex(ValueError, 'frozen source owners'):
                load_publication(root, before, selected, plan)
            paths['expected'].write_text(json.dumps(expected))
            binding['expected']['sha256'] = sha(paths['expected'])
            paths['actual'].write_bytes(b'changed inventory')
            with self.assertRaisesRegex(ValueError, 'evidence changed'):
                load_publication(root, before, selected, plan)


class GeneratedAudit(unittest.TestCase):
    def test_exact_path_records_planned_generated_loss_for_lean_authority(self):
        from .generated_inventory import exact_plan, exact_check
        baseline, _, mapping = fixture()
        selected = [Edit('Base', 0, 5, (('foo',), ('foo', 'congr_simp')))]
        expected = exact_plan(baseline, selected, mapping=mapping)
        after = deepcopy(baseline);after[0]['declarations'].pop(0)
        for row in after[1:]:row['declarations']=[]
        audit = exact_check(baseline, after, selected, expected)
        self.assertTrue(audit['exact_compiled_inventory'])
        self.assertEqual(len(audit['generated_changes']),2)
        self.assertEqual({r['kind'] for r in audit['generated_changes']},{'disappearance'})

    def test_module_cuts_outside_compiled_scope_have_no_invented_keys(self):
        from .generated_inventory import prepare as prepare_generated, check as check_generated
        baseline, _, mapping = fixture()
        selected = [Edit('OutsideIndexedClosure', 0, 100, (), True)]
        expected = prepare_generated(baseline, selected, mapping)
        checked = check_generated(baseline, deepcopy(baseline), selected, expected)
        self.assertEqual(checked['planned_removed_keys'], [])
        bad = deepcopy(baseline);bad[0]['declarations'].pop()
        with self.assertRaisesRegex(ValueError, 'source/unknown inventory'):
            check_generated(baseline, bad, selected, expected)

    def test_abel_tactic_helper_renumbering_is_audited_but_source_and_unknown_stay_exact(self):
        from .generated_inventory import prepare,check
        before,_,mapping=fixture()
        old=['foo','_abel_1_1'];new=['foo','_abel_1_3']
        before[0]['declarations'].append(dict(key=old,name='foo._abel_1_1',canonical_module='Base',theorem=True))
        mapping['records'].append(dict(module='Base',key=old,name='foo._abel_1_1',command_id=0,in_cone=True))
        selected=[Edit('Base',6,10,(('proof',),))]
        expected=prepare(before,selected,mapping)
        after=deepcopy(before);after[0]['declarations']=[d for d in after[0]['declarations'] if d['key'] not in [old,['proof']]]
        after[0]['declarations'].append(dict(key=new,name='foo._abel_1_3',canonical_module='Base',theorem=True))
        receipt=check(before,after,selected,expected)
        self.assertEqual(receipt['change_counts'],dict(disappearance=1,appearance=1))
        self.assertTrue(all(c['command_id']==0 for c in receipt['generated_changes']))
        for key in [['unknown','_abel_1_3'],['foo','_abel_user']]:
            bad=deepcopy(after);bad[0]['declarations'].append(dict(key=key,name='.'.join(key),canonical_module='Base',theorem=True))
            with self.assertRaisesRegex(ValueError,'source/unknown'):check(before,bad,selected,expected)
        mapping['commands'].append(dict(id=9,anchors=['foo._abel_1_3']))
        with self.assertRaisesRegex(ValueError,'source/unknown'):
            check(before,after,selected,prepare(before,selected,mapping))

    def test_shared_case_helper_moves_to_the_next_definition_that_uses_it(self):
        # Two definitions by cases can share one helper. The first in the file owns it,
        # so removing that definition gives the helper a name under the next one.
        from .generated_inventory import prepare,check
        before,_,mapping=fixture()
        private=['_private','Base',0]
        def helper(owner):
            return [dict(key=[*private,owner,'_sparseCasesOn_1',*tail],name='_private.Base.0.'+'.'.join([owner,'_sparseCasesOn_1',*tail]),
                         canonical_module='Base',theorem=bool(tail)) for tail in ([],['else_eq'])]
        before[0]['declarations'] += helper('proof')
        mapping['records'] += [dict(module='Base',key=d['key'],name=d['name'],command_id=None,in_cone=False) for d in helper('proof')]
        selected=[Edit('Base',6,10,(('proof',),))]
        expected=prepare(before,selected,mapping)
        gone=[['proof'],*(d['key'] for d in helper('proof'))]
        after=deepcopy(before);after[0]['declarations']=[d for d in after[0]['declarations'] if d['key'] not in gone]
        moved=deepcopy(after);moved[0]['declarations'] += helper('foo')
        self.assertEqual(check(before,moved,selected,expected)['change_counts'],dict(disappearance=2,appearance=2))
        # Only a helper of a source definition can move, and only in its own module.
        for key in (['unknown','_sparseCasesOn_1'],['foo','_sparseCasesOn_user']):
            bad=deepcopy(moved);bad[0]['declarations'].append(dict(key=key,name='.'.join(key),canonical_module='Base',theorem=False))
            with self.assertRaisesRegex(ValueError,'source/unknown'):check(before,bad,selected,expected)

    def test_dependency_helpers_are_bound_to_cached_source_anchors(self):
        from .generated_inventory import prepare, check, DEPENDENCY_RULE
        before, selected, mapping = fixture()
        mapping['commands'] = mapping['commands'][1:]
        for r in mapping['records']:
            if r['name'].startswith('foo'):
                r['command_id'] = None
        selected = [Edit('Base', 6, 10, (('proof',),))]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'Dep.lean'; ilean = root/'Dep.ilean'; olean = root/'Dep.olean'
            source.write_text('def foo := 0\n')
            ilean.write_text(json.dumps(dict(version=5,module='Dep',decls={
                'foo':[0,0,0,12,0,4,0,7],
                # Imported/generated ranges can copy the parent's selection.
                'foo.congr_simp':[0,0,0,12,0,4,0,7]})))
            olean.write_bytes(b'cached compiled module')
            artifacts=[dict(module='Dep',source=str(source),ilean=str(ilean),olean=str(olean))]
            expected=prepare(before,selected,mapping,dependency_artifacts=artifacts)
            self.assertEqual(expected['rule'],DEPENDENCY_RULE)
            after=deepcopy(before);after[0]['declarations'].pop();after[1]['declarations']=[]
            after[2]['declarations'][0]['canonical_module']='Right'
            receipt=check(before,after,selected,expected)
            self.assertEqual(receipt['change_counts'],dict(disappearance=1,owner_change=1))
            self.assertTrue(all(x['command_id'] is None for x in receipt['generated_changes']))
            bad=deepcopy(after);bad[0]['declarations'].append(dict(key=['unexpected'],theorem=True))
            with self.assertRaisesRegex(ValueError,'source/unknown'):
                check(before,bad,selected,expected)
            source.write_text('def foo := 1\n')
            with self.assertRaisesRegex(ValueError,'artifacts changed'):
                check(before,after,selected,expected)

    def test_retained_owner_churn_is_recorded(self):
        from .generated_inventory import prepare, check
        before, _, mapping = fixture()
        selected = [Edit('Base', 6, 10, (('proof',),))]
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop()
        after[1]['declarations'] = []
        after[2]['declarations'][0]['canonical_module'] = 'Right'
        after[2]['declarations'].append(dict(key=['foo', '_simp_1_2'], name='foo._simp_1_2',
                                           canonical_module='Right', theorem=True))
        receipt = check(before, after, selected, expected)
        self.assertEqual(receipt['change_counts'], dict(disappearance=1, owner_change=1, appearance=1))
        self.assertEqual({x['command_id'] for x in receipt['generated_changes']}, {0})
        self.assertEqual(before[0]['declarations'][0], after[0]['declarations'][0])

    def test_a_challenge_keeps_its_copy_of_a_removed_name(self):
        from .generated_inventory import prepare, check
        before, _, mapping = fixture()
        before.append(dict(module='Challenge', imports=[], declarations=[
            dict(key=['proof'], name='proof', canonical_module='Challenge', theorem=True)]))
        selected = [Edit('Base', 6, 10, (('proof',),))]
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop()
        receipt = check(before, after, selected, expected)
        rows = {row['module']: row for row in receipt['compiled_context_modules']}
        self.assertEqual((rows['Base']['removed'], rows['Challenge']['removed']), ([['proof']], []))
        after[-1]['declarations'] = []
        with self.assertRaisesRegex(ValueError, "'Challenge'.*missing"):
            check(before, after, selected, expected)

    def test_equation_lemma_of_a_generated_function_may_appear(self):
        # Removing one proof made another create `RamanujanTau.ctorIdx.eq_1`.
        from .generated_inventory import prepare, check
        before, selected, mapping = fixture()
        selected = [Edit('Base', 6, 10, (('proof',),))]
        expected = prepare(before, selected, mapping)
        for key, theorem, accepted in ((['foo', 'ctorIdx', 'eq_1'], True, True), (['foo', 'ctorIdx', 'eq_1'], False, False),
                                       (['foo', 'ctorIdx', 'other'], True, False), (['bar', 'ctorIdx', 'eq_1'], True, False)):
            after = deepcopy(before)
            after[0]['declarations'].pop()
            after[0]['declarations'].append(dict(key=key, name='.'.join(key), canonical_module='Base', theorem=theorem))
            with self.subTest(key=key, theorem=theorem):
                if accepted:
                    change, = check(before, after, selected, expected)['generated_changes']
                    self.assertEqual((change['kind'], change['source_key']), ('appearance', ['foo']))
                else:
                    with self.assertRaisesRegex(ValueError, 'inventory differs'):
                        check(before, after, selected, expected)

    def test_unplanned_source_and_unknown_changes_fail(self):
        from .generated_inventory import prepare, check
        before, selected, mapping = fixture()
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        for name in ('unexpected', 'foo.ordinary'):
            bad = deepcopy(after)
            bad[1]['declarations'].append(dict(key=name.split('.'), name=name, theorem=True))
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'source/unknown'):
                check(before, bad, selected, expected)
        after[0]['declarations'] = []
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            check(before, after, selected, expected)

    def test_authored_generated_looking_name_is_source_exact(self):
        from .generated_inventory import prepare, check
        before, selected, mapping = fixture()
        mapping['commands'].append(dict(id=2, aliases=['Left'], start=0, end=9,
                                        anchors=['foo.congr_simp']))
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        after[1]['declarations'] = []
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            check(before, after, selected, expected)

    def test_module_private_match_copies_and_new_numbering(self):
        from .generated_inventory import prepare, check
        before, _, mapping = fixture()
        selected = [Edit('Base', 6, 10, (('proof',),))]
        key = ['_private', 'Left', 0, 'foo', 'match_1', 'eq_1']
        before[1]['declarations'].append(dict(key=key, canonical_module='Left', theorem=True))
        mapping['records'].append(dict(module='Left', key=key, name='private-match-copy',
                                       command_id=None, in_cone=False))
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop()
        after[1]['declarations'].pop()
        after[2]['declarations'].append(dict(key=['_private', 'Right', 1, 'foo', 'match_1_2', 'eq_2'],
                                           canonical_module='Right', theorem=True))
        receipt = check(before, after, selected, expected)
        self.assertEqual(receipt['change_counts'], dict(disappearance=1, appearance=1))
        self.assertTrue(all(x['private_copy'] for x in receipt['generated_changes']))

    def test_cone_helpers_are_audited_not_source_exemptions(self):
        from .generated_inventory import prepare, check
        before, selected, mapping = fixture()
        mapping['records'][2]['in_cone'] = True
        expected = prepare(before, selected, mapping)
        after = deepcopy(before)
        after[0]['declarations'].pop(0)
        after[1]['declarations'] = []
        self.assertEqual(check(before, after, selected, expected)['change_counts'], {'disappearance': 1})
        with self.assertRaisesRegex(ValueError, 'binding'):
            check(before, after, [], expected)


class RemovedOwnerWitnesses(unittest.TestCase):
    def data(self):
        ds=[dict(key=k,name='.'.join(k),canonical_module='M',theorem=False)
            for k in [['d'],['d','_f']]]
        baseline=[dict(module='M',imports=[],declarations=ds)]
        command=dict(id=0,module='M',path='M.lean',aliases=['M'],start=0,end=20,
                     anchors=['d'],source_sha256='bound-authentic-source')
        mapping=dict(commands=[command],records=[dict(module='M',key=d['key'],name=d['name'],
                     canonical_module='M',command_id=0) for d in ds])
        selected=[Edit('M',0,20,(('d',),('d','_f')))]
        after=[dict(module='M',imports=[],declarations=[])]
        return baseline,selected,mapping,after
    def test_nonpattern_structural_helper_has_compiled_and_source_range_witness(self):
        from .generated_inventory import prepare,check
        b,e,m,a=self.data();expected=prepare(b,e,m);audit=check(b,a,e,expected)
        self.assertEqual(audit['removed_source_owners'][0]['key'],['d','_f'])
        self.assertEqual({tuple(k) for k in audit['actually_removed_keys']},{('d',),('d','_f')})
        self.assertEqual(audit['reference_modules'],['M'])
    def test_wrong_source_span_does_not_authorize_owner(self):
        from .generated_inventory import prepare,check
        b,e,m,a=self.data();e=[Edit('M',1,20,e[0].keys)]
        self.assertEqual(check(b,a,e,prepare(b,e,m))['removed_source_owners'],[])
    def test_missing_authentic_source_metadata_cannot_authorize(self):
        from .generated_inventory import prepare
        b,e,m,a=self.data();m['commands'][0].pop('source_sha256')
        self.assertEqual(prepare(b,e,m)['removed_source_owners'],[])
    def test_authored_helper_looking_name_is_not_a_helper_witness(self):
        from .generated_inventory import prepare
        b,e,m,a=self.data();m['commands'][0]['anchors'].append('d._f')
        self.assertEqual(prepare(b,e,m)['removed_source_owners'],[])
    def test_kept_generated_record_is_not_actually_removed_or_authorized(self):
        from .generated_inventory import prepare,check
        b,e,m,a=self.data();a[0]['declarations']=[b[0]['declarations'][1]]
        audit=check(b,a,e,prepare(b,e,m))
        self.assertEqual(audit['removed_source_owners'],[])
        self.assertEqual(audit['actually_removed_keys'],[['d']])

    def test_candidate_only_empty_aggregator_is_not_a_baseline_import(self):
        from .generated_inventory import prepare,check
        b,e,m,a=self.data()
        aggregator=dict(module='NewOutput',imports=['M'],declarations=[],candidate_only=True)
        b.append(aggregator);a.append(deepcopy(aggregator))
        receipt=check(b,a,e,prepare(b,e,m))
        self.assertEqual(receipt['reference_modules'],['M'])
        # A real kept downstream module is still required by the baseline scan.
        b.append(dict(module='KeptDownstream',imports=['M'],declarations=[]))
        a.append(deepcopy(b[-1]))
        self.assertEqual(check(b,a,e,prepare(b,e,m))['reference_modules'],['KeptDownstream','M'])
    def test_candidate_only_label_cannot_hide_a_baseline_declaration(self):
        from .generated_inventory import prepare
        b,e,m,a=self.data();b[0]['candidate_only']=True
        with self.assertRaisesRegex(ValueError,'cannot contain baseline declarations'):prepare(b,e,m)

class DependencyHelperInventory(unittest.TestCase):
    def setUp(self):
        import subprocess
        from types import SimpleNamespace
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.packages = self.root/'.lake/packages'
        dep = self.packages/'mathlib'
        lib = dep/'.lake/build/lib/lean/Mathlib'
        lib.mkdir(parents=True)
        (dep/'Mathlib').mkdir()
        self.source = dep/'Mathlib/Example.lean'
        name = '_root_.Demo.base'
        self.source.write_text(f'def {name} := 0\n')
        def git(*args):
            return subprocess.check_output(['git', *args], cwd=dep).decode().strip()
        git('init','-q')
        git('add','Mathlib/Example.lean')
        git('-c','user.name=Fixture','-c','user.email=test@example.org',
            'commit','-qm','Fixture')
        self.pin = dict(name='mathlib', type='git', rev=git('rev-parse','HEAD'))
        (self.root/'lake-manifest.json').write_text(json.dumps(dict(packages=[self.pin])))
        self.olean = lib/'Example.olean'
        self.olean.write_bytes(b'compiled')
        self.ilean = lib/'Example.ilean'
        self.ilean.write_text(json.dumps(dict(version=5, module='Mathlib.Example',
            decls={'Demo.base':[0,0,0,25,0,4,0,4+len(name)]})))
        self.root_info = self.root/'Main.ilean'
        self.root_info.write_text(json.dumps(dict(version=5, module='Main', decls={})))
        self.runner = SimpleNamespace(check=lambda _: None)
        self.name = 'Demo.base.congr_simp'

    def plan(self, name=None, authored=False, key=None, theorem=True):
        from .dependency_helpers import discover, freeze
        name = name or ('.'.join(map(str, key)) if key else self.name)
        decl = dict(name=name, key=key or name.split('.'), theorem=theorem, canonical_module='Main')
        self.before = [dict(module='Main', declarations=[decl])]
        self.after = [dict(module='Main', declarations=[])]
        mapping = dict(commands=[dict(anchors=[name], id=0)] if authored else [],
                       records=[dict(decl, module='Main', command_id=None)],
                       ilean_evidence={'Main':dict(path=str(self.root_info), sha256=sha(self.root_info))})
        deps = discover(self.root, self.packages, mapping, self.runner)
        return freeze(self.before, [], mapping, deps)

    def audit(self, expected):
        from .generated_inventory import check
        return check(self.before, self.after, [], expected)

    def test_dependency_copy_requires_both_witnesses_and_lost_occurrence(self):
        from .expected_inventory import digest
        expected = self.plan()
        decl = self.before[0]['declarations'][0]
        self.before.append(dict(module='Kept', declarations=[dict(decl)]))
        self.after.append(dict(module='Kept', declarations=[dict(decl, canonical_module='Kept')]))
        expected['baseline_sha256'] = digest(self.before)
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            self.audit(expected)
        witnesses = expected['dependency_disappearances']
        witnesses.append(dict(witnesses[0], module='Kept'))
        self.assertEqual(self.audit(expected)['change_counts'], dict(owner_change=1, disappearance=1))
        self.after[0]['declarations'] = [decl]
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            self.audit(expected)

    def test_import_order_can_move_the_owner_between_surviving_copies(self):
        from .expected_inventory import digest
        expected = self.plan()
        decl = self.before[0]['declarations'][0]
        moved = dict(decl, canonical_module='Kept')
        self.before.append(dict(module='Kept', declarations=[dict(decl)]))
        self.after = [dict(module=m, declarations=[dict(moved)]) for m in ('Main', 'Kept')]
        expected['baseline_sha256'] = digest(self.before)
        # Both surviving copies need a pinned source witness.
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            self.audit(expected)
        witnesses = expected['dependency_disappearances']
        witnesses.append(dict(witnesses[0], module='Kept'))
        receipt = self.audit(expected)
        self.assertEqual(receipt['change_counts'], dict(owner_change=2))
        self.assertEqual({e['module'] for e in receipt['generated_changes']}, {'Main', 'Kept'})
        # The copies must agree on the owner, and it must stay a theorem.
        for index, change in [(0, dict(canonical_module='Main')), (1, dict(canonical_module='Main')),
                              (0, dict(theorem=False)), (1, dict(theorem=False)),
                              (0, dict(canonical_module='Elsewhere'))]:
            with self.subTest(index=index, change=change):
                original = self.after[index]['declarations']
                self.after[index]['declarations'] = [dict(moved, **change)]
                with self.assertRaisesRegex(ValueError, 'source/unknown'):
                    self.audit(expected)
                self.after[index]['declarations'] = original

    def test_import_order_can_move_the_owner_to_a_dependency(self):
        from .expected_inventory import digest
        expected = self.plan()
        decl = self.before[0]['declarations'][0]
        self.before.append(dict(module='Plain', declarations=[]))
        expected['baseline_sha256'] = digest(self.before)
        self.after.append(dict(module='Plain', declarations=[]))
        self.after[0]['declarations'] = [dict(decl, canonical_module='Mathlib.Other')]
        self.assertEqual(self.audit(expected)['change_counts'], dict(owner_change=1))
        # A project module without a copy cannot be the owner.
        self.after[0]['declarations'] = [dict(decl, canonical_module='Plain')]
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            self.audit(expected)
        # The helper still needs its pinned source witness.
        self.after[0]['declarations'] = [dict(decl, canonical_module='Mathlib.Other')]
        expected['dependency_disappearances'] = []
        with self.assertRaisesRegex(ValueError, 'source/unknown'):
            self.audit(expected)

    def test_copy_requires_identical_kernel_checked_theorem(self):
        from .dependency_audit import verify_surviving_copy
        key = tuple(self.name.split('.'))
        row = dict(owner='Keep', kind='theorem', kernel_proposition_checked=True,
                   kernel_proposition=True, type_sha256='type', value_sha256=['body'], identity_sha256='id')
        verify_surviving_copy('Keep', key, row, row)
        for change in [dict(kernel_proposition=False), dict(kernel_proposition_checked=False),
                       dict(kind='definition'), dict(owner='Drop'), dict(value_sha256=[]),
                       dict(type_sha256='other'),
                       dict(value_sha256=['other']), dict(identity_sha256='other')]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_surviving_copy('Keep', key, row, dict(row, **change))

    def test_mathlib_owned_disappearance(self):
        from .dependency_helpers import helper_lines
        events = self.audit(self.plan())['generated_changes']
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['dependency_module'], 'Mathlib.Example')
        self.assertIn(self.name, '\n'.join(helper_lines(events)))

    def test_equation_lemmas_disappear_only_with_a_matching_private_prefix(self):
        from .expected_inventory import digest
        from .generated_inventory import dependency_helper
        parent = ('Demo', 'base')
        for key, expected in [
                ((*parent, 'eq_1'), (parent, 'eq_1')),
                ((*parent, 'eq_def'), (parent, 'eq_def')),
                (('_private', 'Main', 0, *parent, 'eq_1'), (parent, 'eq_1')),
                (('_private', 'Other', 0, *parent, 'eq_1'), None),
                (('_private', 'Main', 1, *parent, 'eq_1'), None),
                (('_private', 'Main', '0', *parent, 'eq_1'), None),
                (('_private', 'Main', *parent, 'eq_1'), None),
                (('_private', 'Main', 0, *parent, 'congr_simp'), None),
                ((*parent, 'eq_1', 'extra'), None),
                ((*parent, 'eq_'), None),
                ((*parent, 'eq_1x'), None),
                (('eq_1',), None)]:
            with self.subTest(key=key):
                self.assertEqual(dependency_helper(key, 'Main'), expected)
        for key in [[*parent, 'eq_1'], ['_private', 'Main', 0, *parent, 'eq_1']]:
            with self.subTest(key=key):
                expected = self.plan(key=key)
                self.assertEqual([(e['kind'], e['family']) for e in self.audit(expected)['generated_changes']],
                                 [('disappearance', 'eq_1')])
                row = self.before[0]['declarations'][0]
                self.after[0]['declarations'] = [dict(row, canonical_module='Mathlib.Other')]
                if key[0] == '_private':
                    with self.assertRaisesRegex(ValueError, 'source/unknown'):
                        self.audit(expected)
                # A definition with this name isn't a helper lemma, so Lean has to look at what uses it.
                expected = self.plan(key=key, theorem=False)
                event, = self.audit(expected)['generated_changes']
                self.assertTrue(event['hidden'] and 'dependency_module' not in event)

    def test_unknown_wrong_parent_and_authored(self):
        for name in ['Demo.base.made_up', 'Demo.base.congr_simp.extra', self.name]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError,'source/unknown'):
                self.audit(self.plan(name, authored=name == self.name))
        self.root_info.write_text(json.dumps(dict(version=5, module='Main',
                                                 decls={self.name:[0]*8})))
        with self.assertRaisesRegex(ValueError,'source/unknown'):
            self.audit(self.plan())

    def test_changed_artifacts_and_unpinned_source(self):
        expected = self.plan()
        for path in (self.source, self.olean, self.ilean):
            original = path.read_bytes()
            path.write_bytes(original+b' ')
            with self.assertRaisesRegex(ValueError,'artifacts changed'):
                self.audit(expected)
            path.write_bytes(original)
        self.source.write_bytes(self.source.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'manifest pin'):
            self.plan()

    def test_changed_candidate_copy(self):
        import shutil
        from .dependency_helpers import verify_copy
        expected = self.plan()
        candidate = self.root/'candidate'
        shutil.copytree(self.root/'.lake', candidate/'.lake')
        shutil.copy(self.root/'lake-manifest.json', candidate)
        verify_copy(self.root, candidate, expected)
        (candidate/self.olean.relative_to(self.root)).write_bytes(b'other')
        with self.assertRaisesRegex(ValueError, 'candidate dependency artifact changed'):
            verify_copy(self.root, candidate, expected)

    def test_lean_must_confirm_a_hidden_helper(self):
        # The name says nothing about where `Demo.other` is, or about what uses the helper.
        # The inventory only passes the question on.
        from .expected_inventory import digest
        private = ['_private', 'Main', 0, 'Demo', 'other', 'match_1']
        for key, theorem in ((['Demo', 'other', 'congr_simp'], True), (['Demo', 'other', 'induct'], True),
                             ([*private, 'eq_1'], True), ([*private, 'splitter'], False),
                             ([*private, 'congr_eq_2', '_sparseCasesOn_1'], False)):
            with self.subTest(key=key):
                expected = self.plan(key=key, theorem=theorem)
                question = dict(key=key, module='Main', source_key=['Demo', 'other'])
                self.assertEqual(self.audit(expected)['hidden_helpers'], [dict(question, kind='disappearance')])
                row = self.before[0]['declarations'].pop()
                self.after[0]['declarations'] = [row]
                expected['baseline_sha256'] = digest(self.before)
                self.assertEqual(self.audit(expected)['hidden_helpers'], [dict(question, kind='appearance')])
                # A dependency can have a copy too, but only of a theorem.
                self.after[0]['declarations'] = [dict(row, canonical_module='Dep')]
                if theorem:
                    self.assertEqual(self.audit(expected)['hidden_helpers'], [dict(question, kind='appearance', shared_with='Dep')])
                else:
                    with self.assertRaisesRegex(ValueError, 'source/unknown'):
                        self.audit(expected)
                self.after[0]['declarations'] = [row]
                # Someone wrote this name, or the plan doesn't say.
                for names in ([key], None):
                    expected['written_helper_names'] = names
                    if names is None:
                        del expected['written_helper_names']
                    with self.assertRaisesRegex(ValueError, 'source/unknown'):
                        self.audit(expected)
        # A definition that another module could have must be gone everywhere.
        for key in (['Demo', 'other', 'hcongr_2'], [*private, 'eq_1'], ['_private', 'Other', 0, *private[3:], 'splitter']):
            with self.subTest(key=key):
                expected = self.plan(key=key, theorem=False)
                self.assertEqual([h['kind'] for h in self.audit(expected)['hidden_helpers']], ['disappearance'])
                self.before[0]['declarations'], self.after[0]['declarations'] = [], self.before[0]['declarations']
                expected['baseline_sha256'] = digest(self.before)
                with self.assertRaisesRegex(ValueError, 'source/unknown'):
                    self.audit(expected)

    def test_extra_or_changed_still_fails(self):
        expected = self.plan()
        for change in [dict(theorem=False), dict(theorem=False, canonical_module='Mathlib.Other'),
                       dict(key=['Demo','other','made_up'])]:
            self.after[0]['declarations'] = [dict(self.before[0]['declarations'][0], **change)]
            with self.assertRaisesRegex(ValueError,'source/unknown'):
                self.audit(expected)


if __name__ == '__main__':
    unittest.main()
