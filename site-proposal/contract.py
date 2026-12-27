"""Generate CLI metadata from the trusted checkout's argparse declaration."""
import argparse
import ast
import contextlib
import io
import json
from pathlib import Path
import shlex


# Semantics that argparse cannot express. Keep in sync with main's validation.
HELP = {
    'project': 'Local Lake checkout or Git URL with @ and a hexadecimal revision.',
    '--target': 'Fully qualified declaration to preserve. Repeat for multiple targets.',
    '--out': 'Fresh destination. For report the default is a sibling named <project>-report, or ./proof-reducer-report for Git inputs.',
    '--keep': 'UTF-8 file of fully qualified names, one per line. Protects their compiled dependencies too.',
    '--resume': 'Continue the same run with the same inputs, options and checkpoint.',
    '--jobs': 'Maximum parallel jobs. Derived from CPU count and memory, capped at four by default.',
    '--memory-gib': 'Memory budget in GiB. Defaults to 65% of physical memory rounded down, bounded to 1–36.',
    '--max-seconds': 'Total wall time budget in seconds. Short runs can withdraw untested proposals.',
    '--baseline-seconds': 'Cumulative baseline budget in seconds, up to six hours.',
    '--build-growth-bytes': 'Estimated additional space for the build, in bytes.',
    '--max-run-bytes': 'Limit the observed loss of free space on the volume, including concurrent writers.',
    '--cache-dir': 'Shared download and analysis cache. Defaults to .proof-reducer-cache beside the output.',
    '--erase-finished-scratch': 'Allow cleanup of unpublished scratch payload after completion. Keep source, records and caches.',
    '--toolchain-dir': 'Directory for compiler installations.',
    '--subdir': 'Path to the Lean package within the repository.',
    '--only': 'Restrict removal to private commands. Preserve the module layout and public declarations.',
    '--merged': 'Combine compiled and source references in one plan. The default for trim.',
    '--slow': 'Use the earlier sweep and source-reference passes.',
    '--baseline-from': 'Reuse a matching, retained kernel-checked baseline directory. Input, manifest, compiler and targets must agree.',
    '--stream-threshold': 'Root-package module count above which analysis streams the dependency cone.',
    '--fast': 'Analyze an already compiled local checkout. Skips source build, freshness checks and kernel replay.',
    '--trim-imports': 'Remove redundant ordinary imports after declaration selection. Recheck import order and run the kernel checks.',
    '--emit-patches': 'Write patches for a clean Git checkout. The complete applied series is checked. Individual subsets carry no such guarantee.',
    '--profile': 'Record CPU and sampled memory use by phase.',
    '--root-analysis': 'Analyze root-package metadata. Enabled for fast reports unless batch commit is selected.',
    '--no-root-analysis': 'Disable the root collector for fast reports.',
    '--aggressive': 'Experimental public API proposals for fast reports only.',
    '--analysis-batch-commit': 'Experimental ingestion in complete batches during fast analysis.',
}
requires = {'--analysis-batch-commit':['--fast'], '--root-analysis':['--fast'], '--aggressive':['--fast']}
pairs = [('merged','slow'),('slow','only'),('fast','slow'),('fast','baseline-from'),
         ('lake-update','slow'),('lake-update','fast'),('trim-imports','only'),('trim-imports','slow'),('aggressive','only'),
         ('root-analysis','no-root-analysis'),('root-analysis','analysis-batch-commit')]
bounds = {'jobs':(1,None),'memory-gib':(1,36),'max-seconds':(1,None),'baseline-seconds':(1,21600),
          'build-growth-bytes':(1,None),'max-run-bytes':(1,None),'stream-threshold':(0,None)}
DATES = {'--trim-imports':'0.5.1','--emit-patches':'0.2.0','--keep':'0.2.0','--fast':'0.3.0','--merged':'0.3.0','--root-analysis':'0.4.0'}
EXAMPLES = {'--profile':'cleanup','--include':'Namespace.extra','--only':'internal','--target':'Namespace.extra','--out':'./result','--subdir':'lean',
            '--keep':'./keep.txt','--cache-dir':'./cache','--emit-patches':'./patches',
            '--toolchain-dir':'./toolchains','--baseline-from':'./previous.proof-reducer/passes/baseline-01'}


def parser_from(source):
    # Run only the parser declaration and preflight from the release, never Pipeline.
    body = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='main').body
    parse = next(i for i,n in enumerate(body) if ast.unparse(n).startswith('args = p.parse_args('))
    stop = next(i for i,n in enumerate(body) if ast.unparse(n)=='pipeline = None')
    # Profile-aware versions normalize argv immediately before parsing.
    if isinstance(body[parse-1],ast.Assign) and ast.unparse(body[parse-1]).startswith('raw ='):
        parse -= 1
    env = dict(defaults=lambda:(2,8),Path=Path,argparse=argparse)
    exec(compile(ast.Module(body[:parse],[]),'cli-parser','exec'),env)
    check = compile(ast.Module(body[parse:stop],[]),'cli-preflight','exec')

    def validate(argv):
        args=env['p'].parse_args(argv)
        # Preflight needs numeric machine defaults and a real local path.
        if args.project.startswith('./'):
            argv=list(argv)
            argv[argv.index(args.project)]='.'
        exec(check,dict(env,argv=argv))
    return env['sub'].choices, validate


SPLIT_HELP = {
    'project': 'Local Lake checkout. Git URLs are not supported.',
    '--module': 'Module that holds the theorem you want.',
    '--patch': 'Write a Git patch to a new file. Without it, the command only shows the savings.',
    '--name': 'Name of the new file under each connector. Change it if that file already exists.',
}


def split_options(source):
    """Read the split parser without running the command."""
    body = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='main').body
    stop = next(i for i,n in enumerate(body) if ast.unparse(n)=='args = parser.parse_args(argv)')
    env = dict(Path=Path,argparse=argparse)
    exec(compile(ast.Module(body[:stop],[]),'split-parser','exec'),env)
    parser = env['parser']
    examples = {'--patch':'./split.patch','--name':'Small'}
    opts = {}
    for a in parser._actions:
        if a.dest=='help': continue
        key = a.option_strings[0] if a.option_strings else a.dest
        argv = ['split','./project','--module','Foo.Main']
        if key in examples: argv += ['--patch','./split.patch']
        if key=='--name': argv += [key,examples[key]]
        parser.parse_args(argv[1:])
        opts[key] = dict(description=SPLIT_HELP[key],required=a.required,repeatable=False,
                         type='path' if a.type is Path else 'string',default=a.default,requires=[],conflicts=[],
                         since='0.8.0',example='proof-reducer '+' '.join(argv))
    assert set(opts)==set(SPLIT_HELP)
    return opts, parser.parse_args


def specification(source,version,split_source):
    parsers,validate_run=parser_from(source)
    split,parse_split=split_options(split_source)

    def validate(argv):
        if argv[:1]==['split']: parse_split(argv[1:])
        else: validate_run(argv)
    help_text = HELP.copy()
    profiles = '--include' in parsers['trim']._option_string_actions
    if profiles:
        help_text['--timings'] = help_text['--profile']
        help_text['--profile'] = 'Choose cleanup for numbered families or extract for all eligible declarations. Patches default to cleanup. Other outputs default to extract.'
        help_text['--include'] = 'Opt a declaration or module into cleanup by exact name. Keep rules and reference protections still apply.'
    if '--lake-update' in parsers['trim']._option_string_actions:
        help_text['--lake-update'] = 'Run lake update in the private copy before building. Use it when the project’s update hook patches its dependencies. Locked revisions and project files must stay the same.'
    limits = bounds.copy()
    if 'args.baseline_seconds<=21600' not in source:
        # Later versions limit the baseline only by the overall time budget.
        limits['baseline-seconds'] = (1, None)
        help_text['--baseline-seconds'] = 'Cumulative baseline budget in seconds. Raise it with --max-seconds for a large project. A stopped run can resume with a higher value.'
    commands={}
    seen=set()
    for cmd,parser in parsers.items():
        opts={}
        for a in parser._actions:
            if a.dest=='help': continue
            key=a.option_strings[0] if a.option_strings else a.dest
            seen.add(key)
            if cmd=='trim' and key in requires: continue
            default='machine' if key in ('--jobs','--memory-gib') else a.default
            if key=='--merged' and cmd=='trim': default=True
            if key=='--root-analysis': default='automatic'
            if key=='--no-root-analysis': default=False
            item=dict(description=help_text[key],required=a.required,repeatable=isinstance(a,argparse._AppendAction),
                      type='boolean' if a.nargs==0 else 'integer' if a.type is int else 'path' if a.type is Path else 'string',
                      default=default,requires=requires.get(key,[]),conflicts=[])
            if key=='--include': item['requires']=['--profile']
            if key=='--profile' and profiles: item['default']='extract' if cmd=='report' else 'cleanup for patches, extract otherwise'
            if key=='--fast': item['input']='local compiled checkout'
            if key=='--emit-patches': item['input']='clean committed Git checkout'
            if a.choices: item['choices']=list(a.choices)
            if key in DATES:item['since']=DATES[key]
            if key in requires and key!='--root-analysis':item['experimental']=True
            if key[2:] in limits:
                lo,hi=limits[key[2:]]
                item['minimum']=lo
                if hi is not None:item['maximum']=hi
            opts[key]=item
        for a,b in pairs:
            x,y='--'+a,'--'+b
            if x in opts and y in opts:
                opts[x]['conflicts'].append(y)
                opts[y]['conflicts'].append(x)
        commands[cmd]=opts
    assert set(help_text)==seen and set(commands)=={'trim','report'}
    for cmd,opts in commands.items():
        for key,item in opts.items():
            argv=[cmd,'./project','--target','Namespace.main','--out','./result']
            if key not in ('project','--out','--target'):
                argv.extend(item['requires']+(['cleanup'] if key=='--include' else [])+[key])
                if item['type']!='boolean': argv.append(EXAMPLES.get(key,str(item['default']) if item['default']!='machine' else '2'))
            validate(argv)
            item['example']='proof-reducer '+' '.join(argv)
            for other in item['conflicts']:
                extra=[other]+(['internal'] if other=='--only' else ['./baseline'] if other=='--baseline-from' else [])
                with contextlib.redirect_stderr(io.StringIO()):
                    try: validate(argv+extra)
                    except SystemExit as e:
                        assert e.code==2
                    else: raise ValueError((cmd,key,other))
    commands['split']=split
    return dict(version=version,program='proof-reducer',commands=commands,
                exit_codes={'0':'Completed the requested mode','1':'Handled run failure','2':'CLI usage error'}),validate


FIELDS={
'schema':('integer','Format revision. Reject unknown revisions before consuming fields.'),
'complete':('boolean','Completion of the requested mode. A completed report still contains proposals.'),
'status':('string','Last recorded phase. A finished run records done. A handled pipeline failure records stopped.'),
'error':('string null','Failure detail if available. A failure before pipeline creation may leave no receipt.'),
'target':('array','Requested declaration names. Match these to the intended input.'),
'toolchain':('string null','Compiler pin, if resolved.'),
'gate_tier':('string null','Final output tier. A successful trim records kernel. Reports have no final tier.'),
'gate_policy':('string null','Identity policy recorded for the result, when available.'),
'baseline_gate_tier':('string null','Checks on the starting project only. Null on fast reports.'),
'proposal_gate_tier':('null','Proposals are unverified, even after a successful baseline.'),
'mode':('string','Report variant. A trim receipt need not carry this field.'),
'removable_commands':('integer','Count of proposed source commands.'),
'declaration_count':('integer','Names associated with proposed commands. A command may introduce several names.'),
'removable_declarations':('array','Candidate rows with file, module, line_start, line_end, names, kind, reason and status.'),
'passes':('array','Per-pass measurements and checks. A successful pass alone does not certify the final output.'),
'wall_seconds':('number','Elapsed seconds since this run started.'),
'peak_rss_bytes':('number null','Peak resident memory, in bytes.'),
'peak_memory_footprint_bytes':('number null','Footprint measurement when available on macOS.'),
'memory_footprint_metric':('string','Platform-specific measurement used for committed memory.'),
'baseline_mode':('string','How the initial project was prepared or why it was skipped.'),
'resume_command':('string','Suggested invocation. Inspect it as data and reconstruct arguments from trusted inputs.'),
'provenance_map_path':('string','Local provenance record. Paths can contain private information.'),
'storage':('object','Volume budget, shared cache and scratch cleanup information.'),
'patches':('object','Applied patch summary when patch output exists.'),
'import_trimming':('object','Import counts in retained files when import trimming ran.'),
'only':('string null','The selected command restriction, if any.'),
'category_counts':('object','Proposed commands grouped by source category.'),
'removal_categories':('object','Category summary from the merged candidate, when emitted.'),
'input_edited':('boolean','Report mode leaves the source checkout unchanged.'),
'metadata_freshness':('string','Compiled-input freshness limitation for merged reports.'),
'no_project_build_or_gate':('boolean','True for a fast report.'),
'limitation':('string','Interpretation limits recorded alongside the candidate list.'),
}
def contracts(base):
    props={k:{'type':t.split() if ' ' in t else t,'description':d} for k,(t,d) in FIELDS.items()}
    props['target'].update(items={'type':'string'},minItems=1)
    props['removable_declarations']['items']={'type':'object','properties':{
        'file':{'type':'string'},'names':{'type':'array','items':{'type':'string'}},
        'line_start':{'type':'integer'},'line_end':{'type':'integer'},'reason':{'type':'string'}}}
    props['schema']['const']=1
    common=dict(schema=1,complete=True,status='done',target=['Namespace.main'],gate_tier=None)
    samples={'trim':dict(common,gate_tier='kernel'),
             'report':dict(common,mode='report',baseline_gate_tier='kernel',proposal_gate_tier=None,
                           removable_commands=0,removable_declarations=[]),
             'fast':dict(common,mode='report --fast',baseline_gate_tier=None,proposal_gate_tier=None,
                         removable_commands=0,removable_declarations=[]),
             'stopped':dict(common,status='stopped',complete=False,error='Example run interrupted')}
    schemas={}
    for k,row in samples.items():
        attrs=dict(props)
        for field in ('complete','status','gate_tier','baseline_gate_tier','proposal_gate_tier','mode'):
            if field in row: attrs[field]=dict(props[field],const=row[field])
        if k=='report': attrs['mode']={'enum':['report','report --merged']}
        schemas[k]={'$schema':'https://json-schema.org/draft/2020-12/schema',
                    '$id':base+'schemas/'+k+'.json','title':k+' receipt (core fields)',
                    'type':'object','properties':attrs,'required':list(row),'additionalProperties':True}
    return schemas,samples
