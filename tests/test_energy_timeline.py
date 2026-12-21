from copy import deepcopy
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from backend.main import app
from backend.energy_timeline import analyze_energy,EnergyRequest,burst_capacity
from backend.catalog import load_characters


def members(n=4):
    return {key:dict(element=element,weapon_type=weapon,er=er,capacity=100,burst_cooldown=12,
                    weapon='DullBlade',refinement=1,sets={})
            for key,element,weapon,er in [('A','Pyro','sword',2),('B','Pyro','bow',1),
                ('C','Hydro','catalyst',1.5),('D','Cryo','polearm',1)][:n]}


def run(events,party=None,energy=None,end=10):
    party=party or members()
    return analyze_energy(dict(team=list(party),initial_active='A',
        initial_energy=energy or {k:0 for k in party},events=events,end_time=end),party)


@pytest.mark.parametrize('size,off',[(2,.8),(3,.7),(4,.6)])
def test_independent_particle_table_party_size_er_and_elements(size,off):
    result=run([dict(time=0,kind='particle',actor='A',element='Pyro',amount=1)],members(size))
    assert result['energy']['A']==6
    assert result['energy']['B']==pytest.approx(3*off)
    if size>=3:assert result['energy']['C']==pytest.approx(1.5*off)


def test_clear_orbs_and_active_switch():
    result=run([dict(time=0,kind='switch',actor='C'),dict(time=1,kind='orb',actor='C',element='Clear',amount=1)])
    assert result['energy']==pytest.approx(dict(A=7.2,B=3.6,C=9,D=3.6))


def test_flat_energy_is_not_scaled_by_er_and_caps_overflow():
    result=run([dict(time=0,kind='flat_energy',actor='A',amount=20)],energy=dict(A=95,B=0,C=0,D=0))
    assert result['energy']['A']==100
    assert result['events'][0]['offered']==20 and result['events'][0]['accepted']==5


@pytest.mark.parametrize('refinement,refund',[(1,12),(2,13.5),(3,15),(4,16.5),(5,18)])
def test_amber_triggers_only_successful_wearer_burst_at_each_refinement(refinement,refund):
    party=members();party['A'].update(weapon='PrototypeAmber',refinement=refinement)
    result=run([dict(time=0,kind='burst',actor='A')],party,dict(A=100,B=0,C=0,D=0))
    assert result['energy']['A']==refund
    assert all(result['energy'][k]==0 for k in ['B','C','D'])
    assert [e['time'] for e in result['events'] if e['kind']=='energy_gain']==[2,4,6]
    assert len([e for e in result['events'] if e['kind']=='potential_healing'])==3
    failed=run([dict(time=0,kind='burst',actor='A')],party)
    assert failed['events'][0]['status']=='insufficient_energy' and len(failed['events'])==1


def test_tick_outside_observation_window_is_not_added():
    party=members();party['A']['weapon']='PrototypeAmber'
    assert run([dict(time=1,kind='burst',actor='A')],party,dict(A=100,B=0,C=0,D=0),end=4)['energy']['A']==4


def test_scroll_two_piece_flat_energy_wearer_only():
    party=members();party['C']['sets']={'ScrollOfTheHeroOfCinderCity':2}
    result=run([dict(time=0,kind='nightsoul_burst',actor='A')],party)
    assert result['energy']==dict(A=0,B=0,C=6,D=0)
    party['C']['sets']['ScrollOfTheHeroOfCinderCity']=1
    assert run([dict(time=0,kind='nightsoul_burst',actor='A')],party)['energy']['C']==0


def test_exile_excludes_caster_and_refund_is_flat():
    party=members();party['C']['sets']={'TheExile':4}
    result=run([dict(time=0,kind='switch',actor='C'),dict(time=0,kind='burst',actor='C')],party,dict(A=0,B=0,C=100,D=0))
    assert result['energy']==dict(A=6,B=6,C=0,D=6)


def test_delayed_consumption_can_waste_first_exile_tick_at_full_energy():
    party=members();party['A']['sets']={'TheExile':4}
    result=run([dict(time=0,kind='burst',actor='A'),dict(time=1,kind='switch',actor='B'),
                dict(time=1,kind='burst',actor='B',energy_consumed_at=2.5)],party,dict(A=100,B=100,C=0,D=0))
    assert result['energy']['B']==4


def test_exact_consumption_refund_tie_is_unknown_rather_than_fake_order():
    party=members();party['A']['sets']={'TheExile':4}
    result=run([dict(time=0,kind='burst',actor='A'),dict(time=1,kind='switch',actor='B'),
                dict(time=1,kind='burst',actor='B',energy_consumed_at=2)],party,dict(A=100,B=100,C=0,D=0))
    assert result['energy']['B'] is None and result['rotation_feasible'] is None
    assert 'same-frame ordering' in ' '.join(result['missing'])


def test_amber_healing_latest_caster_overwrites_without_merging_energy_pools():
    party=members();party['A'].update(weapon='PrototypeAmber',refinement=3);party['C']['weapon']='PrototypeAmber'
    result=run([dict(time=0,kind='burst',actor='A'),dict(time=3,kind='switch',actor='C'),
                dict(time=3,kind='burst',actor='C')],party,dict(A=100,B=0,C=100,D=0))
    heals=[e for e in result['events'] if e['kind']=='potential_healing']
    assert [(e['time'],e['max_hp_ratio']) for e in heals]==[(2,.05),(5,.04),(7,.04),(9,.04)]
    assert result['energy']['A']==15 and result['energy']['C']==12


def test_burst_cooldown_prevents_early_recast():
    party=members()
    result=run([dict(time=0,kind='burst',actor='A'),dict(time=1,kind='flat_energy',actor='A',amount=100),
                dict(time=2,kind='burst',actor='A')],party,dict(A=100,B=0,C=0,D=0))
    assert result['events'][-1]['status']=='cooldown' and result['rotation_feasible'] is False


def test_scholar_restricts_weapon_type_and_three_second_cooldown():
    party=members();party['A']['sets']={'Scholar':4}
    events=[dict(time=t,kind='particle',actor='A',element='Clear',amount=1) for t in [0,2.999,3]]
    result=run(events,party)
    scholar=[e for e in result['events'] if e.get('source')=='Scholar']
    assert [(e['time'],e['actor'],e['offered']) for e in scholar]==[(0,'B',3),(0,'C',3),(3,'B',3),(3,'C',3)]


def test_favonius_proc_requires_on_field_crit_and_does_not_invent_pickup():
    party=members();party['A'].update(weapon='FavoniusSword',refinement=5);party['B'].update(weapon='FavoniusWarbow',refinement=5)
    result=run([dict(time=t,kind='crit_hit',actor=key) for t,key in [(0,'A'),(1,'B'),(5.999,'A'),(6,'A')]],party)
    generated=[e for e in result['events'] if e['kind']=='particle_generated']
    assert [(e['time'],e['count']) for e in generated]==[(0,3),(6,3)]
    assert result['energy']==dict(A=0,B=0,C=0,D=0)


def test_favonius_r1_unconfirmed_roll_stays_unknown():
    party=members();party['A']['weapon']='FavoniusSword'
    result=run([dict(time=0,kind='crit_hit',actor='A')],party)
    assert not result['complete'] and result['events'][0]['chance']==pytest.approx(.6)
    assert not any(e['kind']=='particle_generated' for e in result['events'])


@pytest.mark.parametrize('rank,cooldown,chance',[(1,12,.6),(2,10.5,.7),(3,9,.8),(4,7.5,.9),(5,6,1)])
def test_favonius_every_refinement_matches_independent_description_values(rank,cooldown,chance):
    party=members();party['A'].update(weapon='FavoniusSword',refinement=rank)
    events=[dict(time=t,kind='crit_hit',actor='A',proc_confirmed=True) for t in [0,cooldown-.001,cooldown]]
    result=run(events,party,end=15)
    assert [e['time'] for e in result['events'] if e['kind']=='particle_generated']==[0,cooldown]
    if rank<5:
        unknown=run([dict(time=0,kind='crit_hit',actor='A')],party)
        assert unknown['events'][0]['chance']==chance


def test_unknown_initial_energy_is_explicit_even_without_events():
    result=run([],energy=dict(A=None,B=0,C=0,D=0))
    assert not result['complete'] and result['rotation_feasible'] is None


def test_no_casts_is_not_a_successful_rotation_claim():
    result=run([])
    assert result['burst_casts']==0 and result['rotation_feasible'] is None


def test_input_bool_energy_and_foreign_equipment_are_not_accepted_by_endpoint():
    client=TestClient(app)
    base=dict(team=['Xingqiu'],initial_energy={'Xingqiu':0},initial_active='Xingqiu',events=[],end_time=1)
    assert client.post('/api/rotations/energy',json=base|{'initial_energy':{'Xingqiu':True}}).status_code==422
    assert client.post('/api/rotations/energy',json=base|{'weapon':'PrototypeAmber'}).status_code==422


def test_overlapping_exile_is_not_silently_guessed():
    party=members();party['A']['sets']={'TheExile':4};party['C']['sets']={'TheExile':4}
    result=run([dict(time=0,kind='burst',actor='A'),dict(time=1,kind='switch',actor='C'),
                dict(time=1,kind='burst',actor='C')],party,dict(A=100,B=0,C=100,D=0))
    assert not result['complete'] and 'overwrite/tick' in ' '.join(result['missing'])
    assert all(v is None for v in result['energy'].values())


def test_custom_resources_and_unknown_initial_state_do_not_become_burst_ready():
    party=members();party['A']['capacity']=None
    result=run([dict(time=0,kind='burst',actor='A')],party)
    assert result['events'][0]['status']=='unknown' and not result['complete']
    result=run([dict(time=0,kind='flat_energy',actor='B',amount=6)],energy=dict(A=0,B=None,C=0,D=0))
    assert result['energy']['B'] is None and not result['complete']


def test_validation_rejects_cross_party_actor_and_nonactive_pickup():
    with pytest.raises(ValidationError):EnergyRequest.model_validate(dict(team=['A'],initial_energy={'A':0},initial_active='A',end_time=1,events=[dict(time=0,kind='burst',actor='B')]))
    with pytest.raises(ValueError):run([dict(time=0,kind='particle',actor='B',amount=1,element='Clear')])
    with pytest.raises(ValidationError):run([dict(time=0,kind='particle',actor='A',amount=1.5,element='Clear')])


def test_read_only_endpoint_and_owned_capacity_extraction():
    client=TestClient(app);before=client.get('/api/account').json()
    response=client.post('/api/rotations/energy',json=dict(team=['Xingqiu'],initial_energy={'Xingqiu':0},initial_active='Xingqiu',events=[dict(time=0,kind='flat_energy',actor='Xingqiu',amount=6)],end_time=1))
    assert response.status_code==200 and response.json()['energy']['Xingqiu']==6
    assert client.get('/api/account').json()==before
    x=next(c for c in load_characters() if c.key=='Xingqiu')
    assert burst_capacity(x)==80


def test_unrecognised_favonius_name_cannot_fabricate_a_passive():
    from backend.energy_timeline import members_from_characters
    x=deepcopy(next(c for c in load_characters() if c.key=='Xingqiu'))
    x.equipment['weapons'][0]['key']='FavoniusInvented'
    assert members_from_characters([x])[x.key]['weapon'] is None
