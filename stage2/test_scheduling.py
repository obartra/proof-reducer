import json, pathlib, tempfile, unittest
from unittest.mock import patch
from stage2.scheduling import pipeline, reserves, module_batches, mapped_span, run_deadline, admission_prefixes, remaining_build_budget, scaling_minimum, build_after_preparation
from stage2.workspaces import erase


class SchedulingTests(unittest.TestCase):
    def test_completed_copy_time_can_extend_build_without_spending_gate_reserve(self):
        available=90*60
        initial=remaining_build_budget('grh',available,4200,15*60)
        self.assertTrue(pipeline('grh',available,initial)['admitted'])
        after_copy_and_source=available-60-20
        effective=build_after_preparation('grh',after_copy_and_source,4200)
        self.assertGreater(effective,initial)
        tail=sum(reserves('grh')[k]for k in ('inventory','gate','publish'))
        self.assertGreaterEqual(after_copy_and_source-effective,tail+10)
        self.assertEqual(build_after_preparation('grh',tail-1,4200),0)
        self.assertEqual(build_after_preparation('grh',10000,4200),4200)

    def test_grh_remainder_is_not_lost_to_nonvanishing_batch_floor(self):
        # GRH has 164 eligible plans; its frozen 100-command pilot leaves 64.
        rest=[dict(module='F',fanout=1,lemma=i)for i in range(64)]
        minimum=scaling_minimum('grh',rest)
        self.assertEqual(module_batches(rest,minimum=minimum),([rest],[]))
        self.assertEqual(admission_prefixes(rest,minimum=minimum),[64])
        self.assertEqual(module_batches(rest,minimum=scaling_minimum('nonvanishing',rest)),([],rest))
        self.assertEqual(scaling_minimum('grh',rest*2),100)

    def test_shorter_pilot_window_keeps_every_finalization_reserve(self):
        available=90*60
        self.assertFalse(pipeline('grh',available,4200)['admitted'])
        budget=remaining_build_budget('grh',available,4200,15*60)
        row=pipeline('grh',available,budget)
        self.assertTrue(row['admitted'])
        self.assertGreaterEqual(budget,15*60)
        self.assertLess(budget,4200)
        self.assertGreaterEqual(available-budget,sum(reserves('grh').values()))
        too_short=sum(reserves('grh').values())+5*60
        budget=remaining_build_budget('grh',too_short,4200,15*60)
        self.assertFalse(pipeline('grh',too_short,budget)['admitted'])

    def test_build_cannot_consume_the_inventory_and_gate_window(self):
        # Regression: the stopped 50-fold batch reserved only replay+300+150;
        # that omitted the 600-second inventory audit and most gate headroom.
        tail = reserves('nonvanishing')
        self.assertEqual(tail['inventory'],600)
        self.assertGreaterEqual(tail['gate'],1500)
        self.assertFalse(pipeline('nonvanishing',1800+1000,1800)['admitted'])
        row=pipeline('nonvanishing',1800+sum(tail.values())+1,1800)
        self.assertTrue(row['admitted'])
        # At worst every preceding phase spends its entire admitted budget.
        remaining=row['available_seconds']-tail['copy']-tail['source']-1800
        self.assertGreater(remaining,tail['inventory']+tail['gate']+tail['publish'])

    def test_deadline_is_explicit_and_timezone_aware(self):
        with patch.dict('os.environ',{'STAGE2_DEADLINE_UTC':'2026-12-06T03:00:00Z'}):
            self.assertEqual(run_deadline(0),1796526000)
        with patch.dict('os.environ',{'STAGE2_DEADLINE_UTC':'2026-12-06T03:00:00'}):
            with self.assertRaises(ValueError):run_deadline(0)

    def test_module_groups_and_tail_rebalance(self):
        plans=[dict(module=m,fanout=fanout,lemma=i)for i,(m,fanout)in enumerate([('A',1)]*120+[('B',2)]*110+[('C',3)]*120)]
        batches,tail=module_batches(list(reversed(plans)))
        self.assertFalse(tail)
        self.assertEqual([len(b)for b in batches],[120,110,120])
        self.assertEqual([b[0]['module']for b in batches],['A','B','C'])
        batches,tail=module_batches([dict(module='A',fanout=1,lemma=i)for i in range(250)])
        self.assertEqual(sum(map(len,batches)),250)
        self.assertTrue(all(100<=len(b)<=200 for b in batches));self.assertFalse(tail)
        self.assertEqual(module_batches(plans[:99]),([],plans[:99]))

    def test_current_coordinates_reject_changed_command(self):
        edits={'A':[(0,10,0),(50,55,20)]}
        self.assertEqual(mapped_span(edits,'A',20,30),(10,20))
        self.assertEqual(mapped_span(edits,'A',60,70),(65,75))
        with self.assertRaises(ValueError):mapped_span(edits,'A',45,60)

    def test_admission_never_fragments_below_one_hundred(self):
        batch=[dict(module='A')]*110+[dict(module='B')]*50
        self.assertEqual(admission_prefixes(batch),[160,110,100])
        self.assertEqual(admission_prefixes(batch[:75]),[75]) # failure bisection only

    def test_restart_keeps_frozen_cohort_final_restores_and_learned_forms(self):
        from stage2.selection import fold_candidates
        with tempfile.TemporaryDirectory()as folder:
            base=pathlib.Path(folder)
            (base/'pilot-selected.json').write_text(json.dumps([{'lemma':1}]))
            (base/'pilot-selected-original.json').write_text(json.dumps([{'lemma':2}]))
            plans=[dict(kind='fold',lemma=i,user=20+i,path='F',module='F',deletion_start=i*10,deletion_end=i*10+5,use_start=100+i,use_end=101+i,form='direct')for i in range(1,6)]
            (base/'fold-plans.json').write_text(json.dumps({'plans':plans}))
            failed=base/'scale-old';failed.mkdir()
            learned=dict(plans[2],form='instantiated have')
            (failed/'source-plan.json').write_text(json.dumps({'changes':[learned]}))
            (failed/'status.json').write_text(json.dumps({'restored_commands':[{'lemma':4}]}))
            accepted=[dict(kind='wrapper',lemma=9,path='F',deletion_start=500,deletion_end=510,references=[dict(path='F',start=105,end=106,replacement='callee')])]
            pool,skipped,restored=fold_candidates(base,accepted)
            self.assertEqual(pool,[learned]);self.assertEqual(restored,{4})
            self.assertEqual(sum(skipped.values()),4)

    def test_fresh_calls_use_published_ranges_and_current_native_metadata(self):
        from types import SimpleNamespace
        from stage2.refresh import refresh,source_selection
        from stage2.folding import render
        with tempfile.TemporaryDirectory()as folder:
            root=pathlib.Path(folder);original=root/'original';seed=root/'published'
            original.mkdir();seed.mkdir()
            alias='def oldAlias := Nat\n'
            lemma='theorem helper : True := by\n  have h : True := True.intro\n  exact h\n'
            user='theorem user : True := by\n  exact helper\n'
            raw=(alias+lemma+user).encode();(original/'F.lean').write_bytes(raw)
            start=len(alias.encode());use=raw.rindex(b'helper')
            a=dict(id=0,name='helper',module='F',path='F.lean',source=lemma,start=start,end=start+len(lemma.encode()))
            u=dict(id=1,name='user',module='F',path='F.lean',source=user,start=a['end'],end=len(raw))
            p=dict(kind='fold',lemma=0,user=1,name='helper',into='user',module='F',path='F.lean',deletion_start=a['start'],deletion_end=a['end'],use_start=use,use_end=use+6,form='direct proof',fanout=1,s1_estimate=20)
            accepted=[dict(kind='wrapper',path='F.lean',deletion_start=0,deletion_end=start,references=[])]
            current=render({'F.lean':raw},accepted)['F.lean'];(seed/'F.lean').write_bytes(current)
            ilean=seed/'.lake/build/lib/lean/F.ilean';ilean.parent.mkdir(parents=True)
            line=current[:current.rindex(b'helper')].count(b'\n');column=len(current[:current.rindex(b'helper')].rsplit(b'\n',1)[-1])
            info={'references':{json.dumps({'c':{'n':'helper'}}):{'usages':[[line,column,line,column+6,'user']]}}};ilean.write_text(json.dumps(info))
            def read_current(step,argv,cwd,output):
                request=json.loads(pathlib.Path(argv[1]).read_text())
                self.assertEqual(request['modules'][0]['olean'],str(seed/'.lake/build/lib/lean/F.olean'))
                output.write_text(json.dumps(dict(name='helper',binders=[]))+'\n'+json.dumps(dict(name='user',applications=dict(complete=True,calls=[dict(target='helper',arguments=[])])))+'\n')
            t=SimpleNamespace(original=original,seed_root=seed,sources={'F.lean':raw},ds=[a,u],paths={'F':original/'F.lean'},data={'modules':[{'module':'F'}]},reader=root/'reader',runner=SimpleNamespace(run=read_current),proposals=[dict(id=0,use=dict(start=use,end=use+6))])
            result=refresh(t,[p],accepted,root/'out')
            self.assertEqual(len(result),1);self.assertEqual(result[0]['use_start'],use)
            self.assertGreater(result[0]['saved_tokens'],0)
            info['references'][next(iter(info['references']))]['usages'].append([line,column,line,column+6,'another'])
            ilean.write_text(json.dumps(info))
            result,_,skipped=source_selection(t,[p],accepted,root/'again')
            self.assertFalse(result);self.assertIn('unique',skipped[0]['reason'])

    def test_cleanup_protects_published_current_and_setup_references(self):
        with tempfile.TemporaryDirectory()as folder:
            root=pathlib.Path(folder);trial=root/'attempt';candidate=trial/'candidate';candidate.mkdir(parents=True)
            status=trial/'status.json';status.write_text(json.dumps(dict(finished=1,published=True)))
            with self.assertRaises(ValueError):erase(trial,[],lambda _:None)
            status.write_text(json.dumps(dict(finished=1,published=False)))
            with self.assertRaises(ValueError):erase(trial,[candidate],lambda _:None)
            protected=root/'published';protected.mkdir();(protected/'a.setup.json').write_text(str(candidate))
            with self.assertRaises(ValueError):erase(trial,[protected],lambda _:None)
            (protected/'a.setup.json').unlink();(candidate/'output.olean').write_bytes(b'payload')
            (candidate/'run.log').write_text('record');(candidate/'helper-cache').mkdir();(candidate/'helper-cache/x').write_text('cache')
            outside=root/'baseline';outside.mkdir();(outside/'proof').write_text('keep')
            (candidate/'linked-dependency').symlink_to(outside,target_is_directory=True)
            row=erase(trial,[protected,outside],lambda _:None)
            self.assertFalse(candidate.exists());self.assertEqual((outside/'proof').read_text(),'keep')
            self.assertEqual((trial/'preserved-workspace-records/run.log').read_text(),'record')
            self.assertTrue((trial/'preserved-workspace-records/helper-cache/x').exists())
            self.assertIn('free_after',row)


if __name__=='__main__':unittest.main()
