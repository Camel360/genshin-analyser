"""Owned-build inputs for the separately licensed, browser-local formula calculator."""
from collections import Counter
import json
from .catalog import ROOT
from .stats import MAIN_STATS

MANIFEST = json.loads((ROOT/'data/mechanics/formula-library.json').read_text(encoding='utf-8'))
SUBSTAT_KEYS = {'hp','atk','def','hp_','atk_','def_','eleMas','enerRech_','critRate_','critDMG_'}
# Reviewed source omissions. Empty registered sheets must not look like fully
# implemented equipment because all surrounding character formulas are finite.
PRAYER_SETS = {'PrayersForDestiny','PrayersForIllumination','PrayersForWisdom','PrayersToSpringtime'}


def source_limitations(artifacts):
    counts=Counter(a['setKey'] for a in artifacts)
    warnings=[key+': elemental-affliction duration reduction is not implemented in the source calculator.'
              for key in sorted(PRAYER_SETS & counts.keys())]
    if counts.get('ScrollOfTheHeroOfCinderCity',0)>=2:
        warnings.append('Scroll 2-piece: Nightsoul Burst energy restoration is not evaluated by the source stat/per-hit calculator.')
    return warnings


def build_inputs(character):
    errors = []
    if character.key not in MANIFEST['characters']:
        errors.append('No combat formula sheet for this identity.')
    if any(t > 10 for t in character.talents):
        errors.append('Talent encoding above 10 is ambiguous; base talents are required to avoid double-adding constellation upgrades.')
    if character.ascension is None or not character.equipment:
        errors.append('Character investment or equipment unavailable.')
    equipment = character.equipment or {}
    weapons = equipment.get('weapons', [])
    artifacts = equipment.get('artifacts', [])
    warnings = source_limitations(artifacts)
    if len(weapons) != 1 or character.weapon_level is None:
        errors.append('Exactly one unambiguous equipped weapon is required.')
    slots = Counter(a['slotKey'] for a in artifacts)
    if any(slots[s] != 1 for s in ('flower','plume','sands','goblet','circlet')):
        errors.append('All five artifact slots must be present and unambiguous.')
    inputs = []
    for a in artifacts:
        table = MAIN_STATS.get(str(a['rarity']), {}).get(a['mainStatKey'])
        if not table or a['level'] >= len(table):
            errors.append('Artifact main-stat magnitude unavailable.'); continue
        stats = [{'key':a['mainStatKey'], 'value':table[a['level']]}]
        for sub in a['substats']:
            if sub['key'] == '' and sub['value'] == 0: continue
            if sub['key'] not in SUBSTAT_KEYS:
                errors.append('Unknown artifact substat: '+sub['key']); continue
            stats.append({'key':sub['key'],'value':sub['value']/100 if sub['key'].endswith('_') else sub['value']})
        inputs.append({'set':a['setKey'],'stats':stats})
    if errors: return {'key':character.key, 'errors':sorted(set(errors)), 'warnings':warnings, 'build':None}
    w = weapons[0]
    return {'key':character.key,'errors':[], 'warnings':warnings, 'build':{
        'char':{'key':character.key,'level':character.level,'ascension':character.ascension,
                'constellation':character.constellation,'talent':dict(zip(('auto','skill','burst'),character.talents))},
        'weapon':{k:w[k] for k in ('key','level','ascension','refinement')},'artifacts':inputs}}


def coverage():
    entries = MANIFEST['characters']
    return {'characters':len(entries), 'checked_characters':sum(not any(c.get('error') or c.get('unavailable') or c.get('stat_errors') for c in r['checks']) for r in entries.values()),
            'missing_characters':MANIFEST['missing_characters'], 'source_commit':MANIFEST['commit'],
            'source_repository':MANIFEST['repository'],'license':MANIFEST['license'], 'note':MANIFEST['note']}
