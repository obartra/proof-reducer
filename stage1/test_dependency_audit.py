"""Pure fail-closed controls for dependency identity snapshots."""
import copy,json,signal,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from .dependency_audit import compare_snapshots,read_snapshot
from .shared_replay import V01, shared

class CrashedHelperTests(unittest.TestCase):
    def start(self, script):
        """Run a helper whose compiled program is this shell script."""
        from . import native_helpers
        from .runtime import CommandFailed
        helper=Path('Helper.lean');programs=[]
        adapter=SimpleNamespace(_native_helpers={helper:['sh','-c',script]})
        def start(program):
            programs.append(program[0])
            code=0 if program[0]=='lean' else subprocess.run(program).returncode
            if code:raise CommandFailed(dict(step='audit',log='audit.log',exit_code=code))
            return 'passed'
        def run():
            return native_helpers.run(adapter,None,helper,start)
        return run,programs

    def test_lean_interprets_a_helper_that_crashes(self):
        for script in ('kill -BUS $$','kill -SEGV $$','exit $((128+%d))'%signal.SIGBUS):
            run,programs=self.start(script)
            self.assertEqual(run(),'passed')
            self.assertEqual(programs,['sh','lean'])
            run()
            self.assertEqual(programs,['sh','lean','lean'])  # The rest of the run doesn't try it again.

    def test_macos_links_helpers_without_shared_libraries(self):
        from . import native_helpers
        for system in ('Darwin','Linux'):
            with self.subTest(system), tempfile.TemporaryDirectory() as d:
                root=Path(d);cache=root/'cache';cache.mkdir();helper=root/'Helper.lean';helper.write_text('')
                links=[];tried=[]
                def run(_,label,*args,**kw):
                    if label=='link-helper':links.append(args);Path(args[args.index('-o')+1]).write_text('program')
                adapter=SimpleNamespace(commit='abc',run=run,new_path=lambda name,suffix='':root/(name+suffix),
                                        runner=SimpleNamespace(admit=lambda *a,**kw:None))
                # A program that an earlier version linked to Lean's shared libraries.
                old=cache/f'helper-Helper-abc-{system}-{native_helpers.platform.machine()}-{native_helpers.sha(helper)}'
                old.write_text('shared')
                def works(_,__,binary):tried.append(binary);return binary.is_file()
                with patch.dict('os.environ',STAGE1_STREAM_CACHE=str(cache),PROOF_REDUCER_INTERPRET=''), \
                        patch('platform.system',return_value=system), patch.object(native_helpers,'works',works), \
                        patch.object(native_helpers,'shared_libraries',return_value=['-lleanshared']):
                    program,=native_helpers.build(adapter,root,helper)
                if system=='Linux':
                    self.assertEqual((program,links),(str(old),[]));continue
                self.assertNotIn(old,tried)
                self.assertIn('helper-static-Helper',program)
                self.assertEqual([a[-1] for a in links],['-rdynamic'])
                self.assertFalse(any('-lleanshared' in a for a in links))

    def test_a_failed_or_stopped_helper_does_not_run_again(self):
        from .runtime import CommandFailed
        for script in ('exit 1','kill -KILL $$','kill -TERM $$','exit 137'):
            run,programs=self.start(script)
            with self.assertRaises(CommandFailed):run()
            self.assertEqual(programs,['sh'])


class AuditContextPlanningTests(unittest.TestCase):
    def row(self,module,imports=(),names=()):
        return dict(module=module,imports=list(imports),declarations=[dict(key=[n],canonical_module=module) for n in names])
    def test_independent_duplicate_names_never_coimport_or_steal_target(self):
        from .audit_contexts import plan_contexts
        rows=[self.row('Data',names=['payload']),self.row('Solution',['Data'],['target']),
              self.row('Challenge',names=['payload','target']),self.row('Other',['Data'],['spare'])]
        groups=plan_contexts(rows,['Challenge','Solution','Data','Other'],{'target':'Solution'})
        self.assertEqual(len(groups),2)
        main=next(g for g in groups if g['targets'])
        self.assertEqual(main['targets'],['target']);self.assertNotIn('Challenge',main['closure'])
        self.assertTrue({'Data','Other','Solution'}<=set(main['closure']))
        self.assertEqual(next(g for g in groups if 'Challenge' in g['modules'])['targets'],[])
    def test_real_collision_inside_one_import_closure_still_fails(self):
        from .audit_contexts import plan_contexts
        rows=[self.row('A',names=['payload']),self.row('B',['A'],['payload','target'])]
        with self.assertRaisesRegex(ValueError,'internally ambiguous'):
            plan_contexts(rows,['A','B'],{'target':'B'})
    def test_missing_context_metadata_never_drops_a_module(self):
        from .audit_contexts import plan_contexts
        with self.assertRaisesRegex(ValueError,'lacks compiled module'):
            plan_contexts([self.row('A',names=['target'])],['A','Missing'],{'target':'A'})
    def test_shared_import_has_one_canonical_owner(self):
        from .audit_contexts import plan_contexts
        a=self.row('A',names=['payload']);b=self.row('B',['A'],['target'])
        b['declarations'].append(dict(key=['payload'],canonical_module='A'))
        self.assertEqual(len(plan_contexts([a,b],['A','B'],{'target':'B'})),1)

    def test_external_owner_requires_a_local_kernel_proof(self):
        from unittest.mock import patch
        from .dependency_audit import isolated_events
        key = ('Dep', 'f', 'congr_simp')
        rows = [dict(module='App', declarations=[dict(key=key, canonical_module='Dep.Other')])]
        event = dict(module='App', key=key, source_key=key[:-1], dependency_module='Dep.Basic',
                     family='congr_simp', kind='disappearance', before=['Dep.Other', True], after=None)
        good = dict(kernel_proposition=True, kernel_proposition_checked=True, owner='App',
                    kind='theorem', type_sha256='type', value_sha256=['body'])
        with patch('stage1.dependency_audit.snapshot') as snap:
            for change in [dict(owner='Dep.Other'), dict(kind='definition'),
                           dict(kernel_proposition_checked=False), dict(value_sha256=[])]:
                snap.return_value = ({'declarations': {key: dict(good, **change)}}, {})
                with self.assertRaisesRegex(ValueError, 'unverified isolated'):
                    isolated_events(None, None, None, rows, [event])
            snap.return_value = ({'declarations': {key: good}}, {})
            for change in [dict(dependency_module=None), dict(kind='kind_change'),
                           dict(before=['Missing', True]), dict(source_key=['Other'])]:
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    isolated_events(None, None, None, rows, [dict(event, **change)])
            ordinary, receipts = isolated_events(None, None, None, rows, [event])
            self.assertEqual(ordinary, [])
            self.assertEqual(receipts[0]['event'], event)


class DependencyAuditTests(unittest.TestCase):
    def baseline(self):
        return {'header':{'targets':['target']},'declarations':{('payload',):{'name':'payload','kind':'definition','protected':True,'identity_sha256':'old'}},'axioms':[]}
    def test_changed_definition_body_under_unchanged_target_fails(self):
        before=self.baseline();after=copy.deepcopy(before);after['declarations'][('payload',)]['identity_sha256']='new'
        self.assertEqual(before['header'],after['header'])
        with self.assertRaisesRegex(ValueError,'target dependency identity changed'):compare_snapshots(before,after)
    def test_missing_definition_fails(self):
        before=self.baseline();after=copy.deepcopy(before);after['declarations']={}
        with self.assertRaisesRegex(ValueError,'missing'):compare_snapshots(before,after)
    def test_unchanged_definitions_pass(self):
        self.assertEqual(compare_snapshots(self.baseline(),self.baseline())['protected_declarations'],1)
    def test_kernel_prop_change_passes_but_prop_to_data_fails(self):
        before=self.baseline();old=before['declarations'][('payload',)]
        old.update(kernel_proposition_checked=True,kernel_proposition=True)
        after=copy.deepcopy(before);after['declarations'][('payload',)]['identity_sha256']='new-proof'
        self.assertTrue(compare_snapshots(before,after)['passed'])
        after['declarations'][('payload',)]['kernel_proposition']=False
        with self.assertRaisesRegex(ValueError,'target dependency identity changed'):compare_snapshots(before,after)
    def rows(self):
        return [{'schema':1,'modules':['M'],'root_modules':['M'],'identity_scope':'root-package-target-dependencies-v1','targets':['target'],'required':[]},
            {'node':0,'tag':'nat','payload':7,'children':[]},
            {'declaration':['target'],'name':'target','kind':'definition','owner':'M','protected':True,'type_node':0,'value_nodes':[0],'extra':[],'level_params':[]},
            {'complete':True,'nodes':1,'declarations':1,'axioms':[]}]
    def parse(self,rows):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'snapshot.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows));return read_snapshot(p)
    def test_original_fingerprint_invalidation_and_fresh_prop(self):
        from .dependency_audit import compiled_key
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'lean-toolchain').write_text('pin')
            obj=root/'.lake/build/lib/lean/M.olean'
            obj.parent.mkdir(parents=True)
            obj.write_bytes(b'abc')
            initial=compiled_key(root,['M'])[0]
            obj.write_bytes(b'abd')
            changed=compiled_key(root,['M'])[0]
            self.assertNotEqual(initial,changed)
            obj.with_suffix('.olean.private').write_bytes(b'private')
            self.assertNotEqual(changed,compiled_key(root,['M'])[0])
            cache={}
            def parse(value,prop):
                rows=self.rows()
                rows[1]['payload']=value
                rows[2].update(kernel_proposition_checked=True,kernel_proposition=prop)
                path=root/'snapshot'
                path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                return read_snapshot(path,fingerprints=cache)['declarations'][('target',)]
            a=parse(7,False)
            cached=cache[('target',)]
            b=parse(7,True)
            self.assertIs(cached,cache[('target',)])
            self.assertTrue(b['kernel_proposition'])
            self.assertEqual(a['identity_sha256'],b['identity_sha256'])
            self.assertNotEqual(a['identity_sha256'],parse(8,False)['identity_sha256'])

    def test_shadow_compares_ownership_and_prop_certificates(self):
        from .dependency_audit import semantic_snapshot
        data=self.parse(self.rows())
        data['header']['replayed_root_modules']=['M']
        data['removed_owner_certificate']={'affected_modules':[]}
        for field,value in [('owner','Other'),('kernel_proposition',True),
                            ('kernel_proposition_checked',False),('identity_sha256','changed')]:
            changed=copy.deepcopy(data)
            changed['declarations'][('target',)][field]=value
            self.assertNotEqual(semantic_snapshot(changed),semantic_snapshot(data))

    def test_missing_or_inconsistent_replay_markers_fail_closed(self):
        from .dependency_audit import execution_marker
        data=self.parse(self.rows())
        data['header']['replayed_root_modules']=['M']
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'out'
            part=str((Path(tmp)/'M.olean').resolve())
            paths={part:'digest'}
            marker=dict(single_import_state=True,mode='candidate',total=1,
                        paths=[part],root_modules=1,original=0,replayed=1,compiled_only=0)
            def check():
                return execution_marker(output,'candidate',data,paths)
            with self.assertRaises(FileNotFoundError):check()
            path=Path(str(output)+'.execution.json')
            path.write_text(json.dumps(marker))
            self.assertEqual(check(),marker)
            for bad in [dict(single_import_state=False),dict(mode='original'),
                        dict(total=0),dict(replayed=0),dict(compiled_only=1),
                        dict(paths=['elsewhere'])]:
                path.write_text(json.dumps(marker|bad))
                with self.assertRaises(ValueError):check()

    def context_reference_fixture(self):
        rows=[dict(module='Shared',imports=[],declarations=[dict(key=['gone'],canonical_module='Shared')]),
              dict(module='A',imports=['Shared'],declarations=[dict(key=['target'],canonical_module='A')]),
              dict(module='B',imports=['Shared'],declarations=[dict(key=['target'],canonical_module='B')])]
        return dict(passed=True,compiled_context_modules=[dict(r,removed=[],added=[]) for r in rows],generated_changes=[],retained_helpers=[],
                    retained_helper_modules=[],removed_source_owners=[dict(module='Shared')],
                    reference_modules=['Shared','A','B'])
    def test_isolated_reference_certificates_must_cover_every_context(self):
        from unittest.mock import patch
        from .dependency_audit import audit_pair
        inventory=self.context_reference_fixture()
        def checked(*args):
            return dict(passed=True,protected_declarations=0,axioms=[],
                        baseline=dict(removed_owner_affected_modules=['Shared','A']))
        with patch('stage1.dependency_audit._audit_pair_single',side_effect=checked):
            with self.assertRaisesRegex(ValueError,'kept-reference coverage differs'):
                audit_pair(None,'candidate','baseline',{'target':'A'},inventory)
    def test_all_isolated_reference_checks_run_and_target_owner_stays_fixed(self):
        from unittest.mock import patch
        from .dependency_audit import audit_pair
        calls=[]
        def checked(adapter,root,baseline,owners,inventory):
            calls.append((owners,inventory['reference_modules'],inventory['removed_source_owners']))
            return dict(passed=True,protected_declarations=0,axioms=[],
                        baseline=dict(removed_owner_affected_modules=inventory['reference_modules']))
        with patch('stage1.dependency_audit._audit_pair_single',side_effect=checked):
            result=audit_pair(None,'candidate','baseline',{'target':'A'},self.context_reference_fixture())
        self.assertTrue(result['passed']);self.assertEqual(len(calls),2)
        self.assertEqual([c[0] for c in calls],[{'target':'A'},{}])
        self.assertEqual({m for c in calls for m in c[1]},{'A','B','Shared'})
        self.assertTrue(all(c[2]==[dict(module='Shared')] for c in calls))

    def proof_rows(self, first, second, value=7, prop=True, nested='first'):
        """Data that uses two generated proofs; the second's type mentions one."""
        def const(node, *name): return {'node':node,'tag':'const','payload':[list(name),[]],'children':[]}
        def app(node, *children): return {'node':node,'tag':'app','payload':None,'children':list(children)}
        def decl(name, kind, type_node, values, proposition):
            return {'declaration':name,'name':'.'.join(name),'kind':kind,'owner':'M','protected':kind=='definition',
                    'type_node':type_node,'value_nodes':values,'extra':[],'level_params':[],
                    'kernel_proposition_checked':True,'kernel_proposition':proposition}
        return [self.rows()[0],
            const(0,'P'), const(1,'Q'), const(2,'data',first), const(3,'data',second),
            app(4,1,2 if nested=='first' else 3), {'node':5,'tag':'nat','payload':value,'children':[]},
            app(6,5,2), app(7,6,3), const(8,'Nat'),
            decl(['target'],'definition',8,[7],False),
            decl(['data',first],'theorem',0,[],prop), decl(['data',second],'theorem',4,[],prop),
            {'complete':True,'nodes':9,'declarations':3,'axioms':[]}]

    def compare_streams(self, before, after):
        from .dependency_audit import renumbered_proof_changes
        from .runtime import sha
        with tempfile.TemporaryDirectory() as tmp:
            sides=[]
            for name,rows in (('before',before),('after',after)):
                path=Path(tmp)/name
                path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                sides.append({**read_snapshot(path),'stream':(path,sha(path))})
            return compare_snapshots(*sides,renumbered_proof_changes(*sides))

    def test_generated_proof_numbers_may_change(self):
        before=self.proof_rows('_proof_1','_proof_2')
        self.assertEqual(self.compare_streams(before,before)['renumbered_generated_proofs'],[])
        after=self.proof_rows('_proof_2','_proof_1')
        self.assertEqual(self.compare_streams(before,after)['renumbered_generated_proofs'],['target'])

    def test_renumbered_proofs_never_hide_another_change(self):
        before=self.proof_rows('_proof_1','_proof_2')
        changed={
            'data value':self.proof_rows('_proof_2','_proof_1',value=8),
            'not certified':self.proof_rows('_proof_2','_proof_1',prop=False),
            'authored theorem':self.proof_rows('other','_proof_1')}
        # The references moved to proofs of different statements.
        moved=self.proof_rows('_proof_2','_proof_1',nested='second')
        for row in moved:
            if row.get('kind')=='theorem':
                row['type_node']={0:4,4:0}[row['type_node']]
        changed['different statements']=moved
        universes=copy.deepcopy(self.proof_rows('_proof_2','_proof_1'))
        universes[3]['payload'][1]=[['zero']]
        changed['universe arguments']=universes
        for name,after in changed.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError,'target dependency identity changed'):
                self.compare_streams(before,after)

    def test_target_statement_is_compared_in_full(self):
        def theorem(rows, **change):
            return [{**r,'kind':'theorem','kernel_proposition':True,'protected':False,'value_nodes':[],
                     'type_node':7,**change} if r.get('name')=='target' else r for r in rows]
        before=theorem(self.proof_rows('_proof_1','_proof_2'))
        renumbered=theorem(self.proof_rows('_proof_2','_proof_1'))
        self.assertEqual(self.compare_streams(before,renumbered)['renumbered_generated_proofs'],['target'])
        changed={'type':theorem(self.proof_rows('_proof_1','_proof_2',value=8)),
                 'type and numbers':theorem(self.proof_rows('_proof_2','_proof_1',value=8)),
                 'universes':theorem(self.proof_rows('_proof_1','_proof_2'),level_params=['u']),
                 'kind':theorem(self.proof_rows('_proof_1','_proof_2'),kind='axiom')}
        for name,after in changed.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError,'target statement changed'):
                self.compare_streams(before,after)

    def universe_rows(self, *names, used=0, sort='Sort'):
        """A definition whose value mentions one of its universe parameters."""
        parts=lambda n:[int(p) if p.isdigit() else p for p in n.split('.')]
        return [self.rows()[0],
            {'node':0,'tag':'sort','payload':['succ',['param',parts(names[used])]],'children':[]},
            {'node':1,'tag':'const','payload':[[sort],[['param',parts(names[used])]]],'children':[]},
            {'declaration':['target'],'name':'target','kind':'definition','owner':'M','protected':True,'type_node':0,
             'value_nodes':[1],'extra':[],'level_params':list(names),'kernel_proposition_checked':True,'kernel_proposition':False},
            {'complete':True,'nodes':2,'declarations':1,'axioms':[]}]

    def test_made_up_universe_names_may_change(self):
        name='v._@.M.12._hygCtx._hyg.'
        before=self.universe_rows(name+'9','w')
        self.assertEqual(self.compare_streams(before,self.universe_rows(name+'5','w'))['renumbered_generated_proofs'],['target'])
        two=self.universe_rows(name+'9',name+'10')
        self.assertEqual(self.compare_streams(two,self.universe_rows(name+'10',name+'9'))['renumbered_generated_proofs'],['target'])
        for case,old,new in (('other parameter',two,self.universe_rows(name+'9',name+'10',used=1)),
                             ('authored name',before,self.universe_rows(name+'5','x')),
                             ('authored name in its place',before,self.universe_rows('v','w')),
                             ('order',before,self.universe_rows('w',name+'5',used=1)),
                             ('value',before,self.universe_rows(name+'5','w',sort='Other'))):
            with self.subTest(case), self.assertRaisesRegex(ValueError,'target statement changed|identity changed'):
                self.compare_streams(old,new)

    def test_generated_proofs_that_refer_to_each_other_are_rejected(self):
        before=self.proof_rows('_proof_1','_proof_2')
        after=self.proof_rows('_proof_2','_proof_1',nested='second')
        with self.assertRaisesRegex(ValueError,'refer to each other'):
            self.compare_streams(before,after)

    def test_streamed_hashes_are_sha256(self):self.assertEqual(len(self.parse(self.rows())['declarations'][('target',)]['identity_sha256']),64)
    def test_incomplete_stream_rejected(self):
        with self.assertRaisesRegex(ValueError,'incomplete'):self.parse(self.rows()[:-1])
    def test_forward_node_reference_rejected(self):
        rows=self.rows();rows[1]['children']=[1]
        with self.assertRaisesRegex(ValueError,'forward'):self.parse(rows)
    def test_duplicate_declaration_rejected(self):
        rows=self.rows();rows.insert(3,copy.deepcopy(rows[2]))
        with self.assertRaisesRegex(ValueError,'duplicate'):self.parse(rows)
    def test_hidden_forbidden_axiom_rejected(self):
        rows=self.rows();rows[-1]['axioms']=['sorryAx']
        with self.assertRaisesRegex(ValueError,'forbidden axiom'):self.parse(rows)
    def test_external_definition_row_cannot_be_hashed(self):
        rows=self.rows();rows[2]['owner']='PinnedDependency'
        with self.assertRaisesRegex(ValueError,'outside its root-package scope'):self.parse(rows)
    def test_legacy_or_forged_root_scope_is_rejected(self):
        for change in ['missing','other-module']:
            rows=self.rows()
            if change=='missing':rows[0].pop('identity_scope')
            else:rows[0]['root_modules']=['Other']
            with self.assertRaisesRegex(ValueError,'scope'):self.parse(rows)
    def test_missing_target_rejected(self):
        rows=self.rows();rows[0]['targets']=['missing']
        with self.assertRaisesRegex(ValueError,'omitted'):self.parse(rows)

class AuxiliaryAuthorityTests(unittest.TestCase):
    def data(self):
        from .dependency_audit import audit_auxiliary_changes
        self.audit=audit_auxiliary_changes
        helper={'name':'d.eq_1','kind':'theorem','lean_auxiliary':False,'proof_irrelevant':False,
                'kernel_proposition_checked':True,'kernel_proposition':True,'identity_sha256':'proof','owner':'M'}
        before={'declarations':{('d',):{'kind':'definition'},('d','eq_1'):helper}}
        after=copy.deepcopy(before)
        plan={'passed':True,'planned_removed_keys':[], 'generated_changes':[{'key':['d','eq_1'],'source_key':['d'],'kind':'owner_change','module':'M','before':['M',True],'after':['N',True]}]}
        return before,after,plan
    def test_kernel_proposition_owner_change_passes_without_flags(self):
        b,a,p=self.data();a['declarations'][('d','eq_1')]['owner']='N'
        self.assertEqual(self.audit(b,a,p)['changes'],1)
    def test_identical_private_helper_needs_no_auxiliary_or_prop_flags(self):
        b,a,p=self.data();p['generated_changes']=[];p['retained_helpers']=[{'key':['d','eq_1'],'source_key':['d']}]
        for snapshot in [b,a]:
            snapshot['declarations'][('d','eq_1')].pop('kernel_proposition_checked')
            snapshot['declarations'][('d','eq_1')].pop('kernel_proposition')
        self.assertEqual(self.audit(b,a,p)['kept_definition_helpers_checked'],[['d','eq_1']])
    def test_metadata_flag_is_not_kernel_proposition_authority(self):
        b,a,p=self.data();a['declarations'][('d','eq_1')].update(lean_auxiliary=True,proof_irrelevant=True,kernel_proposition_checked=False)
        with self.assertRaisesRegex(ValueError,'kernel proposition'):self.audit(b,a,p)
    def test_non_proposition_owner_change_fails_even_identical_body(self):
        b,a,p=self.data();a['declarations'][('d','eq_1')]['kernel_proposition']=False
        with self.assertRaisesRegex(ValueError,'kernel proposition'):self.audit(b,a,p)
    def test_changed_kept_nonprop_helper_body_fails(self):
        b,a,p=self.data();p['generated_changes']=[];p['retained_helpers']=[{'key':['d','eq_1'],'source_key':['d']}]
        for snapshot in [b,a]:snapshot['declarations'][('d','eq_1')]['kernel_proposition']=False
        a['declarations'][('d','eq_1')]['identity_sha256']='changed'
        with self.assertRaisesRegex(ValueError,'helper type or body identity'):self.audit(b,a,p)
    def test_kept_proposition_helper_can_disappear(self):
        b,a,p=self.data();del a['declarations'][('d','eq_1')];p['generated_changes'][0].update(kind='disappearance',after=None)
        self.assertEqual(self.audit(b,a,p)['changes'],1)
    def test_retained_proposition_helper_changed_type_and_body_passes(self):
        b,a,p=self.data();p['generated_changes']=[];p['retained_helpers']=[{'key':['d','eq_1'],'source_key':['d']}]
        a['declarations'][('d','eq_1')]['identity_sha256']='changed-proof'
        a['declarations'][('d','eq_1')]['type_sha256']='changed-proposition'
        self.assertTrue(self.audit(b,a,p)['passed'])
    def test_missing_metadata_for_present_event_side_fails(self):
        b,a,p=self.data();del a['declarations'][('d','eq_1')]
        with self.assertRaisesRegex(ValueError,'compiled metadata'):self.audit(b,a,p)
    def test_legacy_changes_need_authority(self):
        b,a,p=self.data();p['canonical_owner_changes']=[{}]
        with self.assertRaisesRegex(ValueError,'legacy'):self.audit(b,a,p)
    def test_new_proposition_helper_appearance_passes(self):
        b,a,p=self.data();del b['declarations'][('d','eq_1')];p['generated_changes'][0].update(kind='appearance',before=None)
        self.assertEqual(self.audit(b,a,p)['changes'],1)
    def test_extra_value_request_coverage_is_checked(self):
        helper=DependencyAuditTests();rows=helper.rows();rows[0]['value_keys']=[['missingProof']]
        with self.assertRaisesRegex(ValueError,'encoded name'):helper.parse(rows)
    def disappearing_helper_request(self,protected=False):
        from .dependency_audit import audit_pair
        from unittest.mock import patch
        b,a,p=self.data();key=('d','eq_1');del a['declarations'][key]
        p['generated_changes'][0].update(kind='disappearance',after=None)
        p['retained_helpers']=[{'key':list(key),'source_key':['d']}]
        p['actually_removed_keys']=[list(key)]
        for snapshot in [b,a]:
            snapshot.update(header={'targets':['target']},axioms=[])
            for name,row in snapshot['declarations'].items():row.update(protected=False,name='.'.join(name))
        b['declarations'][key]['protected']=protected
        if protected:
            b['declarations'][key]['kernel_proposition']=False
        calls=[];results=iter([b,a])
        def snapshot(*args,**kwargs):
            calls.append(kwargs);return next(results),{}
        with patch('stage1.dependency_audit.snapshot',side_effect=snapshot):
            if protected:
                with self.assertRaisesRegex(ValueError,'target dependency identity changed'):
                    audit_pair(None,'candidate','baseline',{'target':'M'},p)
            else:self.assertTrue(audit_pair(None,'candidate','baseline',{'target':'M'},p)['passed'])
        return calls,key
    def test_known_prop_helper_disappearance_keeps_baseline_certificate_without_candidate_request(self):
        calls,key=self.disappearing_helper_request()
        self.assertIn(key,calls[0]['values']);self.assertIn(key,calls[0]['inspect'])
        self.assertNotIn(key,calls[1]['values']);self.assertNotIn(key,calls[1]['inspect'])
        self.assertIn(('d',),calls[1]['inspect'])
    def test_missing_protected_target_dependency_still_requested_and_rejected(self):
        calls,key=self.disappearing_helper_request(protected=True)
        self.assertIn(list(key),calls[1]['required'])
    def test_candidate_cannot_omit_inventory_certificate(self):
        from .dependency_audit import audit_pair
        from unittest.mock import patch
        data={'header':{'targets':['target']},'declarations':{},'axioms':[]}
        with patch('stage1.dependency_audit.snapshot',return_value=(data,{})):
            with self.assertRaisesRegex(ValueError,'explicit source/unknown inventory certificate'):
                audit_pair(None,'candidate','baseline',{'target':'M'},None)
    def test_encoded_private_name_coverage(self):
        helper=DependencyAuditTests();rows=helper.rows();rows[0]['required_keys']=[['_private','M',17,'d']]
        with self.assertRaisesRegex(ValueError,'encoded name'):helper.parse(rows)

class RemovedSourceOwnerTests(unittest.TestCase):
    def data(self):
        from .dependency_audit import audit_auxiliary_changes
        self.audit=audit_auxiliary_changes
        witness=dict(key=['d','_f'],source_key=['d'],command_id=0,module='M',
                     source_sha256='authentic-source',start=0,end=10,path='M.lean',aliases=['M'])
        before={'declarations':{('d',):{'kind':'definition'},('d','_f'):{'kind':'definition'}},
                'removed_owner_certificate':{'complete':True,'kept_references':[],
                'owners':[dict(key=['d','_f'],source_key=['d'],module='M',compiled_prefix_owner=True)]}}
        after={'declarations':{}}
        plan={'passed':True,'planned_removed_keys':[['d'],['d','_f']],
              'actually_removed_keys':[['d'],['d','_f']],
              'removed_source_owners':[witness], 'generated_changes':[
              dict(key=['d','_f'],source_key=['d'],kind='disappearance',module='M',before=['M',False],after=None)]}
        return before,after,plan
    def test_removed_definition_structural_helper_passes_with_compiled_certificate(self):
        b,a,p=self.data();self.assertEqual(self.audit(b,a,p)['removed_owner_disappearances'],1)
    def test_source_plan_authorizes_certified_actual_helper_disappearance(self):
        b,a,p=self.data();p['planned_removed_keys']=[['d']]
        self.assertEqual(self.audit(b,a,p)['removed_owner_disappearances'],1)
    def test_missing_actual_disappearance_rejects_exception(self):
        b,a,p=self.data();p['actually_removed_keys']=[['d']]
        with self.assertRaisesRegex(ValueError,'witness'):self.audit(b,a,p)
    def test_name_pattern_and_planned_key_alone_never_authorize(self):
        b,a,p=self.data();p['removed_source_owners']=[]
        with self.assertRaisesRegex(ValueError,'kernel proposition'):self.audit(b,a,p)
    def test_kept_reference_even_outside_target_cone_rejects_exception(self):
        b,a,p=self.data();b['removed_owner_certificate']['kept_references']=[{'kept':['unrelated'],'helper':['d','_f']}]
        with self.assertRaisesRegex(ValueError,'no-kept-reference'):self.audit(b,a,p)
    def test_missing_compiled_certificate_rejects(self):
        b,a,p=self.data();b['removed_owner_certificate']=None
        with self.assertRaisesRegex(ValueError,'complete compiled'):self.audit(b,a,p)
    def test_owner_must_be_removed_source_command(self):
        b,a,p=self.data();p['planned_removed_keys']=[['d','_f']]
        with self.assertRaisesRegex(ValueError,'witness'):self.audit(b,a,p)
    def test_kept_helper_does_not_get_disappearance_exception(self):
        b,a,p=self.data();a['declarations'][('d','_f')]={'kind':'definition'}
        with self.assertRaisesRegex(ValueError,'witness'):self.audit(b,a,p)
    def test_compiled_owner_not_just_frozen_name_is_required(self):
        b,a,p=self.data();b['removed_owner_certificate']['owners'][0]['compiled_prefix_owner']=False
        with self.assertRaisesRegex(ValueError,'witness'):self.audit(b,a,p)

class PrivateSplitterTests(unittest.TestCase):
    key=['_private','M',0,'d','match_1','splitter']

    def data(self, kind='disappearance'):
        witness=dict(key=self.key,source_key=['d'],module='M',kind=kind)
        full={'declarations':{('d',):{'kind':'definition','owner':'M'},
                              tuple(self.key):{'kind':'definition','owner':'M','identity_sha256':'x'}},
              'removed_owner_certificate':dict(complete=True,splitter_references=[],
                  splitters=[dict(key=self.key,source_key=['d'],module='M')])}
        bare={'declarations':{('d',):{'kind':'definition','owner':'M'}}}
        gone=kind=='disappearance'
        event=dict(key=self.key,source_key=['d'],kind=kind,module='M',
                   before=['M',False] if gone else None,after=None if gone else ['M',False])
        plan={'passed':True,'actually_removed_keys':[self.key] if gone else [],'private_splitters':[witness],
              'generated_changes':[event],
              'retained_helpers':[dict(key=self.key,source_key=['d'])] if gone else []}
        return (full,bare,plan) if gone else (bare,full,plan)

    def test_only_a_complete_proof_only_certificate_authorizes_a_change(self):
        from .dependency_audit import audit_auxiliary_changes as audit
        for kind in ('disappearance','appearance'):
            side=0 if kind=='disappearance' else 1
            self.assertEqual(audit(*self.data(kind))['private_splitter_changes'],1)
            for change in (dict(splitter_references=[dict(kept=['e'],helper=self.key)]),
                           dict(complete=False),dict(splitters=[]),
                           dict(splitters=[dict(key=self.key,source_key=['d'],module='N')])):
                with self.subTest(kind=kind,change=change):
                    data=self.data(kind);data[side]['removed_owner_certificate'].update(change)
                    with self.assertRaisesRegex(ValueError,'private splitter'):audit(*data)
            data=self.data(kind);data[side]['declarations'][tuple(self.key)]['owner']='N'
            with self.assertRaisesRegex(ValueError,'witness'):audit(*data)
            data=self.data(kind);data[2]['private_splitters']=[]
            with self.assertRaisesRegex(ValueError,'kernel proposition'):audit(*data)

    def test_target_can_lose_only_an_authorized_splitter(self):
        from .dependency_audit import compare_snapshots
        helper=DependencyAuditTests();key=tuple(self.key)
        before,after=helper.baseline(),helper.baseline()
        row=dict(next(r for r in before['declarations'].values() if r['protected']),name='splitter')
        before['declarations'][key]=row
        with self.assertRaisesRegex(ValueError,'missing'):compare_snapshots(before,after)
        self.assertTrue(compare_snapshots(before,after,(),{key})['passed'])
        # A splitter that stays must keep its identity.
        after['declarations'][key]=dict(row,identity_sha256='changed')
        with self.assertRaisesRegex(ValueError,'identity changed'):compare_snapshots(before,after,(),{key})

    def test_every_rejected_change_is_reported(self):
        from .dependency_audit import audit_auxiliary_changes as audit
        b,a,p=self.data();p['private_splitters']=[];p['retained_helpers']=[]
        other=[*self.key[:3],'d','match_2','splitter']
        b['declarations'][tuple(other)]=dict(b['declarations'][tuple(self.key)])
        p['generated_changes'].append(dict(p['generated_changes'][0],key=other))
        with self.assertRaisesRegex(ValueError,'match_1.*match_2'):audit(b,a,p)

    def test_name_and_module_must_match(self):
        from .generated_inventory import private_splitter as ok
        self.assertTrue(ok(self.key,['d'],'M'))
        self.assertTrue(ok([*self.key,'_sparseCasesOn_2'],['d'],'M'))
        self.assertTrue(ok(self.key,['_private','N',0,'d'],'M'))
        self.assertTrue(ok([*self.key[:-1],'congr_eq_2','_sparseCasesOn_1'],['d'],'M'))
        self.assertFalse(ok([*self.key[:-1],'congr_eq_2'],['d'],'M'))
        for key,parent,module in [(self.key,['d'],'N'),(self.key,['e'],'M'),(self.key[3:],['d'],'M'),
                                  (['_private','M',1,*self.key[3:]],['d'],'M'),([*self.key,'x'],['d'],'M'),
                                  ([*self.key[:-1],'other'],['d'],'M'),(self.key[:-1],['d'],'M')]:
            with self.subTest(key=key,parent=parent,module=module):self.assertFalse(ok(key,parent,module))

class HiddenHelperTests(unittest.TestCase):
    private=['_private','M',0,'List','lookup','match_1','splitter']
    public=['List','lookup','eq_1']

    def data(self, key, kind):
        witness=dict(key=key,source_key=['List','lookup'],module='M',kind=kind)
        row=dict(kind='definition',owner='M',identity_sha256='x',type_sha256='t') if key==self.private else dict(
            kind='theorem',owner='M',identity_sha256='x',type_sha256='t',kernel_proposition_checked=True,kernel_proposition=True)
        full={'declarations':{tuple(key):row},'removed_owner_certificate':dict(
            complete=True,splitter_references=[],hidden_helpers=[dict(key=key,source_key=['List','lookup'],module='M')])}
        bare={'declarations':{}};gone=kind=='disappearance';side=['M',row['kind']=='theorem']
        event=dict(key=key,source_key=['List','lookup'],kind=kind,module='M',hidden=True,
                   before=side if gone else None,after=None if gone else side)
        plan={'passed':True,'hidden_helpers':[witness],'generated_changes':[event],'retained_helpers':[]}
        return (full,bare,plan) if gone else (bare,full,plan)

    def test_only_a_complete_certificate_authorizes_a_change(self):
        from .dependency_audit import audit_auxiliary_changes as audit
        for key in (self.private,self.public):
            for kind in ('disappearance','appearance'):
                side=0 if kind=='disappearance' else 1
                self.assertEqual(audit(*self.data(key,kind))['hidden_helper_changes'],1)
                for change in (dict(splitter_references=[dict(kept=['e'],helper=key)]),dict(complete=False),dict(hidden_helpers=[]),
                               dict(hidden_helpers=[dict(key=key,source_key=['List','lookup'],module='N')])):
                    with self.subTest(key=key,kind=kind,change=change):
                        data=self.data(key,kind);data[side]['removed_owner_certificate'].update(change)
                        with self.assertRaisesRegex(ValueError,'hidden helpers'):audit(*data)
                data=self.data(key,kind);data[2]['hidden_helpers'][0]['source_key']=['List']
                data[side]['removed_owner_certificate']['hidden_helpers'][0]['source_key']=['List']
                with self.assertRaisesRegex(ValueError,'witness'):audit(*data)

    def test_a_dependency_can_hold_a_copy_too(self):
        from .dependency_audit import audit_auxiliary_changes as audit
        for key,theorem,passes in ((self.public,True,True),(self.public,False,False),(self.private,True,False)):
            with self.subTest(key=key,theorem=theorem):
                data=self.data(key,'disappearance');data[0]['declarations'].clear()
                data[0]['removed_owner_certificate']['hidden_helpers'][0]['theorem']=theorem
                with self.assertRaisesRegex(ValueError,'witness'):audit(*data)
                data[2]['hidden_helpers'][0]['shared_with']='Dep'
                if passes:self.assertEqual(audit(*data)['hidden_helper_changes'],1)
                else:
                    with self.assertRaisesRegex(ValueError,'witness'):audit(*data)

    def test_the_compiled_helper_must_match(self):
        from .dependency_audit import audit_auxiliary_changes as audit
        data=self.data(self.private,'appearance');data[1]['declarations'][tuple(self.private)]['owner']='N'
        with self.assertRaisesRegex(ValueError,'hidden helper'):audit(*data)
        for change in (dict(kernel_proposition=False),dict(kind='definition')):
            data=self.data(self.public,'appearance');data[1]['declarations'][tuple(self.public)].update(change)
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'hidden helper'):audit(*data)
        # An equation can move to another module, but only with the same statement.
        data=self.data(self.public,'appearance');row=data[1]['declarations'][tuple(self.public)]
        data[0]['declarations'][tuple(self.public)]=dict(row,owner='N')
        self.assertTrue(audit(*data)['passed'])
        data[0]['declarations'][tuple(self.public)]['type_sha256']='other'
        with self.assertRaisesRegex(ValueError,'hidden helper'):audit(*data)

class PrivateRemovedOwnerTests(RemovedSourceOwnerTests):
    def test_native_private_resolution_needs_source_binding_and_lean_certificate(self):
        b,a,p=self.data();private=['_private','M',0,'d','_f'];w=p['removed_source_owners'][0]
        w.update(key=private,private_resolution=True);p['planned_removed_keys']=[['d'],private]
        p['generated_changes'][0]['key']=private;p['actually_removed_keys']=[['d'],private]
        b['declarations'][tuple(private)]=b['declarations'].pop(('d','_f'))
        cert=b['removed_owner_certificate']['owners'][0]
        cert.update(key=private,private_name_resolution=True,resolved_name=['d','_f'])
        self.assertEqual(self.audit(b,a,p)['removed_owner_disappearances'],1)
        cert['resolved_name']=['foreign','_f']
        with self.assertRaisesRegex(ValueError,'witness'):self.audit(b,a,p)

# This control runs under every supported native CI pin. It tests the public
# adapter, not a synthetic Merkle record, and preserves the baseline build.
import os,shutil
@unittest.skipUnless(os.getenv('PROOF_REDUCER_TEST_NATIVE')=='1' and shutil.which('lake'),'requires native Lean fixture pin')
class NativeDependencyIdentityTests(unittest.TestCase):
    def setUp(self):
        shared(self)

    def test_all_compiled_payload_fields_compare_without_record_beq(self):
        from .dependency_audit import HELPER
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-payload-fields-')).resolve()
        program=HELPER.read_text().rsplit('\nunsafe def main',1)[0]
        fields={
            'axiomInfo':('AxiomVal',{'isUnsafe':'!base.isUnsafe'}),
            'defnInfo':('DefinitionVal',{'value':'Lean.mkConst ``True','hints':'.regular 1','safety':'.safe','all':'base.all ++ [`changed]'}),
            'thmInfo':('TheoremVal',{'value':'Lean.mkConst ``True','all':'base.all ++ [`changed]'}),
            'opaqueInfo':('OpaqueVal',{'value':'Lean.mkConst ``True','isUnsafe':'!base.isUnsafe','all':'base.all ++ [`changed]'}),
            'inductInfo':('InductiveVal',{'numParams':'base.numParams + 1','numIndices':'base.numIndices + 1','all':'base.all ++ [`changed]','ctors':'base.ctors ++ [`changed]','numNested':'base.numNested + 1','isRec':'!base.isRec','isUnsafe':'!base.isUnsafe','isReflexive':'!base.isReflexive'}),
            'ctorInfo':('ConstructorVal',{'induct':'`changed','cidx':'base.cidx + 1','numParams':'base.numParams + 1','numFields':'base.numFields + 1','isUnsafe':'!base.isUnsafe'}),
            'recInfo':('RecursorVal',{'all':'base.all ++ [`changed]','numParams':'base.numParams + 1','numIndices':'base.numIndices + 1','numMotives':'base.numMotives + 1','numMinors':'base.numMinors + 1','rules':'[rule]','k':'!base.k','isUnsafe':'!base.isUnsafe'}),
            'quotInfo':('QuotVal',{'kind':'.ctor'})}
        lines=['unsafe def main (_ : List String) : IO Unit := do',
               '  let same := ProofReducer.DependencyAudit.sameCompiledConstant',
               '  let rule : Lean.RecursorRule := {ctor := `c, nfields := 0, rhs := Lean.mkConst ``True.intro}']
        checks=0
        for ctor,(kind,extra) in fields.items():
            lines+=['  do',f'    let base : Lean.{kind} := default',
                    f'    unless same (.{ctor} base) (.{ctor} base) do throw (IO.userError "{kind} identical")']
            checks+=1
            for field,value in {'name':'`changed','levelParams':'base.levelParams ++ [`u]','type':'Lean.mkConst ``True',**extra}.items():
                lines.append(f'    if same (.{ctor} base) (.{ctor} {{base with {field} := {value}}}) then throw (IO.userError "{kind}.{field} was ignored")')
                checks+=1
        lines+=['  let sameRules := ProofReducer.DependencyAudit.sameRecursorRules',
                '  unless sameRules [rule] [rule] do throw (IO.userError "same recursor rule")']
        for field,value in [('ctor','`different'),('nfields','1'),('rhs','Lean.mkConst ``False')]:
            lines.append(f'  if sameRules [rule] [{{rule with {field} := {value}}}] then throw (IO.userError "recursor rule {field}")')
        lines += ['  if sameRules [rule] [] || sameRules [] [rule] || sameRules [rule] [rule, rule] then throw (IO.userError "recursor rule list length")',
                  '  if ProofReducer.DependencyAudit.sameHints (.regular 7) (.regular 8) then throw (IO.userError "hint height")',
                  '  if ProofReducer.DependencyAudit.sameHints .opaque .abbrev then throw (IO.userError "hint kind")',
                  '  if ProofReducer.DependencyAudit.sameSafety .safe .partial || ProofReducer.DependencyAudit.sameSafety .unsafe .partial then throw (IO.userError "definition safety kind")',
                  '  if same (.axiomInfo default) (.thmInfo default) then throw (IO.userError "constant constructor")',
                  '  IO.println "all explicit payload and recursor-rule comparisons passed"']
        script=root/'PayloadFields.lean';script.write_text(program+'\n'+'\n'.join(lines)+'\n');evidence=root/'evidence';evidence.mkdir()
        Runner(evidence,180).run('compiled-payload-fields',['lean','--run',str(script)],root)
        self.assertGreater(checks,50)

    def test_root_scope_excludes_core_hashes_but_keeps_full_axiom_walk(self):
        from .adapter import PIN,adapter_for
        from .dependency_audit import snapshot,SCOPE
        from .runtime import Runner,atomic
        root=Path(tempfile.mkdtemp(prefix='stage1-root-hash-boundary-')).resolve();evidence=root/'evidence';evidence.mkdir()
        (root/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (root/'lakefile.toml').write_text('name="Scope"\ndefaultTargets=["Scope"]\n[[lean_lib]]\nname="Hidden"\n[[lean_lib]]\nname="Bridge"\n[[lean_lib]]\nname="Scope"\n')
        (root/'Hidden.lean').write_text('def payload : Nat := Nat.add 2 3\n')
        (root/'Bridge.lean').write_text('import Hidden\n')
        (root/'Scope.lean').write_text('import Bridge\ntheorem target : payload = payload := rfl\ntheorem proofTarget : True = True := propext Iff.rfl\n')
        runner=Runner(evidence,600);runner.run('build-root-scope-fixture',['lake','--keep-toolchain','build'],root)
        adapter=adapter_for(root,runner,None,['target','proofTarget'],'kernel')
        # Bridge is deliberately absent from the requested identity imports.
        # Seeding it as external would transitively import Hidden before replay.
        data,binding=snapshot(adapter,root,['Scope','Hidden'])
        self.assertEqual(data['header']['identity_scope'],SCOPE)
        self.assertTrue(all(d['owner'] in {'Scope','Bridge','Hidden'} for d in data['declarations'].values()))
        self.assertEqual(set(data['header']['replayed_root_modules']),{'Scope','Bridge','Hidden'})
        self.assertEqual(data['declarations'][('payload',)]['owner'],'Hidden')
        self.assertIn(('payload',),data['declarations']);self.assertNotIn(('Nat','add'),data['declarations'])
        self.assertGreater(data['external_declarations_traversed'],0)
        self.assertIn('propext',data['axioms'])
        atomic(evidence/'root-scope-check.json',dict(passed=True,root_only_hashes=True,full_dependency_axiom_walk=True,binding=binding,external_declarations_traversed=data['external_declarations_traversed']))

    def test_proofs_that_the_gate_replays_are_not_checked_twice(self):
        from .adapter import PIN,adapter_for
        from .dependency_audit import semantic_snapshot,snapshot
        from .runtime import CommandFailed,Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-proofs-once-')).resolve();evidence=root/'evidence';evidence.mkdir()
        (root/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (root/'lakefile.toml').write_text('name="Once"\ndefaultTargets=["Once"]\n[[lean_lib]]\nname="Forge"\n[[lean_lib]]\nname="Once"\n')
        (root/'Forge.lean').write_text('import Lean\nopen Lean Elab Command\n'
            'elab "forge " n:ident : command => liftCoreM do\n'
            '  withOptions (fun o => o.setBool `debug.skipKernelTC true) do\n'
            '    addDecl (.thmDecl {name := n.getId, levelParams := [], type := mkConst ``False, value := mkConst ``True.intro})\n')
        runner=Runner(evidence,900)
        def adapter(source):
            (root/'Once.lean').write_text('import Forge\n'+source)
            runner.run('build-once-fixture',['lake','--keep-toolchain','build'],root)
            return adapter_for(root,runner,None,['target'],'kernel')
        def read(a,replayed):
            a.targets_replayed=replayed
            return snapshot(a,root,['Once'],role='candidate')
        a=adapter('theorem used : 1 + 1 = 2 := rfl\ntheorem spare : 2 + 2 = 4 := rfl\n'
                  'def number : Nat := Eq.rec (motive := fun _ _ => Nat) 5 used\n'
                  'theorem target : number = 5 \u2227 1 + 1 = 2 := \u27e8rfl, used\u27e9\n')
        (slow,slow_binding),(fast,fast_binding)=read(a,False),read(a,True)
        self.assertEqual(semantic_snapshot(slow),semantic_snapshot(fast))
        left=[b['execution']['marker']['proofs_left_to_gate_replay'] for b in (slow_binding,fast_binding)]
        self.assertEqual(left[0],0)
        # Without its proof, `used` could not compute. Then everything is replayed.
        self.assertIn(left[1],(0,2))
        a=adapter('theorem used : 1 + 1 = 2 := rfl\ntheorem spare : 2 + 2 = 4 := rfl\ntheorem target : 1 + 1 = 2 := used\n')
        slow,(fast,binding)=read(a,False)[0],read(a,True)
        self.assertEqual(semantic_snapshot(slow),semantic_snapshot(fast))
        self.assertEqual(binding['execution']['marker']['proofs_left_to_gate_replay'],2)
        # The target doesn't use this proof, so no export has it. It is still checked here.
        a=adapter('forge Once.wrong\ntheorem target : 1 + 1 = 2 := rfl\n')
        with self.assertRaises(CommandFailed):read(a,True)
        # The gate's own replay rejects a wrong proof that the target uses.
        a=adapter('forge Once.wrong\ntheorem target : 1 + 1 = 3 := Once.wrong.elim\n')
        with self.assertRaises(CommandFailed):read(a,False)
        modules={'Once':root/'Once.lean'}
        with self.assertRaises(CommandFailed):a.kernel_replay(root,{'target':'Once'},modules)

    def test_only_a_passed_replay_of_every_target_counts(self):
        from .adapter import COMBINED,DEPENDENCIES,replays_targets
        owners={'t':'A','u':'B'}
        ok=dict(exit_code=0)
        self.assertTrue(replays_targets([dict(targets=['t','u'],replay=ok)],owners))
        self.assertTrue(replays_targets([dict(checked_modules=['A'],replay=ok),dict(checked_modules=['B','C'],replay=ok)],owners))
        self.assertTrue(replays_targets([dict(module=COMBINED,combines=['A','B'],replay=ok)],owners))
        own=dict(checked_modules=['A','B'],replay=ok)
        dependencies=dict(module=DEPENDENCIES,combines=9,targets=[dict(module='A')],replay=ok)
        self.assertTrue(replays_targets([own,dependencies],owners))
        self.assertFalse(replays_targets([dependencies],owners))
        for rows in (None,[],[dict(targets=['t'],replay=ok)],[dict(targets=['t','u'],replay=dict(exit_code=1))],
                     [dict(targets=['t','u'])],[dict(checked_modules=['A'],replay=ok)]):
            self.assertFalse(replays_targets(rows,owners))

    def test_large_shared_expression_dag_preserves_hash_and_reuses_nodes(self):
        from .dependency_audit import HELPER,digest
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-large-dependency-dag-')).resolve()
        output=root/'dag.jsonl';script=root/'Dag.lean'
        # Exercise the actual emitter on a large live DAG, keeping expressions
        # alive so pointer identities remain authentic. Repeated roots must
        # reuse node IDs; the expected Merkle hash is computed independently.
        count=16384
        program=HELPER.read_text().rsplit('\nunsafe def main',1)[0]
        program+='''
unsafe def main (args : List String) : IO Unit := do
  let definition (value : Nat) : Lean.ConstantInfo := .defnInfo {
    name := `payload
    levelParams := []
    type := Lean.mkConst ``Nat
    value := Lean.mkNatLit value
    hints := .abbrev
    safety := .safe
  }
  let quotient (kind : Lean.QuotKind) : Lean.ConstantInfo := .quotInfo {
    name := `quotientPayload
    levelParams := []
    type := .sort .zero
    kind := kind
  }
  let same := ProofReducer.DependencyAudit.sameCompiledConstant
  unless same (definition 7) (definition 7) &&
      !same (definition 7) (definition 8) &&
      same (quotient .type) (quotient .type) &&
      !same (quotient .type) (quotient .ctor) &&
      !same (definition 7) (quotient .type) do
    throw (IO.userError "compiled constant structural equality regression")
  let out ← IO.FS.Stream.ofHandle <$> IO.FS.Handle.mk args.head! .write
  out.putStrLn "{\\"schema\\":1,\\"modules\\":[\\"M\\"],\\"root_modules\\":[\\"M\\"],\\"identity_scope\\":\\"root-package-target-dependencies-v1\\",\\"targets\\":[\\"target\\"]}"
  let ref ← IO.mkRef ({} : ProofReducer.DependencyAudit.State)
  let f := Lean.Expr.const ``Nat.succ []
  let mut terms : Array Lean.Expr := #[]
  for i in [:16384] do
    terms := terms.push (.app f (.lit (.natVal i)))
  let mut last := 0
  for e in terms do
    last ← ProofReducer.DependencyAudit.expression ref out e
  for e in terms do
    discard <| ProofReducer.DependencyAudit.expression ref out e
  out.putStrLn (Lean.Json.mkObj [("declaration", Lean.toJson #["target"]),
    ("name", Lean.toJson "target"), ("kind", Lean.toJson "definition"), ("owner", Lean.toJson "M"),
    ("protected", Lean.toJson true), ("type_node", Lean.toJson last),
    ("value_nodes", Lean.toJson (#[last] : Array Nat)),
    ("extra", Lean.toJson (#[] : Array String)),
    ("level_params", Lean.toJson (#[] : Array String))]).compress
  out.putStrLn (Lean.Json.mkObj [("complete", Lean.toJson true),
    ("nodes", Lean.toJson (← ref.get).next), ("declarations", Lean.toJson (1 : Nat)),
    ("axioms", Lean.toJson (#[] : Array String))]).compress
  out.flush
'''
        script.write_text(program)
        evidence=root/'evidence';evidence.mkdir()
        Runner(evidence,180).run('large-dependency-dag',['lean','--run',str(script),str(output)],root)
        parsed=read_snapshot(output)
        self.assertEqual(parsed['nodes'],2*count+1)
        fn=digest(['expression-v1','const',[['Nat','succ'],[]],[]])
        arg=digest(['expression-v1','nat',str(count-1),[]])
        expected=digest(['expression-v1','app',None,[fn,arg]])
        self.assertEqual(parsed['declarations'][('target',)]['value_sha256'],[expected])

    def test_trim_accepts_numbers_with_thousands_of_digits(self):
        from .adapter import PIN
        root=Path(tempfile.mkdtemp(prefix='stage1-long-number-')).resolve();source=root/'input';source.mkdir()
        (source/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (source/'lakefile.toml').write_text('name="App"\ndefaultTargets=["App"]\n[[lean_lib]]\nname="App"\n')
        number='7'*4855
        (source/'App.lean').write_text(f'theorem unused : True := .intro\ndef long : Nat := {number}\ntheorem target : long = {number} := rfl\n')
        run=subprocess.run([sys.executable,'-B','-m',V01,'trim',str(source),'--target','target','--out',str(root/'out'),
            '--jobs','1','--memory-gib','6','--max-seconds','1500'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        text=(root/'out/App.lean').read_text()
        self.assertNotIn('unused',text);self.assertEqual(text.count(number),2)

    def test_independent_modules_with_duplicate_names_keep_separate_kernel_contexts(self):
        from .adapter import PIN,adapter_for
        from .dependency_audit import audit_pair
        from .runtime import Runner,atomic
        root=Path(tempfile.mkdtemp(prefix='stage1-independent-contexts-')).resolve()
        evidence=root/'evidence';evidence.mkdir();baseline=root/'baseline';baseline.mkdir()
        (baseline/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (baseline/'lakefile.toml').write_text('name="Contexts"\ndefaultTargets=["A","B"]\n[[lean_lib]]\nname="A"\n[[lean_lib]]\nname="B"\n')
        def source(value,proof='True',helper='payload'):
            return f'def payload : Nat := {value}\ndef payload.helper : Nat := {helper}\ntheorem payload.proof : {proof} := by trivial\ntheorem target : payload = payload := rfl\n'
        (baseline/'A.lean').write_text(source(7));(baseline/'B.lean').write_text(source(8))
        runner=Runner(evidence,1200);runner.run('build-independent-baseline',['lake','build'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel')
        _,modules,_,_=adapter.discover(baseline)
        # These are deliberately independent environments. Read each actual
        # compiled inventory separately, just as the corpus challenge reader
        # does; co-importing them would fail before the audit under test.
        index=[]
        for module,path in sorted(modules.items()):
            index.extend(adapter.index(baseline,{module:path}))
        inventory=dict(passed=True,generated_changes=[],removed_source_owners=[],reference_modules=[],
            actually_removed_keys=[],planned_removed_keys=[],retained_helper_modules=['A','B'],
            retained_helpers=[dict(key=['payload','helper'],source_key=['payload']),dict(key=['payload','proof'],source_key=['payload'])],
            compiled_context_modules=[dict(module=r['module'],imports=r['imports'],declarations=r['declarations'],removed=[],added=[]) for r in index])
        import shutil
        candidate=root/'candidate';shutil.copytree(baseline,candidate)
        (candidate/'B.lean').write_text(source(8,'True ∧ True'))
        runner.run('build-independent-proof-change',['lake','build'],candidate)
        result=audit_pair(adapter,candidate,baseline,{'target':'A'},inventory)
        self.assertTrue(result['passed']);self.assertEqual(len(result['contexts']),2)
        self.assertEqual([c['context']['targets'] for c in result['contexts']],[['target'],[]])
        atomic(evidence/'independent-context-positive.json',result)
        # A target's data remains exact even though the unrelated context has
        # the same public names. Choosing B's declaration cannot mask A's edit.
        (candidate/'A.lean').write_text(source(9))
        runner.run('build-independent-data-change',['lake','build'],candidate)
        with self.assertRaisesRegex(ValueError,'target dependency identity changed'):
            audit_pair(adapter,candidate,baseline,{'target':'A'},inventory)
        (candidate/'A.lean').write_text(source(7));(candidate/'B.lean').write_text(source(8,helper='99'))
        runner.run('build-independent-helper-change',['lake','build'],candidate)
        with self.assertRaisesRegex(ValueError,'kept helper type or body identity changed'):
            audit_pair(adapter,candidate,baseline,{'target':'A'},inventory)

    def test_changed_definition_under_unchanged_target_fails_real_gate(self):
        from .adapter import PIN,adapter_for
        from .runtime import Runner
        root=Path(tempfile.mkdtemp(prefix='stage1-body-identity-')).resolve()
        baseline=root/'baseline';baseline.mkdir();evidence=root/'evidence';evidence.mkdir()
        pin=os.getenv('STAGE1_FIXTURE_PIN',PIN)
        (baseline/'lean-toolchain').write_text(pin+'\n')
        (baseline/'lakefile.toml').write_text('name="Identity"\ndefaultTargets=["Identity"]\n[[lean_lib]]\nname="Identity"\n')
        source='def payload : Nat := 7\ntheorem target : payload = payload := rfl\ntheorem extraProof : True := True.intro\n'
        (baseline/'Identity.lean').write_text(source)
        runner=Runner(evidence,900);runner.run('update',['lake','update'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel')
        versions=adapter.preflight(baseline);_,modules,_,_=adapter.discover(baseline)
        trusted=adapter.gate(baseline,modules,{'target':'Identity'},versions)
        from .dependency_audit import snapshot
        metadata,_=snapshot(adapter,baseline,['Identity'],inspect=[['extraProof']],values=[['extraProof']])
        self.assertTrue(metadata['declarations'][('extraProof',)]['value_nodes'])
        self.assertFalse(metadata['declarations'][('extraProof',)]['protected'])
        from .generated_inventory import exact_plan, exact_check
        inventory_before=adapter.index(baseline,modules)
        expected=exact_plan(inventory_before,[],sources={'Identity':source.encode()},paths=modules,root=baseline,runner=runner)
        candidate=root/'candidate';shutil.copytree(baseline,candidate)
        paths={'Identity':candidate/'Identity.lean'}
        (candidate/'Identity.lean').write_text(source.replace(':= 7',':= 8'))
        inventory=exact_check(inventory_before,adapter.index(candidate,paths),[],expected)
        old_checks=adapter.gate(candidate,paths,{'target':'Identity'},versions,baseline=trusted,inventory_audit=inventory)
        self.assertTrue(old_checks['passed'])
        with self.assertRaisesRegex(ValueError,'target dependency identity changed'):
            adapter.compare(candidate,baseline,{'target':'Identity'},trusted,old_checks)
        (candidate/'Identity.lean').write_text(source)
        inventory=exact_check(inventory_before,adapter.index(candidate,paths),[],expected)
        restored=adapter.gate(candidate,paths,{'target':'Identity'},versions,baseline=trusted,inventory_audit=inventory)
        result=adapter.compare(candidate,baseline,{'target':'Identity'},trusted,restored)
        self.assertTrue(result['dependency_identity']['passed'])
        self.assertGreater(result['dependency_identity']['protected_declarations'],0)

    def test_removed_structural_helper_passes_and_changed_kept_helper_fails(self):
        from .adapter import PIN,adapter_for
        from .runtime import Runner,atomic
        from .core import Edit,overlay
        from .fastmap import classify
        from .generated_inventory import prepare,check
        from .dependency_audit import snapshot
        root=Path(tempfile.mkdtemp(prefix='stage1-removed-source-owner-')).resolve()
        baseline=root/'baseline';baseline.mkdir();evidence=root/'evidence';evidence.mkdir()
        (baseline/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (baseline/'lakefile.toml').write_text('name="Owners"\ndefaultTargets=["Owners"]\n[[lean_lib]]\nname="Owners"\n')
        # Use distinct recursive types: two Nat recursors can legitimately
        # share a compiled matcher, making the deletion fail the kept-reference
        # rule. The positive control must not contain such a kept reference.
        source=('def doomed (n : Nat) := aux n\nwhere\n  aux : Nat → Nat\n'
                '    | 0 => 0\n    | n + 1 => aux n\n'
                'def kept (xs : List Nat) := aux xs\nwhere\n  aux : List Nat → Nat\n'
                '    | [] => 7\n    | _ :: xs => aux xs\n'
                'theorem target : True := True.intro\n')
        (baseline/'Owners.lean').write_text(source)
        runner=Runner(evidence,1200);runner.run('update',['lake','update'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel')
        versions=adapter.preflight(baseline);_,paths,_,_=adapter.discover(baseline)
        trusted=adapter.gate(baseline,paths,{'target':'Owners'},versions)
        before=adapter.index(baseline,paths)
        mapping=classify(before,set(),{'Owners':source.encode()},paths,baseline,runner=runner,reference_definitions=True)
        command=next(c for c in mapping['commands'] if 'doomed' in c['anchors'])
        keys=tuple(tuple(r['key']) for r in mapping['records'] if r['command_id']==command['id'])
        structural=[k for k in keys if k[-1]=='_f']
        self.assertTrue(structural,'fixture must really contain a compiled structural-recursion _f helper')
        source_keys=tuple(tuple(r['key']) for r in mapping['records']
                          if r['command_id']==command['id'] and r['name'] in command['anchors'])
        self.assertTrue(source_keys);self.assertFalse(set(source_keys).intersection(structural))
        edit=Edit('Owners',command['start'],command['end'],source_keys)
        # The emitted import-only aggregator exists in the candidate only.
        # It must be inventoried/built there, never imported from the baseline.
        augmented=[*before,dict(module='NewOutput',imports=['Owners'],declarations=[],candidate_only=True)]
        expected=prepare(augmented,[edit],mapping)
        candidate=root/'removed';shutil.copytree(baseline,candidate)
        (candidate/'Owners.lean').write_bytes(overlay(source.encode(),[edit]))
        (candidate/'NewOutput.lean').write_text('import Owners\n')
        with (candidate/'lakefile.toml').open('a') as config:
            config.write('\n[[lean_lib]]\nname="NewOutput"\n')
        modules={'Owners':candidate/'Owners.lean','NewOutput':candidate/'NewOutput.lean'};adapter.build(candidate,modules)
        actual=adapter.index(candidate,modules);inventory=check(augmented,actual,[edit],expected)
        self.assertTrue(any(tuple(w['key']) in structural for w in inventory['removed_source_owners']))
        self.assertFalse(any(k in inventory['planned_removed_keys'] for k in map(list,structural)))
        self.assertTrue(any(k in inventory['actually_removed_keys'] for k in map(list,structural)))
        gate=adapter.gate(candidate,modules,{'target':'Owners'},versions,baseline=trusted,inventory_audit=inventory)
        passed=adapter.compare(candidate,baseline,{'target':'Owners'},trusted,gate)
        self.assertTrue(passed['dependency_identity']['passed'])
        self.assertGreater(passed['dependency_identity']['auxiliary_changes']['removed_owner_disappearances'],0)
        atomic(evidence/'removed-owner-positive-gate.json',passed)
        # The kept definition is outside the target cone. Inventory names and
        # target statement are unchanged; its generated helper still matters.
        changed=root/'changed-kept';shutil.copytree(baseline,changed)
        (changed/'Owners.lean').write_text(source.replace('| [] => 7','| [] => 8'))
        modules={'Owners':changed/'Owners.lean'};adapter.build(changed,modules)
        inventory=check(before,adapter.index(changed,modules),[],prepare(before,[],mapping))
        gate=adapter.gate(changed,modules,{'target':'Owners'},versions,baseline=trusted,inventory_audit=inventory)
        with self.assertRaisesRegex(ValueError,'helper type or body identity changed'):
            adapter.compare(changed,baseline,{'target':'Owners'},trusted,gate)
        atomic(evidence/'kept-helper-negative.json',{'passed':True,'meaning':'changed kept helper rejected; stock replay and unchanged target statement had passed','root':str(root)})

    def test_private_theorem_proof_helper_unchanged_passes(self):
        from .adapter import PIN,adapter_for
        from .runtime import Runner,atomic
        from .fastmap import classify
        from .generated_inventory import prepare,check
        from .dependency_audit import read_snapshot
        root=Path(tempfile.mkdtemp(prefix='stage1-private-proof-helper-')).resolve()
        baseline=root/'baseline';baseline.mkdir();evidence=root/'evidence';evidence.mkdir()
        (baseline/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (baseline/'lakefile.toml').write_text('name="PrivateProof"\ndefaultTargets=["PrivateProof"]\n[[lean_lib]]\nname="PrivateProof"\n')
        source='private theorem hidden : True := by\n  as_aux_lemma => exact True.intro\ntheorem target : True := True.intro\n'
        (baseline/'PrivateProof.lean').write_text(source)
        runner=Runner(evidence,1200);runner.run('update',['lake','update'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel');versions=adapter.preflight(baseline)
        modules={'PrivateProof':baseline/'PrivateProof.lean'};trusted=adapter.gate(baseline,modules,{'target':'PrivateProof'},versions)
        before=adapter.index(baseline,modules)
        mapping=classify(before,set(),{'PrivateProof':source.encode()},modules,baseline,runner=runner,reference_definitions=True)
        helpers=[tuple(r['key']) for r in mapping['records'] if r['key'][0]=='_private' and any(str(x).startswith('_proof') for x in r['key'])]
        self.assertTrue(helpers,'must have an actual compiler-generated private theorem proof helper')
        candidate=root/'unchanged';shutil.copytree(baseline,candidate);modules={'PrivateProof':candidate/'PrivateProof.lean'}
        inventory=check(before,adapter.index(candidate,modules),[],prepare(before,[],mapping))
        gate=adapter.gate(candidate,modules,{'target':'PrivateProof'},versions,baseline=trusted,inventory_audit=inventory)
        gate=adapter.compare(candidate,baseline,{'target':'PrivateProof'},trusted,gate)
        dep=gate['dependency_identity'];self.assertTrue(dep['passed'])
        old=read_snapshot(evidence/dep['baseline']['output']);new=read_snapshot(evidence/dep['candidate']['output'])
        for key in helpers:
            self.assertEqual(old['declarations'][key]['identity_sha256'],new['declarations'][key]['identity_sha256'])
            self.assertTrue(new['declarations'][key]['kernel_proposition'])
        atomic(evidence/'unchanged-private-proof-positive-gate.json',gate)
        changed=root/'changed-helper';shutil.copytree(baseline,changed)
        (changed/'PrivateProof.lean').write_text(source.replace(
            'private theorem hidden : True :=','private theorem hidden : True ∧ True :=').replace(
            'as_aux_lemma => exact True.intro',
            'as_aux_lemma => exact (And.intro True.intro True.intro)'))
        modules={'PrivateProof':changed/'PrivateProof.lean'};adapter.build(changed,modules)
        inventory=check(before,adapter.index(changed,modules),[],prepare(before,[],mapping))
        gate=adapter.gate(changed,modules,{'target':'PrivateProof'},versions,baseline=trusted,inventory_audit=inventory)
        gate=adapter.compare(changed,baseline,{'target':'PrivateProof'},trusted,gate)
        dep=gate['dependency_identity'];new=read_snapshot(evidence/dep['candidate']['output'])
        changed_keys=[k for k in helpers if k in new['declarations'] and
                      old['declarations'][k]['identity_sha256']!=new['declarations'][k]['identity_sha256']]
        self.assertTrue(changed_keys,'actual retained proof-helper identity must change')
        self.assertTrue(all(old['declarations'][k]['type_sha256']!=new['declarations'][k]['type_sha256'] for k in changed_keys))
        self.assertTrue(all(new['declarations'][k]['kernel_proposition'] for k in changed_keys))
        self.assertTrue(dep['passed'])
        atomic(evidence/'changed-private-prop-helper-positive-gate.json',gate)
        # The kept private theorem can elaborate to the same proposition without
        # its old proof helper. Only the baseline kernel Prop certificate permits
        # that disappearance; metadata collection must not require it afterward.
        vanished=root/'vanished-helper';shutil.copytree(baseline,vanished)
        (vanished/'PrivateProof.lean').write_text(source.replace('as_aux_lemma => exact True.intro','exact True.intro'))
        modules={'PrivateProof':vanished/'PrivateProof.lean'};adapter.build(vanished,modules)
        inventory=check(before,adapter.index(vanished,modules),[],prepare(before,[],mapping))
        self.assertTrue(any(list(k) in inventory['actually_removed_keys'] for k in helpers))
        gate=adapter.gate(vanished,modules,{'target':'PrivateProof'},versions,baseline=trusted,inventory_audit=inventory)
        gate=adapter.compare(vanished,baseline,{'target':'PrivateProof'},trusted,gate)
        self.assertTrue(gate['dependency_identity']['passed'])
        self.assertTrue(gate['dependency_identity']['auxiliary_changes']['kernel_certified_kept_helper_changes'])
        atomic(evidence/'disappeared-private-prop-helper-positive-gate.json',gate)

    def test_changed_kept_data_instance_fails_real_gate(self):
        from .adapter import PIN,adapter_for
        from .runtime import Runner,atomic
        from .generated_inventory import exact_plan,exact_check
        root=Path(tempfile.mkdtemp(prefix='stage1-instance-identity-')).resolve()
        baseline=root/'baseline';baseline.mkdir();evidence=root/'evidence';evidence.mkdir()
        (baseline/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (baseline/'lakefile.toml').write_text('name="InstanceIdentity"\ndefaultTargets=["InstanceIdentity"]\n[[lean_lib]]\nname="InstanceIdentity"\n')
        source='class DataTag where\n  value : Nat\ninstance keptInstance : DataTag := ⟨7⟩\ntheorem target : DataTag.value = DataTag.value := rfl\n'
        (baseline/'InstanceIdentity.lean').write_text(source)
        runner=Runner(evidence,900);runner.run('update',['lake','update'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel');versions=adapter.preflight(baseline)
        modules={'InstanceIdentity':baseline/'InstanceIdentity.lean'}
        trusted=adapter.gate(baseline,modules,{'target':'InstanceIdentity'},versions)
        before=adapter.index(baseline,modules)
        expected=exact_plan(before,[],sources={'InstanceIdentity':source.encode()},paths=modules,root=baseline,runner=runner)
        candidate=root/'candidate';shutil.copytree(baseline,candidate)
        (candidate/'InstanceIdentity.lean').write_text(source.replace('⟨7⟩','⟨8⟩'))
        modules={'InstanceIdentity':candidate/'InstanceIdentity.lean'}
        inventory=exact_check(before,adapter.index(candidate,modules),[],expected)
        gate=adapter.gate(candidate,modules,{'target':'InstanceIdentity'},versions,baseline=trusted,inventory_audit=inventory)
        self.assertTrue(gate['passed'])
        with self.assertRaisesRegex(ValueError,'target dependency identity changed'):
            adapter.compare(candidate,baseline,{'target':'InstanceIdentity'},trusted,gate)
        atomic(evidence/'changed-data-instance-negative.json',{'passed':True,'meaning':'same target statement and stock replay; changed data instance rejected'})

    def test_kernel_proposition_owner_change_passes(self):
        self.move_helper(proposition=True)

    def test_nonprop_owner_change_fails(self):
        self.move_helper(proposition=False)

    def move_helper(self,proposition):
        from .adapter import PIN,adapter_for
        from .runtime import Runner,atomic
        from .fastmap import classify
        from .generated_inventory import prepare,check
        support='''import Lean.Elab.Command
open Lean Elab Command
elab "emit_proof_helper" : command => do
  let helper : TheoremVal := {
    name := `d._proof_1
    levelParams := []
    type := mkConst ``True
    value := mkConst ``True.intro
  }
  liftCoreM <| addDecl (.thmDecl helper)
elab "emit_data_helper" : command => do
  let helper : DefinitionVal := {
    name := `d.match_1
    levelParams := []
    type := mkConst ``Nat
    value := mkNatLit 7
    hints := .abbrev
    safety := .safe
  }
  liftCoreM <| addDecl (.defnDecl helper)
'''
        root=Path(tempfile.mkdtemp(prefix='stage1-helper-owner-prop-' if proposition else 'stage1-helper-owner-data-')).resolve()
        baseline=root/'baseline';baseline.mkdir();evidence=root/'evidence';evidence.mkdir()
        (baseline/'lean-toolchain').write_text(os.getenv('STAGE1_FIXTURE_PIN',PIN)+'\n')
        (baseline/'lakefile.toml').write_text('name="B"\ndefaultTargets=["B"]\n[[lean_lib]]\nname="Support"\n[[lean_lib]]\nname="A"\n[[lean_lib]]\nname="B"\n')
        command='emit_proof_helper' if proposition else 'emit_data_helper'
        sources={'Support':support,'A':'import Support\ndef d : Nat := 7\n'+command+'\n','B':'import A\ntheorem target : True := True.intro\n'}
        for module,source in sources.items():(baseline/(module+'.lean')).write_text(source)
        runner=Runner(evidence,1200);runner.run('update',['lake','update'],baseline)
        adapter=adapter_for(baseline,runner,None,['target'],'kernel');versions=adapter.preflight(baseline)
        modules={m:baseline/(m+'.lean')for m in sources};trusted=adapter.gate(baseline,modules,{'target':'B'},versions)
        before=adapter.index(baseline,modules)
        mapping=classify(before,set(),{m:v.encode()for m,v in sources.items()},modules,baseline,runner=runner,reference_definitions=True)
        expected=prepare(before,[],mapping)
        candidate=root/'moved';shutil.copytree(baseline,candidate)
        (candidate/'A.lean').write_text('import Support\ndef d : Nat := 7\n')
        (candidate/'B.lean').write_text('import A\n'+command+'\ntheorem target : True := True.intro\n')
        modules={m:candidate/(m+'.lean')for m in sources};adapter.build(candidate,modules)
        actual=adapter.index(candidate,modules);inventory=check(before,actual,[],expected)
        helper=['d','_proof_1' if proposition else 'match_1']
        old_owners={d['canonical_module'] for row in before for d in row['declarations'] if d['key']==helper}
        new_owners={d['canonical_module'] for row in actual for d in row['declarations'] if d['key']==helper}
        self.assertEqual(old_owners,{'A'});self.assertEqual(new_owners,{'B'})
        self.assertTrue(any(e['key']==helper for e in inventory['generated_changes']))
        gate=adapter.gate(candidate,modules,{'target':'B'},versions,baseline=trusted,inventory_audit=inventory)
        if proposition:
            gate=adapter.compare(candidate,baseline,{'target':'B'},trusted,gate)
            self.assertTrue(gate['dependency_identity']['passed']);atomic(evidence/'kernel-prop-owner-positive-gate.json',gate)
        else:
            with self.assertRaisesRegex(ValueError,'kernel proposition'):
                adapter.compare(candidate,baseline,{'target':'B'},trusted,gate)
            atomic(evidence/'nonprop-owner-negative.json',{'passed':True,'meaning':'same body non-Prop helper reowned; stock subgate passes, new kernel-proposition gate rejects'})
