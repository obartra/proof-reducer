import datetime
import tempfile
from pathlib import Path
import unittest
from .archive_scheduler import policy_workers,policy_decision,replay_priority,replay_capacity,replay_eta_seconds,candidate_reserve,candidate_slots,rss_action,descendant_groups,job_claims,claims_overlap,failure_window,GIB

class ArchiveServiceFixtures(unittest.TestCase):
    def test_large_replay_budget_fits_transaction_without_shortening_gate(self):
        from .archive_job import replay_step_budget
        self.assertEqual(replay_step_budget({}),10800)
        self.assertEqual(replay_step_budget({'replay_step_seconds':36000}),36000)
        for value in [10799,43200,True,'36000']:
            with self.assertRaises(ValueError):replay_step_budget({'replay_step_seconds':value})

    def test_idle_active_and_night_boundaries(self):
        at=lambda h:datetime.datetime(2026,12,8,h,0)
        self.assertEqual(policy_workers(599,at(12)),3)
        self.assertEqual(policy_workers(600,at(12)),4)
        self.assertEqual(policy_workers(None,at(12)),3)
        self.assertEqual(policy_workers(0,at(1)),4)
        self.assertEqual(policy_workers(0,at(7)),4)
        self.assertEqual(policy_workers(0,at(8)),3)
        self.assertEqual(policy_workers(0,at(0)),3)

    def test_replay_floor_prevents_active_and_blanket_reservation_starvation(self):
        # The prior policy gave replay zero during every active-user build and
        # also during idle periods with a 28 GiB candidate reservation.
        self.assertEqual(replay_priority(3,True,True),1)
        self.assertEqual(replay_priority(4,True,True),2)
        self.assertEqual(candidate_slots(3,1,{'component':20*GIB},[('B',8*GIB)]),[])
        self.assertEqual(replay_priority(3,False,True),0)
        self.assertEqual(replay_priority(4,True,False),4)

    def test_two_independent_candidates_can_run_with_reserved_replay(self):
        low=candidate_reserve('build',10575)
        self.assertEqual(candidate_slots(3,1,{},[('component',16*GIB),('B',low)]),['component','B'])
        self.assertEqual(candidate_slots(4,2,{'component':10*GIB},[('B',low)]),['B'])
        self.assertEqual(candidate_slots(4,2,{'component':19*GIB},[('B',low)]),[])

    def test_idle_spare_returns_to_replay_after_one_candidate_finishes(self):
        self.assertEqual(replay_capacity(4,True,[10*GIB,4*GIB]),2)
        self.assertEqual(replay_capacity(4,True,[10*GIB]),3)
        self.assertEqual(replay_capacity(4,True,[18.5*GIB]),2)
        self.assertEqual(replay_capacity(4,True,[]),4)
        self.assertEqual(replay_capacity(3,True,[10*GIB]),1)

    def test_eta_uses_current_epoch_replay_allocation_not_old_idle_mix(self):
        mix=dict(wall_seconds=3600,replay_worker_seconds=3*3600,idle_seconds=999999,active_seconds=0)
        self.assertEqual(replay_eta_seconds(1000,30,mix),10000)
        self.assertIsNone(replay_eta_seconds(1000,30,dict(wall_seconds=60,replay_worker_seconds=0)))

    def test_maintenance_keeps_replay_until_the_candidate_checkpoint(self):
        from .archive_service_upgrade import maintenance_control
        ctl=dict(enabled=dict(replay=True,component=True,**{'class-b':True}))
        before=maintenance_control(ctl,True)
        self.assertTrue(before['enabled']['replay']);self.assertFalse(before['enabled']['class-b'])
        after=maintenance_control(before,False)
        self.assertFalse(after['enabled']['replay']);self.assertTrue(after['enabled']['component'])
        self.assertFalse(maintenance_control(before,True,True)['enabled']['replay'])

    def test_claims_protect_shared_alias_but_not_equal_module_names(self):
        a=dict(workspace='/a/work',records='/a/records',publication='/pub/a',current_alias='/current')
        b=dict(workspace='/b/work',records='/b/records',publication='/pub/b',current_alias='/current')
        self.assertFalse(claims_overlap(job_claims(a,'build'),job_claims(b,'build')))
        self.assertTrue(claims_overlap(job_claims(a,'publish'),job_claims(b,'publish')))
        b['workspace']='/a/work/nested'
        self.assertTrue(claims_overlap(job_claims(a,'build'),job_claims(b,'build')))

    def test_idle_decision_records_hid_and_local_night_reason(self):
        at=lambda h:datetime.datetime(2026,12,9,h,0)
        self.assertEqual(policy_decision(601,at(12))['reason'],'HID idle')
        self.assertEqual(policy_decision(0,at(1))['reason'],'overnight')
        self.assertEqual(policy_decision(0,at(7))['replay_floor'],2)
        self.assertEqual(policy_decision(0,at(8))['replay_floor'],1)

    def test_memory_pressure_stops_candidates_before_starving_replay(self):
        self.assertIsNone(rss_action(31*GIB,True))
        self.assertEqual(rss_action(33*GIB,True),'candidate yields to replay')
        self.assertIsNone(rss_action(33*GIB,False))
        self.assertEqual(rss_action(34*GIB,True),'stop all below hard limit')
        self.assertEqual(rss_action(34*GIB,False),'stop all below hard limit')

    def test_emergency_groups_exclude_parent_and_unrelated_jobs(self):
        rows=[(10,1,10),(11,10,10),(12,11,12),(13,12,13),(14,10,10),(50,1,50),(51,50,51)]
        self.assertEqual(descendant_groups(10,rows),{12,13})

    def test_supervisor_launches_both_disjoint_jobs_and_one_active_replay(self):
        import json,os
        from unittest.mock import patch
        from . import archive_service as service
        class Process:
            pid=1234
            returncode=None
            def poll(self):return self.returncode
            def terminate(self):self.returncode=-15
            def kill(self):self.returncode=-9
            def wait(self):return self.returncode
        class Guard:
            def check(self,*a,**kw):return 500_000_000_000
        with tempfile.TemporaryDirectory()as folder:
            root=Path(folder);runtime=root/'runtime';runtime.mkdir()
            (runtime/'identity.json').write_text('{"files":{}}')
            for sub in ['logs','events','milestones','replay']:(root/sub).mkdir()
            (root/'control.json').write_text(json.dumps(dict(enabled=dict(replay=True,component=True,**{'class-b':True}))))
            configs={}
            for name in ['component','class-b']:
                rec=root/name;rec.mkdir();(rec/'plan.json').write_text('{"rebuild_modules":["M"]}')
                c=dict(workspace=str(root/(name+'-work')),records=str(rec),publication=str(root/(name+'-pub')),current_alias=str(root/'current'))
                path=root/(name+'.json');path.write_text(json.dumps(c));configs[name]=str(path)
            cfg=dict(environment={},root=str(root),runtime=str(runtime),jobs=configs,replay_out=str(root/'replay'),replay_project=str(root/'base'),baseline_run=str(root/'baseline'),toolchain=str(root/'lean'),context_counts={'M':10575})
            with(root/'heavy').open('a')as heavy,patch.object(service,'active',return_value=Guard()),patch.object(service,'heavy_lock',return_value=(heavy,False)),patch.object(service,'next_transaction',return_value=('build','M')),patch.object(service,'idle_seconds',return_value=0),patch.object(service,'policy_decision',return_value=dict(workers=3,reason='active',replay_floor=1)),patch.object(service,'process_tree_rss',return_value=100),patch.object(service.subprocess,'Popen',side_effect=lambda *a,**k:Process())as launch,patch.object(service.time,'sleep',side_effect=KeyboardInterrupt),patch.dict(os.environ,STAGE1_SCHEDULER_RSS_ROOT=str(os.getpid())):
                with self.assertRaises(KeyboardInterrupt):service.serve(cfg)
            status=json.loads((root/'status.json').read_text())
            self.assertEqual(launch.call_count,3)
            self.assertEqual(json.loads((root/'replay-control.json').read_text())['workers'],1)
            self.assertEqual([v['workers']for v in status['jobs'].values()],[1,1])

    def test_canary_aborts_at_first_early_source_failure(self):
        good=failure_window([True]*20,1000)
        self.assertFalse(good['abort']);self.assertEqual(good['canary_modules'],20)
        self.assertTrue(failure_window([False],1000)['abort'])
        late=failure_window([True]*20+[False],1000)
        self.assertTrue(late['abort']);self.assertFalse(late['canary'])
        self.assertEqual((late['start'],late['end']),(20,70))
        self.assertFalse(failure_window([True]*99+[False],5000)['abort']) # exactly 1%
        self.assertTrue(failure_window([True]*98+[False],5000)['abort'])

    def test_no_internal_fallback_when_mount_is_plain_directory(self):
        from .archive_service_bootstrap import mounted
        with tempfile.TemporaryDirectory()as d:
            cfg=dict(environment=dict(STAGE1_EXTERNAL_VOLUME=d,STAGE1_EXTERNAL_UUID='not-a-volume'))
            self.assertFalse(mounted(cfg))

    def test_9255_mb_breach_refuses_step(self):
        from unittest.mock import patch
        from .volume_guard import VolumeGuard,VolumeUnavailable
        from types import SimpleNamespace
        g=object.__new__(VolumeGuard);g.mount=Path('/external');g.device=Path('/').stat().st_dev;g.external_floor=60_000_000_000;g.internal_floor=15_000_000_000;g.reserve=11_000_000_000;g.minimum_internal_free=None
        with patch.object(g,'check_identity'),patch('stage1.volume_guard.shutil.disk_usage',side_effect=[SimpleNamespace(free=300_000_000_000),SimpleNamespace(free=9_255_000_000)]):
            with self.assertRaisesRegex(VolumeUnavailable,'internal free-space stop'):g.check()

    def test_wrong_shared_lock_descriptor_fails(self):
        import os
        from unittest.mock import patch
        from .archive_scheduler import heavy_lock
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);(root/'stage2-runs/fold-s2-1205').mkdir(parents=True);(root/'stage2-runs/fold-s2-1205/heavy.lock').touch()
            with(root/'other').open('w')as other,patch.dict(os.environ,STAGE1_EXTERNAL_VOLUME=d):
                with self.assertRaisesRegex(ValueError,'wrong scheduler lock'):heavy_lock(other.fileno())

    def test_class_b_import_edit_preserves_every_source_body_byte(self):
        from .archive_class_b import header_edits
        before='/- α -/\nimport Dead\nimport Kept\n\nnamespace X\n@[simp] theorem t : True := by trivial\nend X\n'.encode()
        after,edits=header_edits(before,{'Dead'},{'Dead':['Leaf','Kept']})
        self.assertIn(b'import Leaf\n',after)
        self.assertEqual(after[after.index(b'namespace'):],before[before.index(b'namespace'):])
        self.assertEqual(len(edits),1)

    def test_class_b_frontier_retains_flagged_dependency(self):
        from .archive_class_b import graph_cut
        new,edited,_=graph_cut({'Main':['Use'],'Use':['Dead'],'Dead':['Instances'],'Instances':[]},{'Dead'})
        self.assertEqual(new['Use'],['Instances']);self.assertEqual(edited,{'Use'})

    def test_stopped_services_do_not_reacquire_heavy_lock_after_login(self):
        import json
        from .archive_service_bootstrap import enabled_work
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);cfg=dict(root=d,queue_file=str(root/'queue.json'))
            (root/'control.json').write_text(json.dumps(dict(enabled=dict(replay=False,component=False))))
            (root/'queue.json').write_text('{}')
            self.assertFalse(enabled_work(cfg))
            (root/'control.json').write_text(json.dumps(dict(enabled=dict(replay=True))))
            self.assertTrue(enabled_work(cfg))

    def test_registration_overlay_distinguishes_scope_use_from_declaration(self):
        from .archive_class_b import registration_flags
        self.assertEqual(registration_flags(b'open scoped InnerProductSpace ENNReal\ntheorem t : True := by trivial\n'),[])
        self.assertIn('scoped',registration_flags(b'scoped notation "x" => 1\n'))
        self.assertIn('deriving',registration_flags(b'inductive T | t deriving DecidableEq\n'))
        self.assertIn('run_cmd',registration_flags(b'run_cmd Lean.logInfo "hello"\n'))
        self.assertEqual(registration_flags(b'/- run_cmd instance -/\ndef s := "scoped class"\n'),[])

    def test_slow_canary_cannot_silently_exceed_ten_day_admission(self):
        from .archive_job import remaining_admission
        cfg=dict(module_source_estimates={'A':10,'B':90},source_seconds_estimate=100,kernel_seconds_estimate=100,finalization_seconds=10,admission_max_seconds=1000)
        state=dict(first_service_start_time=0)
        fast=remaining_admission(cfg,state,{'A':dict(receipt=dict(wall_seconds=5))},10)
        self.assertTrue(fast['admitted']);self.assertEqual(fast['source_cost_factor'],1)
        slow=remaining_admission(cfg,state,{'A':dict(receipt=dict(wall_seconds=200))},200)
        self.assertFalse(slow['admitted']);self.assertEqual(slow['source_cost_factor'],20)

    def test_restoring_registered_module_restores_its_helper_protection(self):
        from .archive_modules import executable_a
        graph={'Main':['Instances','Agg'],'Instances':['Helper'],'Agg':['OldCut'],'OldCut':[],'Helper':[]}
        prior_cuts={'Helper','OldCut'}
        removed,protected,_=executable_a(graph,prior_cuts,{'Main','Agg'})
        self.assertEqual(removed,{'OldCut'});self.assertEqual(protected['Helper'],'Instances')

if __name__=='__main__':unittest.main()

class QuiesceAllFixtures(unittest.TestCase):
    def test_upgrade_waits_for_every_running_candidate_without_signalling_it(self):
        from .archive_service_upgrade import maintenance_control
        ctl=dict(enabled=dict(replay=True,component=True,profile=True,**{'class-b':True}))
        self.assertEqual(maintenance_control(ctl,True,quiesce_all=True),ctl)
        self.assertFalse(any(maintenance_control(ctl,False,quiesce_all=True)['enabled'].values()))
