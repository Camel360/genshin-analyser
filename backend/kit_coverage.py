"""Full-kit completion requires per-requirement implementation and independent evidence."""
import hashlib
import json
from pathlib import PurePosixPath
from .catalog import ROOT,GAME_DATA,MANIFEST
from .mechanics import get_profile

ACCEPTANCE=json.loads((ROOT/'data/mechanics/kit-validation.json').read_text(encoding='utf-8'))
SPECIAL_GAPS=json.loads((ROOT/'data/mechanics/special-sheet-gaps.json').read_text(encoding='utf-8'))
TIMELINE_REQUIREMENTS={
    'rotation.actions':'Action order, cast/hit timing, cancels and field time',
    'rotation.cooldowns':'Cooldowns, charges and cooldown changes',
    'rotation.application':'Every attack stream, gauge, ICD and application ownership',
    'rotation.resources':'Energy, particle generation/collection and unique resources',
    'rotation.health':'HP changes, healing/shield restrictions and survival-dependent triggers',
    'rotation.effects':'Buff recipients, trigger timing, snapshots and dynamic effects',
    'rotation.shared':'Shared resources, stack generation/consumption/refresh and ordering',
    'rotation.reactions':'Applicable reaction/enabler bindings and contributor ownership',
    'rotation.targets':'Target count, targeting and propagation behavior',
    'rotation.repeat':'Sustained rotation, readiness and independently checked repeat cycles',
    'rotation.ranking':'Actual-build effects integrated into the default recommendation engine',
}


def required_components(key):
    info=GAME_DATA['characters'][key]
    talents=info.get('talents') or {}
    if not any(isinstance(talents.get(k),dict) for k in ['combat1','combat2','combat3']):return {}
    required={'attacks.normal':'Normal attacks','attacks.charged':'Charged attacks','attacks.plunging':'Plunging attacks'}
    for identity,record in talents.items():
        if isinstance(record,dict) and record.get('name'):
            required['talent.'+identity]=record['name']
    for i in range(1,7):
        record=(info.get('constellations') or {}).get('c'+str(i),{})
        required['constellation.c'+str(i)]=record.get('name','Missing constellation source record')
    return required|TIMELINE_REQUIREMENTS


def evidence_errors(record,root=ROOT):
    if not isinstance(record,dict) or record.get('status')!='independently_validated':return ['Independent acceptance record missing.']
    errors=[]
    for role in ['implementation','tests','oracle']:
        files=record.get(role)
        if not isinstance(files,list) or not files:
            errors.append(role+' evidence missing.');continue
        for item in files:
            if not isinstance(item,dict):errors.append(role+' evidence malformed.');continue
            name=item.get('path','');path=PurePosixPath(name)
            if not name or '\\' in name or ':' in name or path.is_absolute() or '..' in path.parts:
                errors.append(role+' evidence path invalid.');continue
            target=root.joinpath(*path.parts)
            allowed={'implementation':('backend/','frontend/','tools/'),'tests':('tests/',),'oracle':('tests/fixtures/','data/mechanics/')}[role]
            if not name.startswith(allowed) or not target.is_file() or not target.resolve().is_relative_to(root.resolve()) or target.resolve().is_relative_to((root/'data/accounts').resolve()):
                errors.append(role+' evidence unavailable or private.');continue
            if hashlib.sha256(target.read_bytes()).hexdigest()!=item.get('sha256'):
                errors.append(role+' evidence hash mismatch.')
    if not record.get('source_urls') or not all(isinstance(url,str) and url.startswith('https://') for url in record['source_urls']):errors.append('Reviewed mechanic sources missing.')
    if record.get('independent_oracle') is not True:errors.append('Evaluation-only checks are not independent oracles.')
    return errors


def character_coverage(key,acceptance=None):
    document=ACCEPTANCE if acceptance is None else acceptance
    required=required_components(key);profile=get_profile(key)
    approval=document.get('characters',{}).get(key,{})
    issues=[]
    if document.get('source_commit')!=MANIFEST['sources']['genshin_db']['commit']:issues.append('Acceptance is for a different data snapshot.')
    if not document.get('game_version'):issues.append('Reviewed game version is not established.')
    if SPECIAL_GAPS['formulas'].get(key) or key=='Nefer':issues.append('Special-reaction source formulas have unresolved pipeline exclusions.')
    checks=[]
    for identity,label in required.items():
        errors=evidence_errors(approval.get(identity))
        checks.append({'id':identity,'name':label,'status':'outstanding' if errors else 'validated','missing':errors})
    return {'key':key,'combat_identity':bool(required),'full_kit_and_rotation':bool(required) and not issues and all(c['status']=='validated' for c in checks),
        'reference_profile':'partial' if profile else 'unavailable','requirements':checks,'acceptance_gaps':issues,
        'validated_requirements':sum(c['status']=='validated' for c in checks),'required_requirements':len(checks),
        'note':'Per-hit formulas and partial action profiles do not establish full kit/rotation acceptance.'}


def roster_coverage():
    rows=[character_coverage(key) for key in GAME_DATA['characters']]
    combat=[row for row in rows if row['combat_identity']]
    return {'version':ACCEPTANCE['version'],'combat_identities':len(combat),
        'fully_validated':sum(row['full_kit_and_rotation'] for row in combat),
        'not_full':sum(not row['full_kit_and_rotation'] for row in combat),'characters':rows,
        'noncombat_identities':[row['key'] for row in rows if not row['combat_identity']]}
