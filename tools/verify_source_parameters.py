"""Compare separately extracted GO/genshin-db numeric records; never open accounts.

Agreement validates extraction, not gameplay semantics: both projects ultimately
extract game data. Missing records and mismatches remain explicit in the report.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.catalog import GAME_DATA, MANIFEST
from backend.stats import TALENT_DATA, CHAR_DATA, WEAPON_DATA


def compare_sources(go):
    report = {'classification': 'Independent extraction comparison, not independent combat validation',
              'sources': {'genshin_db': MANIFEST['sources']['genshin_db']['commit'],
                          'optimizer': MANIFEST['sources']['good']['commit']},
              'checks': 0, 'mismatches': [], 'missing': [], 'parameter_mapping': [], 'characters': {}, 'weapons': {}}

    def check(identity, path, left, right):
        report['checks'] += 1
        if not math.isclose(left, right, rel_tol=1e-7, abs_tol=1e-6):
            report['mismatches'].append({'identity': identity, 'parameter': path,
                                         'genshin_db': left, 'optimizer': right})

    report['growth_curve_checks'] = 0
    for kind, db, namespace in [('characters', CHAR_DATA, 'char'), ('weapons', WEAPON_DATA, 'weapon')]:
        for curve, values in go[namespace].get('expCurve', {}).items():
            for level, value in enumerate(values):
                if level == 0:continue # GO's unused sentinel, not a game level.
                expected = db['curve'][kind].get(str(level), {}).get(curve)
                if expected is None:
                    report['missing'].append({'identity': kind, 'kind': f'{curve}.level{level}'})
                else:
                    check(kind, f'{curve}.level{level}', expected, value)
                    report['growth_curve_checks'] += 1

    for key, record in GAME_DATA['characters'].items():
        slug = key.lower() if key.startswith('Traveler') else record['source_slug']
        source = TALENT_DATA['stats']['talents'].get(slug)
        params = go['char']['skillParam'].get(key)
        traveler = key.startswith('Traveler')
        if traveler:
            # Verify both elemental skill/burst variants. The DB export does not
            # identify the normal-attack persona, so neither gender is inferred.
            variants = [go['char']['skillParam'].get(key + sex) for sex in ['M', 'F']]
            if all(variants):
                params = {'skill': variants[0]['skill'] + variants[1]['skill'],
                          'burst': variants[0]['burst'] + variants[1]['burst']}
            report['missing'].append({'identity': key, 'kind': 'Normal attack gender cannot be independently identified in genshin-db export'})
        start = report['checks']
        if not source or not params:
            report['missing'].append({'identity': key, 'kind': 'talent parameters'})
        else:
            for talent, combat in [('auto', 'combat1'), ('skill', 'combat2'), ('burst', 'combat3')]:
                if traveler and talent == 'auto':continue
                db = source.get(combat, {})
                port = params.get(talent, [])
                # GO expands repeated hits and omits some unused fields. Numeric
                # column matching must not assume its array indices are DB param IDs.
                # This checks values; the semantic binding is still unverified.
                for index, column in enumerate(port):
                    matches = [name for name, values in db.items() if len(values) == len(column)
                               and all(math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-6)
                                       for a, b in zip(values, column))]
                    report['parameter_mapping'].append({'identity': key, 'talent': talent,
                        'optimizer_index': index, 'genshin_db_parameters': matches,
                        'semantic_binding': 'unverified'})
                    if not matches:
                        report['mismatches'].append({'identity': key, 'parameter': f'{talent}[{index}]',
                            'optimizer': column, 'reason': 'No matching genshin-db level column'})
                    else:
                        for level, (left, right) in enumerate(zip(db[matches[0]], column), 1):
                            check(key, f'{combat}.{matches[0]}.level{level}', left, right)
        base = CHAR_DATA['stats']['characters'].get(record['source_slug'])
        port_base = go['char']['data'].get('Traveler' if key.startswith('Traveler') else key)
        if base and port_base:
            for curve in port_base['lvlCurves']:
                stat = {'atk': 'attack', 'def': 'defense', 'hp': 'hp'}[curve['key']]
                check(key, 'base.' + stat, base['base'][stat], curve['base'])
                for ascension, value in enumerate(port_base['ascensionBonus'][curve['key']]):
                    check(key, f'ascension{ascension}.{stat}', base['promotion'][ascension][stat], value)
        else:
            report['missing'].append({'identity': key, 'kind': 'base stats'})
        report['characters'][key] = {'numeric_checks': report['checks'] - start,
                                     'combat_correctness': 'unverified', 'constellation_effects': 'unverified'}

    for key, record in GAME_DATA['weapons'].items():
        source = WEAPON_DATA['stats']['weapons'].get(record['source_slug'])
        port = go['weapon']['data'].get(key)
        start = report['checks']
        if not source or not port:
            report['missing'].append({'identity': key, 'kind': 'weapon stats'})
        else:
            check(key, 'base.attack', source['base']['attack'], port['mainStat']['base'])
            for ascension, value in enumerate(port['ascensionBonus']['atk']):
                check(key, f'ascension{ascension}.attack', source['promotion'][ascension]['attack'], value)
            if port.get('subStat'):
                check(key, 'base.specialized', source['base']['specialized'], port['subStat']['base'])
        report['weapons'][key] = {'numeric_checks': report['checks'] - start, 'passive_correctness': 'unverified'}
    return report


if __name__ == '__main__':
    from tools.check_game_data import check_bundle
    check_bundle(ROOT)
    path = ROOT / '.tmp/formula-source/libs/gi/stats/src/allStat_gen.json'
    payload = path.read_bytes()
    manifest = json.loads((ROOT / 'data/mechanics/formula-library.json').read_text(encoding='utf-8'))
    expected = manifest['files']['libs/gi/stats/src/allStat_gen.json']
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError('Cached Optimizer numeric data differs from the pinned source manifest.')
    report = compare_sources(json.loads(payload))
    report['optimizer_data_sha256'] = hashlib.sha256(payload).hexdigest()
    (ROOT / 'docs/source-parameter-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'checks': report['checks'], 'mismatch_count': len(report['mismatches']),
                      'missing_count': len(report['missing']), 'mismatches': report['mismatches'][:5]}))
    if report['mismatches']:
        raise SystemExit(1)
