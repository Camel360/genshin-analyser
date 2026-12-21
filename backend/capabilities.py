"""Roster-wide structured source parameters and explicit execution coverage."""
import json
import re
from .catalog import GAME_DATA, MANIFEST, ROOT
from .stats import TALENT_DATA
from .mechanics import get_profile

REGISTRY=json.loads((ROOT/'data/game/engine-registry.json').read_text(encoding='utf-8'))

def engine_mapping(kind,key):
    if key in REGISTRY['validation'].get(kind,{}).get('rejected',{}): return None
    return REGISTRY['mappings'][kind].get(key)

def talent_upgrades(info):
    result=[]
    for key,record in (info.get('constellations') or {}).items():
        if not isinstance(record,dict) or not re.fullmatch('c[1-6]',key):continue
        for slot,label in [('auto','combat1'),('skill','combat2'),('burst','combat3')]:
            title=(info.get('talents') or {}).get(label,{}).get('name')
            if title and 'Increases the Level of '+title in record.get('description','') and 'by 3' in record['description']:
                result.append(dict(at=int(key[1]),talent=slot,amount=3,source_path=key))
    return result

def character_capabilities(key):
    from .kit_coverage import character_coverage
    from .formula_library import MANIFEST as FORMULA_MANIFEST
    from .party_timeline import SPEC as TIMELINE_SPEC
    info=GAME_DATA['characters'][key]; p=get_profile(key)
    numeric_slug=key.lower() if key.startswith('Traveler') else info['source_slug']
    numeric=TALENT_DATA['stats']['talents'].get(numeric_slug,{})
    abilities=[]
    for id,record in (info.get('talents') or {}).items():
        if not isinstance(record,dict) or not record.get('name'):continue
        fields=[]
        for label in record.get('attributes',{}).get('labels',[]):
            title,_,expression=label.partition('|')
            fields.append(dict(name=title,template=expression,parameters=[dict(key=m[0],format=m[1]) for m in re.findall(r'\{(param\d+):([^}]+)\}',expression)]))
        abilities.append(dict(id=id,name=record['name'],type={'combat1':'normal_attack','combat2':'skill','combat3':'burst'}.get(id,'passive'),
            parameter_fields=fields,coefficients_by_talent_level=numeric.get(id,{}),
            scope=None,gauge=None,icd=None,trigger=None,
            condition_status='Unknown unless covered by the researched executable profile below.',
            source_status='Pinned structured source parameters; not a complete executable mechanic.'))
    constellations=[dict(id=id,name=record['name'],required_constellation=int(id[1]),
        effects_status='See implemented profile; unlisted effects unknown.')
        for id,record in (info.get('constellations') or {}).items()
        if re.fullmatch('c[1-6]',id) and isinstance(record,dict) and 'name' in record]
    return dict(key=key,contact_timeline={'available':key in TIMELINE_SPEC['characters'],'status':'supplied-contact adapter; full automatic rotation acceptance open','version':TIMELINE_SPEC['version']},full_kit_coverage=character_coverage(key),abilities=abilities,constellations=constellations,talent_upgrades=talent_upgrades(info),
        executable_formula_sheet=FORMULA_MANIFEST['characters'].get(key),
        reference_profile_implemented=bool(p),engine_identity=engine_mapping('characters',key),
        engine_commit=REGISTRY['engine_commit'],
        execution_note='Engine setup acceptance does not establish a reviewed rotation or full combat correctness.',
        source=dict(repository=MANIFEST['sources']['genshin_db']['repository'],commit=MANIFEST['sources']['genshin_db']['commit']))

def coverage():
    return dict(engine_commit=REGISTRY['engine_commit'],engine_validation=REGISTRY['validation'],unmapped=REGISTRY['unmapped'],
        structured_characters=len(GAME_DATA['characters']),
        numeric_characters=sum(any(a['coefficients_by_talent_level'] for a in character_capabilities(key)['abilities']) for key in GAME_DATA['characters']),
        reference_profiles=sum(bool(get_profile(key)) for key in GAME_DATA['characters']),
        note='Structured parameters, executable reference profiles, engine setup acceptance and released-roster completeness are separate claims.')
