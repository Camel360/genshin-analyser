import copy
import hashlib
import json
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app
from backend.catalog import load_characters
from backend.formula_library import MANIFEST, build_inputs, coverage


def test_empty_artifact_sheet_cannot_hide_missing_effect():
    from backend.formula_library import source_limitations
    for key in ['PrayersForDestiny','PrayersForIllumination','PrayersForWisdom','PrayersToSpringtime']:
        warnings=source_limitations([{'setKey':key}])
        assert len(warnings)==1 and 'not implemented' in warnings[0]
    assert source_limitations([{'setKey':'ScrollOfTheHeroOfCinderCity'}])==[]
    assert 'not evaluated' in source_limitations([{'setKey':'ScrollOfTheHeroOfCinderCity'}]*2)[0]


def test_formula_bundle_and_license_match_pinned_manifest():
    assert hashlib.sha256(Path('frontend/vendor/formula-library.mjs').read_bytes()).hexdigest() == MANIFEST['bundle_sha256']
    assert hashlib.sha256(Path('frontend/vendor/genshin-optimizer-LICENSE.txt').read_bytes()).hexdigest() == MANIFEST['license_sha256']
    assert coverage()['checked_characters'] == coverage()['characters'] == 127
    assert set(MANIFEST['missing_characters']) == {'Manekin','Manekina'}


def test_owned_input_endpoint_preserves_base_talents_and_does_not_replace_account():
    client=TestClient(app)
    before=client.get('/api/account').json()
    c=next(c for c in before['characters'] if c['key']=='Xingqiu')
    response=client.post('/api/formulas/builds',json={'team':['Xingqiu']})
    assert response.status_code==200
    row=response.json()['builds'][0]
    assert not row['errors']
    assert list(row['build']['char']['talent'].values()) == c['talents']
    assert len(row['build']['artifacts'])==5
    assert client.get('/api/account').json()==before


def test_formula_inputs_block_ambiguity_and_do_not_substitute():
    c=next(c for c in load_characters() if c.key=='Zhongli')
    c.equipment['weapons'].append(copy.deepcopy(c.equipment['weapons'][0]))
    c.talents[1]=12
    row=build_inputs(c)
    assert row['build'] is None
    assert any('weapon' in e for e in row['errors'])
    assert any('Talent encoding' in e for e in row['errors'])


def test_formula_endpoint_rejects_unowned_and_duplicate_personas():
    client=TestClient(app)
    assert client.post('/api/formulas/builds',json={'team':['MissingCharacter']}).status_code==422
    assert client.post('/api/formulas/builds',json={'team':['Zhongli','Zhongli']}).status_code==422
    assert client.post('/api/formulas/builds',json={'team':['Zhongli']*5}).status_code==422


def test_artifact_input_stats_exclude_base_weapon_and_set_bonuses():
    c=next(c for c in load_characters() if c.key=='Zhongli')
    row=build_inputs(c)['build']
    hp=sum(s['value'] for a in row['artifacts'] for s in a['stats'] if s['key']=='hp')
    assert hp==4780
    assert all(set(a)=={'set','stats'} for a in row['artifacts'])


def test_flat_def_substat_is_preserved_in_formula_inputs():
    c=next(c for c in load_characters() if c.key=='Zhongli')
    c.equipment['artifacts'][0]['substats'].append({'key':'def','value':19})
    row=build_inputs(c)
    assert not row['errors']
    assert {'key':'def','value':19} in row['build']['artifacts'][0]['stats']
