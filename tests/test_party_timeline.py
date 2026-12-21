"""Synthetic behavior and literal numerical checks, not full-roster certification."""
import copy
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.synthetic import reference_party
from backend.party_timeline import PartyTimeline,PartyPlan,KEYS,SPEC
from backend.timeline_resources import TimedPool


def build(key,cons=0):
    c=reference_party([key])[0];c.constellation=cons
    c.stats['values'].update(atk=1000,base_atk=1000,atk_percent=0,hp=20000,base_hp=10000,em=800,crit_rate=0,crit_damage=.5,er=1,weapon_key='BeginnersProtector',sets={})
    c.stats['values']['damage_bonus']={el:0 for el in ['Pyro','Hydro','Electro','Cryo','Dendro','Anemo','Geo','Physical']}
    c.stats['values']['kind_bonus']={kind:0 for kind in ['normal','charged','skill','burst']}
    return c


def event(actor,kind,ability='',frame=0,**kwargs):return dict(actor=actor,kind=kind,ability=ability,frame=frame,**kwargs)
def timeline(party,events,end=1200,**kwargs):
    return PartyTimeline(party,dict(team=[c.key for c in party],initial_active=party[0].key,events=events,end_frame=end,**kwargs))


def test_pool_has_independent_expiry_consumption_and_refresh():
    pool=TimedPool(4);assert pool.add(2,0,100,'a')==2
    pool.add(2,50,100,'b');assert pool.live(100)==2
    assert pool.consume(1,100) and pool.live(100)==1
    pool.add(1,110,100,'b',True);assert pool.live(151)==2
    pool.clear('b');assert pool.live(151)==0


@pytest.mark.parametrize('key',sorted(KEYS))
def test_every_requested_character_has_server_bound_params_and_read_only_endpoint(key):
    client=TestClient(app);before=client.get('/api/account').json()
    body=dict(team=[key],initial_active=key,synthetic_reference=True,events=[event(key,'contact','normal1')])
    response=client.post('/api/rotations/party',json=body)
    assert response.status_code==200,response.text
    assert response.json()['events'][0]['damage']>0
    assert client.post('/api/rotations/party',json=body|{'atk':999999}).status_code==422
    assert client.get('/api/account').json()==before


@pytest.mark.parametrize('key',sorted(KEYS))
@pytest.mark.parametrize('cons',[0,6])
def test_all_bound_talent_parameters_exist_at_c0_and_c6(key,cons):
    c=build(key,cons);runner=timeline([c],[])
    for name,attack in SPEC['characters'][key]['attacks'].items():
        for param in attack['params'].values():assert runner.param(c,attack['slot'],param)>=0,(key,name,param)


def test_nefer_two_skill_charges_and_performance_dew_gate():
    c=build('Nefer');runner=timeline([c],[event(c.key,'cast','skill'),event(c.key,'cast','skill',1),event(c.key,'cast','skill',2),event(c.key,'cast','performance',3)])
    result=runner.run()
    assert len([e for e in result['log'] if e['kind']=='cast'])==2
    assert len([e for e in result['log'] if e['kind']=='rejected'])==2


def test_nefer_c6_replaces_second_personal_hit_instead_of_double_counting():
    c=build('Nefer',6)
    events=[event(c.key,'cast','skill'),event(c.key,'dew',amount=1,frame=1),event(c.key,'cast','performance',2),event(c.key,'contact','phantasm2',3)]
    result=timeline([c],events).run();hits=result['events']
    assert [h['pipeline'] for h in hits]==['Lunar-Bloom']
    assert [h['ability'] for h in hits]==['phantasm2']
    # Extra C6 hit is unavailable until all five original performance contacts finish.
    # C2 grants two veils; Nascent Gleam does not activate the veil multiplier.
    assert hits[0]['damage']==pytest.approx((.85+.6)*800*(1+.14)*(1+6*800/2800)*1.05)


def test_lauma_hold_consumes_shared_dew_and_burst_converts_moon_song_once():
    c=build('Lauma')
    events=[event(c.key,'dew',amount=3),event(c.key,'cast','hold',1),event(c.key,'cast','burst',2)]
    runner=timeline([c],events,initial_energy={c.key:60},end=100)
    result=runner.run()
    assert result['verdant_dew']==0 and result['pale_hymn']==36
    runner.convert_song(c);assert runner.pale.live(100)==36


def test_lauma_hymn_shared_pool_consumes_one_per_target_and_excludes_own_c6():
    c=build('Lauma',6)
    runner=timeline([c],[event(c.key,'cast','skill'),event(c.key,'cast','burst',1),event(c.key,'contact','sanctuary',2,targets=['a','b'])],initial_energy={c.key:60},end=30)
    result=runner.run()
    # Ordinary Sanctuary does not consume Hymn; its C6 attack generates two stacks once.
    assert result['pale_hymn']==20
    assert len([h for h in result['events'] if h['ability']=='lauma_c6'])==2


def test_pale_hymn_expires_independently():
    c=build('Lauma');runner=timeline([c],[event(c.key,'cast','burst')],initial_energy={c.key:60},end=901)
    assert runner.run()['pale_hymn']==0


def test_columbina_cleanse_requires_dew_and_has_three_contact_budget():
    c=build('Columbina')
    events=[event(c.key,'dew',amount=1),event(c.key,'cast','cleanse',1)]+[event(c.key,'contact','cleanse',f) for f in [2,3,4,5]]
    result=timeline([c],events).run()
    assert len(result['events'])==3 and result['verdant_dew']==0
    assert any(e['kind']=='rejected' for e in result['log'])


def test_nahida_mark_is_applied_after_initial_damage_and_tri_karma_is_dynamic():
    c=build('Nahida')
    runner=timeline([c],[event(c.key,'cast','skill'),event(c.key,'contact','skill',1),event(c.key,'contact','tri_karma',2)])
    result=runner.run()
    assert result['events'][0]['damage']==pytest.approx(1000*1.6728*.5*.9)
    # 800 EM -> A4 60% DMG bonus and 18% CRIT Rate.
    assert result['events'][1]['damage']==pytest.approx((1000*1.7544+800*3.5088)*1.6*1.09*.5*.9)


def test_nahida_c1_counts_virtual_elements_without_requiring_them_in_party():
    c=build('Nahida',1);runner=timeline([c],[event(c.key,'cast','burst')],initial_energy={c.key:50},end=1);runner.run()
    assert runner.state[c.key]['tri_interval']==pytest.approx(2.0784)
    assert runner.state[c.key]['burst']==round(20.6848*60)


def test_mualani_collision_cooldown_momentum_and_surging_bite_hp_scaling():
    c=build('Mualani')
    events=[event(c.key,'cast','skill')]+[event(c.key,'collision',frame=f) for f in [1,43,85]]+[event(c.key,'contact','bite',90)]
    result=timeline([c],events,end=100).run()
    assert result['events'][0]['damage']==pytest.approx(20000*(.14756+3*.07378+.3689)*.5*.9)


def test_mualani_puffer_pickup_is_separate_from_generation_and_c4_energy():
    c=build('Mualani',4)
    events=[event(c.key,'cast','skill'),event(c.key,'collision',frame=1),event(c.key,'contact','bite',5),event(c.key,'puffer',frame=60)]
    runner=timeline([c],events,end=61);result=runner.run()
    assert result['energy'][c.key]==8 and runner.state[c.key]['puffers']==1


def test_mavuika_burst_uses_fighting_spirit_not_energy():
    c=build('Mavuika')
    denied=timeline([c],[event(c.key,'cast','burst')]).run()
    assert denied['resource_feasible'] is False and denied['rotation_feasible'] is None
    runner=timeline([c],[event(c.key,'cast','burst'),event(c.key,'contact','burst',1)],initial_fighting_spirit=100,end=2)
    result=runner.run()
    # Sunfell base + per-spirit coefficient; A4 .2 damage bonus (decays after cast).
    assert result['events'][0]['damage']==pytest.approx(1000*(7.5616+100*.0272)*(1+.2*(1-1/1200))*.5*.9)
    assert runner.state[c.key]['fighting_spirit']==0


def test_mavuika_shared_nightsoul_consumption_and_c1_efficiency():
    c=build('Mavuika',1);runner=timeline([c],[event(c.key,'cast','skill'),event(c.key,'nightsoul_spend',amount=80)],end=0)
    runner.run();assert runner.state[c.key]['fighting_spirit']==100


def test_sandrone_refined_tactics_accumulate_fractional_repairs():
    c=build('Sandrone');runner=timeline([c],[event(c.key,'decoding_change',amount=55),event(c.key,'decoding_change',amount=-5,frame=1),event(c.key,'decoding_change',amount=-5,frame=2)],end=3)
    runner.run();assert runner.state[c.key]['tactics'].live(3)==1


def test_sandrone_special_beam_excludes_ordinary_damage_and_defense():
    c=build('Sandrone');c.stats['values']['damage_bonus']['Cryo']=50
    events=[event(c.key,'polestar',amount=0),event(c.key,'cast','decoding'),event(c.key,'contact','beam',1)]
    result=timeline([c],events).run()
    assert result['events'][0]['pipeline']=='Stellar-Conduct'
    # A4 adds 80 EM at 1000 ATK; base-bonus passive is 7%.
    from backend.stats import talent_param
    coeff=talent_param(c,'auto','param6')
    assert result['events'][0]['damage']==pytest.approx(1000*coeff*1.07*(1+6*880/2880)*.9)


def test_odette_conduct_has_priority_and_coda_c1_is_a_separate_special_hit():
    c=build('Odette',1)
    events=[event(c.key,'polestar',amount=0),event(c.key,'stellar_swirl'),event(c.key,'cast','skill'),event(c.key,'cast','coda',1),event(c.key,'contact','coda_final',2)]
    result=timeline([c],events).run()
    assert len(result['events'])==2 and all(h['pipeline']=='Stellar-Conduct' for h in result['events'])
    assert result['events'][1]['damage']==pytest.approx(3000*1.07*(1+6*800/2800+.9)*.9)


def test_odette_off_field_splendor_transfers_at_one_second_boundaries():
    c=build('Odette',1);other=build('YaeMiko')
    runner=timeline([c,other],[event(c.key,'cast','skill'),event(other.key,'switch',frame=1)],end=121)
    runner.run();assert runner.state[c.key]['splendor'].live(121)==2
    assert runner.state[c.key]['shared_splendor']==4


def test_yae_sakura_levels_use_confirmed_adjacency_and_c6_def_ignore():
    c=build('YaeMiko',6)
    events=[event(c.key,'cast','skill',0,slot=1,neighbors=[2,3]),event(c.key,'cast','skill',1,slot=2,neighbors=[1,3]),event(c.key,'cast','skill',2,slot=3,neighbors=[1,2]),event(c.key,'contact','sakura',3,slot=1)]
    result=timeline([c],events).run()
    # Skill level 12, C2 Sakura level 4, A4 120% bonus, C6 60% DEF ignore.
    assert result['events'][0]['damage']==pytest.approx(1000*2.37*2.2*(190/(190+190*.4))*.9)


def test_yae_burst_destroys_summons_resets_charges_and_refunds_once_per_bolt():
    c=build('YaeMiko',1)
    events=[event(c.key,'cast','skill',0,slot=1),event(c.key,'cast','skill',1,slot=2),event(c.key,'cast','skill',2,slot=3),event(c.key,'cast','burst',3),event(c.key,'contact','thunderbolt',4,targets=['a','b'])]
    runner=timeline([c],events,initial_energy={c.key:90},end=5);result=runner.run()
    assert result['energy'][c.key]==8 and not runner.state[c.key]['sakura'] and runner.state[c.key]['charges']==3


def test_unresearched_application_does_not_certify_a_team_total():
    c=build('Nefer');result=timeline([c],[event(c.key,'contact','normal1')]).run()
    assert result['total'] is None and result['known_damage']>0 and result['missing']


def test_burst_contact_cannot_be_repeated_without_a_new_cast():
    c=build('Mavuika');result=timeline([c],[event(c.key,'cast','burst'),event(c.key,'contact','burst',1),event(c.key,'contact','burst',2)],initial_fighting_spirit=100).run()
    assert len(result['events'])==1 and result['resource_feasible'] is False and result['rotation_feasible'] is None


def test_nefer_c6_extra_requires_the_performance_to_finish():
    c=build('Nefer',6)
    events=[event(c.key,'cast','skill'),event(c.key,'dew',amount=1,frame=1),event(c.key,'cast','performance',2),event(c.key,'contact','c6_extra',3)]
    events += [event(c.key,'contact',name,frame=10+i) for i,name in enumerate(['phantasm1','phantasm2','shade1','shade2','shade3'])]
    events.append(event(c.key,'contact','c6_extra',20))
    result=timeline([c],events).run()
    assert [h['ability'] for h in result['events']].count('c6_extra')==1
    assert any(e['kind']=='rejected' and e['frame']==3 for e in result['log'])


def test_unknown_application_invalidates_later_target_aura():
    a=build('Nefer');b=build('Columbina')
    result=timeline([a,b],[event(a.key,'contact','normal1'),event(b.key,'switch',frame=1),event(b.key,'contact','normal1',2)]).run()
    assert result['total'] is None and result['aura_events']==[]


def test_nefer_c1_scales_all_converted_c6_performance_hits():
    c=build('Nefer',6)
    events=[event(c.key,'cast','skill'),event(c.key,'dew',amount=1,frame=1),event(c.key,'cast','performance',2)]
    events += [event(c.key,'contact',name,frame=10+i) for i,name in enumerate(['phantasm1','phantasm2','shade1','shade2','shade3'])]
    events.append(event(c.key,'contact','c6_extra',20))
    result=timeline([c],events).run();extra=next(hit for hit in result['events'] if hit['ability']=='c6_extra')
    assert extra['damage']==pytest.approx((1.2+.6)*800*1.14*(1+6*800/2800)*1.05)


def test_columbina_moonridge_dew_is_separate_and_used_after_regular_dew():
    col=build('Columbina');nefer=build('Nefer')
    events=[event(col.key,'cast','burst'),event(col.key,'lunar_bloom',frame=1),event(nefer.key,'switch',frame=2),event(nefer.key,'cast','skill',3),event(nefer.key,'cast','performance',4)]
    result=timeline([col,nefer],events,initial_energy={col.key:60},end=5).run()
    assert result['moonridge_dew']==0 and not any(e['kind']=='rejected' for e in result['log'])


def test_no_complete_total_from_incomplete_owned_build():
    c=build('Mavuika');c.stats['complete']=False
    result=timeline([c],[event(c.key,'cast','burst'),event(c.key,'contact','burst',1)],initial_fighting_spirit=200).run()
    assert result['total'] is None and not result['events']


def test_lauma_a4_skill_bonus_does_not_buff_normal_attacks():
    c=build('Lauma')
    from backend.stats import talent_param
    result=timeline([c],[event(c.key,'contact','normal1')]).run()
    assert result['events'][0]['damage']==pytest.approx(1000*talent_param(c,'auto','param1')*.5*.9)


def test_cross_actor_same_frame_application_order_remains_unknown():
    a=build('Nahida');b=build('YaeMiko')
    result=timeline([a,b],[event(a.key,'cast','skill'),event(a.key,'contact','skill',1),event(b.key,'contact','charged',1)]).run()
    assert result['total'] is None and any('same-frame' in m for m in result['missing'])


def test_attack_registry_integrity_is_independently_pinned():
    from tools.check_game_data import check_bundle
    assert 'party-timeline' in check_bundle()['checked']


def test_odette_c2_ordinary_shred_does_not_stack_across_aoe_targets():
    o=build('Odette',2);s=build('Sandrone')
    events=[event(o.key,'polestar',amount=0),event(o.key,'cast','skill'),event(s.key,'switch',frame=1),event(s.key,'contact','sweep',2,targets=['a','b'])]
    result=timeline([o,s],events).run();hits=result['events']
    assert len(hits)==2 and hits[0]['damage']==hits[1]['damage'] and hits[0]['damage']>0


def test_nahida_em_share_is_active_only_dynamic_and_nonrecursive():
    n=build('Nahida');other=build('Nefer')
    runner=timeline([n,other],[event(n.key,'cast','burst'),event(other.key,'switch',frame=1)],initial_energy={n.key:50},end=2)
    runner.run()
    assert runner.values(other)['em']==1000 and runner.values(n)['em']==800
    assert runner.values(other)['em']==1000


def test_sandrone_em_conversion_includes_odette_transferred_atk():
    o=build('Odette',2);s=build('Sandrone')
    runner=timeline([o,s],[event(o.key,'cast','skill'),event(s.key,'switch',frame=1)],end=121)
    runner.run()
    assert runner.values(s)['atk']==1280 and runner.values(s)['em']==pytest.approx(902.4)


def test_mavuika_c1_does_not_refresh_after_nightsoul_was_already_exhausted():
    c=build('Mavuika',1)
    events=[event(c.key,'cast','skill'),event(c.key,'contact','normal1',2400)]
    result=timeline([c],events,end=2401).run()
    baseline=timeline([c],[event(c.key,'contact','normal1',2400)],end=2401).run()
    assert result['events'][0]['damage']==pytest.approx(baseline['events'][0]['damage'])


def test_lauma_c6_replacement_spends_conversion_and_hit_buff_charges_separately():
    c=build('Lauma',6);m=build('Mavuika')
    runner=timeline([c,m],[event(c.key,'cast','burst'),event(c.key,'contact','normal1',1)],initial_energy={c.key:60},end=2)
    result=runner.run()
    assert result['events'][0]['pipeline']=='Lunar-Bloom' and result['pale_hymn']==16
    assert runner.state[m.key]['fighting_spirit']==0


def test_lauma_c6_field_hit_occurs_sixteen_frames_after_sanctuary():
    c=build('Lauma',6)
    events=[event(c.key,'cast','skill'),event(c.key,'contact','sanctuary',10)]
    result=timeline([c],events,end=30).run()
    assert next(h['frame'] for h in result['events'] if h['ability']=='lauma_c6')==26
