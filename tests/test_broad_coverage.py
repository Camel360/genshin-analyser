import json
from fastapi.testclient import TestClient
from backend.main import app
from backend.capabilities import REGISTRY, character_capabilities, talent_upgrades
from backend.catalog import GAME_DATA,load_characters
from backend.simulation_export import draft_config
from backend.stats import talent_level, baseline_stats
from backend.simulation_results import inspect_result

def test_every_metadata_character_has_explicit_structured_coverage():
    for key in GAME_DATA['characters']:
        data=character_capabilities(key)
        assert data['key']==key and data['source']['commit']
        assert all(a['scope'] is None and a['icd'] is None for a in data['abilities'])
    assert REGISTRY['validation']['characters']['accepted']==118
    assert REGISTRY['validation']['weapons']['accepted']==244
    assert REGISTRY['validation']['artifacts']['accepted']==55
    assert TestClient(app).get('/api/data/coverage').json()['reference_profiles']==24

def test_nonprofile_talent_upgrade_preserves_exported_base():
    c=load_characters()[0].model_copy(update={'key':'Keqing','talents':[9,9,9],'constellation':3})
    assert talent_level(c,'burst')[0]==12
    assert c.talents==[9,9,9]
    c.talents=[9,9,12]
    assert talent_level(c,'burst')[0]==12 and talent_level(c,'burst')[1]

def test_broad_build_export_does_not_invent_a_rotation():
    roster={c.key:c for c in load_characters()};party=[roster[k] for k in ['Xiangling','Xingqiu','Sucrose','Neuvillette']]
    assert not draft_config(party,'Sucrose',{'hp_fraction':1})['supported']
    build=draft_config(party,'Sucrose',{'hp_fraction':1},build_only=True)
    assert build['supported'] and 'rotation required' in build['status']
    assert 'neuvillette char' in build['config'] and 'burst;' not in build['config'] and 'attack;' not in build['config']
    party[-1]=party[-1].model_copy(update={'level':100})
    assert 'neuvillette char lvl=100/100' in draft_config(party,'Sucrose',{'hp_fraction':1},build_only=True)['config']

def test_simulation_source_stats_preserve_ownership_and_energy():
    from tests.test_simulation_results import result
    raw=result();raw['statistics'].update(source_reactions=[{'sources':{'vaporize':{'mean':3,'sd':0}}}],
        total_source_energy=[{'sources':{'bennett':{'mean':15,'sd':2}}}],
        target_aura_uptime=[{'sources':{'pyro':{'mean':40,'sd':5}}}],field_time=[{'mean':20,'sd':0}])
    parsed=inspect_result(json.dumps(raw).encode())
    assert parsed['reaction_ownership'][0]['values']['vaporize']['mean']==3
    assert parsed['energy_received'][0]['values']['bennett']['mean']==15
    assert not parsed['ranking_changed']
