"""Dependency-body identities from a streamed compiled-expression DAG.

This audit supplements stock replay; neither this parser nor its hashes replace
kernel checking. The authoritative auxiliary flags come from Lean extensions.
"""
import hashlib,json,os,re
from pathlib import Path

from .generated_inventory import dependency_helper, hidden_helper, own_private, private_splitter

RULE='root-target-data-identity-proof-irrelevance-v7'
POLICY='kernel-plus-root-data-identity-proof-irrelevance-fresh-v8'
SCOPE='root-package-target-dependencies-v1'
HELPER=Path(__file__).with_name('DependencyAudit.lean')
ALLOWED_AXIOMS={'propext','Classical.choice','Quot.sound'}
def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def kernel_proposition(row):
    return row is not None and row.get('kernel_proposition_checked') is True and row.get('kernel_proposition') is True

def read_snapshot(path, *, fingerprints=None):
    nodes=[];decls={};header=None;complete=None;removed_owners=None;statements=None
    with Path(path).open() as stream:
        for line in stream:
            row=json.loads(line)
            if complete is not None:raise ValueError('dependency audit has data after its completion record')
            if 'schema' in row:
                if header is not None or nodes or decls or row['schema']!=1:raise ValueError('invalid dependency audit header')
                header=row;continue
            if header is None:raise ValueError('dependency audit omitted header')
            if 'statements' in row:
                if statements is not None:raise ValueError('duplicate target statements')
                statements=row['statements'];continue
            if 'removed_owner_certificate' in row:
                if removed_owners is not None:raise ValueError('duplicate removed-owner certificate')
                removed_owners=row['removed_owner_certificate'];continue
            if 'node' in row:
                if type(row['node']) is not int or row['node']!=len(nodes):raise ValueError('dependency DAG node sequence differs')
                if any(type(n) is not int or not 0<=n<len(nodes) for n in row['children']):raise ValueError('dependency DAG has forward or unknown edge')
                nodes.append(digest(['expression-v1',row['tag'],row['payload'],[nodes[i] for i in row['children']]]));continue
            if 'declaration' in row:
                key=tuple(row['declaration'])
                if key in decls:raise ValueError('duplicate dependency declaration')
                ids=[row['type_node'],*row['value_nodes']]
                if any(type(n) is not int or not 0<=n<len(nodes) for n in ids):raise ValueError('dependency declaration references missing expression')
                row['type_sha256']=nodes[row['type_node']];row['value_sha256']=[nodes[i] for i in row['value_nodes']]
                content=[row['kind'],row['level_params'],row['type_sha256'],row['value_sha256'],row['extra']]
                if fingerprints is None:
                    row['identity_sha256']=digest(content)
                else:
                    # Only pure expression fingerprints are reusable. The kernel,
                    # proof classification and ownership witnesses are always fresh.
                    cached=fingerprints.get(key)
                    if cached is None or cached[0]!=content:
                        fingerprints[key]=(content,digest(content))
                    row['identity_sha256']=fingerprints[key][1]
                decls[key]=row;continue
            if row.get('complete') is True:complete=row;continue
            raise ValueError('unknown dependency audit record')
    if complete is None or complete['nodes']!=len(nodes) or complete['declarations']!=len(decls):raise ValueError('dependency audit is incomplete')
    if header.get('identity_scope')!=SCOPE or not header.get('root_modules') or not set(header['modules'])<=set(header['root_modules']):
        raise ValueError('dependency audit root-package identity scope is absent or invalid')
    root_modules=set(header['root_modules'])
    if any(row.get('owner') not in root_modules for row in decls.values()):
        raise ValueError('dependency audit hashed a declaration outside its root-package scope')
    if set(complete['axioms'])-ALLOWED_AXIOMS:raise ValueError('forbidden axiom in complete target dependency environment: '+repr(sorted(set(complete['axioms'])-ALLOWED_AXIOMS)))
    if header.get('required'):
        raise ValueError('dependency audit requires encoded private/name keys, not strings')
    if not set(header['targets'])<={row['name'] for row in decls.values()}:
        raise ValueError('dependency audit omitted requested declaration')
    keys={tuple(key) for key in header.get('required_keys',[])+header.get('inspect_keys',[])+header.get('value_keys',[])}
    if not keys<=decls.keys():raise ValueError('dependency audit omitted requested encoded name')
    return {'header':header,'declarations':decls,'axioms':complete['axioms'],'nodes':len(nodes),'removed_owner_certificate':removed_owners,'statements':statements or [],'external_declarations_traversed':complete.get('external_declarations_traversed',0)}

# Lean stores a proof found inside a definition as a separate theorem, named
# after the declaration being compiled and numbered in creation order.
GENERATED_PROOF=re.compile(r'_proof_[1-9][0-9]*')


def generated_proofs(data):
    """Return the compiled proofs that a reference may name by number."""
    return {key: row for key, row in data['declarations'].items()
            if (row['kind'] == 'theorem' and kernel_proposition(row)
                and isinstance(key[-1], str) and GENERATED_PROOF.fullmatch(key[-1]))}


class Hashes:
    """Hashes for one set of parameter names over the ones that don't need them."""
    def __init__(self, own, shared):
        self.own, self.shared = own, shared

    def __getitem__(self, node):
        known = self.shared[node]
        return self.own.get(node) if known is None else known

    def __setitem__(self, node, value):
        self.own[node] = value


def generated_universes(row):
    """Position of each universe parameter whose name Lean made up.

    Such a name ends in a counter that depends on the commands before it. Every
    use of the declaration gives its universes by position, never by name.
    """
    return {name: i for i, name in enumerate(row['level_params']) if '._@.' in name}


def rename_universes(payload, names):
    if isinstance(payload, list):
        if len(payload) == 2 and payload[0] == 'param' and isinstance(payload[1], list):
            position = names.get('.'.join(map(str, payload[1])))
            if position is not None:
                return ['generated-universe', position]
        return [rename_universes(part, names) for part in payload]
    return payload


def has_generated_universe(level):
    if not isinstance(level, list) or not level:
        return False
    if level[0] == 'param':
        return '_@' in level[1]
    return any(has_generated_universe(part) for part in level)


def proof_blind_identities(data, keys):
    """Rehash declarations with generated proofs named by what they prove.

    A reference to a generated proof becomes its universe parameters, its type
    and the universe arguments supplied. Two such references are definitionally
    equal by proof irrelevance. Types can mention other generated proofs, so
    they are resolved the same way. Every other constant keeps its exact name.
    Universe parameters that Lean named become their position.
    """
    from .runtime import sha
    path, expected = data['stream']
    if sha(path) != expected:
        raise ValueError('dependency audit stream changed after it was read')
    proofs = generated_proofs(data)
    hashes, pending, local = [], {}, {}
    with Path(path).open() as stream:
        for line in stream:
            row = json.loads(line)
            if 'node' not in row:
                continue
            tag, payload, children = row['tag'], row['payload'], row['children']
            proof = proofs.get(tuple(payload[0])) if tag == 'const' else None
            made_up = tag in ('sort', 'const') and has_generated_universe(payload[1] if tag == 'const' else payload)
            if proof is None and not made_up and all(hashes[i] is not None for i in children):
                hashes.append(digest(['expression-v1', tag, payload, [hashes[i] for i in children]]))
            else:
                pending[len(hashes)] = tag, payload, children, proof
                hashes.append(None)

    shared = hashes

    def resolve(root, row):
        # The same expression means something else under other parameter names,
        # so a declaration with made-up names gets its own hashes.
        names = generated_universes(row)
        own = local.setdefault(tuple(sorted(names.items())), {})
        hashes = Hashes(own, shared)
        stack, active = [root], set()
        while stack:
            node = stack[-1]
            if hashes[node] is not None:
                stack.pop()
                continue
            tag, payload, children, proof = pending[node]
            needed = [proof['type_node']] if proof else children
            missing = [i for i in needed if hashes[i] is None]
            if missing:
                if node in active:
                    raise ValueError('generated proof types refer to each other')
                active.add(node)
                stack.extend(missing)
            elif proof:
                hashes[node] = digest(['generated-proof-v1', proof['level_params'],
                                       hashes[proof['type_node']], rename_universes(payload[1], names)])
            else:
                renamed = (rename_universes(payload, names) if tag == 'sort' else
                           [payload[0], rename_universes(payload[1], names)] if tag == 'const' else payload)
                hashes[node] = digest(['expression-v1', tag, renamed, [hashes[i] for i in children]])
        return hashes[root]

    result = {}
    for key in keys:
        row = data['declarations'][key]
        names = generated_universes(row)
        parameters = [['generated-universe', names[n]] if n in names else n for n in row['level_params']]
        statement = [row['kind'], parameters, resolve(row['type_node'], row)]
        result[key] = (digest(statement), digest([
            *statement, [resolve(i, row) for i in row['value_nodes']], row['extra']]))
    return result


def target_rows(data):
    targets = set(data['header']['targets'])
    return {key: row for key, row in data['declarations'].items() if row['name'] in targets}


def same_statement(old, new):
    return all(old[k] == new[k] for k in ('kind', 'level_params', 'type_sha256'))


def renumbered_proof_changes(before, after):
    """Find target statements and data that differ only in generated proof names."""
    if not all('stream' in data for data in (before, after)):
        return set()
    new = after['declarations']
    statements = {key for key, row in target_rows(before).items()
                  if key in new and not same_statement(row, new[key])}
    data = {key for key, row in before['declarations'].items()
            if (key in new and row['identity_sha256'] != new[key]['identity_sha256']
                and not kernel_proposition(row) and not kernel_proposition(new[key]))}
    keys = statements | data
    if not keys:
        return set()
    old_hashes, new_hashes = (proof_blind_identities(side, keys) for side in (before, after))
    # A target's proof may change, so only its statement is compared.
    return {key for key in keys if all(
        old_hashes[key][part] == new_hashes[key][part]
        for part, wanted in ((0, statements), (1, data)) if key in wanted)}


def compare_snapshots(before,after,renumbered=(),proof_only=()):
    if before['header']['targets']!=after['header']['targets']:raise ValueError('dependency audit targets differ')
    # The gate also compares printed statements, but Lean's printer shortens
    # deep terms. The hash of the compiled type covers all of it.
    changed=[row['name'] for key,row in target_rows(before).items()
             if key not in renumbered and not (
                 key in after['declarations'] and same_statement(row,after['declarations'][key]))]
    if changed:raise ValueError('target statement changed: '+json.dumps(sorted(changed)))
    required={key:row for key,row in before['declarations'].items() if row['protected']}
    differences=[]
    for key,old in required.items():
        new=after['declarations'].get(key)
        if kernel_proposition(old) and (new is None or kernel_proposition(new)):
            continue
        if new is not None and key in renumbered:
            continue
        # A target's proof can use a splitter that moved to another module.
        # Lean confirmed that no statement or definition refers to it.
        if new is None and key in proof_only:
            continue
        if new is None or new['identity_sha256']!=old['identity_sha256']:
            differences.append({'name':old['name'],'kind':old['kind'],'reason':'missing' if new is None else 'type, body, universe, inductive or recursor identity changed'})
    if differences:raise ValueError('target dependency identity changed: '+json.dumps(differences,sort_keys=True))
    return {'rule':RULE,'renumbered_generated_proofs':sorted(before['declarations'][key]['name'] for key in renumbered),'identity_scope':SCOPE,'dependency_trust_boundary':'Pinned dependency declaration bodies are not hashed; complete target axiom walk, stock replay and exact statements remain mandatory','passed':True,'protected_declarations':len(required),'before_declarations':len(before['declarations']),'after_declarations':len(after['declarations']),'axioms':sorted(set(after['axioms']))}

def compiled_key(root,modules):
    from .runtime import sha
    base=(Path(root)/'.lake/build/lib/lean').resolve()
    paths={}
    for module in modules:
        file=base.joinpath(*module.split('.')).with_suffix('.olean')
        for suffix in ('','.server','.private'):
            part=Path(str(file)+suffix)
            if part.exists():
                paths[str(part.resolve())]=sha(part)
    if not paths:raise ValueError('no compiled root inputs for fingerprints')
    return digest([sha(HELPER),sha(Path(__file__)),sha(Path(root)/'lean-toolchain'),sorted(paths.items())]),paths

def execution_marker(output,role,data,paths):
    marker=json.loads(Path(str(output)+'.execution.json').read_bytes())
    if marker.get('single_import_state') is not True or marker['mode']!=role:
        raise ValueError('identity execution marker absent or wrong mode')
    total=len(data['declarations'])
    if marker['total']!=total or marker['root_modules']!=len(data['header']['replayed_root_modules']):
        raise ValueError('identity coverage differs')
    if len(marker['paths'])!=marker['root_modules'] or any(str(Path(p).resolve()) not in paths for p in marker['paths']):
        raise ValueError('unbound compiled identity input')
    counts=(marker['original'],marker['replayed'],marker['compiled_only'])
    if any(type(n)!=int or n<0 for n in counts) or sum(counts)!=total:
        raise ValueError('invalid fingerprint counts')
    if role=='original' and counts!=(total,0,0) or role=='candidate' and counts[0]:
        raise ValueError('wrong fingerprint source')
    return marker

def semantic_snapshot(data):
    # Node numbers are local to a stream. Compare their recursive digests,
    # declaration metadata, ownership, kernel certificates and traversal.
    rows={key:{k:v for k,v in row.items() if k not in ('type_node','value_nodes')}
          for key,row in data['declarations'].items()}
    header=dict(data['header'])
    header['replayed_root_modules']=sorted(header['replayed_root_modules'])
    cert=dict(data['removed_owner_certificate'])
    cert['affected_modules']=sorted(cert['affected_modules'])
    return header,rows,cert,sorted(data['axioms']),data['external_declarations_traversed']

def snapshot(adapter,root,modules,*,role='original',required=(),inspect=(),values=(),removed_owners=(),splitters=(),hidden=(),removed=(),targets=None):
    from .runtime import atomic,sha
    request=adapter.new_path('dependency-audit-request');output=adapter.new_path('dependency-audit','.jsonl')
    for key in [*required,*inspect,*values]:
        if not isinstance(key,(list,tuple)) or any(type(p) not in (int,str) for p in key):
            raise ValueError('dependency audit names must use encoded Name components')
    _,root_paths,_,_=adapter.discover(root)
    root_modules=sorted(root_paths)
    if not set(modules)<=set(root_modules):
        raise ValueError('dependency audit import modules are outside authenticated root package')
    mode=os.environ.get('PROOF_REDUCER_IDENTITY','integrated')
    if mode not in ('ordinary','shadow','integrated'):raise ValueError('unknown identity mode')
    execution={}
    payload={'root_modules':root_modules,'modules':sorted(set(modules)),'targets':adapter.targets if targets is None else targets,'required_keys':list(required),'inspect_keys':list(inspect),'value_keys':list(values),'removed_owner_checks':list(removed_owners),'splitter_checks':list(splitters),'hidden_checks':list(hidden),'planned_removed_keys':list(removed)}
    if mode!='ordinary':
        key,paths=compiled_key(root,root_modules)
        payload['fingerprint_mode']=role
        payload['targets_replayed']=getattr(adapter,'targets_replayed',False) is True
    atomic(request,payload)
    from .native_helpers import run
    receipt=run(adapter,root,HELPER,lambda program:adapter.run(root,'dependency-audit','env',*program,str(request),str(output)))
    cache=None
    if mode!='ordinary' and role=='original':
        # Adapter lifetime is one run. A changed compiled tree gets a new map.
        if not hasattr(adapter,'_fingerprints'):adapter._fingerprints={}
        cache=adapter._fingerprints.setdefault(key,{})
    data=read_snapshot(output,fingerprints=cache)
    data['stream']=(output,sha(output))
    if mode!='ordinary':
        marker=execution_marker(output,role,data,paths)
        execution=dict(mode=mode,compiled_sha256=key,marker=marker)
        if mode=='shadow':
            shadow_request=adapter.new_path('shadow-request')
            shadow_output=adapter.new_path('shadow-audit','.jsonl')
            atomic(shadow_request,{k:v for k,v in payload.items() if k not in ('fingerprint_mode','targets_replayed')})
            shadow=adapter.run(root,'shadow-identity','env','lean','--run',str(HELPER),str(shadow_request),str(shadow_output))
            if semantic_snapshot(data)!=semantic_snapshot(read_snapshot(shadow_output)):
                raise ValueError('integrated and ordinary identity snapshots disagree: '+output.name+' '+shadow_output.name)
            execution.update(shadow_agrees=True,shadow=shadow,shadow_output=shadow_output.name,shadow_sha256=sha(shadow_output))
        if compiled_key(root,root_modules)!=(key,paths):
            if cache is not None:adapter._fingerprints.pop(key,None)
            raise ValueError('compiled inputs changed during identity replay')
    if data['header'].get('root_modules')!=root_modules or data['header']['modules']!=sorted(set(modules)):
        raise ValueError('dependency audit changed its authenticated root scope')
    return data,{'execution':execution,'removed_owner_affected_modules':(data.get('removed_owner_certificate') or {}).get('affected_modules',[]),'identity_scope':SCOPE,'root_modules':root_modules,'request':request.name,'request_sha256':sha(request),'output':output.name,'output_sha256':sha(output),'helper_sha256':sha(HELPER),'receipt':receipt}


def removed_owner_authority(before, after, inventory_audit):
    witnesses=inventory_audit.get('removed_source_owners',[])
    if not witnesses:return {}
    cert=before.get('removed_owner_certificate')
    if not cert or cert.get('complete') is not True or cert.get('kept_references') != []:
        raise ValueError('removed-owner helpers need complete compiled no-kept-reference certificate')
    actual={tuple(w['key']):w for w in cert['owners']}
    if len(actual)!=len(cert['owners']) or set(actual)!={tuple(w['key']) for w in witnesses}:
        raise ValueError('removed-owner certificate coverage differs')
    removed={tuple(k) for k in inventory_audit.get('planned_removed_keys',[])}
    disappeared={tuple(k) for k in inventory_audit.get('actually_removed_keys',[])}
    for witness in witnesses:
        key=tuple(witness['key']);parent=tuple(witness['source_key']);row=actual[key]
        if (row.get('compiled_prefix_owner') is not True or row['source_key']!=list(parent)
                or row['module']!=witness['module'] or (key[:len(parent)]!=parent and not (witness.get('private_resolution') and row.get('private_name_resolution') and tuple(row.get('resolved_name',[]))[:len(parent)]==parent)) or len(key)<=len(parent)
                or key not in disappeared or parent not in disappeared or parent not in removed
                or key not in before['declarations'] or parent not in before['declarations']
                or key in after['declarations'] or parent in after['declarations']
                or not witness.get('source_sha256') or type(witness.get('command_id')) is not int):
            raise ValueError('removed-source owner witness is incomplete or differs from compiled inventory')
    return {tuple(w['key']):w for w in witnesses}


def splitter_authority(before, after, inventory_audit):
    """Private matcher splitters that only proofs refer to, on the side that has them."""
    witnesses=inventory_audit.get('private_splitters',[])
    present={tuple(k) for k in inventory_audit.get('actually_removed_keys',[])}
    result={}
    for kind,side,other in [('disappearance',before,after),('appearance',after,before)]:
        group={tuple(w['key']):w for w in witnesses if w['kind']==kind}
        if not group:continue
        cert=side.get('removed_owner_certificate')
        if not cert or cert.get('complete') is not True or cert.get('splitter_references')!=[]:
            raise ValueError('private splitters need a complete compiled proof-only certificate: '
                             +repr((cert or {}).get('splitter_references')))
        row=lambda w:(tuple(w['key']),tuple(w['source_key']),w['module'])
        if sorted(map(row,cert.get('splitters',[])),key=repr)!=sorted(map(row,group.values()),key=repr):
            raise ValueError('private splitter certificate coverage differs')
        for key,witness in group.items():
            row_=side['declarations'].get(key)
            if (not private_splitter(key,witness['source_key'],witness['module']) or row_ is None
                    or row_.get('owner')!=witness['module'] or tuple(witness['source_key']) not in side['declarations']
                    or key in other['declarations'] or (key in present)!=(kind=='disappearance')):
                raise ValueError('private splitter witness is incomplete or differs from compiled inventory')
            result[key]=witness
    if len(result)!=len(witnesses):
        raise ValueError('private splitter witness is duplicated or has an unknown kind')
    return result


def hidden_authority(before, after, inventory_audit):
    """Hidden helpers that only proofs refer to, by module, name and kind of change."""
    witnesses=inventory_audit.get('hidden_helpers',[])
    gone={tuple(k) for k in inventory_audit.get('actually_removed_keys',[])}
    result={}
    for kind,side,other in [('disappearance',before,after),('appearance',after,before)]:
        group=[w for w in witnesses if w['kind']==kind]
        if not group:continue
        cert=side.get('removed_owner_certificate')
        if not cert or cert.get('complete') is not True or cert.get('splitter_references')!=[]:
            raise ValueError('hidden helpers need a complete compiled proof-only certificate: '
                             +repr((cert or {}).get('splitter_references')))
        row=lambda w:(tuple(w['key']),tuple(w['source_key']),w['module'])
        if sorted(map(row,cert.get('hidden_helpers',[])),key=repr)!=sorted(map(row,group),key=repr):
            raise ValueError('certificate coverage of hidden helpers differs')
        theorems={(r['module'],tuple(r['key'])) for r in cert['hidden_helpers'] if r.get('theorem') is True}
        for witness in group:
            key=tuple(witness['key']);info=hidden_helper(key,witness['module'])
            if (witness.get('shared_with') and info is not None and info[0]==tuple(witness['source_key'])
                    and not own_private(key,witness['module']) and (witness['module'],key) in theorems):
                # A dependency has the same theorem, and the audit doesn't hash
                # dependencies. The certificate covers this module's copy.
                result[witness['module'],key,kind]=witness
                continue
            found=side['declarations'].get(key);still=other['declarations'].get(key)
            if info is None or info[0]!=tuple(witness['source_key']) or found is None:
                raise ValueError('hidden helper has no valid witness: '+repr(key))
            if own_private(key,witness['module']):
                # Its name holds the module, so no other module can have it.
                valid=found.get('owner')==witness['module'] and still is None
            elif kind=='disappearance' and still is None and key in gone:
                valid=True
            else:
                # Several modules can prove the same equation. It must be the same statement.
                valid=all(kernel_proposition(r) and r.get('kind')=='theorem' for r in (found,still) if r is not None) and (
                    still is None or found.get('type_sha256')==still.get('type_sha256'))
            if not valid:
                raise ValueError('hidden helper differs from the compiled inventory: '+repr(key))
            result[witness['module'],key,kind]=witness
    if len(result)!=len(witnesses):
        raise ValueError('witness for a hidden helper is duplicated or has an unknown kind')
    return result


def unsupported_helpers(adapter, root, baseline_root, inventory_audit):
    """Changed helpers that the full audit would reject, by module.

    The audit runs after the last build, when it's too late to put code back.
    This looks at one build with the same questions. It accepts nothing.
    """
    from .native_helpers import run
    from .runtime import atomic
    result={}
    for kind,folder in (('disappearance',baseline_root),('appearance',root)):
        checks=[dict(w,hidden=hidden) for name,hidden in (('private_splitters',False),('hidden_helpers',True))
                for w in inventory_audit.get(name,[]) if w['kind']==kind]
        if not checks:continue
        _,paths,_,_=adapter.discover(folder)
        request,output=adapter.new_path('helper-check-request'),adapter.new_path('helper-check')
        atomic(request,dict(root_modules=sorted(paths),unsupported_checks=checks,
                            planned_removed_keys=inventory_audit['actually_removed_keys'] if kind=='disappearance' else []))
        run(adapter,folder,HELPER,lambda program:adapter.run(folder,'helper-check','env',*program,str(request),str(output)))
        found=json.loads(Path(output).read_bytes())
        if found.get('complete') is not True:raise ValueError('helper check is incomplete')
        bad={tuple(k) for k in found['unsupported']}
        for w in checks:
            if tuple(w['key']) in bad:result.setdefault(w['module'],set()).add(tuple(w['key']))
    return result


def audit_auxiliary_changes(before, after, inventory_audit, renumbered=()):
    """Generated-looking names are never authority to change a declaration.

    This supplements exact source/unknown inventory. A removed-source exception
    needs compiled prefix ownership and a complete no-kept-reference certificate;
    other changes need positive Lean authority. No spelling-only fallback exists.
    """
    if inventory_audit is None:
        return {'passed':True,'changes':0,'policy':'exact inventory path; no generated allowance supplied'}
    if not inventory_audit.get('passed'):
        raise ValueError('dependency audit requires a passed source inventory audit')
    if inventory_audit.get('removed_helper_copies') or inventory_audit.get('canonical_owner_changes'):
        raise ValueError('legacy generated changes lack authoritative Lean auxiliary metadata')
    removed={tuple(key) for key in inventory_audit.get('planned_removed_keys',[])}
    events=inventory_audit.get('generated_changes',[])
    allowed=removed_owner_authority(before,after,inventory_audit)
    splitters=splitter_authority(before,after,inventory_audit)
    hidden=hidden_authority(before,after,inventory_audit)
    checked=[];rejected=[]
    def same(old,new):
        return (old is not None and new is not None and
                old['identity_sha256']==new['identity_sha256'] and old.get('owner')==new.get('owner'))
    def certify(key,old,new,kind):
        # Unchanged helpers need no auxiliary/proof metadata, private or public.
        if same(old,new) and kind not in {'owner_change','kind_change'}:
            return 'identical compiled type/body and owner; no proof certification needed'
        if (key in renumbered and old.get('owner')==new.get('owner')
                and kind not in {'owner_change','kind_change'}):
            return 'identical except for names that Lean generated'
        present=[row for row in [old,new] if row is not None]
        if present and all(kernel_proposition(row) for row in present):
            return 'proof-irrelevant: each present type checked as Prop in the replayed kernel environment'
        if old is not None and new is not None and old['identity_sha256']!=new['identity_sha256']:
            raise ValueError('kept helper type or body identity changed: '+repr((kind,key)))
        raise ValueError('helper change lacks replayed kernel proposition authority: '+repr((kind,key)))
    for event in events:
        key=tuple(event['key']);parent=tuple(event['source_key'])
        old=before['declarations'].get(key);new=after['declarations'].get(key)
        if (event['kind']=='disappearance' and event['after'] is None and key in allowed
                and tuple(allowed[key]['source_key'])==parent):
            authority='compiled removed source-command owner; no kept compiled references'
        elif key in splitters and splitters[key]['kind']==event['kind'] and tuple(splitters[key]['source_key'])==parent:
            authority='private matcher splitter; only compiled proofs refer to it'
        elif (event['module'],key,event['kind']) in hidden:
            authority='hidden helper of a definition; only compiled proofs refer to it'
        else:
            # Exact source/unknown checking already classified this as a helper.
            # Missing metadata on a purported present side is never ignored.
            for label,snapshot in [('before',before),('after',after)]:
                if event[label] is not None and key not in snapshot['declarations']:
                    raise ValueError('helper change lacks compiled metadata: '+repr((key,label)))
            try:
                authority=certify(key,old,new,event['kind'])
            except ValueError as error:
                # Report every rejected change together. Each audit can take hours.
                rejected.append(str(error));continue
        checked.append({'key':list(key),'kind':event['kind'],'module':event['module'],'authority':authority})
    kept_checked=[];proof_changes=[]
    for item in inventory_audit.get('retained_helpers',[]):
        key=tuple(item['key']);parent=tuple(item['source_key'])
        if before['declarations'].get(parent) is None:
            raise ValueError('kept-helper source parent lacks compiled metadata: '+repr(parent))
        old=before['declarations'].get(key);new=after['declarations'].get(key)
        # The disappearance was authorized above, with its definition kept.
        if key in splitters:
            continue
        try:
            authority=certify(key,old,new,'retained helper')
        except ValueError as error:
            rejected.append(str(error));continue
        if not same(old,new):proof_changes.append({'key':list(key),'authority':authority})
        kept_checked.append(list(key))
    if rejected:
        raise ValueError('; '.join(rejected))
    return {'passed':True,'changes':len(checked),'events':checked,
            'kept_definition_helpers_checked':kept_checked,'kernel_certified_kept_helper_changes':proof_changes,
            'removed_owner_disappearances':len(allowed),
            'private_splitter_changes':len(splitters),
            'hidden_helper_changes':len(hidden),
            'policy':'Identical helpers need no flags; changed kept helpers need replayed kernel type : Prop; removed-owner helpers need compiled ownership and no kept references'}



def verify_surviving_copy(module, key, original, candidate):
    for row in (original, candidate):
        if (not kernel_proposition(row) or row.get('owner') != module
                or row.get('kind') != 'theorem' or not row.get('type_sha256')
                or len(row.get('value_sha256', ())) != 1):
            raise ValueError(f'unverified dependency proposition copy: {module} {key}')
    if any(original[k] != candidate[k] for k in ('type_sha256', 'value_sha256', 'identity_sha256')):
        raise ValueError(f'dependency helper type or body changed: {module} {key}')


def audit_surviving_copies(adapter, root, baseline_root, events):
    # The combined environment can hide the original value behind another
    # module's same-named constant. Import each surviving module on its own.
    groups = {}
    for event in events:
        if event['kind'] == 'owner_change' and event.get('dependency_module'):
            groups.setdefault(event['module'], []).append(tuple(event['key']))
    receipts = []
    for module, keys in sorted(groups.items()):
        args = dict(modules=[module], targets=[], inspect=keys, values=keys)
        before, initial = snapshot(adapter, baseline_root, role='original', **args)
        after, final = snapshot(adapter, root, role='candidate', **args)
        for key in keys:
            verify_surviving_copy(module, key, before['declarations'].get(key),
                                  after['declarations'].get(key))
        receipts.append(dict(module=module, keys=keys, baseline=initial, candidate=final,
                             same_type_and_body=True, kernel_propositions=True))
    return receipts


def _audit_pair_single(adapter,root,baseline_root,owners,inventory_audit=None):
    events=(inventory_audit or {}).get('generated_changes',[])
    modules={'before':set(owners.values()),'after':set(owners.values())}
    forced=(inventory_audit or {}).get('_context_import_modules',[])
    if forced:
        modules['before'].update(forced)
        _,candidate_modules,_,_=adapter.discover(root)
        modules['after'].update(set(forced) & set(candidate_modules))
    requested={'before':set(),'after':set()}
    removed={tuple(key) for key in (inventory_audit or {}).get('planned_removed_keys',[])}
    for event in events:
        parent=tuple(event['source_key'])
        # Every event occurs in a surviving root module. Inspect its baseline
        # source parent even when the helper itself is a new appearance.
        # A verified dependency helper's parent is outside the root package. Its
        # pinned source and compiled hashes bind it. The helper is still inspected.
        external=((event['kind']=='disappearance' and event['after'] is None or
                   event['kind']=='owner_change' and event['after'][1] is True) and
                  bool(event.get('dependency_module')) and
                  dependency_helper(event['key'],event['module'])==(parent,event['family']))
        for side in ['before','after']:
            modules[side].add(event['module'])
            if event.get('shared_with'):
                continue
            if not external and not event.get('hidden') and (side=='before' or parent not in removed):
                requested[side].add(parent)
            if event[side] is not None:
                modules[side].add(event[side][0])
                requested[side].add(tuple(event['key']))
    values=set()
    for item in (inventory_audit or {}).get('retained_helpers',[]):
        key=tuple(item['key']);parent=tuple(item['source_key'])
        values.add(key)
        for side in ['before','after']:
            requested[side].update([key,parent])
    # The retained helper may be outside the target owners' import closure.
    # Source parent modules are explicit fields of the finite inventory audit.
    for module in (inventory_audit or {}).get('retained_helper_modules',[]):
        modules['before'].add(module);modules['after'].add(module)
    removed_owners=(inventory_audit or {}).get('removed_source_owners',[])
    splitters={kind:[w for w in (inventory_audit or {}).get('private_splitters',[]) if w['kind']==kind]
               for kind in ('disappearance','appearance')}
    hidden={kind:[w for w in (inventory_audit or {}).get('hidden_helpers',[]) if w['kind']==kind]
             for kind in ('disappearance','appearance')}
    if removed_owners or splitters['disappearance'] or hidden['disappearance']:
        modules['before'].update(inventory_audit['reference_modules'])
    for witness in removed_owners:
        requested['before'].update([tuple(witness['key']),tuple(witness['source_key'])])
    if splitters['appearance'] or hidden['appearance']:
        # Every module that could refer to a new helper must be in the replay.
        _,candidate_modules,_,_=adapter.discover(root)
        modules['after'].update(set(inventory_audit['reference_modules']) & set(candidate_modules))
    before,binding=snapshot(adapter,baseline_root,modules['before'],inspect=sorted(requested['before'],key=repr),values=sorted(values,key=repr),removed_owners=removed_owners,splitters=splitters['disappearance'],hidden=hidden['disappearance'],removed=(inventory_audit or {}).get('actually_removed_keys',[]),targets=sorted(owners))
    moved={tuple(w['key']) for w in splitters['disappearance']+hidden['disappearance']}
    required=[list(key) for key,row in before['declarations'].items()
              if row['protected'] and not kernel_proposition(row) and key not in moved]
    # The exact compiled inventory can certify a helper's disappearance.
    # Its baseline Prop certificate remains mandatory; asking the candidate
    # to export that absent helper would fail before the authority check.
    # Protected target dependencies stay in `required` and still fail missing.
    absent_after={tuple(key) for key in (inventory_audit or {}).get('actually_removed_keys',[])}
    if inventory_audit is None and Path(root).resolve()==Path(baseline_root).resolve():
        # The first check of the original project compares it with itself. The
        # fingerprint of the same compiled files is the same, so take it once.
        after,other=before,dict(binding,same_input_as='baseline')
    else:
        after,other=snapshot(adapter,root,modules['after'],role='candidate',required=required,splitters=splitters['appearance'],hidden=hidden['appearance'],inspect=sorted(requested['after']-absent_after,key=repr),values=sorted(values-absent_after,key=repr),targets=sorted(owners))
    renumbered=renumbered_proof_changes(before,after)
    # This raises unless Lean certified every private splitter change.
    proof_only={key for key,w in splitter_authority(before,after,inventory_audit or {}).items()
                if w['kind']=='disappearance'}
    proof_only|={key for _,key,kind in hidden_authority(before,after,inventory_audit or {}) if kind=='disappearance'}
    result=compare_snapshots(before,after,renumbered,proof_only)
    if copies := audit_surviving_copies(adapter,root,baseline_root,events):
        result["dependency_copy_checks"] = copies
    if inventory_audit is None and Path(root).resolve()!=Path(baseline_root).resolve():
        raise ValueError("new kernel policy requires an explicit source/unknown inventory certificate for a candidate")
    result.update(auxiliary_changes=audit_auxiliary_changes(before,after,inventory_audit,renumbered),baseline=binding,candidate=other,
                  statements=dict(before=before.get('statements',[]),after=after.get('statements',[])))
    return result


def isolated_events(adapter, root, baseline_root, rows, events):
    """Audit every dependency helper event in the local module that holds it.

    The owner that Lean reports for duplicate copies depends on import order.
    The inventory imports the whole package, while a target context imports a
    few modules, so the two can disagree and a dependency copy can come first.
    Never add that module to the root set. Import each local module alone, so
    Lean identifies its own copy.
    """
    indexed = {row['module']: row for row in rows}
    ordinary, lost, surviving = [], {}, {}
    for event in events:
        old, new = event['before'], event['after']
        if event.get('shared_with') or (not event.get('dependency_module')
                and all(side is None or side[0] in indexed for side in (old, new))):
            ordinary.append(event)
            continue
        module, key = event['module'], tuple(event['key'])
        copies = [d for d in indexed.get(module, {}).get('declarations', [])
                  if tuple(d['key']) == key]
        gone = event['kind'] == 'disappearance' and new is None
        moved = event['kind'] == 'owner_change' and new is not None and new[1] is True
        if not ((gone or moved) and old is not None
                and old[1] is True and event.get('dependency_module')
                and dependency_helper(key, module) == (tuple(event['source_key']), event['family'])
                and len(copies) == 1 and copies[0]['canonical_module'] == old[0]):
            raise ValueError('audit context lacks compiled module metadata')
        (lost if gone else surviving).setdefault(module, []).append(event)
    receipts = []
    for module, group in sorted(lost.items()):
        # Use the same pinned-parent inventory authority as a local disappearance.
        keys = [tuple(e['key']) for e in group]
        data, binding = snapshot(adapter, baseline_root, [module], targets=[],
                                 inspect=keys, values=keys)
        for event, key in zip(group, keys):
            row = data['declarations'].get(key)
            if not (kernel_proposition(row) and row['owner'] == module
                    and row['kind'] == 'theorem' and row.get('type_sha256')
                    and len(row.get('value_sha256', ())) == 1):
                raise ValueError(f'unverified isolated dependency helper: {module} {key}')
            receipts.append(dict(event=event, baseline=binding, kernel_proposition=True))
    for proof in audit_surviving_copies(
            adapter, root, baseline_root, [e for group in surviving.values() for e in group]):
        receipts.extend(dict(event=event, copy_check=proof, kernel_proposition=True)
                        for event in surviving[proof['module']])
    return ordinary, receipts


def audit_pair(adapter,root,baseline_root,owners,inventory_audit=None):
    rows=(inventory_audit or {}).get('compiled_context_modules')
    if rows is None:
        return _audit_pair_single(adapter,root,baseline_root,owners,inventory_audit)
    from .audit_contexts import plan_contexts
    events, isolated = isolated_events(
        adapter, root, baseline_root, rows, inventory_audit.get('generated_changes', []))
    wanted=set(owners.values()) | {r['event']['module'] for r in isolated}
    for event in events:
        wanted.add(event['module'])
        if not event.get('shared_with'):
            wanted.update(event[side][0] for side in ['before','after'] if event[side] is not None)
    wanted.update(inventory_audit.get('retained_helper_modules',[]))
    wanted.update(inventory_audit.get('reference_modules',[]))
    contexts=plan_contexts(rows,wanted,owners)
    keys_by_module={row['module']:{tuple(d['key']) for d in row['declarations']} for row in rows}
    later_by_module={row['module']:keys_by_module[row['module']]-{tuple(k) for k in row['removed']}|{tuple(k) for k in row['added']}
                     for row in rows}
    results=[];covered_helpers=set();covered_events=set();affected=set()
    for context in contexts:
        cone=set(context['closure'])
        present=set().union(*(keys_by_module[m] for m in cone))
        later=set().union(*(later_by_module[m] for m in cone))
        sub=dict(inventory_audit)
        sub.pop('compiled_context_modules',None)
        sub['_context_import_modules']=context['modules']
        # Another module can declare the same name on its own, such as a
        # Comparator challenge. Only the modules of this context count here.
        sub['actually_removed_keys']=[list(k) for k in sorted(present-later,key=repr)]
        sub['planned_removed_keys']=[k for k in inventory_audit.get('planned_removed_keys',[]) if tuple(k) not in later]
        sub['generated_changes']=[e for e in events if e['module'] in cone]
        for event in sub['generated_changes']:
            if not event.get('shared_with') and any(event[side] is not None and event[side][0] not in cone for side in ['before','after']):
                raise ValueError('helper owner change crosses incompatible compiled contexts')
            covered_events.add((event['module'],event['kind'],tuple(event['key'])))
        sub['retained_helpers']=[h for h in inventory_audit.get('retained_helpers',[]) if tuple(h['key']) in present
                                 and tuple(h['source_key']) not in present-later]
        covered_helpers.update(tuple(h['key']) for h in sub['retained_helpers'])
        sub['retained_helper_modules']=sorted(cone & set(inventory_audit.get('retained_helper_modules',[])))
        sub['removed_source_owners']=[w for w in inventory_audit.get('removed_source_owners',[]) if w['module'] in cone]
        sub['private_splitters']=[w for w in inventory_audit.get('private_splitters',[]) if w['module'] in cone]
        sub['hidden_helpers']=[w for w in inventory_audit.get('hidden_helpers',[]) if w['module'] in cone]
        sub['reference_modules']=sorted(cone & set(inventory_audit.get('reference_modules',[])))
        context_owners={t:owners[t] for t in context['targets']}
        result=_audit_pair_single(adapter,root,baseline_root,context_owners,sub)
        result['context']=context
        # The native certificate scans every imported downstream root module.
        # Bind actual native coverage, rather than trusting this partition alone.
        actual=result['baseline'].get('removed_owner_affected_modules',[])
        affected.update(actual)
        results.append(result)
    if covered_helpers!={tuple(h['key']) for h in inventory_audit.get('retained_helpers',[])}:
        raise ValueError('compiled context helper coverage differs')
    for receipt in isolated:
        event = receipt['event']
        result = next(r for r in results if event['module'] in r['context']['modules'])
        result.setdefault('isolated_events', []).append(receipt)
        covered_events.add((event['module'], event['kind'], tuple(event['key'])))
    if covered_events!={(e['module'],e['kind'],tuple(e['key'])) for e in inventory_audit.get('generated_changes',[])}:
        raise ValueError('compiled context event coverage differs')
    if (inventory_audit.get('removed_source_owners') or any(
            w['kind']=='disappearance' for name in ('private_splitters','hidden_helpers') for w in inventory_audit.get(name,[]))) and not set(inventory_audit.get('reference_modules',[]))<=affected:
        raise ValueError('compiled context kept-reference coverage differs')
    if len(results)==1:
        return results[0]
    return dict(rule=RULE,identity_scope=SCOPE,passed=True,
        statements={side:[row for r in results for row in r.get('statements',{}).get(side,[])] for side in ('before','after')},
        protected_declarations=sum(r['protected_declarations'] for r in results),
        declaration_count_scope='sum of isolated compiled contexts; shared declarations can occur in multiple contexts',
        axioms=sorted({a for r in results for a in r['axioms']}),contexts=results,
        auxiliary_changes=dict(passed=True,context_count=len(results)),
        dependency_trust_boundary='Pinned dependency bodies are not hashed; stock replay, complete target axiom walk and exact statements remain mandatory')
