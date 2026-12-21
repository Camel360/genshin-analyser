"""Extract numeric public level data; never import or execute upstream TypeScript."""
import hashlib
import json
import re

def reaction_levels(payload,commit):
    source=payload.decode('utf-8')
    match=re.search(r'const transLvlMultis = \[(.*?)\]',source,re.S)
    if not match: raise ValueError('Upstream reaction level table changed; review required.')
    raw=re.sub(r'//[^\n]*','',match[1]).replace('Number.NaN','null')
    levels=json.loads('['+raw.rstrip().rstrip(',')+']')
    if len(levels)!=91 or any(not isinstance(x,(int,float)) or x<=0 for x in levels[1:]):
        raise ValueError('Unexpected reaction level coverage; review required.')
    return dict(source_url=f'https://github.com/frzyc/genshin-optimizer/blob/{commit}/libs/gi/formula/src/data/common/reaction.ts',
        source_sha256=hashlib.sha256(payload).hexdigest(),verified_on='2026-10-12',level_multipliers=levels,
        note='Numeric level data only, 1–90. Reaction coefficients use separately researched KQM data, not older GO coefficients.')


def crystallize_levels(payload):
    match=re.search(r'const cryLvlMultis = \[(.*?)\]',payload.decode('utf-8'),re.S)
    if not match:raise ValueError('Crystallize level table missing; review required.')
    raw=re.sub(r'//[^\n]*','',match[1]).replace('Number.NaN','null')
    values=json.loads('['+raw.rstrip().rstrip(',')+']')
    if len(values)!=91 or any(type(x) not in (int,float) or x<=0 for x in values[1:]):raise ValueError('Unexpected Crystallize level coverage.')
    return values


def engine_reaction_levels(payload):
    match=re.search(r'var reactionLvlBase = \[\]float64\{(.*?)\}',payload.decode('utf-8'),re.S)
    if not match:raise ValueError('Pinned engine reaction table changed.')
    values=json.loads('['+match[1].strip().rstrip(',')+']')
    if len(values)<100 or any(type(v) not in (int,float) or v<=0 for v in values[:100]):raise ValueError('Invalid engine reaction constants.')
    return [None]+values[:100]
