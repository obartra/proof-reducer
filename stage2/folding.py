"""Conservative source-level proof folding; immutable UTF-8 input coordinates."""
from collections import defaultdict
import re
import textwrap
from stage1.references import tokens
from stage1.leanlean_tokens import remove_lean_comments, count_lean_tokens_in_source
from stage2.analyze import bodypart


class Skip(ValueError):
    pass


def signature(source):
    raw=source.encode();ts=tokens(raw)
    k=next((i for i,t in enumerate(ts)if t[0]in ('lemma','theorem')),None)
    if k is None:raise Skip('not a source lemma')
    i=k+2
    if i>=len(ts)or ts[i][0]=='.':raise Skip('explicit universe declaration')
    begin=ts[i][1];names=[]
    while i<len(ts)and ts[i][0]in ('(','{','[','⦃'):
        opener=ts[i][0];closing={'(':')','{':'}','[':']','⦃':'⦄'}[opener];stack=[];j=i
        while j<len(ts):
            v=ts[j][0]
            if v in ('(','{','[','⦃'):stack.append(v)
            elif v in (')','}',']','⦄'):
                if not stack:raise Skip('unbalanced source binder')
                stack.pop()
                if not stack:break
            j+=1
        if j==len(ts)or ts[j][0]!=closing:raise Skip('unbalanced binder')
        content=ts[i+1:j]
        if any(t[0]==':='for t in content):raise Skip('default-valued source binder')
        colon=next((n for n,t in enumerate(content)if t[0]==':'),None)
        if opener=='[':
            names.append(content[0][0]if colon==1 else None)
        elif colon is not None:
            declared=[v for v,a,b in content[:colon]]
            if not declared or any(not re.fullmatch(r"(?:«[^»]+»|[\w'!?]+)",v)for v in declared):raise Skip('complex binder names')
            names.extend(v.strip('«»')if v!='_'else None for v in declared)
        else:raise Skip('untyped source binder')
        i=j+1
    if i>=len(ts)or ts[i][0]!=':':raise Skip('missing explicit source statement')
    body,offset=bodypart(source)
    if offset is None:raise Skip('missing proof assignment')
    if re.search(r'\b(?:where|termination_by|decreasing_by)\b',remove_lean_comments(body,mask_strings=True)):raise Skip('proof has attached auxiliary syntax')
    # Dedent before stripping: stripping first discards the first type line's
    # indentation while leaving later `let`/`match` lines at their old margin.
    statement=textwrap.dedent(raw[ts[i][2]:offset-2].decode()).strip()
    return raw[begin:ts[i][1]].decode().strip(),names,statement,body.strip()


def direct_term(binders,body,indent):
    """Keep proof-local layout relative, with a closing delimiter on its own line."""
    if '\n'not in body and '--'not in body and '\n'not in binders:
        return '('+('fun '+binders+' => 'if binders else '')+body+')'
    pad=' '*indent
    if body.startswith('by')and (len(body)==2 or body[2].isspace()):
        rest=body[2:]
        first=rest.split('\n',1)[0].strip()
        if first:
            normalized=textwrap.dedent(rest)
        else:normalized=textwrap.dedent(rest.lstrip('\n'))
        proof='by\n'+textwrap.indent(normalized.strip('\n'),pad+'  ')
    else:
        proof=textwrap.indent(textwrap.dedent(body),pad+'  ').lstrip()
    head=('fun '+binders+' => 'if binders else '')
    return '('+head+proof+'\n'+pad+')'


def fold(source_l,source_u,use,metadata):
    binders,names,statement,body=signature(source_l['source'])
    actual=metadata.get('binders',[])
    if len(actual)<len(names)or any(n is not None and n!=a for n,a in zip(names,actual)):
        raise Skip('auto/section parameter would change lambda context')
    if not names and actual:raise Skip('implicit or statement-forall context needs explicit instantiation')
    # The caller binds the same module/namespace and unchanged ambient context.
    raw=source_u['source'].encode();a=use['start']-source_u['start'];b=use['end']-source_u['start']
    spelling=raw[a:b].decode()
    if not(source_l['name']==spelling or source_l['name'].endswith('.'+spelling)):
        raise Skip('dot notation or non-identifier reference range')
    if raw[max(0,a-1):a]in (b'@',b'.')or raw[b:b+2]==b'.{':raise Skip('explicit application/universe or projection syntax')
    prior=raw[:a].decode();line=prior.rsplit('\n',1)[-1];indent=len(line)-len(line.lstrip(' '))
    term=direct_term(binders,body,indent+2)
    changed=raw[:a]+term.encode()+raw[b:]
    before=count_lean_tokens_in_source(source_l['source'])+count_lean_tokens_in_source(source_u['source'])
    after=count_lean_tokens_in_source(changed.decode())
    if before<=after:raise Skip('nonpositive rendered token saving')
    return dict(kind='fold',lemma=source_l['id'],user=source_u['id'],name=source_l['name'],into=source_u['name'],
                module=source_l['module'],path=source_l['path'],use_start=use['start'],use_end=use['end'],
                replacement=term,before_tokens=before,after_tokens=after,saved_tokens=before-after,
                form='direct proof'if not binders else'lambda proof',statement=statement,
                deletion_start=source_l['start'],deletion_end=source_l['end'])


def render(sources,plans):
    patches=defaultdict(list)
    for p in plans:
        patches[p['path']].append((p['deletion_start'],p['deletion_end'],b''))
        refs=p.get('references')
        if refs is None:refs=[dict(path=p['path'],start=p['use_start'],end=p['use_end'],replacement=p['replacement'])]
        for ref in refs:
            patches[ref['path']].append((ref['start'],ref['end'],ref.get('replacement',p.get('replacement','')).encode()))
    out=dict(sources)
    for path,edits in patches.items():
        value=sources[path];last=len(value)+1
        for a,b,text in sorted(edits,reverse=True):
            if not 0<=a<=b<=len(value)or b>last:raise ValueError('overlapping or invalid planned source edits')
            value=value[:a]+text+value[b:];last=a
        out[path]=value
    return out


def groups(prefix):
    raw=prefix.encode();ts=tokens(raw);out=[];i=0
    while i<len(ts):
        opener=ts[i][0];stack=[];j=i
        if opener not in ('(','{','[','⦃'):raise Skip('unsupported source binder')
        while j<len(ts):
            v=ts[j][0]
            if v in ('(','{','[','⦃'):stack.append(v)
            elif v in (')','}',']','⦄'):
                stack.pop()
                if not stack:break
            j+=1
        inside=ts[i+1:j];colon=next((k for k,t in enumerate(inside)if t[0]==':'),None)
        names=[t[0].strip('«»')for t in inside[:colon]]if colon is not None else[None]
        if opener=='['and colon is None:names=[None]
        typ=raw[inside[colon][2]:ts[j][1]].decode().strip()if colon is not None else raw[ts[i][2]:ts[j][1]].decode().strip()
        for name in names:out.append(dict(name=name,implicit=opener!='(',instance=opener=='[',type=typ))
        i=j+1
    return out


def call_arguments(raw,start,parameters):
    """Consume only complete atomic source applications; no guessing expression ends."""
    ts=tokens(raw[start:]);i=0;supplied={};explicit=[k for k,p in enumerate(parameters)if not p['implicit']];last=start
    keywords={'_','by','fun','show','from','at','with','only','rfl','inferInstance','exact','apply','in','then','else','intro','intros','rintro','have','let','obtain','refine','apply','simpa','simp','rw','cases','induction','constructor','left','right','case','change','done','assumption','trivial'}
    def atom(j):
        if j>=len(ts):raise Skip('partial source application')
        v,a,b=ts[j]
        if v=='('and j+2<len(ts)and ts[j+2][0]==')':
            value,end,nexti=atom(j+1)
            if nexti!=j+2:raise Skip('complex parenthesized argument')
            return value,start+ts[j+2][2],j+3
        if not re.fullmatch(r"(?:«[^»]+»|[^\W\d][\w'!?]*|_[\w'!?]+)(?:\.(?:«[^»]+»|[^\W\d][\w'!?]*|_[\w'!?]+))*",v)or v in keywords:
            raise Skip('non-atomic or context-dependent source argument')
        return raw[start+a:start+b].decode(),start+b,j+1
    while i<len(ts):
        if ts[i][0]=='('and i+2<len(ts)and ts[i+2][0]==':=':
            name=ts[i+1][0];matches=[n for n,p in enumerate(parameters)if p['name']==name]
            if len(matches)!=1:break
            value,end,j=atom(i+3)
            if j>=len(ts)or ts[j][0]!=')':raise Skip('complex named argument')
            supplied[matches[0]]=value;last=start+ts[j][2];i=j+1;continue
        missing=[n for n in explicit if n not in supplied]
        if not missing:break
        value,end,i=atom(i);supplied[missing[0]]=value;last=end
    if any(n not in supplied for n in explicit):raise Skip('partial source application')
    return supplied,last


def expression(arg,visible):
    if arg is None:raise Skip('compiled implicit argument needs unsupported expression')
    if 'local'in arg:
        name=arg['local']
        if name not in visible or not re.fullmatch(r"[^\W\d][\w'!?]*|_[\w'!?]+",name):raise Skip('compiled local is not source-visible')
        return name
    if 'constant'in arg:
        name=arg['constant']
        if name.startswith('_private.')or any(x.isdecimal()for x in name.split('.')):raise Skip('private/numeric implicit constant cannot be relocated')
        return '_root_.'+name
    if 'application'in arg:
        xs=arg['application'];head=expression(xs[0],visible)
        return '(@'+head+' '+ ' '.join(expression(x,visible)for x in xs[1:])+')'
    raise Skip('unsupported compiled implicit argument')


def beta_fold(source_l,source_u,use,metadata,user_metadata,*,typed=False):
    # Type equality alone cannot certify a computational caller's value:
    # a copied unqualified global may bind to one of the caller's locals.
    kind=source_u.get('kind')
    if kind is None:
        kind=next((v for v,a,b in tokens(source_u['source'].encode())if v in ('lemma','theorem','def','abbrev','opaque','instance')),None)
    if not user_metadata.get('theorem',kind in ('lemma','theorem')):
        raise Skip('computational caller needs a value-preservation certificate')
    prefix,names,statement,body=signature(source_l['source']);params=groups(prefix)
    actual=metadata.get('binders',[])
    if len(actual)!=len(params)or any(n is not None and n!=a for n,a in zip(names,actual)):
        raise Skip('auto/section/result-forall parameters need separate instantiation')
    if len({x['name']for x in params if x['name']is not None})!=sum(x['name']is not None for x in params):raise Skip('shadowed source parameters')
    raw=source_u['source'].encode();a=use['start']-source_u['start'];b=use['end']-source_u['start'];spelling=raw[a:b].decode()
    line_prefix=raw[:a].decode().rsplit('\n',1)[-1]
    # These syntactic elaboration sites infer a proof's type rather than supply
    # it. The pilot demonstrated that an untyped `by` is invalid here.
    inferred_site=bool(re.search(r'\b(?:have|let)\b[^:\n]*:=\s*(?:\(\s*)?$',line_prefix)
        or re.search(r'\b(?:apply|rcases|cases|obtain|simpa(?:\s+only\s*\[[^\]]*\])?\s+using)\s*(?:\(\s*)?$',line_prefix)
        or re.search(r'\b(?:rw|rwa|erw|simp|simp_all|linarith|nlinarith|positivity|polyrith|aesop)\b[^\n]*\[[^\]]*$',line_prefix))
    typed=typed or inferred_site
    if not(source_l['name']==spelling or source_l['name'].endswith('.'+spelling)):raise Skip('dot-notation or non-identifier reference')
    if raw[max(0,a-1):a]in (b'@',b'.')or raw[b:b+2]==b'.{':raise Skip('explicit application/universe or projection syntax')
    supplied,end=call_arguments(raw,b,params)
    calls=user_metadata.get('applications')or{}
    if not calls.get('complete'):raise Skip('compiled application scan incomplete')
    found={str(x['arguments']):x['arguments']for x in calls['calls']if x['target']==source_l['name']}
    if params and(len(found)!=1 or len(next(iter(found.values())))!=len(params)):raise Skip('compiled application is absent, repeated or not saturated')
    arguments=next(iter(found.values()))if found else[]
    visible={v for v,x,y in tokens(raw[:a])};values=[];bound=[];instances=[]
    for i,p in enumerate(params):
        name=p['name']or'__stage2_instance_'+str(source_l['id'])+'_'+str(i)
        if name.startswith('__stage2_')and name in visible:raise Skip('fresh binder collision')
        try:value=supplied[i]if i in supplied else expression(arguments[i],visible)
        except Skip:
            if not p['instance']:raise
            # Anonymous caller instances are referenced by type in their original context.
            typ=p['type']
            substitutions={params[j]['name']:values[j]for j in range(i)if params[j]['name']}
            edits=[(x,y,'('+substitutions[v]+')')for v,x,y in tokens(typ.encode())if v in substitutions]
            value_type=typ.encode()
            for x,y,replacement in reversed(edits):value_type=value_type[:x]+replacement.encode()+value_type[y:]
            value='(inferInstance : '+value_type.decode()+')'
        bound.append(name);values.append(value)
        if p['instance']:instances.append(name)
    line=raw[:a].decode().rsplit('\n',1)[-1];indent=len(line)-len(line.lstrip(' '));pad=' '*(indent+2)
    lines=[]
    # Reuse an identical visible parameter. Redundant lets can inhibit tactics
    # that index hypotheses by free-variable identity (e.g. field_simp).
    active=[i for i,name in enumerate(bound)if values[i]!=name and not(params[i]['instance']and params[i]['name']is None and i not in supplied)]
    captures={}
    for i in active:
        value=values[i];refs={v.split('.')[0]for v,x,y in tokens(value.encode())}
        if any(bound[j]in refs and values[j]!=bound[j]for j in active if j<i):
            fresh='__stage2_capture_'+str(source_l['id'])+'_'+str(i)
            if fresh in visible or fresh in source_l['source']:raise Skip('fresh capture collision')
            lines.append('let '+fresh+' := '+value);captures[i]=fresh
    for i in active:lines.append('let '+bound[i]+' := '+captures.get(i,values[i]))
    # An omitted instance argument was synthesized in the unchanged caller
    # context. Only an explicit override requires a new local instance alias.
    lines+=['letI := '+bound[i]for i,p in enumerate(params)if p['instance']and i in supplied]
    is_by=body.startswith('by')and(len(body)==2 or body[2].isspace())
    if typed:
        local='__stage2_fold_'+str(source_l['id'])
        if local in visible:raise Skip('fresh have collision')
        annotation=statement
        if '\n'in statement:
            # Keep layout-sensitive type syntax in a block of its own. Its
            # first token must not inherit the column of `have h :`.
            annotation='(\n'+textwrap.indent(statement,'  ')+'\n)'
        lines.append('have '+local+' : '+annotation+' := '+body)
        # A `by` expression itself needs an expected type. A term-level `have`
        # can infer its result even inside `have h := ...` in the caller.
        lines.append(local)
    elif is_by:
        rest=body[2:];lines.append(textwrap.dedent(rest.lstrip('\n')).strip('\n'))
    else:lines.append(body)
    replacement=('(\n'if typed or not is_by else'(by\n')+textwrap.indent('\n'.join(lines),pad)+'\n'+' '*indent+')'
    if not typed and not is_by and len(lines)==1:replacement='('+body+')'
    new=raw[:a]+replacement.encode()+raw[end:]
    before=count_lean_tokens_in_source(source_l['source'])+count_lean_tokens_in_source(source_u['source']);after=count_lean_tokens_in_source(new.decode())
    if before<=after:raise Skip('nonpositive rendered token saving'+(' for typed have'if typed else''))
    return dict(kind='fold',lemma=source_l['id'],user=source_u['id'],name=source_l['name'],into=source_u['name'],module=source_l['module'],path=source_l['path'],use_start=source_u['start']+a,use_end=source_u['start']+end,replacement=replacement,before_tokens=before,after_tokens=after,saved_tokens=before-after,form='instantiated have'if typed else'instantiated direct by'if is_by else'direct term',inference_site=inferred_site,deletion_start=source_l['start'],deletion_end=source_l['end'])
