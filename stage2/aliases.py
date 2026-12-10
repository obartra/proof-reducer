# Release export: machine-specific locations replaced with home/environment expressions.
"""Include explicit alias commands; keep their multi-name source ranges atomic."""
import os
import collections, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from stage1.fastmap import Positions
from stage1.leanlean_tokens import count_lean_tokens_in_source, remove_lean_comments
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205'))
for project in ('grh', 'nonvanishing'):
    p = G / project / 'input.json'
    d = json.loads(p.read_text())
    backup = G / project / 'input-before-alias-definitions.json'
    assert not backup.exists()
    backup.write_bytes(p.read_bytes())
    known = {(x['module'], x['name']) for x in d['commands']}
    for m in d['modules']:
        src = pathlib.Path(m['source']).read_bytes()
        text = src.decode()
        lines = text.splitlines(keepends=True)
        starts = []
        pos = 0
        for line in lines:
            starts.append(pos)
            pos += len(line.encode())
        aliases = {i for i, line in enumerate(lines) if re.match('^\\s*(?:protected\\s+|private\\s+)?alias\\b', remove_lean_comments(line))}
        if not aliases:
            continue
        info = json.loads(pathlib.Path(m['ilean']).read_text())
        for encoded, loc in info['references'].items():
            c = json.loads(encoded).get('c')
            definition = loc.get('definition')
            if not c or not definition or c['m'] != m['module'] or (definition[0] not in aliases) or ((m['module'], c['n']) in known):
                continue
            i = definition[0]
            start = starts[i]
            raw = lines[i].rstrip('\r\n')
            end = start + len(raw.encode())
            cid = len(d['commands'])
            d['commands'].append(dict(id=cid, name=c['n'], module=m['module'], modules=[m['module']], path=str(pathlib.Path(m['source']).relative_to(d['root'])), start=start, end=end, line=i + 1, kind='alias', source=raw, body=raw.split(':=', 1)[-1], proof_tokens=None, command_tokens=count_lean_tokens_in_source(raw), decorated=False, source_sha256=m['source_sha256'], compound=True))
            m['names'].append(c['n'])
            known.add((m['module'], c['n']))
    counts = collections.Counter(((x['path'], x['start'], x['end']) for x in d['commands']))
    for x in d['commands']:
        x['compound'] = counts[x['path'], x['start'], x['end']] > 1
    p.write_text(json.dumps(d, ensure_ascii=False) + '\n')
    print(project, 'definition aliases', sum((x['kind'] == 'alias' for x in d['commands'])))
