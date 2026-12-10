"""One boundary for Lean's .ilean wire formats; planning data, never proof evidence.

Lean <=4.36 emits v5 maps with JSON-encoded identifiers. Lean 4.37 emits v6
alternating identifier/value arrays. Normalize to the existing internal v5
shape without dropping records; preserve the original wire version explicitly.
Unknown versions, malformed tags and duplicate identities fail closed.
"""
import json
from pathlib import Path


def normalize(value, module=None):
    if not isinstance(value,dict) or value.get('version') not in (5,6):
        raise ValueError('unsupported .ilean version')
    if not isinstance(value.get('module'),str) or (module is not None and value['module']!=module):
        raise ValueError('.ilean module identity differs')
    version=value['version'];refs=value.get('references',{})
    if version==5:
        if not isinstance(refs,dict):raise ValueError('invalid v5 .ilean reference map')
    else:
        if not isinstance(refs,list) or len(refs)%2:raise ValueError('invalid v6 .ilean reference pairs')
        result={}
        for i in range(0,len(refs),2):
            ident,entry=refs[i:i+2]
            if (not isinstance(ident,list) or len(ident)!=3 or type(ident[0]) is not int
                    or ident[0] not in (0,1) or any(not isinstance(x,str) for x in ident[1:])):
                raise ValueError('invalid v6 .ilean reference identity')
            if not isinstance(entry,dict) or not isinstance(entry.get('usages'),list):
                raise ValueError('invalid v6 .ilean reference locations')
            kind='c' if ident[0]==0 else 'f';name='n' if ident[0]==0 else 'i'
            encoded=json.dumps({kind:{'m':ident[1],name:ident[2]}},separators=(',',':'))
            if encoded in result:raise ValueError('duplicate v6 .ilean reference identity')
            result[encoded]=entry
        refs=result
    return {**value,'version':5,'wire_version':value.get('wire_version',version),'references':refs}


def read(path, module=None):
    return normalize(json.loads(Path(path).read_text()),module)
