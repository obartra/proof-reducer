#!/usr/bin/env python3
"""Refresh report presentation only after validating a completed frozen run.

Never builds, edits Lean/configuration, or rewrites a pass artifact. Records the
operator intervention required by a formatting fix in this validation block.
"""
import argparse
from argparse import Namespace
from pathlib import Path
import json
import shutil
import time
from stage1.runtime import Runner,atomic,sha,manifest
from stage1.v01 import Pipeline,external_environment,measured_rows

p=argparse.ArgumentParser();p.add_argument('state',type=Path);a=p.parse_args()
state=a.state.resolve();external_environment(state)
checkpoint=json.loads((state/'checkpoint.json').read_text())
if not checkpoint.get('complete') or checkpoint.get('gate_tier')!='kernel':
    raise SystemExit('Refusing report refresh: run has no completed kernel result')
for record in checkpoint['passes'].values():
    for name,digest in record['artifacts'].items():
        if sha(Path(name))!=digest:raise SystemExit('Changed pass artifact: '+name)
out=Path(checkpoint['result']);emit=Path(checkpoint['passes']['emit']['path'])
if out.resolve()!=(emit/'result').resolve():raise SystemExit('Output link changed')
expected=json.loads((emit/'source-manifest.json').read_text());actual=manifest(out)
for name in ('report.md','report.json'):actual.pop(name,None)
if expected!=actual:raise SystemExit('Output source changed; no report refresh')
old=json.loads((state/'report.json').read_text())
if measured_rows(old['passes'])==old['passes']:
    print('Report presentation is already current');raise SystemExit(0)
before=sha(state/'report.json')
checkpoint['interventions'].append({'at':time.time(),'cause':'generic report-only correction: compiled closure and sequential pass deltas/order','source_edits':False,'proof_gate_repeated':False})
atomic(state/'checkpoint.json',checkpoint)
obj=object.__new__(Pipeline);obj.state=state;obj.out=out;obj.checkpoint=checkpoint
obj.args=Namespace(target=checkpoint['identity']['targets'])
obj.runner=Runner(state/'evidence',60)
obj.runner.peak=old['peak_rss_bytes']//1024
obj.runner.minimum_free_bytes=min(obj.runner.minimum_free_bytes,old['minimum_free_bytes'])
if obj.runner.external and old.get('minimum_internal_free_bytes') is not None:
    obj.runner.external.minimum_internal_free=min(obj.runner.external.minimum_internal_free,old['minimum_internal_free_bytes'])
obj.resume_command=lambda:old['resume_command']
obj.report()
for name in ('report.md','report.json'):shutil.copy2(state/name,out/name)
atomic(state/'evidence'/f'{time.time_ns()}-report-refresh.json',{
    'before_report_sha256':before,'after_report_sha256':sha(state/'report.json'),
    'formatter_sha256':sha(Path(__file__).resolve()),'at':time.time(),
    'source_changed':False,'pass_artifacts_changed':False,'manual_intervention':True})
print('Report refreshed; proof and pass artifacts unchanged')
