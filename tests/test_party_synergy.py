import copy
import json
from pathlib import Path
import pytest
from backend.account import build_characters
from backend.catalog import metadata
from backend.good import parse_good
from backend.recommendations import recommend, choose_driver, calculation_conditions
from backend.models import Mode
from backend.effects import collect_effects
from backend.damage import Event,event_damage,modeled_damage
from backend.stats import baseline_stats


@pytest.fixture
def roster():
    raw=json.loads(Path('tests/fixtures/synthetic-good-v3.json').read_text())
    extras=['Skirk','Escoffier','Citlali','Vodyanitsa','Nefer','Lauma','Columbina','Neuvillette','Furina']
    weapons={'Sword':'FavoniusSword','Polearm':'FavoniusLance','Catalyst':'FavoniusCodex','Bow':'FavoniusWarbow','Claymore':'FavoniusGreatsword'}
    for key in extras:
        if any(c['key']==key for c in raw['characters']):continue
        raw['characters'].append(dict(key=key,level=90,ascension=6,constellation=2 if key in ['Citlali','Vodyanitsa'] else 0,talent=dict(auto=9,skill=9,burst=9)))
        raw['weapons'].append(dict(key='StarcallersWatch' if key=='Citlali' else weapons[metadata('characters',key)['weaponText']],level=90,ascension=6,refinement=1,location=key))
        raw['artifacts'] += [a|dict(location=key,setKey='ScrollOfTheHeroOfCinderCity' if key=='Citlali' else a['setKey']) for a in raw['artifacts'][:5]]
    return {c.key:c for c in build_characters(parse_good(json.dumps(raw).encode()))}


@pytest.mark.parametrize('mode',list(Mode))
def test_lunar_bloom_does_not_rank_pyro_as_a_compatible_fourth(mode,roster):
    core=[roster[k] for k in ['Nefer','Lauma','Columbina']]
    result=recommend(core,list(roster.values()),mode)
    keys=[r['character']['key'] for r in result['results']]
    assert keys.index('Nahida')<keys.index('Xiangling')
    row=next(r for r in result['results'] if r['character']['key']=='Xiangling')
    assert row['party_compatibility']['status']=='reaction conflict'
    assert row['context']['driver']=='Nefer'
    assert any('Verdant Dew' in text for text in row['drawbacks'])


@pytest.mark.parametrize('mode',list(Mode))
def test_skirk_core_keeps_driver_and_off_element_tradeoffs_out_of_top_group(mode,roster):
    core=[roster[k] for k in ['Skirk','Furina','Escoffier']]
    before=copy.deepcopy([c.model_dump() for c in roster.values()])
    result=recommend(core,list(roster.values()),mode)
    rows={r['character']['key']:r for r in result['results']}
    assert all(r['context']['driver']=='Skirk' for r in rows.values())
    assert rows['Citlali']['party_compatibility']['priority']==0
    assert rows['Vodyanitsa']['party_compatibility']['priority']==0
    for key in ['Nahida','Xiangling','RaidenShogun','Fischl','Neuvillette']:
        assert rows[key]['party_compatibility']['priority']>0
    keys=[r['character']['key'] for r in result['results']]
    assert keys.index('Citlali')<keys.index('Neuvillette')
    assert keys.index('Vodyanitsa')<keys.index('Xiangling')
    assert [c.model_dump() for c in roster.values()]==before


def test_escoffier_threshold_and_crit_scope_are_calculated(roster):
    e=roster['Escoffier'];e.constellation=1
    party=[roster[k] for k in ['Skirk','Furina','Escoffier','Citlali']]
    stats={c.key:c.stats for c in party}
    buffs=collect_effects(party,stats,'Skirk',None)
    assert [(b.element,b.magnitude) for b in buffs if b.id.startswith('escoffier_shred')]==[('Hydro',.55),('Cryo',.55)]
    assert next(b for b in buffs if b.id=='escoffier_c1').element=='Cryo'
    party[-1]=roster['Nahida'];stats['Nahida']=roster['Nahida'].stats
    buffs=collect_effects(party,stats,'Skirk',None)
    assert next(b for b in buffs if b.id=='escoffier_shred').magnitude==.15
    assert not any(b.id=='escoffier_c1' for b in buffs)


def test_citlali_actual_signature_c2_scroll_and_confirmed_trigger_scope(roster):
    c=roster['Citlali'];v=c.stats['values']
    assert c.stats['complete'] and not c.stats['unknown']
    c0=c.model_copy(update={'constellation':0});base=baseline_stats(c0)['values']
    assert v['em']-base['em']==125
    party=[roster[k] for k in ['Skirk','Furina','Escoffier','Citlali']];stats={m.key:m.stats for m in party}
    conditions=dict(citlali_frozen_or_melt=True,citlali_skill_cast=True,citlali_shield_active=True,
        starcaller_shield_created=True,scroll_reaction_elements=['Hydro','Cryo'],scroll_nightsoul=True)
    effects=collect_effects(party,stats,'Skirk',None,conditions)
    assert next(e for e in effects if e.id=='citlali_shred').magnitude==.4
    assert not any(e.stat=='res_shred' and e.caster==c.key and e.element=='Cryo' for e in effects)
    assert next(e for e in effects if e.id=='starcaller').magnitude==.28
    assert sum(e.magnitude for e in effects if e.id.startswith('scroll') and e.element=='Cryo')==pytest.approx(.4)
    assert next(e for e in effects if e.id=='citlali_c1_add').max_procs==10
    assert not any(e.id=='starcaller' for e in collect_effects(party,stats,'Skirk',None,{}))


def test_skirk_stacks_require_confirmed_actual_teammates(roster):
    c=roster['Skirk'];party=[roster[k] for k in ['Skirk','Furina','Escoffier','Citlali']]
    event=Event('one','Cryo','normal',{'atk':1},1)
    base=event_damage(c,event,c.stats['values'],[],c.key)
    conditions=calculation_conditions(party,{'skirk_crossing_sources':['Furina','Escoffier','Citlali']})
    assert event_damage(c,event,c.stats['values'],[],c.key,conditions=conditions)/base==pytest.approx(1.7)
    conditions=calculation_conditions(party,{'skirk_crossing_sources':['Furina','Escoffier','Nahida']})
    assert event_damage(c,event,c.stats['values'],[],c.key,conditions=conditions)/base==pytest.approx(1.2)
    assert calculation_conditions(party,{})['_skill_level_bonus']==1
    assert calculation_conditions(party[:-1]+[roster['Nahida']],{})['_skill_level_bonus']==0


def test_vodyanitsa_c2_is_time_bounded_and_vortex_changes_buff(roster):
    party=[roster[k] for k in ['Skirk','Furina','Escoffier','Vodyanitsa']];stats={c.key:c.stats for c in party}
    effects=collect_effects(party,stats,'Skirk',None,{'vodyanitsa_horn_hit':True})
    assert next(e for e in effects if e.id=='vodyanitsa_c2').duration==5
    assert next(e for e in effects if e.id=='vodyanitsa_shred').magnitude==pytest.approx(.285)
    effects=collect_effects(party,stats,'Skirk',None,{'vodyanitsa_horn_hit':True,'vodyanitsa_vortex_state':True})
    assert not any(e.id=='vodyanitsa_c2' for e in effects)


def test_skirk_burst_only_is_explicit_and_not_silently_assigned_zero(roster):
    core=[roster[k] for k in ['Skirk','Furina','Escoffier']]
    assert choose_driver(core,roster['Neuvillette'],conditions={'skirk_playstyle':'burst_only'})=='Neuvillette'
    stats={c.key:c.stats for c in core}
    result=modeled_damage(roster['Skirk'],stats,[],'Neuvillette',True,True,{'skirk_playstyle':'burst_only'})
    assert result['total'] is None and 'burst-only' in result['missing'][0]


def test_azurelight_finale_and_c2_use_their_actual_conditions(roster):
    c=roster['Skirk'];values=copy.deepcopy(c.stats['values'])
    event=Event('Seven-Phase hit','Cryo','normal',{'atk':1},1)
    values['weapon_key']='Azurelight';values['sets']={'FinaleOfTheDeepGalleries':4}
    plain=values|{'weapon_key':'FavoniusSword','sets':{}}
    actual=event_damage(c,event,values,[],c.key,time=0)
    expected=(values['atk']+.48*values['base_atk'])*(1+values['damage_bonus']['Cryo']+values['kind_bonus']['normal']+.6)*(1+values['crit_rate']*(values['crit_damage']+.4))*.5*.9
    assert actual==pytest.approx(expected)
    assert actual>event_damage(c,event,plain,[],c.key)
    assert event_damage(c,event,values,[],c.key,time=12)<actual
    c.constellation=2
    assert event_damage(c,event,values,[],c.key,conditions={'skirk_special_burst_used':True})>actual


def test_symphonist_off_field_atk_does_not_apply_to_instant_cast(roster):
    c=roster['Escoffier'];v=copy.deepcopy(c.stats['values']);v['weapon_key']='SymphonistOfScents'
    plain=v|{'weapon_key':'FavoniusLance'}
    cast=Event('cast','Cryo','skill',{'atk':1},1,active_at_cast=True)
    tick=Event('tick','Cryo','skill',{'atk':1},1)
    assert event_damage(c,cast,v,[],'Skirk')==event_damage(c,cast,plain,[],'Skirk')
    assert event_damage(c,tick,v,[],'Skirk')>event_damage(c,tick,plain,[],'Skirk')
    assert event_damage(c,tick,v,[],c.key)==event_damage(c,tick,plain,[],c.key)


def test_citlali_initial_blades_are_not_applied_to_all_twenty_one_skirk_hits(roster):
    party=[roster[k] for k in ['Skirk','Furina','Escoffier','Citlali']];stats={c.key:c.stats for c in party}
    c=roster['Skirk'];conditions={'citlali_skill_cast':True}
    effects=[e for e in collect_effects(party,stats,c.key,None,conditions) if e.id=='citlali_c1_add']
    before=modeled_damage(c,stats,[],c.key,True,True,conditions)['total']
    after=modeled_damage(c,stats,effects,c.key,True,True,conditions)['total']
    one=event_damage(c,Event('one additive hit','Cryo','normal',{},1),stats[c.key]['values'],effects,c.key)
    assert after-before==pytest.approx(10*one,abs=1)


def test_pyro_setup_cast_is_not_confused_with_sustained_pyronado(roster):
    from backend.party_synergy import assess_party
    core=[roster[k] for k in ['Nefer','Lauma','Columbina']]
    assert assess_party(core,roster['Bennett'],'Nefer')['priority']==1
    assert assess_party(core,roster['Xiangling'],'Nefer')['priority']==2


def test_complete_citlali_build_has_numeric_shield_and_vody_heal_stays_unknown(roster):
    from backend.survival import defense_for
    party=[roster[k] for k in ['Skirk','Furina','Escoffier','Citlali','Vodyanitsa']];stats={c.key:c.stats for c in party}
    shield=defense_for(roster['Citlali'],roster['Skirk'],stats)
    assert shield['shield']>0 and shield['unknown']==[]
    song=defense_for(roster['Vodyanitsa'],roster['Skirk'],stats)
    assert song['healing'] is None and 'timing/uptime' in song['unknown'][0]
