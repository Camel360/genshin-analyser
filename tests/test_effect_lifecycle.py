"""Independent numeric oracles for time, capture and consumable effect ordering."""
from types import SimpleNamespace
import pytest
from backend.damage import Event, event_damage, modeled_damage
from backend.effects import Effect


def actor():
    return SimpleNamespace(key='Synthetic', level=90, constellation=0, refinement=1,
                           ascension=6, element='Pyro')


def stats():
    return dict(atk=100, base_atk=100, hp=1000, base_hp=1000, defense=0,
                **{'def':100}, em=0, crit_rate=0, crit_damage=.5,
                weapon_key='DullBlade', sets={}, damage_bonus={'Pyro':0},
                kind_bonus={'skill':0})


def buff(**kwargs):
    return Effect('fixture','Fixture','Synthetic','party','atk_flat',100,5,**kwargs)


def test_activation_and_expiry_are_half_open():
    c=actor(); event=Event('hit','Pyro','skill',{'atk':1},1)
    effect=buff(activation_time=3)
    # 100 ATK x .5 defense x .9 resistance; doubled only in [3,8).
    assert [event_damage(c,event,stats(),[effect],c.key,time=t) for t in [2,3,7.999,8]] == [45,90,90,45]


def test_snapshot_does_not_capture_future_effect_or_survive_precast_expiry():
    c=actor(); effect=buff(activation_time=3,snapshot_capture=True)
    early=Event('early','Pyro','skill',{'atk':1},1,True,cast_time=2)
    during=Event('during','Pyro','skill',{'atk':1},1,True,cast_time=4)
    late=Event('late','Pyro','skill',{'atk':1},1,True,cast_time=8)
    assert event_damage(c,early,stats(),[effect],c.key,time=6)==45
    assert event_damage(c,during,stats(),[effect],c.key,time=20)==90
    assert event_damage(c,late,stats(),[effect],c.key,time=20)==45


def test_dynamic_buff_on_snapshot_attack_still_expires():
    c=actor(); event=Event('hit','Pyro','skill',{'atk':1},1,True,cast_time=1)
    assert event_damage(c,event,stats(),[buff()],c.key,time=6)==45


def test_ramp_starts_at_activation_and_snapshot_captures_cast_value():
    c=actor(); effect=buff(activation_time=3,snapshot_capture=True,ramp_per_second=20,cap=150)
    event=Event('hit','Pyro','skill',{'atk':1},1,True,cast_time=4)
    assert event_damage(c,event,stats(),[effect],c.key,time=20)==pytest.approx(99)


def test_proc_budget_follows_hit_times_not_component_declaration(monkeypatch):
    import backend.damage as module
    c=actor()
    # Late component appears first; early hit must receive the single charge.
    late=Event('late','Pyro','skill',{'atk':2},1,cast_time=4)
    early=Event('early','Pyro','skill',{'atk':1},1,cast_time=1)
    monkeypatch.setattr(module,'events_for',lambda *args:([late,early],[]))
    result=modeled_damage(c,{c.key:{'values':stats(),'complete':True,'unknown':[]}},
                          [buff(max_procs=1)],c.key,False,False)
    assert [r['damage'] for r in result['events']]==[90,90]


def test_expired_or_ineligible_hit_does_not_spend_charge(monkeypatch):
    import backend.damage as module
    c=actor()
    events=[Event('before','Pyro','skill',{'atk':1},1,cast_time=1),
            Event('after','Pyro','skill',{'atk':1},1,cast_time=4)]
    monkeypatch.setattr(module,'events_for',lambda *args:(events,[]))
    result=modeled_damage(c,{c.key:{'values':stats(),'complete':True,'unknown':[]}},
                          [buff(activation_time=3,max_procs=1)],c.key,False,False)
    assert [r['damage'] for r in result['events']]==[45,90]


def test_party_consumes_one_shared_budget_in_chronological_order(monkeypatch):
    import backend.damage as module
    first=actor(); second=actor(); second.key='Other'
    monkeypatch.setattr(module,'events_for',lambda c,*args:([
        Event('hit','Pyro','skill',{'atk':1},1,cast_time=1 if c.key=='Other' else 2)],[]))
    builds={c.key:{'values':stats(),'complete':True,'unknown':[]} for c in [first,second]}
    result=module.modeled_party_damage([first,second],builds,[buff(max_procs=1)],first.key,False,False)
    assert result['Other']['total']==90
    assert result['Synthetic']['total']==45


def test_same_frame_shared_consumption_stays_unknown(monkeypatch):
    import backend.damage as module
    first=actor(); second=actor(); second.key='Other'
    monkeypatch.setattr(module,'events_for',lambda *args:([Event('hit','Pyro','skill',{'atk':1},1)],[]))
    builds={c.key:{'values':stats(),'complete':True,'unknown':[]} for c in [first,second]}
    result=module.modeled_party_damage([first,second],builds,[buff(max_procs=1)],first.key,False,False)
    assert all(r['total']==45 and 'ordering unknown' in r['missing'][0] for r in result.values())


def test_same_frame_order_does_not_matter_when_every_hit_has_a_charge(monkeypatch):
    import backend.damage as module
    first=actor(); second=actor(); second.key='Other'
    monkeypatch.setattr(module,'events_for',lambda *args:([Event('hit','Pyro','skill',{'atk':1},1)],[]))
    builds={c.key:{'values':stats(),'complete':True,'unknown':[]} for c in [first,second]}
    result=module.modeled_party_damage([first,second],builds,[buff(max_procs=2)],first.key,False,False)
    assert all(r['total']==90 and r['missing']==[] for r in result.values())


def test_same_actor_different_value_components_do_not_invent_frame_priority(monkeypatch):
    import backend.damage as module
    c=actor()
    monkeypatch.setattr(module,'events_for',lambda *args:([
        Event('small','Pyro','skill',{'atk':1},1),Event('large','Pyro','skill',{'atk':2},1)],[]))
    result=modeled_damage(c,{c.key:{'values':stats(),'complete':True,'unknown':[]}},[buff(max_procs=1)],c.key,False,False)
    assert result['total']==135 and 'ordering unknown' in result['missing'][0]


def test_separate_casters_do_not_share_a_charge_pool(monkeypatch):
    import backend.damage as module
    c=actor()
    monkeypatch.setattr(module,'events_for',lambda *args:([Event('hit','Pyro','skill',{'atk':1},2,duration=4)],[]))
    left=buff(max_procs=1);right=buff(max_procs=1);right.caster='Other'
    result=modeled_damage(c,{c.key:{'values':stats(),'complete':True,'unknown':[]}},[left,right],c.key,False,False)
    assert result['total']==180


def test_unresolved_shared_stacks_lower_damage_confidence():
    from backend.confidence import assess
    from backend.models import Mode
    c=actor();c.name='Synthetic'
    note='Shared charge ordering unknown: Fixture; contribution omitted.'
    result=assess(c,object(),[],{c.key:{'complete':True}},Mode.damage,1,
                  {'normal_attacks':True},[],{'total':45,'missing':[note]},
                  {},{},[])
    assert result['level']=='low'
    assert result['gaps']==[{'kind':'shared_stacks','message':note}]
