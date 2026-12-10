# Release export: machine-specific locations replaced with home/environment expressions.
"""Read-only source-closed recovery admission from immutable failed trials."""
from collections import defaultdict, deque
import gzip, json, shutil, sys, time
from pathlib import Path
R = Path(str(__import__('pathlib').Path.home()) + '/repos/proof-reducer-stage1-expected-generated')
sys.path.insert(0, str(R))
from stage1.reference_batches import inventory_recovery, BatchPlanner
from stage1.reference_relax import relax
from stage1.sweep import edits_from
from stage1.runtime import sha, copy_budget
F = Path(__file__).parent
B = Path(str(__import__('pathlib').Path.home()) + '/stage1-runs')
project = sys.argv[1]
if project == 'nonvanishing':
    base = B / 'overnight-1201/nonvanishing-closure-retained'
    prior = B / 'relax-e-1203/nonvanishing-refined-recovery'
    refdir = B / 'reference-1202/nonvanishing-reference-v9'
    mappingdir = B / 'sweep-1202/nonvanishing-classification-v9'
    previous = [F / 'nonvanishing-expected-A-resume1', F / 'nonvanishing-expected-A-recovery2']
    margin = 536870912
    limit = 2924
else:
    assert project == 'grh'
    base = B / 'overnight-1201/grh-closure-retained'
    prior = B / 'reference-1202/grh-final-prune'
    refdir = B / 'reference-1202/grh-reference-v8'
    mappingdir = B / 'sweep-1202/grh-classification-v9'
    previous = [F / 'grh-expected-A-resume1']
    margin = 6300000000
    limit = 100
original = json.load(gzip.open(refdir / 'references.json.gz', 'rt'))
mapping = json.load(gzip.open(mappingdir / 'classification.json.gz', 'rt'))
prior_plan = json.loads((prior / 'plan.json').read_text())
fixed = edits_from(prior_plan['edits'])
first_ids = json.loads((previous[0] / 'class-a-batches.json').read_text())[0]['command_ids']
ref, ids, _ = relax(original, mapping, fixed, all_relaxed_a=True, allowed_ids=first_ids)
spans = {(c['module'], c['start'], c['end']): c['id'] for c in mapping['commands']}
extra = [e for e in edits_from(mapping['edits']) if spans[e.module, e.start, e.end] in ids]
command_ids = {e: spans[e.module, e.start, e.end] for e in extra}
absent = {r['command_id'] for r in ref['commands'] if r['already_removed']}
absent.update((c['id'] for c in mapping['commands'] if any((e.module in c['aliases'] and e.start <= c['start'] and (c['end'] <= e.end) for e in fixed))))
index = json.loads((base / 'provenance.json').read_text())['modules']
index = [r for r in index if r.get('compiled_inventory') != 'unavailable']
work = (prior / 'result').resolve()
paths = {alias: work / c['path'] for c in mapping['commands'] for alias in c['aliases']}
for row in index:
    m = row['module']
    if m not in paths:
        pp = [work / folder / (m.replace('.', '/') + '.lean') for folder in ('', 'src', 'lean')]
        pp = [p for p in pp if p.is_file()]
        assert len(pp) == 1
        paths[m] = pp[0]
rejected = set()
recoveries = []
for failed in previous:
    rs, receipt = inventory_recovery(failed, json.loads((base / 'identity.json').read_text()), sha(refdir / 'references.json.gz'), prior_plan, extra, command_ids, ref['references'], absent)
    rejected.update(rs)
    recoveries.append(receipt)
allowed = sorted((command_ids[e] for e in extra if e not in rejected))
ref, selected, relaxation = relax(original, mapping, fixed, all_relaxed_a=True, allowed_ids=allowed)
remaining = [e for e in extra if command_ids[e] in selected]
planner = BatchPlanner(index, work, paths)
growth = planner.estimate(remaining)
free = shutil.disk_usage(F).free
allowance = free - 15000000000 - 11000000000 - margin
batch, forecast = planner.choose(remaining, command_ids, ref['references'], allowance, limit, absent=absent)
consumers = defaultdict(set)
for edge in ref['references']:
    if edge['producer'] in selected and edge['consumer'] not in absent:
        consumers[edge['producer']].add(edge['consumer'])
by_id = {command_ids[e]: e for e in remaining}
minimum = None
for seed in sorted(selected):
    seen = {seed}
    queue = deque([seed])
    valid = True
    while queue:
        for consumer in consumers[queue.popleft()] - seen:
            if consumer not in selected:
                valid = False
                break
            seen.add(consumer)
            queue.append(consumer)
        if not valid:
            break
    if not valid:
        continue
    est = planner.estimate([by_id[cid] for cid in seen])
    cost = est['prospective_growth_bytes']
    if cost is not None and est['affected_modules_upper_bound'] <= limit:
        candidate = dict(command_ids=sorted(seen), estimate=est, required_free_bytes=26000000000 + margin + cost)
        if minimum is None or (cost, len(seen), sorted(seen)) < (minimum['estimate']['prospective_growth_bytes'], len(minimum['command_ids']), minimum['command_ids']):
            minimum = candidate
if minimum:
    minimum['shortfall_bytes'] = max(0, minimum['required_free_bytes'] - free + 1)
copy, basis = copy_budget(work, clone=True)
row = dict(schema=2, at=time.time(), project=project, free_bytes=free, hard_floor_bytes=15000000000, shutdown_reserve_bytes=11000000000, finalization_margin_bytes=margin, copy_budget_bytes=copy, copy_required_bytes=26000000000 + copy, copy_shortfall_bytes=max(0, 26000000000 + copy - free + 1), copy_basis=basis, failed_runs=[str(p) for p in previous], recoveries=recoveries, scoped_proposed_commands=len(extra), union_rejected_commands=len(rejected), remaining_commands=len(remaining), full_recovery_estimate=growth, whole_required_bytes=26000000000 + margin + growth['prospective_growth_bytes'], current_disk_batch={k: v for k, v in forecast.items() if k != 'skipped_module_groups'}, current_disk_batch_command_ids=sorted((command_ids[e] for e in batch)), minimum_positive_source_closed_cohort=minimum, read_only=True, no_candidate_created=True)
output = F / (project + '-next-recovery-forecast-v2.json')
assert not output.exists()
output.write_text(json.dumps(row, indent=2) + '\n')
proposal = F / (project + '-next-recovery-proposal-ids-v2.json')
assert not proposal.exists()
proposal.write_text(json.dumps(dict(schema=1, frozen_reference_sha256=sha(refdir / 'references.json.gz'), command_ids=sorted(selected), basis='Union of actual failed inventory-module/source-dependency holds, followed by scoped source-reference fixpoint; no individual necessity inferred.', failed_runs=[dict(path=str(p), trial_summary_sha256=sha(p / 'trial-summary.json')) for p in previous]), indent=2) + '\n')
print({k: v for k, v in row.items() if k not in ('recoveries', 'current_disk_batch_command_ids')})
