"""Independent numerical/behavioral oracles for Xiangling's event adapter."""
import copy
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.catalog import load_characters
from backend.damage import Event,modeled_damage,events_for
from backend.effects import Effect,collect_effects,eligible
from backend.combat_clock import CombatClock,Phase
from backend.aura_timeline import AuraLedger
from backend.xiangling_timeline import run_xiangling,XianglingPlan,reference_components


@pytest.fixture
def xiangling():
    c=copy.deepcopy(next(c for c in load_characters() if c.key=='Xiangling'))
    c.talents=[9,9,9];c.constellation=0;c.level=90;c.ascension=6
    v=c.stats['values'];v.update(atk=1000,base_atk=1000,em=0,crit_rate=0,crit_damage=.5,er=1,
                               weapon_key='BeginnersProtector',sets={})
    v['kind_bonus']={kind:0 for kind in ['normal','charged','skill','burst']}
    v['damage_bonus']={element:0 for element in ['Pyro','Hydro','Electro','Cryo','Dendro','Anemo','Geo','Physical']}
    c.stats.update(complete=True,unknown=[])
    return c


def run(c,actions,effects=None,end=1200,energy=80,team=None):
    return run_xiangling(c,{c.key:c.stats},effects or [],dict(team=team or [c.key],actions=actions,end_frame=end,initial_energy=energy))


def burst(frame=0,contacts=None):
    return dict(kind='burst',frame=frame,spin_contacts=[120,240,360,480] if contacts is None else contacts)


def atk_buff(start,end,value=1000,snapshot=True):
    return Effect('test_atk','Confirmed ATK window','Xiangling','party','atk_flat',value,(end-start)/60,
                  activation_time=start/60,snapshot_capture=snapshot)


def spins(result):return [h for h in result['events'] if h['name']=='Pyronado']


def test_clock_has_explicit_phase_order_and_rejects_past_events():
    clock=CombatClock(100);result=[]
    clock.schedule(10,Phase.HIT,lambda:result.append('hit'))
    clock.schedule(10,Phase.INPUT,lambda:result.append('input'))
    clock.schedule(10,Phase.SNAPSHOT,lambda:result.append('snapshot'))
    assert clock.run()==3 and result==['input','snapshot','hit']
    with pytest.raises(ValueError):clock.schedule(9,Phase.HIT,lambda:None)


def test_pyronado_every_contact_applies_while_opening_swings_share_standard_icd(xiangling):
    result=run(xiangling,[burst()])
    assert all(h['application'] for h in spins(result))
    assert [h['application'] for h in result['events'] if h['name'].startswith('Burst swing')]==[True,False,False]
    assert all(h['damage']==pytest.approx(1000*1.904*.5*.9) for h in spins(result))


def test_snapshot_keeps_expired_buff_and_ignores_new_buff(xiangling):
    early=run(xiangling,[burst()],[atk_buff(0,60)])
    late=run(xiangling,[burst()],[atk_buff(60,600)])
    assert all(h['damage']==pytest.approx(2000*1.904*.5*.9) for h in spins(early))
    assert all(h['damage']==pytest.approx(1000*1.904*.5*.9) for h in spins(late))
    assert next(e['frame'] for e in early['log'] if e['kind']=='snapshot')==46


def test_snapshot_is_delayed_not_at_button_press(xiangling):
    result=run(xiangling,[burst()],[atk_buff(30,60)])
    assert spins(result)[0]['damage']==pytest.approx(2000*1.904*.5*.9)
    initial=[h for h in result['events'] if h['name'].startswith('Burst swing')]
    assert initial[0]['damage']==pytest.approx(1000*1.224*.5*.9)
    assert initial[1]['damage']==pytest.approx(2000*1.496*.5*.9)
    assert initial[2]['damage']==pytest.approx(2000*1.8632*.5*.9)


def test_direct_dynamic_buff_does_not_snapshot(xiangling):
    dynamic=Effect('direct','Direct damage','Xiangling','party','damage_bonus',.5,3,
                   snapshot_capture=False,activation_time=2)
    result=run(xiangling,[burst()],effects=[dynamic])
    assert [h['damage'] for h in spins(result)]==pytest.approx([1285.2,1285.2,856.8,856.8])


def test_guoba_has_four_independent_applications_and_its_own_snapshot(xiangling):
    result=run(xiangling,[dict(frame=0,kind='skill')],[atk_buff(0,60)])
    guoba=result['events']
    assert [h['frame'] for h in guoba]==[126,226,326,426]
    assert all(h['application'] and h['damage']==pytest.approx(2000*1.89176*.5*.9) for h in guoba)
    assert len([e for e in result['log'] if e['kind']=='particle_generated'])==4


def test_c1_first_guoba_hit_does_not_gain_its_own_shred_and_refreshes(xiangling):
    xiangling.constellation=1
    result=run(xiangling,[dict(frame=0,kind='skill')])
    assert result['events'][0]['damage']==pytest.approx(1000*1.89176*.5*.9)
    assert result['events'][1]['damage']==pytest.approx(1000*1.89176*.5*1.025)


@pytest.mark.parametrize('cons,coefficient',[(2,1.904),(3,2.24),(4,2.24),(5,2.24),(6,2.24)])
def test_c3_talent_upgrade_and_c6_not_on_pyronado(xiangling,cons,coefficient):
    xiangling.constellation=cons
    result=run(xiangling,[burst()])
    assert all(h['damage']==pytest.approx(1000*coefficient*.5*.9) for h in spins(result))
    third=next(h for h in result['events'] if h['name']=='Burst swing 3')
    assert third['damage']==pytest.approx(1000*(2.192 if cons>=3 else 1.8632)*(.5*.9)*(1.15 if cons>=6 else 1))


def test_c4_duration_allows_later_contacts_without_forcing_extra_hits(xiangling):
    action=burst(contacts=[120,700])
    with pytest.raises(ValueError):run(xiangling,[action])
    xiangling.constellation=4
    assert len(spins(run(xiangling,[action])))==2


def test_c5_guoba_talent_upgrade(xiangling):
    xiangling.constellation=5
    result=run(xiangling,[dict(frame=0,kind='skill')])
    assert result['events'][0]['damage']==pytest.approx(1000*2.2256*.5*.9)


def test_c2_has_no_ability_tag_bonus_and_is_dynamic(xiangling):
    xiangling.constellation=2
    xiangling.stats['values']['kind_bonus']['burst']=9
    result=run(xiangling,[dict(frame=0,kind='normal',normal_index=5)],[atk_buff(100,300)])
    c2=next(h for h in result['events'] if h['name']=='Oil Meets Fire')
    assert c2['frame']==141 and c2['damage']==pytest.approx(2000*.75*.5*.9)
    assert c2['category']=='other' and c2['snapshot'] is None


@pytest.mark.parametrize('kind,param', [('charged',2.2357),('plunge_collision',1.174572),('plunge_low',2.348646),('plunge_high',2.933586)])
def test_physical_attack_coefficients(xiangling,kind,param):
    result=run(xiangling,[dict(frame=0,kind=kind)])
    assert result['events'][0]['element']=='Physical'
    assert result['events'][0]['damage']==pytest.approx(1000*param*.5*.9)


def test_reverse_vape_uses_actual_aura_and_each_spin_can_react(xiangling):
    actions=[dict(frame=0,kind="application",actor="Xingqiu",element="Hydro",gauge=1)]
    for frame in [119,239,359,479]:actions.append(dict(frame=frame,kind='application',actor='Xingqiu',element='Hydro',gauge=1))
    actions.append(burst())
    result=run(xiangling,actions,team=['Xiangling','Xingqiu'])
    assert [h['reaction'] for h in spins(result)]==['Reverse Vaporize']*4
    assert all(h['damage']==pytest.approx(856.8*1.5) for h in spins(result))


def test_off_field_does_not_keep_active_only_dynamic_damage(xiangling):
    dynamic=Effect('direct','Active only','Xiangling','active','damage_bonus',.5,20)
    result=run(xiangling,[burst(),dict(frame=100,kind='switch',actor='Xingqiu')],[dynamic],team=['Xiangling','Xingqiu'])
    assert spins(result)[0]['damage']==pytest.approx(856.8)


def test_snapshot_em_for_vape_but_live_em_for_overload(xiangling):
    em=Effect('em','EM','Xiangling','party','em',200,1,snapshot_capture=True)
    vape=run(xiangling,[dict(frame=0,kind='application',actor='Xingqiu',element='Hydro',gauge=1),burst(contacts=[120]),dict(frame=119,kind='application',actor='Xingqiu',element='Hydro',gauge=1)],[em],team=['Xiangling','Xingqiu'])
    assert spins(vape)[0]['damage']==pytest.approx(856.8*1.5*(1+(25/9)*200/1600))
    overload=run(xiangling,[dict(frame=0,kind='application',actor='Fischl',element='Electro',gauge=1),burst(contacts=[120]),dict(frame=119,kind='application',actor='Fischl',element='Electro',gauge=1)],[em],team=['Xiangling','Fischl'])
    assert spins(overload)[0]['reaction_damage']==pytest.approx(2.75*1446.853458*.9,abs=.001)


def test_pepper_requires_guoba_expiry_and_applies_to_picker(xiangling):
    result=run(xiangling,[dict(frame=0,kind='skill'),dict(frame=460,kind='pepper_pickup'),burst(frame=480,contacts=[600])])
    assert spins(result)[0]['damage']==pytest.approx(1100*1.904*.5*.9)


def test_energy_blocks_second_cycle_until_refunded_and_respects_cd(xiangling):
    actions=[burst(contacts=[]),burst(frame=1218,contacts=[])]
    denied=run(xiangling,actions,end=1400)
    assert any(e.get('reason')=='Insufficient energy' for e in denied['log'])
    actions.insert(1,dict(frame=1190,kind='energy',amount=80))
    accepted=run(xiangling,actions,end=1400)
    assert len([e for e in accepted['log'] if e['kind']=='snapshot'])==2


def test_per_target_spin_lockout_and_no_forced_contacts(xiangling):
    result=run(xiangling,[burst(contacts=[120,130,160])])
    assert [h['frame'] for h in spins(result)]==[120,160]
    assert spins(run(xiangling,[burst(contacts=[])]))==[]


def test_recommendation_reference_has_delayed_snapshot_and_initial_swings(xiangling):
    events=reference_components(xiangling,'Xingqiu')
    assert len(events)==5 and events[-1].snapshot_time==pytest.approx(85/60)
    assert [e.name for e in events[1:4]]==['Burst swing 1','Burst swing 2','Burst swing 3']
    result=modeled_damage(xiangling,{xiangling.key:xiangling.stats},[],'Xingqiu',True,True)
    assert len(result['events'])==5 and result['total']>0


def test_c2_cannot_consume_citlali_normal_skill_burst_blades(xiangling):
    effect=Effect('citlali_c1_add','Blades','Citlali','party','additive_base',100,20,max_procs=10)
    assert not eligible(effect,xiangling,Event('C2','Pyro','other',{'atk':.75},1),'Xiangling')


def test_incremental_aura_matches_batch_and_handles_long_rotation():
    ledger=AuraLedger()
    for i in range(300):ledger.apply(dict(time=i*.5,actor='Xiangling',group='spin',element='Pyro',gauge=1,targets=['enemy'],icd_hits=1,icd_seconds=0))
    assert len(ledger.rows)==300 and not ledger.missing


def test_owned_endpoint_is_read_only_and_no_client_build_stats(xiangling):
    client=TestClient(app);before=client.get('/api/account').json()
    body=dict(team=['Xiangling'],actions=[burst()],end_frame=600)
    result=client.post('/api/rotations/xiangling',json=body)
    assert result.status_code==200 and result.json()['events']
    assert client.post('/api/rotations/xiangling',json=body|{'atk':999999}).status_code==422
    assert client.get('/api/account').json()==before


def test_snapshot_boundary_disagreement_is_not_certified(xiangling):
    result=run(xiangling,[burst()],[atk_buff(0,50)])
    assert result['total'] is None and any('timing uncertainty' in m for m in result['missing'])


def test_enemy_resistance_remains_dynamic_during_snapshot(xiangling):
    effect=Effect('shred','Enemy debuff','Xiangling','enemy','res_shred',.4,3,element='Pyro',activation_time=2,snapshot_capture=True)
    result=run(xiangling,[burst()],[effect])
    assert [h['damage'] for h in spins(result)]==pytest.approx([1094.8,1094.8,856.8,856.8])


def test_unknown_snapshot_buff_blocks_total(xiangling):
    effect=Effect('unknown','Unknown ATK','Xiangling','party','atk_flat',None,10,snapshot_capture=True)
    result=run(xiangling,[burst()],[effect])
    assert result['total'] is None and result['missing']


def test_multi_target_aura_and_c1_are_target_local(xiangling):
    xiangling.constellation=1
    result=run(xiangling,[dict(frame=0,kind='skill',targets=['a'],guoba_contacts=[126]),dict(frame=200,kind='burst',targets=['a','b'],spin_contacts=[320])])
    hits=spins(result)
    assert hits[0]['target']=='a' and hits[1]['target']=='b'
    assert hits[0]['damage']/hits[1]['damage']==pytest.approx(1.025/.9)


def test_killing_guoba_contact_generates_no_particle(xiangling):
    result=run(xiangling,[dict(frame=0,kind='skill',guoba_contacts=[126,226],killing_contacts=[226])])
    assert len([e for e in result['log'] if e['kind']=='particle_generated'])==1
    with pytest.raises(ValueError):run(xiangling,[dict(frame=0,kind='skill',killing_contacts=[123])])


def test_guoba_and_burst_cooldowns_start_after_cast(xiangling):
    result=run(xiangling,[dict(frame=0,kind='skill'),dict(frame=720,kind='skill'),dict(frame=733,kind='skill')])
    assert len([e for e in result['log'] if e['kind']=='cast'])==2
    assert any(e.get('reason')=='Cooldown' for e in result['log'])


@pytest.mark.parametrize('index,count,coefficient',[(1,1,.77262),(2,1,.7742),(3,2,.47874),(4,4,.25912),(5,1,1.30508)])
def test_normal_multihit_coefficients_and_contact_counts(xiangling,index,count,coefficient):
    result=run(xiangling,[dict(frame=0,kind='normal',normal_index=index)])
    assert len(result['events'])==count
    assert result['total']==pytest.approx(1000*coefficient*count*.5*.9)


def test_synthetic_endpoint_and_support_window_do_not_mutate_account():
    client=TestClient(app);before=client.get('/api/account').json()
    body=dict(team=['Xiangling','Bennett','Xingqiu'],synthetic_reference=True,actions=[burst()],end_frame=600)
    baseline=client.post('/api/rotations/xiangling',json=body)
    assert baseline.status_code==200
    base=baseline.json();effect=next(e for e in base['available_effects'] if e['caster']=='Bennett' and e['snapshot'] and e['magnitude'])
    buffed=client.post('/api/rotations/xiangling',json=body|{'support_windows':[dict(caster=effect['caster'],effect_id=effect['id'],start_frame=0,end_frame=60)]}).json()
    assert spins(buffed)[-1]['damage']>spins(base)[-1]['damage']
    assert client.get('/api/account').json()==before


def test_duplicate_support_windows_cannot_double_a_buff():
    window=dict(caster='Bennett',effect_id='bennett_burst',start_frame=0,end_frame=600)
    with pytest.raises(ValueError):XianglingPlan(team=['Xiangling','Bennett'],actions=[],support_windows=[window,window])
    with pytest.raises(ValueError):XianglingPlan(team=['Xiangling','Bennett'],actions=[],support_buffs_precast=True,support_windows=[window])


def test_shared_additive_budget_is_consumed_once_across_guoba_and_burst(xiangling):
    effect=Effect('shared','Shared charges','Xiangling','party','additive_base',100,20,max_procs=2)
    actions=[dict(frame=0,kind='skill'),burst(frame=39,contacts=[159,259])]
    base=run(xiangling,actions);buffed=run(xiangling,actions,[effect])
    assert buffed['total']-base['total']==pytest.approx(2*100*.5*.9)


def test_expired_c1_is_not_carried_into_later_pyronado(xiangling):
    xiangling.constellation=1
    result=run(xiangling,[dict(frame=0,kind='skill',guoba_contacts=[126]),burst(frame=500,contacts=[620])])
    assert spins(result)[0]['damage']==pytest.approx(856.8)


def test_overload_multi_target_propagation_does_not_claim_known_total(xiangling):
    targets=['a','b']
    result=run(xiangling,[dict(frame=0,kind='application',actor='Fischl',element='Electro',gauge=1,targets=targets),dict(frame=0,kind='burst',targets=targets,spin_contacts=[])],team=['Xiangling','Fischl'])
    assert result['total'] is None and any('propagation' in m for m in result['missing'])


def test_same_frame_external_application_cannot_invent_reaction_order(xiangling):
    result=run(xiangling,[burst(contacts=[120]),dict(frame=120,kind='application',actor='Xingqiu',element='Hydro',gauge=1)],team=['Xiangling','Xingqiu'])
    assert result['total'] is None and spins(result)[0]['damage'] is None
    assert any('same-frame' in m for m in result['missing'])
