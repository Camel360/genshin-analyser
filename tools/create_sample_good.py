"""Create an explicitly synthetic GOOD v3 fixture without reading account files."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
demo = json.loads((ROOT / 'data' / 'sample_characters.json').read_text(encoding='utf-8'))
catalog = json.loads((ROOT / 'data' / 'game' / 'catalog.json').read_text(encoding='utf-8'))
slug = lambda value: re.sub('[^a-z0-9]', '', value.lower())
weapon_keys = {slug(v['name']): k for k, v in catalog['weapons'].items()}
set_keys = {v['name']: k for k, v in catalog['artifacts'].items()}
fixture = {'format': 'GOOD', 'version': 3, 'source': 'Genshin Team Lab synthetic fixture',
           'characters': [], 'weapons': [], 'artifacts': [], 'fixtureNotice': 'Not a real account.'}
for c in demo:
    ascension = 6 if c['level'] >= 80 else 5
    fixture['characters'].append({'key': c['key'], 'level': c['level'], 'ascension': ascension,
        'constellation': c['constellation'], 'talent': dict(zip(['auto', 'skill', 'burst'], [min(t, 10 if ascension == 6 else 8) for t in c['talents']]))})
    fixture['weapons'].append({'key': weapon_keys[slug(c['weapon'])], 'level': c['weapon_level'],
        'ascension': 6 if c['weapon_level'] > 70 else 4, 'refinement': c['refinement'], 'location': c['key'], 'lock': True})
    set_key = set_keys[c['artifacts'].split(' · ')[0]]
    for slot, stat in [('flower', 'hp'), ('plume', 'atk'), ('sands', 'enerRech_'), ('goblet', 'atk_'), ('circlet', 'critRate_')]:
        fixture['artifacts'].append({'setKey': set_key if slot != 'circlet' else 'GladiatorsFinale',
            'slotKey': slot, 'level': 20, 'rarity': 5, 'mainStatKey': stat,
            'location': c['key'], 'lock': True, 'substats': [{'key': 'critDMG_', 'value': 14.0}, {'key': 'eleMas', 'value': 40}]})
target = ROOT / 'tests' / 'fixtures' / 'synthetic-good-v3.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(fixture, indent=2), encoding='utf-8')
print('Created synthetic fixture: 12 characters, 12 weapons, 60 artifacts.')
