import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from backend.main import app
from backend.stellar_fields import PolestarRequest, VortexRequest, polestar_state, vortex_state


def field(at=4.1, applications=None, **changes):
    return dict(created_at=0., creation_attack_id='create', observed_at=at,
                applications=applications or []) | changes


def application(time, attack='one'):
    return dict(time=time, attack_id=attack)


def test_initial_field_buff_is_not_invented():
    result=polestar_state(field(3.9,[application(1)]))
    assert result['buffs'] is None and result['missing']
    assert result['current_window_applications']==1


def test_creation_attack_and_aoe_targets_do_not_inflate_stacks():
    result=polestar_state(field(applications=[application(0,'create'),application(0,'create'),
                                            application(1),application(1),application(2,'two')]))
    assert result['completed_window']['applications']==2
    assert result['buffs']['reaction_multiplier']==1.5


def test_last_completed_window_controls_buff_not_current_pending_hits():
    result=polestar_state(field(5,[application(1),application(4.5,'two'),application(4.7,'three')]))
    assert result['buffs']['reaction_multiplier']==1.45
    assert result['buffs']['valid_from']==4 and result['buffs']['valid_until']==8
    assert result['current_window_applications']==2
    result=polestar_state(field(8,[application(1),application(4.5,'two'),application(4.7,'three')]))
    assert result['buffs']['reaction_multiplier']==1.5


def test_empty_window_resets_previous_buff_and_stack_count_caps_at_twelve():
    applications=[application(i*.1,str(i)) for i in range(20)]
    assert polestar_state(field(applications=applications))['buffs']['reaction_multiplier']==2
    assert polestar_state(field(8,applications))['buffs']['reaction_multiplier']==1


def test_same_frame_reset_order_is_explicitly_unverified():
    result=polestar_state(field(applications=[application(4)]))
    assert result['buffs'] is None and 'same-frame' in result['missing'][0]


@pytest.mark.parametrize('body',[field(-1),field(1,[application(2)]),
    field(applications=[application(1),application(2)]),field(created_at=2,applications=[application(1)]),
    field(observed_at=float('inf'))])
def test_invalid_or_inconsistent_chronology_is_rejected(body):
    with pytest.raises(ValidationError):PolestarRequest.model_validate(body)


def test_polestar_endpoint_is_read_only_and_can_feed_direct_formula():
    client=TestClient(app);before=client.get('/api/account').json()
    response=client.post('/api/formulas/special/polestar',json=field(applications=[application(1)]))
    assert response.status_code==200
    assert response.json()['buffs']['recorded_applications']==1
    assert client.get('/api/account').json()==before


def swirl(time,event,attack=None):
    return dict(time=time,event_id=event,attack_id=attack or event)


def vortex(at,triggers):
    return dict(observed_at=at,triggers=triggers)


def test_vortex_delays_explosion_and_applies_cryo_once():
    assert vortex_state(vortex(2.9,[swirl(0,'one')]))['active']['level']==1
    result=vortex_state(vortex(3,[swirl(0,'one')]))
    assert result['active'] is None
    assert result['explosions']==[dict(time=3,vortex_level=1,reaction_multiplier=2,
        premature=False,cryo_gauge=1,high_jump_opportunity_until=8)]


def test_two_additional_triggers_upgrade_without_extending_timer():
    triggers=[swirl(0,'one'),swirl(1,'two'),swirl(2,'three')]
    result=vortex_state(vortex(2,triggers))
    assert result['active']['level']==2 and result['active']['scheduled_explosion']==3
    assert vortex_state(vortex(3,triggers))['explosions'][0]['reaction_multiplier']==3


def test_creation_aoe_does_not_upgrade_but_later_aoe_counts_individual_reactions():
    triggers=[swirl(0,str(i),'create') for i in range(4)]
    assert vortex_state(vortex(1,triggers))['active']['additional_triggers']==0
    triggers += [swirl(1,'later1','later'),swirl(1,'later2','later')]
    assert vortex_state(vortex(1,triggers))['active']['level']==2


def test_five_additional_triggers_detonate_early_without_extra_damage_coefficient():
    triggers=[swirl(i*.4,str(i)) for i in range(6)]
    result=vortex_state(vortex(2,triggers))
    assert result['active'] is None
    assert result['explosions'][0]['time']==2
    assert result['explosions'][0]['premature'] is True
    assert result['explosions'][0]['reaction_multiplier']==3


def test_later_trigger_after_explosion_starts_new_vortex():
    result=vortex_state(vortex(4,[swirl(0,'one'),swirl(4,'two')]))
    assert len(result['explosions'])==1 and result['active']['created_at']==4


@pytest.mark.parametrize('triggers',[[swirl(0,'one'),swirl(3,'two')],
    [swirl(0,'one'),swirl(0,'two')],
    [swirl(0,'one')]+[swirl(1,str(i),'aoe') for i in range(6)]])
def test_vortex_unknown_same_frame_order_never_invents_state(triggers):
    result=vortex_state(vortex(5,triggers))
    assert result['missing'] and result['active'] is None


def test_vortex_duplicate_future_or_inconsistent_attack_times_rejected():
    for triggers in [[swirl(0,'one'),swirl(1,'one')],[swirl(6,'one')],
        [swirl(0,'one','attack'),swirl(1,'two','attack')]]:
        with pytest.raises(ValidationError):VortexRequest.model_validate(vortex(5,triggers))


def test_vortex_endpoint_is_read_only():
    client=TestClient(app);before=client.get('/api/account').json()
    response=client.post('/api/formulas/special/vortex',json=vortex(3,[swirl(0,'one')]))
    assert response.status_code==200 and response.json()['explosions'][0]['reaction_multiplier']==2
    assert client.get('/api/account').json()==before
