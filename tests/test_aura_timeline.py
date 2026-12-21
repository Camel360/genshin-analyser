import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from backend.main import app
from backend.aura_timeline import analyze_timeline,TimelineRequest


def hit(time,element,actor=None,gauge=1,targets=None,**extra):
    return dict(time=time,element=element,actor=actor or element,group='hit',gauge=gauge,
                targets=targets or ['one'],icd_hits=1,icd_seconds=0)|extra


def trace(events,end=10,**extra):
    return analyze_timeline(dict(events=events,end_time=end)|extra)


def test_tax_decay_refresh_and_original_non_pyro_decay_rate():
    assert trace([hit(0,'Hydro')],9.5)['final_auras']['one'] is None
    result=trace([hit(0,'Hydro'),hit(1,'Hydro',gauge=4)],2)
    aura=result['final_auras']['one']
    assert aura['seconds_per_unit']==11.875
    assert aura['gauge']==pytest.approx(3.2-1/11.875)


def test_pyro_changed_gauge_updates_decay_but_weaker_application_does_not():
    result=trace([hit(0,'Pyro'),hit(1,'Pyro',gauge=4)],1)
    assert result['final_auras']['one']['seconds_per_unit']==5.3125
    result=trace([hit(0,'Pyro',gauge=4),hit(1,'Pyro')],1)
    assert result['final_auras']['one']['seconds_per_unit']==5.3125


def test_order_changes_lunar_bloom_production_and_pyro_consumes_hydro_first():
    base=trace([hit(0,'Hydro'),hit(.1,'Dendro')],1,lunar_bloom_enabled=True)
    assert base['events'][1]['reaction']=='Lunar-Bloom'
    assert base['events'][1]['trigger_actor']=='Dendro' and base['events'][1]['owner'] is None
    interrupted=trace([hit(0,'Hydro'),hit(.05,'Pyro',gauge=2),hit(.1,'Dendro')],1,lunar_bloom_enabled=True)
    assert interrupted['events'][1]['reaction']=='Reverse Vaporize'
    assert all(e['reaction']!='Lunar-Bloom' for e in interrupted['events'])
    assert interrupted['complete']


def test_directional_bloom_consumption_and_ordinary_trigger_ownership():
    reverse=trace([hit(0,'Dendro'),hit(0,'Hydro')],0)
    assert reverse['events'][1]['consumed']==.5
    assert reverse['final_auras']['one']['gauge']==pytest.approx(.3)
    assert reverse['events'][1]['owner']=='Hydro'
    forward=trace([hit(0,'Hydro'),hit(0,'Dendro')],0)
    assert forward['events'][1]['consumed']==.8 and forward['final_auras']['one'] is None


def test_excess_trigger_never_becomes_a_new_aura():
    result=trace([hit(0,'Cryo'),hit(0,'Pyro',gauge=4)],0)
    assert result['final_auras']['one'] is None


def test_multi_target_icd_and_auras_are_separate():
    events=[hit(0,'Hydro',targets=['one','two']),hit(.1,'Pyro',targets=['one']),hit(.2,'Dendro',targets=['two'])]
    result=trace(events,1)
    assert [e['reaction'] for e in result['events'] if e['reaction']]==['Reverse Vaporize','Bloom']
    assert result['final_auras']['one']['element']=='Hydro' and result['final_auras']['two'] is None


def test_hit_rule_timer_and_shared_actor_groups():
    events=[hit(t,'Hydro',icd_hits=3,icd_seconds=2.5) for t in [0,.1,.2,.3,2.5]]
    result=trace(events,3)
    assert [e['time'] for e in result['events'] if e['applied']]==[0,.3,2.5]


@pytest.mark.parametrize('element',['Anemo','Geo'])
def test_no_anemo_geo_aura_or_fake_dendro_reaction(element):
    assert trace([hit(0,element)],0)['final_auras'].get('one') is None
    result=trace([hit(0,'Dendro'),hit(0,element)],0)
    assert result['complete'] and result['final_auras']['one']['element']=='Dendro'


@pytest.mark.parametrize('elements',[['Cryo','Hydro'],['Hydro','Electro'],['Dendro','Pyro'],['Dendro','Electro']])
def test_unimplemented_coexistence_poisoning_does_not_fabricate_future_state(elements):
    result=trace([hit(0,e) for e in elements]+[hit(1,'Hydro')],2)
    assert not result['complete'] and result['missing']
    assert result['final_auras']['one']=={'unknown':True}
    assert result['events'][-1]['reaction'] is None


def test_unknown_source_gauge_never_defaults_to_one():
    result=trace([hit(0,'Hydro',gauge=None),hit(1,'Dendro')],2)
    assert not result['complete'] and result['final_auras']['one']=={'unknown':True}


def test_invalid_shared_icd_and_duplicate_target_input_rejected():
    for events in [[hit(0,'Hydro',targets=['one','one'])],
                   [hit(0,'Hydro'),hit(1,'Hydro',icd_seconds=2.5)]]:
        with pytest.raises(ValidationError):TimelineRequest.model_validate(dict(events=events,end_time=3))


def test_trace_api_is_read_only():
    client=TestClient(app);before=client.get('/api/account').json()
    response=client.post('/api/rotations/gauge',json=dict(events=[hit(0,'Hydro'),hit(1,'Dendro')],end_time=3))
    assert response.status_code==200 and response.json()['events'][1]['reaction']=='Bloom'
    assert client.get('/api/account').json()==before
