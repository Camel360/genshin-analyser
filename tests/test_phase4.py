"""Synthetic independently computed reference cases for advanced mechanics."""
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from backend.account import build_characters
from backend.catalog import load_characters
from backend.damage import Event, event_damage, events_for, modeled_damage
from backend.effects import collect_effects, effects_for, eligible
from backend.equipment import contextual_stats
from backend.good import parse_good
from backend.main import app
from backend.mechanics import PROFILES, VERSION
from backend.models import CombatConditions, Mode
from backend.reactions import application_analysis
from backend.reaction_reference import gauge_pairs, reaction_event, references_for
from backend.recommendations import recommend
from backend.stats import baseline_stats, talent_param
from backend.survival import defense_for, defensive_increment

@pytest.fixture
def roster():
    raw=json.loads(Path('tests/fixtures/synthetic-good-v3.json').read_text(encoding='utf-8'))
    for key,weapon in [('Yelan','FavoniusWarbow'),('KukiShinobu','IronSting'),('Beidou','PrototypeArchaic'),('SangonomiyaKokomi','PrototypeAmber'),('Noelle','Whiteblind')]:
        raw['characters'].append(dict(key=key,level=90,ascension=6,constellation=0,talent=dict(auto=8,skill=8,burst=8)))
        raw['weapons'].append(dict(key=weapon,level=90,ascension=6,refinement=1,location=key))
        for slot,stat in [('flower','hp'),('plume','atk'),('sands','eleMas'),('goblet','hp_'),('circlet','heal_')]:
            raw['artifacts'].append(dict(setKey='GladiatorsFinale',slotKey=slot,level=20,rarity=5,mainStatKey=stat,substats=[],location=key))
    return {c.key:c for c in build_characters(parse_good(json.dumps(raw).encode()))}

def records(roster): return {k:c.stats for k,c in roster.items()}

def test_new_profiles_are_typed_and_known_builds(roster):
    assert VERSION=='support-expansion-v2'
    assert len(PROFILES)==24
    for key in ['Yelan','KukiShinobu','Beidou','SangonomiyaKokomi']:
        assert roster[key].stats['complete']
        assert PROFILES[key].source.status=='reviewed'
        assert PROFILES[key].applications

def test_yelan_party_diversity_and_constellation_casts(roster):
    y=roster['Yelan']; data=records(roster); before=copy.deepcopy(data)
    party=[y,roster['Xiangling'],roster['Sucrose'],roster['Fischl']]
    context=contextual_stats(party,data,{})
    assert context[y.key]['values']['hp']==pytest.approx(y.stats['values']['hp']+.3*y.stats['values']['base_hp'])
    assert data==before
    y.constellation=1
    assert next(e for e in events_for(y,'Sucrose',True,True)[0] if e.name=='Lingering Lifeline').count==2
    y.constellation=2
    assert next(e for e in events_for(y,'Sucrose',True,True)[0] if 'C2 arrows' in e.name).scaling=={'hp':.14}
    assert application_analysis(y,{'Pyro'},True,True,None)['applications']==18

def test_yelan_ramp_is_dynamic_active_only(roster):
    y=roster['Yelan']; actor=roster['Xiangling']; data=records(roster)
    ramp=next(e for e in effects_for(y,[y,actor],data,actor.key,None) if e.id=='yelan_a4')
    event=Event('reference','Pyro','burst',{'atk':1},1,snapshot=True,duration=10)
    v=actor.stats['values']
    assert not eligible(ramp,actor,event,'Sucrose')
    start=event_damage(actor,event,v,[ramp],actor.key,time=0)
    late=event_damage(actor,event,v,[ramp],actor.key,time=10)
    base_bonus=v['damage_bonus']['Pyro']+v['kind_bonus']['burst']
    if v['weapon_key']=='TheCatch': base_bonus+=.16+.04*(actor.refinement-1)
    assert late/start==pytest.approx((1+base_bonus+.36)/(1+base_bonus+.01))

def test_kuki_healing_em_low_hp_and_c2(roster):
    k=roster['KukiShinobu']; active=roster['Sucrose']; data=records(roster); v=k.stats['values']
    tick=v['hp']*talent_param(k,'skill','param2')+talent_param(k,'skill','param3')+.75*v['em']
    high=defense_for(k,active,data)
    assert high['healing']==pytest.approx(tick*8*(1+v['healing_bonus']),abs=.1)
    low=defense_for(k,active,data,{'hp_fraction':.5})
    assert low['healing']==pytest.approx(tick*8*(1+v['healing_bonus']+.15),abs=.1)
    k.constellation=2
    assert defense_for(k,active,data)['healing']/high['healing']==pytest.approx(1.25,abs=.001)
    assert application_analysis(k,{'Dendro'},True,True,None)['sources'][0]['hits']==11
    assert next(e for e in events_for(k,active.key,True,True,{'hp_fraction':.5})[0] if e.kind=='burst').count==12

def test_beidou_trigger_distinguishes_raiden_from_yelan(roster):
    b=roster['Beidou']; y=roster['Yelan']
    assert not any(e.name=='Stormbreaker discharges' for e in events_for(b,'RaidenShogun',True,True)[0])
    assert any(e.name=='Exquisite Throw' for e in events_for(y,'RaidenShogun',True,True)[0])
    assert application_analysis(b,{'Hydro'},True,True,None,'RaidenShogun')['applications']==0
    assert application_analysis(b,{'Hydro'},True,True,None,'Sucrose')['applications']>0

def test_beidou_shield_counter_and_additive_reduction(roster):
    b=roster['Beidou']; active=roster['Sucrose']; x=roster['Xingqiu']; data=records(roster)
    b.constellation=1
    assert defense_for(b,active,data)['shield']==pytest.approx(.16*b.stats['values']['hp'],abs=.1)
    tap=events_for(b,active.key,True,True)[0][0]
    counter=events_for(b,active.key,True,True,{'counter_charges':2})[0][0]
    assert counter.scaling['atk']-tap.scaling['atk']==pytest.approx(2*talent_param(b,'skill','param4'))
    result=defensive_increment(b,[x],active,data)
    drx=defense_for(x,active,data)['damage_reduction']; drb=talent_param(b,'burst','param3')
    mitigation=active.stats['values']['hp']*.75*(1/(1-drx-drb)-1/(1-drx))
    assert result['increment_score']==pytest.approx(.75*.16*b.stats['values']['hp']+mitigation,abs=1)

def test_kokomi_healing_and_negative_crit(roster):
    k=roster['SangonomiyaKokomi']; v=k.stats['values']
    assert v['crit_rate']==pytest.approx(-.95)
    assert v['healing_bonus']==pytest.approx(.359+.25)
    assert application_analysis(k,{'Pyro'},True,True,None)['applications']==6
    event=Event('reference','Hydro','burst',{'hp':1},1)
    damage=event_damage(k,event,v,[],k.key)
    assert damage==pytest.approx(v['hp']*(1+v['damage_bonus']['Hydro']+v['kind_bonus']['burst'])*.5*.9)

def test_existing_passives_and_noelle_c6(roster):
    z=roster['Zhongli']
    assert events_for(z,'Sucrose',True,True)[0][0].scaling['hp']==.33
    n=roster['Noelle']; data=records(roster); n.constellation=5
    low=modeled_damage(n,data,[],n.key,True,True)['total']; n.constellation=6
    assert modeled_damage(n,data,[],n.key,True,True)['total']>low
    assert sum(e.count for e in events_for(n,n.key,True,True)[0] if e.kind=='normal')==16

def test_neuvillette_confirmed_stacks_and_hp(roster):
    c=roster['Neuvillette']; c.constellation=0
    event=Event('reference','Hydro','charged',{'hp':1},1)
    v=c.stats['values']
    zero=event_damage(c,event,v,[],c.key,conditions={'hp_fraction':.3,'draconic_stacks':0})
    three=event_damage(c,event,v,[],c.key,conditions={'hp_fraction':.3,'draconic_stacks':3})
    assert three/zero==pytest.approx(1.6)
    c.constellation=1
    assert event_damage(c,event,v,[],c.key,conditions={'hp_fraction':.3})/zero==pytest.approx(1.1)
    c.constellation=2
    two=event_damage(c,event,v,[],c.key,conditions={'hp_fraction':.3,'draconic_stacks':2})
    expected=1.6*(1+min(1,v['crit_rate'])*(v['crit_damage']+.42))/(1+min(1,v['crit_rate'])*v['crit_damage'])
    assert two/zero==pytest.approx(expected)

def test_nahida_a4_is_specific_and_capped(roster):
    n=roster['Nahida']; v=copy.deepcopy(n.stats['values']); v['em']=1200
    karma=Event('Tri-Karma Purification','Dendro','skill',{'atk':1},1)
    other=Event('Other skill','Dendro','skill',{'atk':1},1)
    bonus=v['damage_bonus']['Dendro']+v['kind_bonus']['skill']
    expected=(1+bonus+.8)/(1+bonus)*(1+min(1,v['crit_rate']+.24)*v['crit_damage'])/(1+v['crit_rate']*v['crit_damage'])
    assert event_damage(n,karma,v,[],n.key)/event_damage(n,other,v,[],n.key)==pytest.approx(expected)

def test_conditional_equipment_is_explicit_and_never_mutates(roster):
    c=roster['Nahida']; data=records(roster); data[c.key]['values']['sets']={'GildedDreams':4,'MarechausseeHunter':4}
    party=[c,roster['Xiangling'],roster['Xingqiu'],roster['Sucrose']]
    before=copy.deepcopy(data)
    default=contextual_stats(party,data,{})
    enabled=contextual_stats(party,data,{'equipment_triggers':True,'marechaussee_stacks':3})
    assert default[c.key]['values']['em']==data[c.key]['values']['em']
    assert enabled[c.key]['values']['em']==data[c.key]['values']['em']+150
    assert enabled[c.key]['values']['crit_rate']==pytest.approx(data[c.key]['values']['crit_rate']+.36)
    assert data==before

def test_equipment_scopes_and_nonstacking_shield_strength(roster):
    c=roster['KukiShinobu']; party=[c,roster['Zhongli'],roster['Sucrose']]; data=records(roster)
    data[c.key]['values']['sets']={'TenacityOfTheMillelith':4}
    effects=collect_effects(party,data,'Sucrose',None,{'equipment_triggers':True})
    z=roster['Zhongli']; active=roster['Sucrose']
    assert defense_for(z,active,data,effects=effects)['shield']/defense_for(z,active,data)['shield']==pytest.approx(1.3,abs=.001)
    assert not any(e.id.startswith('tenacity') for e in collect_effects(party,data,'Sucrose',None))

def test_pinned_weapon_hp_and_atk_passives(roster):
    c=roster['KukiShinobu'].model_copy(deep=True); c.refinement=5
    w=c.equipment['weapons'][0]; w['key']='PrimordialJadeCutter'; w['refinement']=5
    jade=baseline_stats(c)
    assert jade['complete']
    assert any('baseline' in s.lower() for s in jade['notes'])
    # Level-90 R5 HP passive: +40% base HP, R5 ATK conversion: 2.4% final HP.
    base=c.stats['values']['base_hp']
    assert jade['values']['hp']==pytest.approx(c.stats['values']['hp']+.4*base)

def test_gauge_tax_direction_and_no_excess_aura(roster):
    stream=[{'name':'reference','gauge':1}]
    reverse=gauge_pairs(roster['Xiangling'],{'Hydro'},stream)[0]
    forward=gauge_pairs(roster['Yelan'],{'Pyro'},stream)[0]
    assert reverse['consumption']==.5 and reverse['remaining']==.3
    assert forward['consumption']==2 and forward['remaining']==0
    assert reverse['assumed_aura']==.8 and reverse['aura_lifetime']==9.5

def test_reaction_formulas_are_separate_and_higher_levels_unknown():
    assert reaction_event('Hyperbloom',90,0)==pytest.approx(3*1446.8535*.9)
    assert reaction_event('Hyperbloom',90,1000)==pytest.approx(3*1446.8535*(1+16/3)*.9)
    assert reaction_event('Overloaded',90,0)==pytest.approx(2.75*1446.8535*.9)
    assert reaction_event('Aggravate',90,0)==pytest.approx(1.15*1446.8535)
    assert reaction_event('Reverse Vaporize',90,0)==1.5
    assert reaction_event('Hyperbloom',100,1000)==pytest.approx(3*1674.8092*(1+16/3)*.9)
    assert reaction_event('Hyperbloom',101,1000) is None

def test_reaction_ownership_not_inferred_from_application_count(roster):
    k=roster['KukiShinobu']; data=records(roster)
    reaction=application_analysis(k,{'Dendro','Hydro'},True,True,None)
    ref=references_for(k,{'Dendro','Hydro'},data,[],'Sucrose',{},reaction['sources'])
    assert next(r for r in ref['event_references'] if r['reaction']=='Hyperbloom')['value']>0
    assert all('Not added to ranking' in r['note'] for r in ref['event_references'])
    assert 'does not establish' in ref['ownership_note']

@pytest.mark.parametrize('conditions',[{'hp_fraction':0},{'hp_fraction':'Infinity'},{'draconic_stacks':4},{'counter_charges':-1},{'marechaussee_stacks':'3'},{'equipment_triggers':'yes'}])
def test_invalid_conditions_rejected(conditions):
    response=TestClient(app).post('/api/recommendations',json={'team':['Xiangling','Xingqiu','Sucrose'],'conditions':conditions})
    assert response.status_code==422

def test_request_conditions_retained_and_account_untouched(roster):
    owned=list(roster.values()); core=[roster[k] for k in ['Xiangling','Xingqiu','Sucrose']]
    snapshot=copy.deepcopy([c.model_dump() for c in owned])
    result=recommend(core,owned,Mode.damage,conditions={'hp_fraction':.3,'equipment_triggers':True})
    assert result['coverage']['structured_profiles']==24
    assert result['conditions']['hp_fraction']==.3
    assert all(r['conditions']['equipment_triggers'] for r in result['results'])
    assert [c.model_dump() for c in owned]==snapshot
