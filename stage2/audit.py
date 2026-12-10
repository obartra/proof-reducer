# Release export: machine-specific locations replaced with home/environment expressions.
"""Verify current result bindings and export small, hash-bound measurement evidence."""
import gzip, hashlib, json, os, pathlib, shutil, time
from prepare import G, snapshot
R = pathlib.Path(__file__).resolve().parents[1]
E = R / 'docs/evidence/stage2-measure-2026-12-05'

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()

def gz(p, x):
    with gzip.open(p, 'wt', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False)

def main():
    assert shutil.disk_usage(G).free > 28000000000
    E.mkdir(parents=True, exist_ok=True)
    bindings = []
    for project in ('grh', 'nonvanishing'):
        p = G / project
        d = json.loads((p / 'input.json').read_text())
        root = pathlib.Path(d['root'])
        assert (pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs') / (project + '-current')).resolve() == root
        before = json.loads((p / 'before-state.json').read_text())
        after = snapshot(root)
        assert before == after, project + ' changed'
        assert sha(pathlib.Path(d['run']) / 'provenance.json') == d['provenance_sha256']
        if (p / 'before-state-v1.json').exists():
            assert json.loads((p / 'before-state-v1.json').read_text()) == after
        artifacts = []
        for m in d['modules']:
            assert sha(pathlib.Path(m['source'])) == m['source_sha256']
            assert sha(pathlib.Path(m['ilean'])) == m['ilean_sha256']
            row = {k: m[k] for k in ('module', 'source', 'source_sha256', 'ilean', 'ilean_sha256', 'imports')}
            row['compiled'] = []
            for suffix in ('', '.server', '.private'):
                q = pathlib.Path(m['olean'] + suffix)
                if q.exists():
                    row['compiled'].append(dict(path=str(q), bytes=q.stat().st_size, sha256=sha(q)))
            artifacts.append(row)
        mid = json.loads((p / 'intermediate.json').read_text())
        db = pathlib.Path(mid['import_db'])
        binding = dict(project=project, root=str(root), run=d['run'], input_sha256=sha(p / 'input.json'), provenance_sha256=d['provenance_sha256'], unchanged_files=len(after), unchanged=True, source_modules=artifacts, import_db=dict(path=str(db), sha256=sha(db)), before_snapshot_sha256=sha(p / 'before-state.json'))
        binding['external_compiled'] = []
        for req in json.loads((p / 'external-request.json').read_text()):
            for suffix in ('', '.server', '.private'):
                q = pathlib.Path(req['olean'] + suffix)
                if q.exists():
                    binding['external_compiled'].append(dict(path=str(q), bytes=q.stat().st_size, sha256=sha(q)))
        gz(E / (project + '-artifact-bindings.json.gz'), binding)
        bindings.append({k: v for k, v in binding.items() if k != 'source_modules'})
        fields = ('id', 'name', 'module', 'modules', 'path', 'start', 'end', 'line', 'kind', 'proof_tokens', 'command_tokens', 'decorated', 'compound', 'statement_hash', 'source_use_count', 'compiled_user_count', 'compiled_unmapped_users')
        gz(E / (project + '-commands.json.gz'), [{k: c[k] for k in fields if k in c} for c in mid['commands']])
        for f in (p / 'final').iterdir():
            shutil.copy2(f, E / (project + '-' + f.name))
        alpha = []
        for f in sorted((p / 'alpha').glob('*.jsonl')):
            for line in f.open():
                row = json.loads(line)
                if 'raw' in row:
                    alpha.append(row)
        gz(E / (project + '-alpha-raw.json.gz'), alpha)
        print(project, 'unchanged', len(after), 'files; artifact hashes bound', flush=True)
    receipts = [json.loads(f.read_text()) for f in G.glob('*-receipt.json')]
    manifest = []
    for project in ('grh', 'nonvanishing'):
        for folder in ('compiled', 'additional', 'aliases', 'external', 'alpha'):
            for f in sorted((G / project / folder).glob('*')):
                if f.is_file():
                    manifest.append(dict(path=str(f), bytes=f.stat().st_size, sha256=sha(f)))
    gz(E / 'raw-output-manifest.json.gz', manifest)
    gz(E / 'receipts.json.gz', receipts)
    provenance = json.loads((G / 'vendor-provenance.json').read_text())
    shutil.copy2(G / 'vendor-provenance.json', E / 'vendor-provenance.json')
    resource = dict(at=time.time(), current_free=shutil.disk_usage(G).free, minimum_free=min((r['minimum_free'] for r in receipts)), peak_rss=max((r['peak_rss'] for r in receipts)), step_wall_seconds=sum((r['wall_seconds'] for r in receipts)), project_builds=0, project_writes=0, erased_paths=[], bindings=bindings, tool_sources=[dict(path=str(f.relative_to(R)), sha256=sha(f)) for f in sorted((R / 'stage2').rglob('*')) if f.is_file() and '__pycache__' not in str(f)])
    (E / 'audit.json').write_text(json.dumps(resource, indent=2) + '\n')
    print({k: v for k, v in resource.items() if k not in ('bindings', 'tool_sources')}, flush=True)
if __name__ == '__main__':
    main()
