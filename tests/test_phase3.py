import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from backend.account import build_characters
from backend.catalog import load_characters, GAME_DATA
from backend.damage import Event, event_damage, defense_multiplier, resistance_multiplier, modeled_damage
from backend.effects import Effect, eligible, collect_effects, effects_for
from backend.good import parse_good
from backend.main import app
from backend.mechanics import PROFILES, roles_for
from backend.models import Mode
from backend.reactions import filter_icd, application_analysis
from backend.recommendations import recommend
from backend.stats import baseline_stats, talent_param, talent_level
from backend.survival import defense_for, defensive_increment

client=TestClient(app)


@pytest.fixture
def roster():
    return {c.key:c for c in load_characters()}


def stats(roster): return {key:c.stats for key,c in roster.items()}


def test_baseline_values_match_researched_reference(roster):
    b=roster['Bennett'].stats['values']
    assert b['base_hp']==pytest.approx(12397,abs=1)
    assert b['base_atk']==pytest.approx(191+565,abs=1)
    assert b['hp']==pytest.approx(12397+4780,abs=1)
    assert b['em']==200
    assert b['crit_rate']==pytest.approx(.05+.311,abs=.001)
    assert b['crit_damage']==pytest.approx(.5+.14*5)
    assert all(c.stats['complete'] for c in roster.values())


def test_level_refinement_and_artifact_main_stats_change_model(roster):
    c=roster['Xiangling']
    data=stats(roster)
    events=Event('burst reference','Pyro','burst',{'atk':1},1)
    before=event_damage(c,events,c.stats['values'],[],c.key)
    c1=c.model_copy(update={'refinement':1})
    assert event_damage(c1,events,c.stats['values'],[],c.key)<before
    improved=c.model_copy(deep=True)
    flower=next(a for a in improved.equipment['artifacts'] if a['slotKey']=='flower')
    flower['substats'].append({'key':'atk_','value':20})
    improved.stats=baseline_stats(improved)
    assert event_damage(improved,events,improved.stats['values'],[],c.key)>before


def test_active_scope_not_all_party_and_snapshot_is_explicit(roster):
    effect=Effect('active','Active only','Bennett','active','atk_flat',1000,12,snapshot_capture=True)
    off=Event('dynamic rain','Hydro','burst',{'atk':1},1)
    snapshot=Event('Pyronado','Pyro','burst',{'atk':1},1,True)
    assert not eligible(effect,roster['Xingqiu'],off,'Sucrose')
    assert eligible(effect,roster['Sucrose'],off,'Sucrose')
    assert eligible(effect,roster['Xiangling'],snapshot,'Sucrose')
    instant=Event('instant skill','Hydro','skill',{'atk':1},1,active_at_cast=True)
    assert eligible(effect,roster['Xingqiu'],instant,'Sucrose')


def test_single_switch_recipient_and_refinement(roster):
    party=[roster[k] for k in ['Barbara','Xiangling','Xingqiu','Sucrose']]
    effect=next(e for e in effects_for(roster['Barbara'],party,stats(roster),'Sucrose','Pyro') if e.id=='ttds')
    assert effect.magnitude==pytest.approx(.48)
    assert effect.recipient=='Sucrose'
    assert eligible(effect,roster['Sucrose'],Event('hit','Anemo','skill',{'atk':1},1),'Sucrose')
    assert not eligible(effect,roster['Xiangling'],Event('hit','Pyro','burst',{'atk':1},1,True),'Sucrose')


def test_atk_buff_does_not_improve_hp_or_def_scaling(roster):
    effect=Effect('atk','ATK buff','Bennett','party','atk_flat',1000,12)
    c=roster['Neuvillette']; v=c.stats['values']
    hp_hit=Event('HP hit','Hydro','charged',{'hp':.1},1)
    assert event_damage(c,hp_hit,v,[effect],c.key)==event_damage(c,hp_hit,v,[],c.key)
    def_hit=Event('DEF hit','Geo','skill',{'def':2},1)
    assert event_damage(c,def_hit,v,[effect],c.key)==event_damage(c,def_hit,v,[],c.key)
    atk_hit=Event('ATK hit','Pyro','skill',{'atk':2},1)
    assert event_damage(c,atk_hit,v,[effect],c.key)>event_damage(c,atk_hit,v,[],c.key)


def test_bennett_c1_c5_c6_and_base_atk(roster):
    c0=roster['Bennett'].model_copy(update={'constellation':0})
    c6=roster['Bennett']
    assert talent_level(c0,'burst')[0]==10
    assert talent_level(c6,'burst')[0]==13
    party=[roster['Xiangling'],roster['Xingqiu'],roster['Sucrose'],c0]
    e0=next(e for e in effects_for(c0,party,stats(roster),'Sucrose','Pyro') if e.id=='bennett_atk')
    e6=next(e for e in effects_for(c6,party,stats(roster),'Sucrose','Pyro') if e.id=='bennett_atk')
    assert e0.magnitude==pytest.approx(c0.stats['values']['base_atk']*1.008)
    assert e6.magnitude==pytest.approx(c6.stats['values']['base_atk']*1.39)
    assert e6.magnitude>e0.magnitude
    # Artifact ATK does not increase Bennett's buff base.
    enhanced=c6.model_copy(deep=True)
    enhanced.equipment['artifacts'][0]['substats'].append({'key':'atk_','value':50})
    enhanced.stats=baseline_stats(enhanced)
    changed=stats(roster)|{'Bennett':enhanced.stats}
    assert next(e for e in effects_for(enhanced,party,changed,'Sucrose','Pyro') if e.id=='bennett_atk').magnitude==e6.magnitude
    above10=c6.model_copy(update={'talents':[1,1,12]})
    assert talent_level(above10,'burst')[0]==12
    assert 'ambiguous' in talent_level(above10,'burst')[1]


def test_element_specific_buff_and_no_automatic_double_swirl(roster):
    party=[roster[k] for k in ['Xiangling','Xingqiu','Sucrose','KaedeharaKazuha']]
    buffs=effects_for(roster['KaedeharaKazuha'],party,stats(roster),'Sucrose','Pyro')
    bonus=next(e for e in buffs if e.id=='kazuha_a4')
    assert bonus.element=='Pyro'
    assert eligible(bonus,roster['Xiangling'],Event('p','Pyro','burst',{'atk':1},1),'Sucrose')
    assert not eligible(bonus,roster['Xingqiu'],Event('h','Hydro','burst',{'atk':1},1),'Sucrose')


def test_nahida_em_cap_and_active_target(roster):
    party=[roster[k] for k in ['Xiangling','Xingqiu','Sucrose','Nahida']]
    data=copy.deepcopy(stats(roster)); data['Sucrose']['values']['em']=2000
    buff=next(e for e in effects_for(roster['Nahida'],party,data,'Sucrose','Pyro') if e.id=='nahida_em')
    assert buff.magnitude==250
    off=Event('karma','Dendro','skill',{'em':2},1)
    assert not eligible(buff,roster['Nahida'],off,'Sucrose')
    assert eligible(buff,roster['Sucrose'],off,'Sucrose')


def test_nonstacking_noblesse_and_vv(roster):
    party=[roster[k] for k in ['Bennett','Diona','Sucrose','KaedeharaKazuha']]
    effects=collect_effects(party,stats(roster),'Sucrose','Pyro')
    assert sum(e.id=='noblesse' for e in effects)==1
    assert sum(e.id=='vv' for e in effects)==1


def test_icd_timer_and_hit_counter_independence():
    assert filter_icd([0,.1,.2,.3,2.6],3,2.5)==[0,.3,2.6]
    assert filter_icd([0,1,2,3],1,0)==[0,1,2,3]
    assert filter_icd([0,1],None,None) is None


def test_hits_not_applications_c6_and_unknown_hydro(roster):
    x0=roster['Xingqiu'].model_copy(update={'constellation':0})
    c0=application_analysis(x0,{'Pyro'},True,True,'Pyro')
    c6=application_analysis(roster['Xingqiu'],{'Pyro'},True,True,'Pyro')
    assert c0['sources'][0]['hits']>c0['applications']
    assert c6['applications']>c0['applications']
    slow=application_analysis(roster['Barbara'],{'Pyro'},True,True,'Pyro')
    assert slow['applications'] is None
    assert 'unknown' in ' '.join(slow['limitations'])
    no_normals=application_analysis(roster['Xingqiu'],{'Pyro'},False,True,'Pyro')
    assert no_normals['applications']==0


def test_refreshing_xingqiu_c2_requires_trigger(roster):
    party=[roster[k] for k in ['Neuvillette','Xingqiu','Sucrose','Bennett']]
    assert not any(e.id=='xingqiu_c2' for e in effects_for(roster['Xingqiu'],party,stats(roster),'Neuvillette','Hydro'))
    assert next(e for e in effects_for(roster['Xingqiu'],party,stats(roster),'Sucrose','Hydro') if e.id=='xingqiu_c2').duration==15


def test_shield_formula_and_shields_do_not_stack(roster):
    z=roster['Zhongli']; active=roster['Sucrose']
    shield=defense_for(z,active,stats(roster))
    expected=(talent_param(z,'skill','param6')*z.stats['values']['hp']+talent_param(z,'skill','param5'))*1.5
    assert shield['shield']==pytest.approx(expected,abs=.1)
    weak=roster['Diona'].model_copy(update={'constellation':0,'talents':[1,1,1]})
    weak_def=defensive_increment(weak,[z,roster['Xiangling'],roster['Xingqiu']],active,stats(roster))
    assert weak_def['existing_shield']>=weak_def['shield']
    assert weak_def['increment_score']<weak_def['shield']


def test_external_healing_restriction_is_recognized(roster):
    active=roster['Neuvillette'].model_copy(update={'key':'Arlecchino','name':'Arlecchino'})
    data=stats(roster)|{'Arlecchino':active.stats}
    heal=defense_for(roster['Barbara'],active,data)
    assert heal['healing_blocked']
    assert heal['healing']==0
    assert any('cannot receive' in text for text in heal['details'])
    shield=defense_for(roster['Zhongli'],active,data)
    assert shield['shield']>0


def test_defense_and_damage_goals_change_order_and_use_buffs(roster):
    owned=list(roster.values()); core=owned[:3]
    damage=recommend(core,owned,Mode.damage)
    defensive=recommend(core,owned,Mode.survivability)
    assert damage['results'][0]['character']['key']=='Bennett'
    assert defensive['results'][0]['character']['key']=='Zhongli'
    bennett=damage['results'][0]['damage_estimate']
    assert sum(c['delta'] for c in bennett['core_comparison'])>bennett['personal']
    assert damage['team']==defensive['team']


def test_missing_equipment_is_not_assumed_ideal_or_zero(roster):
    bad=roster['Zhongli'].model_copy(deep=True); bad.equipment['weapons']=[]; bad.weapon_level=None
    bad.stats=baseline_stats(bad)
    assert not bad.stats['complete']
    assert bad.stats['values']['atk'] is None
    owned=list(roster.values())+[bad.model_copy(update={'key':'FutureHero','name':'FutureHero','roles':[]})]
    response=recommend(owned[:3],owned,Mode.damage)
    missing=next(row for row in response['results'] if row['character']['key']=='FutureHero')
    assert missing['score'] is None
    assert missing['damage_estimate']['gain'] is None
    assert missing['confidence'].startswith('Low')


def test_resistance_and_defense_reference_formulas():
    assert resistance_multiplier(.1)==.9
    assert resistance_multiplier(-.2)==1.1
    assert resistance_multiplier(.8)==pytest.approx(1/4.2)
    assert defense_multiplier(90)==.5
    assert defense_multiplier(90,reduction=.3,ignore=.6)==pytest.approx(1/(1+.7*.4))


def test_mitigation_uptime_and_unknown_core_defense(roster):
    active=roster['Sucrose']; xq=roster['Xingqiu'].model_copy(deep=True)
    xq.constellation=0
    c0=defense_for(xq,active,stats(roster))
    xq.constellation=2
    c2=defense_for(xq,active,stats(roster))
    assert c0['damage_reduction_coverage']==.75
    assert c2['damage_reduction_coverage']==.9
    unknown=active.model_copy(update={'key':'FutureHero','name':'Unknown'})
    records=stats(roster)|{'FutureHero':active.stats}
    result=defensive_increment(roster['Zhongli'],[unknown],active,records)
    assert result['increment_score'] is None
    assert result['existing_shield'] is None


def test_api_profile_provenance_and_setup_validation():
    record=client.get('/api/data/characters/Bennett').json()
    assert record['profile']['abilities']
    assert all(a['source']['verified_on']=='2026-10-12' for a in record['profile']['abilities'])
    assert client.get('/api/data').json()['profile_count']==24
    assert client.post('/api/recommendations',json={'team':['Xiangling','Xingqiu','Sucrose'],'driver':'Unowned'}).status_code==422
    data=client.post('/api/recommendations',json={'team':['Xiangling','Xingqiu','Sucrose'],'driver':'Xiangling','swirl_element':'Hydro'}).json()
    assert data['context']['driver']=='Xiangling'
    assert data['context']['swirl_element']=='Hydro'
    assert all(a.source.url.startswith('https://') for p in PROFILES.values() for a in p.abilities)
