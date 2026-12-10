# Release export: machine-specific locations replaced with home/environment expressions.
import json, pathlib, tempfile, unittest
from unittest.mock import patch
from stage2.costs import ledger, certify, scaling_cost

class CostLedgerTests(unittest.TestCase):

    def test_legacy_timing_logs_use_the_external_location_view(self):
        from stage2 import paths
        with tempfile.TemporaryDirectory() as root:
            runs = pathlib.Path(root) / 'fold-s2-1205'
            base = runs / 'grh'
            trial = base / 'pilot-0001'
            (trial / 'evidence').mkdir(parents=True)
            (trial / 'source-plan.json').write_text(json.dumps(dict(changes=[dict(lemma=1, module='A'), dict(lemma=2, module='B')])))
            name = 'legacy-relocation-fixture.log'
            (trial / 'evidence' / name).write_text('Built A (1s)\nBuilt B (3s)')
            old = str(__import__('pathlib').Path.home()) + '/stage2-runs/fold-s2-1205/grh/pilot-0001/evidence/' + name
            (trial / 'evidence/0-build-closure.json').write_text(json.dumps(dict(wall_seconds=20, log=old)))
            with patch.dict('os.environ', {'STAGE2_RUN_ROOT': str(runs)}), patch.object(paths, 'G', runs):
                row = ledger(base, {1, 2})
            self.assertEqual(row['per_fold_seconds'], {1: 5, 2: 15})
            self.assertFalse(row['receipts'][0]['fallback_equal_allocation'])

    def test_published_partial_pilot_keeps_unfinished_commands_held(self):
        with tempfile.TemporaryDirectory() as root:
            base = pathlib.Path(root)
            trial = base / 'pilot-small'
            (trial / 'evidence').mkdir(parents=True)
            plans = [dict(lemma=i) for i in range(1, 51)]
            restored = [dict(lemma=i, reason='typed form failed') for i in range(92, 101)]
            (base / 'pilot-selected-original.json').write_text(json.dumps([dict(lemma=i) for i in range(1, 101)]))
            (base / 'pilot-selected-pilot-small.json').write_text(json.dumps(plans))
            (base / 'pilot-result.json').write_text(json.dumps(dict(result=str(trial), actual_tokens=500, passed=True, restored=restored)))
            (trial / 'status.json').write_text(json.dumps(dict(published=True)))
            (trial / 'source-plan.json').write_text(json.dumps(dict(changes=plans)))
            (trial / 'evidence/0-build-closure.json').write_text(json.dumps(dict(wall_seconds=500)))
            result = certify(base)
            self.assertEqual(result['commands'], 50)
            self.assertEqual(result['failed_commands'], 9)
            self.assertEqual(result['restore_rate'], 0.09)
            self.assertEqual(result['held_incomplete_commands'], list(range(51, 92)))
            self.assertFalse(result['scale_quality_admitted'])
            self.assertFalse(result['scale_admitted'])

    def test_restart_keeps_failed_controller_cost_in_scaling_guard(self):
        self.assertEqual(scaling_cost(1600, 0, 0, 10, 50)['available'], -1100)
        self.assertEqual(scaling_cost(1600, 400, 40, 0, 50)['average'], 50)

    def test_retries_charged_to_changed_fold_and_restoration_work_preserved(self):
        with tempfile.TemporaryDirectory() as root:
            base = pathlib.Path(root)
            trial = base / 'pilot-0001'
            (trial / 'evidence').mkdir(parents=True)
            for n, (seconds, plans) in enumerate([(20, [dict(lemma=1, form='direct'), dict(lemma=2, form='direct')]), (6, [dict(lemma=1, form='typed'), dict(lemma=2, form='direct')]), (4, [dict(lemma=1, form='typed')])]):
                folder = trial / 'rounds' / str(n)
                folder.mkdir(parents=True)
                (folder / 'source-plan.json').write_text(json.dumps(dict(changes=plans)))
                (trial / 'evidence' / (str(n) + '-build-closure.json')).write_text(json.dumps(dict(wall_seconds=seconds)))
            row = ledger(base, {1})
            self.assertEqual(row['rebuild_count'], 3)
            self.assertEqual(row['total_rebuild_seconds'], 30)
            self.assertEqual(row['per_fold_seconds'], {1: 30})
            self.assertEqual(row['median_seconds'], 30)

    def test_module_timings_allocate_shared_wall_and_charge_retries(self):
        with tempfile.TemporaryDirectory() as root:
            base = pathlib.Path(root)
            trial = base / 'pilot-0001'
            (trial / 'evidence').mkdir(parents=True)
            plans = [dict(lemma=1, module='A'), dict(lemma=2, module='B')]
            for n, (seconds, log) in enumerate([(20, 'Built A (4s)\nBuilt B (6s)'), (6, 'Building A (3s)')]):
                folder = trial / 'rounds' / str(n)
                folder.mkdir(parents=True)
                (folder / 'source-plan.json').write_text(json.dumps(dict(changes=plans)))
                evidence = trial / 'evidence'
                (evidence / (str(n) + '.log')).write_text(log)
                (evidence / (str(n) + '-build-closure.json')).write_text(json.dumps(dict(wall_seconds=seconds, log=str(n) + '.log')))
            row = ledger(base, {1, 2})
            self.assertEqual(row['per_fold_seconds'], {1: 14, 2: 12})
            self.assertEqual(row['median_seconds'], 13)
            self.assertEqual(sum(row['per_fold_seconds'].values()), 26)

    def test_successful_compiler_retries_do_not_count_as_restores(self):
        with tempfile.TemporaryDirectory() as root:
            base = pathlib.Path(root)
            trial = base / 'pilot-0001'
            (trial / 'evidence').mkdir(parents=True)
            plans = [dict(lemma=i) for i in range(1, 93)]
            (base / 'pilot-selected-pilot-0001.json').write_text(json.dumps([dict(lemma=i) for i in range(1, 101)]))
            (base / 'pilot-result.json').write_text(json.dumps(dict(result=str(trial), actual_tokens=6105, passed=True)))
            (trial / 'status.json').write_text(json.dumps(dict(published=True, compiler_failed_commands=list(range(1, 73)))))
            previous = base / 'pilot-0000'
            previous.mkdir()
            (previous / 'status.json').write_text(json.dumps(dict(published=False, restored_commands=[dict(lemma=99, reason='earlier typed form failed')])))
            (base / 'recovery-1.json').write_text(json.dumps(dict(suspects=list(range(1, 73)), typed_retry=list(range(1, 73)))))
            (trial / 'source-plan.json').write_text(json.dumps(dict(changes=plans)))
            (trial / 'evidence/0-build-closure.json').write_text(json.dumps(dict(wall_seconds=920)))
            result = certify(base)
            self.assertEqual(result['retry_rate'], 0.72)
            self.assertEqual(result['restore_rate'], 0.08)
            self.assertTrue(result['scale_admitted'])
            self.assertEqual(result['scale_cost_limit_seconds'], 20)
            self.assertEqual(result['restored'], [dict(lemma=99, reason='earlier typed form failed')])
if __name__ == '__main__':
    unittest.main()
