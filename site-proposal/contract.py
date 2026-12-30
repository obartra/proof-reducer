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
    'project': 'The folder of your Lake project, or a Git URL followed by @ and a commit hash.',
    '--target': 'The full name of a theorem or definition to keep. Repeat it to keep more than one.',
    '--out': 'A new folder for the result. It must not exist yet.',
    '--keep': 'A text file of other names to keep, one full name per line. Everything they depend on stays too.',
    '--resume': 'Continue a run that stopped. Repeat the original command and add this option.',
    '--jobs': 'How many jobs to run at once. Use fewer to leave room for other work or to save memory.',
    '--memory-gib': 'How much memory the run may use, in GiB. The run stops if it needs more.',
    '--max-seconds': 'Time limit for the whole run, in seconds. If time runs short, some unused code may stay in the result.',
    '--baseline-seconds': 'Time limit for building and checking the original project, in seconds.',
    '--build-growth-bytes': 'How much disk space you expect the build to add, in bytes. The run won’t start without that much room.',
    '--max-run-bytes': 'Stop if free disk space drops by more than this many bytes. Files written by other programs count too.',
    '--cache-dir': 'Folder for downloads and saved analysis. Share it between runs to save time.',
    '--erase-finished-scratch': 'Delete temporary build files when the run finishes. Your result and its records stay.',
    '--toolchain-dir': 'Use the Lean compiler in this folder. It has to match the version your project asks for.',
    '--subdir': 'Folder of the Lean package, if it isn’t at the top of the repository.',
    '--only': 'Remove only private declarations. Public names and all files stay.',
    '--merged': 'The standard method. You don’t need to set it for trim.',
    '--slow': 'Use the first version of the removal method. It takes longer.',
    '--baseline-from': 'Reuse the checked original from an earlier run. The project, commit, compiler and targets must be the same.',
    '--stream-threshold': 'Projects with more modules than this are analyzed in parts to save memory.',
    '--fast': 'Skip the build and read the files that your last lake build left. This takes seconds or minutes, but the list may be out of date if you changed the code since.',
    '--trim-imports': 'Also remove imports that another import already provides. This adds a rebuild.',
    '--emit-patches': 'Write Git patches to this folder, against your original project. Commit your changes first. Lean checks the complete series. Check any subset separately.',
    '--profile': 'Record how much time and memory each step takes.',
    '--root-analysis': 'Read only your project’s own compiled files. This is already the default with --fast.',
    '--no-root-analysis': 'Use the earlier analysis with --fast.',
    '--aggressive': 'With --fast, also suggest unused public lemmas and instances that carry attributes. Nothing checks these suggestions.',
    '--analysis-batch-commit': 'With --fast, save the analysis in batches.',
}
# What the reader types after the option, and defaults that need words.
VALUES = {'--target':'NAME','--out':'FOLDER','--keep':'FILE','--profile':'extract | cleanup','--include':'NAME','--only':'internal',
          '--jobs':'N','--memory-gib':'N','--max-seconds':'N','--baseline-seconds':'N','--build-growth-bytes':'N','--max-run-bytes':'N',
          '--stream-threshold':'N','--min-free-gib':'N','--cache-dir':'FOLDER','--toolchain-dir':'FOLDER','--subdir':'FOLDER','--emit-patches':'FOLDER',
          '--baseline-from':'FOLDER','--module':'NAME','--patch':'FILE','--name':'NAME','--comparator':'FILE'}
DEFAULT_TEXT = {'project':'the current folder','--out':{'report':'<project>-report next to the project','trim':'<project>-trimmed next to the project'},'--cache-dir':'.proof-reducer-cache next to the output folder',
                '--toolchain-dir':'an installed compiler, or a download','--profile':{'trim':'extract, or cleanup with --emit-patches'}}
GROUPS = [
    ('What to keep',['project','--target','--comparator','--keep','--only']),
    ('What to remove',['--profile','--include','--trim-imports']),
    ('Output',['--out','--emit-patches','--resume','--quiet']),
    ('Speed and limits',['--quick','--fast','--jobs','--memory-gib','--min-free-gib','--max-seconds','--baseline-seconds']),
    ('Project setup',['--subdir','--lake-update','--cache-dir','--toolchain-dir']),
    ('Rarely needed',['--recheck-dependencies','--max-run-bytes','--build-growth-bytes','--erase-finished-scratch','--baseline-from','--stream-threshold','--timings',
                      '--merged','--slow','--root-analysis','--no-root-analysis','--aggressive','--analysis-batch-commit']),
]
requires = {'--analysis-batch-commit':['--fast'], '--root-analysis':['--fast'], '--aggressive':['--fast']}
pairs = [('quick','slow'),('quick','only'),('quick','trim-imports'),('quick','emit-patches'),('merged','slow'),('slow','only'),('fast','slow'),('fast','baseline-from'),
         ('lake-update','slow'),('lake-update','fast'),('trim-imports','only'),('trim-imports','slow'),('aggressive','only'),
         ('root-analysis','no-root-analysis'),('root-analysis','analysis-batch-commit')]
bounds = {'jobs':(1,None),'memory-gib':(1,36),'max-seconds':(1,None),'baseline-seconds':(1,21600),
          'build-growth-bytes':(1,None),'max-run-bytes':(1,None),'min-free-gib':(5,None),'stream-threshold':(0,None)}
DATES = {'--comparator':'0.10.1','--trim-imports':'0.5.1','--emit-patches':'0.2.0','--keep':'0.2.0','--fast':'0.3.0','--merged':'0.3.0','--root-analysis':'0.4.0'}
EXAMPLES = {'--comparator':'./project/comparator.json','--profile':'cleanup','--include':'Namespace.extra','--only':'internal','--target':'Namespace.extra','--out':'./result','--subdir':'lean',
            '--keep':'./keep.txt','--cache-dir':'./cache','--emit-patches':'./patches',
            '--toolchain-dir':'./toolchains','--baseline-from':'./previous.proof-reducer/passes/baseline-01'}


def argparse_namespace():
    from types import SimpleNamespace
    return SimpleNamespace(Parser=argparse.ArgumentParser)


def parser_from(source):
    # Run only the parser declaration and preflight from the release, never Pipeline.
    body = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='main').body
    parse = next(i for i,n in enumerate(body) if ast.unparse(n).startswith('args = p.parse_args('))
    stop = next(i for i,n in enumerate(body) if ast.unparse(n)=='pipeline = None')
    # Profile-aware versions normalize argv immediately before parsing.
    if isinstance(body[parse-1],ast.Assign) and ast.unparse(body[parse-1]).startswith('raw ='):
        parse -= 1
    import re
    env = dict(defaults=lambda:(2,8),Path=Path,argparse=argparse,re=re,messages=argparse_namespace(),named_targets=lambda raw,project:[raw],
               chosen_targets=lambda args:[*(args.target or []),*(args.comparator or [])] or ['Namespace.main'])
    exec(compile(ast.Module(body[:parse],[]),'cli-parser','exec'),env)
    check = compile(ast.Module(body[parse:stop],[]),'cli-preflight','exec')

    def validate(argv):
        args=env['p'].parse_args(argv)
        # Preflight needs numeric machine defaults and a real local path.
        if (args.project or '').startswith('./'):
            argv=list(argv)
            argv[argv.index(args.project)]='.'
        exec(check,dict(env,argv=argv))
    return env['sub'].choices, validate


SPLIT_HELP = {
    'project': 'The folder of your Lake project. Git URLs don’t work here.',
    '--module': 'The module that holds the theorem you want.',
    '--patch': 'Write the change to this new file as a Git patch. Without it, the command only shows what it would save.',
    '--name': 'Name for the new files that the patch adds. Change it if a file with that name already exists.',
}


def split_options(source):
    """Read the split parser without running the command."""
    body = next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='main').body
    stop = next(i for i,n in enumerate(body) if ast.unparse(n)=='args = parser.parse_args(argv)')
    env = dict(Path=Path,argparse=argparse,messages=argparse_namespace())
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
        if key in VALUES: opts[key]['value']=VALUES[key]
    assert set(opts)==set(SPLIT_HELP)
    return opts, parser.parse_args


def specification(source,version,split_source):
    parsers,validate_run=parser_from(source)
    split,parse_split=split_options(split_source)

    def validate(argv):
        if argv[:1]==['split']: parse_split(argv[1:])
        else: validate_run(argv)
    help_text = HELP.copy()
    if '--quiet' in parsers['trim']._option_string_actions:
        help_text['--quiet'] = 'Hide progress on stderr. Errors still appear.'
    profiles = '--include' in parsers['trim']._option_string_actions
    if profiles:
        help_text['--timings'] = help_text['--profile']
        help_text['--profile'] = 'Which names to consider. extract looks for unused declarations across the project. cleanup focuses on groups of numbered names.'
        help_text['--include'] = 'With cleanup, also consider this declaration or module. Repeat it to add more.'
    if '--min-free-gib' in parsers['trim']._option_string_actions:
        help_text['--min-free-gib'] = 'How much disk space to leave free, in GiB. The run stops before it uses more.'
    if '--recheck-dependencies' in parsers['trim']._option_string_actions:
        help_text['--recheck-dependencies'] = 'Check every imported module again, for the original and for the result, without using saved records. This only matters on Lean 4.34 and earlier.'
    if '--quick' in parsers['trim']._option_string_actions:
        help_text['--quick'] = 'Check the reduced proofs and their axioms against the allowed list. The statements must still match. The original’s own proofs aren’t checked.'
    if '--lake-update' in parsers['trim']._option_string_actions:
        help_text['--lake-update'] = 'Run lake update in the copy before building. Use it if the project changes its dependencies during lake update.'
    if 'named_targets' in source:
        help_text['--target'] += ' You can also give a Comparator file, such as comparator.json, to keep every result it lists.'
    limits = bounds.copy()
    if '--comparator' in parsers['trim']._option_string_actions:
        help_text['--comparator'] = 'A Comparator file. Every result that it lists is kept. You need this only if the project has more than one.'
        help_text['--target'] = HELP['--target'] + ' Without it, the project’s Comparator file says what to keep.'
    if 'args.baseline_seconds<=21600' not in source:
        # Later versions limit the baseline only by the overall time budget.
        limits['baseline-seconds'] = (1, None)
        help_text['--baseline-seconds'] += ' Raise it with --max-seconds for a large project. A stopped run can resume with a higher value.'
    machine = {'--jobs':'one for each core with 4 GiB of memory','--memory-gib':'80% of the machine’s memory'}
    if 'min(36' in source:
        # Released versions keep their own defaults and limit.
        machine = {'--jobs':'up to 4, depending on cores and memory','--memory-gib':'65% of the machine’s memory, up to 36'}
    else:
        limits['memory-gib'] = (1, None)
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
            if key in VALUES:item['value']=VALUES[key]
            words=machine.get(key) or DEFAULT_TEXT.get(key)
            if isinstance(words,dict):words=words.get(cmd)
            if words:item['default_text']=words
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
'error_kind':('string','Optional failure category. One of input, resource, verification or bug.'),
'error_code':('string','Optional stable failure identifier for scripts.'),
'error_hint':('string','Optional advice for the next attempt.'),
'error_log':('string','Optional log path relative to the run records folder.'),
'error_prompt':('string','Optional prompt for a coding agent. Pass it on together with the error.'),
'error':('string null','Failure detail if available. If the run stops before setup finishes, there may be no report.'),
'target':('array','Requested declaration names. Match these to the intended input.'),
'toolchain':('string null','Exact Lean version, when known.'),
'gate_tier':('string null','Which checks the result passed. A successful trim records kernel. A report leaves this null because it never checks a reduced project.'),
'gate_policy':('string null','Version of the rules for comparing the result with the original, when recorded.'),
'baseline_gate_tier':('string null','Checks on the starting project only. Null on fast reports.'),
'proposal_gate_tier':('null','Proposed deletions remain unchecked even if the original project passed.'),
'mode':('string','Report variant. A trim report need not carry this field.'),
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
                    '$id':base+'schemas/'+k+'.json','title':k+' report (core fields)',
                    'type':'object','properties':attrs,'required':list(row),'additionalProperties':True}
    return schemas,samples
