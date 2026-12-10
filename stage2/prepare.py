# Release export: machine-specific locations replaced with home/environment expressions.
"""Bind read-only current sources/compiled artifacts and .ilean source anchors."""
import os
import collections, hashlib, json, os, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from stage1.fastmap import Positions, HEAD
from stage1.leanlean_tokens import proof_length, count_lean_tokens_in_source, remove_lean_comments
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', str(__import__('pathlib').Path.home()) + '/stage2-runs/measure-1205'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def snapshot(root):
    out = {}
    for folder, dirs, files in os.walk(root, followlinks=False):
        p = pathlib.Path(folder)
        rel = p.relative_to(root)
        if not rel.parts:
            dirs[:] = [d for d in dirs if d not in ('.git',)]
        elif rel.parts[0] == '.lake':
            dirs[:] = [d for d in dirs if (rel / d).parts[:2] == ('.lake', 'build') or (len(rel.parts) > 1 and rel.parts[1] == 'build')]
        for n in files:
            q = p / n
            if q.is_symlink():
                continue
            if rel.parts and rel.parts[0] == '.lake' and (len(rel.parts) < 2 or rel.parts[1] != 'build'):
                continue
            st = q.stat()
            out[str(q.relative_to(root))] = [st.st_size, st.st_mtime_ns, st.st_ino]
    return out

def main():
    allrows = {}
    for project in sys.argv[1:] or ('grh', 'nonvanishing'):
        root = (pathlib.Path(str(__import__('pathlib').Path.home()) + '/stage1-runs') / (project + '-current')).resolve()
        run = root
        while not (run / 'provenance.json').exists():
            run = run.parent
        prov = json.loads((run / 'provenance.json').read_text())
        mods = []
        decls = []
        refs = []
        source_map = {}
        skips = collections.Counter()
        physical = {}
        for row in prov['modules']:
            m = row['module']
            src = (root / 'src' if project == 'grh' else root) / (m.replace('.', '/') + '.lean')
            ilean = root / '.lake/build/lib/lean' / (m.replace('.', '/') + '.ilean')
            olean = ilean.with_suffix('.olean')
            if not (src.is_file() and ilean.is_file() and olean.is_file()):
                skips['module_without_source_or_artifact'] += 1
                continue
            data = src.read_bytes()
            info = json.loads(ilean.read_text())
            assert info['module'] == m and info['version'] == 5
            pos = Positions(data)
            anchors = []
            for name, loc in info['decls'].items():
                try:
                    start, end = (pos.byte(*loc[:2]), pos.byte(*loc[2:4]))
                    a, b = (pos.byte(*loc[4:6]), pos.byte(*loc[6:8]))
                    spelling = data[a:b].decode().strip('«»')
                    if not spelling or not (name == spelling or name.endswith('.' + spelling)):
                        continue
                    text = data[start:end].decode()
                    masked = remove_lean_comments(text, mask_strings=True)
                    prefix = remove_lean_comments(data[start:a].decode(), mask_strings=True)
                    head = re.search('\\b(lemma|theorem|def|abbrev|opaque|instance)\\s*$', prefix)
                    if not head:
                        skips['authored_non_plain_command'] += 1
                        continue
                    kind = head.group(1)
                    if kind not in ('lemma', 'theorem', 'def', 'abbrev', 'opaque', 'instance'):
                        continue
                    key = (str(src.resolve().relative_to(root)), start, end, name)
                    cid = physical.get(key)
                    if cid is None:
                        cid = len(decls)
                        physical[key] = cid
                        proof = proof_length(text)
                        assignment = masked.find(':=')
                        body = text[assignment + 2:] if assignment >= 0 else ''
                        decls.append(dict(id=cid, name=name, module=m, modules=[m], path=key[0], start=start, end=end, line=loc[0] + 1, kind=kind, source=text, body=body, proof_tokens=proof if proof < 10 ** 9 else None, command_tokens=count_lean_tokens_in_source(text), decorated='@[' in masked or kind == 'instance' or bool(re.search('\\b(set_option|attribute|scoped|local)\\b', prefix)), source_sha256=sha(src)))
                    else:
                        decls[cid]['modules'].append(m)
                    anchors.append(name)
                    source_map[m, name] = cid
                except (ValueError, TypeError):
                    skips['invalid_anchor'] += 1
            for encoded, value in info['references'].items():
                k = json.loads(encoded).get('c')
                if not k:
                    continue
                for usage in value.get('usages', []):
                    try:
                        refs.append(dict(target=k['n'], target_module=k['m'], module=m, start=pos.byte(*usage[:2]), end=pos.byte(*usage[2:4]), owner=usage[4] if len(usage) > 4 else None))
                    except (ValueError, TypeError):
                        skips['invalid_reference'] += 1
            mods.append(dict(module=m, source=str(src), source_sha256=sha(src), ilean=str(ilean), ilean_sha256=sha(ilean), olean=str(olean), names=anchors, imports=row['imports']))
        counts = collections.Counter(((d['path'], d['start'], d['end']) for d in decls))
        for d in decls:
            d['compound'] = counts[d['path'], d['start'], d['end']] > 1
        p = G / project
        p.mkdir(exist_ok=True)
        binding = dict(project=project, root=str(root), run=str(run), at=time.time(), modules=mods, commands=decls, references=refs, skipped=dict(skips), provenance_sha256=sha(run / 'provenance.json'))
        (p / 'input.json').write_text(json.dumps(binding, ensure_ascii=False) + '\n')
        (p / 'before-state.json').write_text(json.dumps(snapshot(root), sort_keys=True) + '\n')
        print(project, len(mods), 'modules', len(decls), 'source anchors', len(refs), 'references', dict(skips), flush=True)
if __name__ == '__main__':
    main()
