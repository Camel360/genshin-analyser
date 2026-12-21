import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.account import account_view, build_characters
from backend.catalog import GAME_DATA, MANIFEST
from backend.good import MAX_BYTES, ImportErrorDetail, parse_good
from backend.main import app
from backend.storage import AccountStore
from backend.simulation_export import draft_config

FIXTURE = Path(__file__).parent / 'fixtures' / 'synthetic-good-v3.json'
client = TestClient(app)


def document():
    return json.loads(FIXTURE.read_text(encoding='utf-8'))


def parse(doc):
    return parse_good(json.dumps(doc).encode())


@pytest.mark.parametrize('version', [1, 2, 3])
def test_versions_preserve_investment_and_link_equipment(version):
    doc = document(); doc['version'] = version
    account = parse(doc)
    assert account['good_version'] == version
    assert account['quarantined'] == []
    assert [len(account[k]) for k in ('characters', 'weapons', 'artifacts')] == [12, 12, 60]
    chars = {c.key: c for c in build_characters(account)}
    assert chars['Xingqiu'].constellation == 6
    assert chars['Xiangling'].weapon.strip('"') == 'The Catch'
    assert chars['Xiangling'].refinement == 5
    assert len(chars['Xiangling'].equipment['artifacts']) == 5
    assert chars['Xiangling'].talents == [2, 8, 10]


def test_unknowns_and_extensions_are_preserved():
    doc = document()
    doc['characters'][0]['key'] = 'FutureHero'
    doc['characters'][0]['futureFlag'] = {'extra': True}
    doc['weapons'][0]['key'] = 'FuturePolearm'
    doc['artifacts'][0]['setKey'] = 'FutureSet'
    doc['artifacts'][0]['mainStatKey'] = 'futureStat'
    account = parse(doc)
    assert not account['characters'][0]['recognised']
    assert account['characters'][0]['raw']['futureFlag'] == {'extra': True}
    assert not account['weapons'][0]['recognised']
    assert not account['artifacts'][0]['recognised']
    assert account['raw_document'] == doc
    assert build_characters(account)[0].element == 'Unknown'
    assert build_characters(account)[0].roles == []


def test_astral_mark_and_empty_substat_placeholder_do_not_change_build_stats():
    doc=document(); baseline=build_characters(parse(doc))
    for artifact in doc['artifacts']:
        artifact['astralMark']=True
    doc['artifacts'][0]['substats']=doc['artifacts'][0]['substats'][:3]+[{'key':'','value':0}]
    control=copy.deepcopy(doc);control['artifacts'][0]['substats']=control['artifacts'][0]['substats'][:3]
    marked=parse(doc);chars=build_characters(marked);expected=build_characters(parse(control))
    assert all(c.stats['complete'] for c in chars)
    assert [c.stats['values'] for c in chars]==[c.stats['values'] for c in expected]
    assert all(a['raw']['astralMark'] for a in marked['artifacts'])
    team=[c for c in chars if c.key in ['Xiangling','Xingqiu','Sucrose','Bennett']]
    assert draft_config(team,'Sucrose',{'hp_fraction':1})['supported']


def test_nonzero_unidentified_substat_remains_unknown():
    doc=document();doc['artifacts'][0]['substats'][0]={'key':'','value':42}
    assert not build_characters(parse(doc))[0].stats['complete']


def test_import_summary_reports_accepted_item_and_equipment_issues():
    doc = document()
    doc['artifacts'][0]['mainStatKey'] = 'futureStat'
    doc['weapons'][1]['location'] = 'AbsentCharacter'
    doc['weapons'].append(copy.deepcopy(doc['weapons'][0]))
    account = parse(doc)
    before = copy.deepcopy(account)
    view = account_view(account)
    diagnostics = view['import_issues']
    assert any(i['path'] == 'artifacts[0]' and 'stat key' in i['message'] for i in diagnostics)
    assert any(i['path'] == 'weapons[1]' and 'orphan' in i['message'] for i in diagnostics)
    assert any(i['path'] == 'equipment.Xiangling' and 'Multiple weapons' in i['message'] for i in diagnostics)
    assert len({(i['path'], i['message']) for i in diagnostics}) == len(diagnostics)
    assert view['weapon_count'] == 13 and not view['quarantined']
    assert account == before  # Existing snapshots are neither rewritten nor normalized.


@pytest.mark.parametrize('mutation', [
    lambda d: d['characters'][0].update(constellation=7),
    lambda d: d['characters'][0].update(level=True),
    lambda d: d['characters'][0].update(level='90'),
    lambda d: d['characters'][0].update(level=80, ascension=0),
    lambda d: d['characters'][0].pop('talent'),
    lambda d: d['weapons'][0].update(refinement=6),
    lambda d: d['artifacts'][0].update(level=20, rarity=4),
    lambda d: d['artifacts'][0].update(slotKey='bad'),
    lambda d: d['artifacts'][0].update(mainStatKey='critRate_'),
    lambda d: d['artifacts'][0]['substats'][0].update(value=-1),
])
def test_bad_records_quarantined_with_originals(mutation):
    doc = document(); mutation(doc)
    account = parse(doc)
    assert len(account['quarantined']) == 1
    row = account['quarantined'][0]
    assert row['raw'] in doc[row['kind']]


def test_duplicate_characters_and_conflicting_equipment():
    doc = document()
    doc['characters'].append(copy.deepcopy(doc['characters'][0]))
    parsed = parse(doc)
    assert len(parsed['quarantined']) == 2
    assert all(c['key'] != 'Xiangling' for c in parsed['characters'])
    doc = document()
    doc['weapons'].append(copy.deepcopy(doc['weapons'][0]))
    doc['artifacts'].append(copy.deepcopy(doc['artifacts'][0]))
    char = build_characters(parse(doc))[0]
    assert char.weapon_level is None
    assert len(char.equipment['weapons']) == 2
    assert len(char.equipment['artifacts']) == 6
    assert any('Multiple artifacts' in issue for issue in char.equipment['issues'])


def test_weapon_type_conflict_not_substituted():
    doc = document(); doc['weapons'][0]['key'] = 'SacrificialSword'
    char = build_characters(parse(doc))[0]
    assert char.weapon_level is None
    assert char.equipment['weapons'][0]['key'] == 'SacrificialSword'
    assert any('weapon type' in issue for issue in char.equipment['issues'])


def test_traveler_equipment_shared_and_persona_cannot_duplicate():
    doc = document()
    traveler = dict(doc['characters'][0], key='TravelerAnemo')
    doc['characters'] += [traveler, dict(traveler, key='TravelerDendro')]
    doc['weapons'].append(dict(doc['weapons'][1], location='Traveler'))
    result = client.post('/api/import', json=doc).json()
    variants = [c for c in result['characters'] if c['key'].startswith('Traveler')]
    assert all(c['weapon'] == 'Sacrificial Sword' for c in variants)
    assert client.post('/api/preview', json={'team': ['TravelerAnemo', 'TravelerDendro', 'Xiangling']}).status_code == 422
    rows = client.post('/api/preview', json={'team': ['TravelerAnemo', 'Xingqiu', 'Sucrose']}).json()['results']
    assert not any(row['character']['key'].startswith('Traveler') for row in rows)


@pytest.mark.parametrize('level', [95, 100])
def test_post_90_levels_preserved(level):
    doc = document(); doc['characters'][0]['level'] = level
    assert build_characters(parse(doc))[0].level == level


@pytest.mark.parametrize('payload', [b'{', b'[]', b'{"format":"GOOD","format":"GOOD"}',
    b'{"format":"GOOD","version":4,"source":"test"}',
    b'{"format":"GOOD","version":true,"source":"test"}',
    b'{"format":"GOOD","version":3,"source":"test","characters":null}',
    b'{"format":"GOOD","version":3,"source":"test","extra":1e999}',
    b'{"format":"GOOD","version":3,"source":"test","extra":NaN}',
    b'\xff\xfe', b'{"format":"GOOD","version":3,"source":"test"}'])
def test_invalid_document_does_not_replace_active_account(payload):
    client.post('/api/import', json=document())
    original = client.get('/api/account').json()['imported_at']
    response = client.post('/api/import', content=payload)
    assert response.status_code == 422
    assert client.get('/api/account').json()['imported_at'] == original


def test_size_record_count_and_depth_limits():
    assert client.post('/api/import', content=b'x' * (MAX_BYTES + 1)).status_code == 413
    assert client.post('/api/import', content=b'{}', headers={'Content-Length': str(MAX_BYTES + 1)}).status_code == 413
    assert client.post('/api/import', content=(chunk for chunk in [b'x' * MAX_BYTES, b'x'])).status_code == 413
    doc = document(); doc['characters'] *= 84
    with pytest.raises(ImportErrorDetail, match='Too many'): parse(doc)
    nested = []
    for _ in range(70): nested = [nested]
    doc = document(); doc['nested'] = nested
    with pytest.raises(ImportErrorDetail, match='nesting'): parse(doc)
    with pytest.raises(ImportErrorDetail, match='numeric size'):
        parse_good(b'{"huge":' + b'9' * 5000 + b'}')


def test_utf8_bom_and_partial_arrays():
    doc = document(); del doc['weapons']; del doc['artifacts']
    parsed = parse_good(b'\xef\xbb\xbf' + json.dumps(doc).encode())
    assert len(parsed['warnings']) == 2
    assert parsed['weapons'] == []
    assert all(c.weapon_level is None for c in build_characters(parsed))


def test_local_storage_survives_reopening_and_keeps_raw(tmp_path):
    path = tmp_path / 'persistent.sqlite3'
    store = AccountStore(path); account = parse(document()); store.save(account)
    reloaded = AccountStore(path).load()
    assert reloaded['raw_document'] == document()
    assert account_view(reloaded)['character_count'] == 12
    store.use_demo(); assert store.load() is None
    with store.connect() as connection:
        assert connection.execute('SELECT COUNT(*) FROM accounts').fetchone()[0] == 1


def test_account_only_candidates_and_demo_switch():
    doc = document(); doc['characters'] = doc['characters'][:4]
    assert client.post('/api/import', json=doc).status_code == 200
    assert client.post('/api/preview', json={'team': ['Xiangling', 'Xingqiu', 'Sucrose']}).json()['results'][0]['character']['key'] == 'Bennett'
    assert client.post('/api/preview', json={'team': ['Xiangling', 'Xingqiu', 'Zhongli']}).status_code == 422
    assert client.post('/api/account/demo').json()['kind'] == 'synthetic'


def test_cross_site_import_is_blocked():
    assert client.post('/api/import', json=document(), headers={'Origin': 'https://untrusted.example'}).status_code == 403
    assert client.post('/api/account/demo', headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 403


def test_pinned_catalog_coverage_and_provenance():
    data = client.get('/api/data').json()
    assert data['counts'] == {'characters': 129, 'weapons': 252, 'artifacts': 63}
    assert len(data['sources']['genshin_db']['commit']) == 40
    assert 'Somnia' in data['missing_metadata']['characters']
    assert all(c['elementText'] != 'None' for k, c in GAME_DATA['characters'].items() if k.startswith('Traveler'))
    assert client.get('/api/data/characters/Xingqiu').json()['metadata']['talents']
