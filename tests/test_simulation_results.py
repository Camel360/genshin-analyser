import copy
import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.simulation_results import inspect_result

def result():
    return dict(schema_version=dict(major='4',minor='2'),sim_version='1f9c1f2e9698239a24b44e38a21358a00fd16bff',
        config_file='Synthetic example only; never executed by the API.',character_details=[dict(name='bennett')],
        statistics=dict(iterations=100,duration=dict(mean=20,sd=0),dps=dict(mean=1000,sd=25),
            character_dps=[dict(mean=1000,sd=25)],failed_actions=[dict(insufficient_energy=dict(mean=2,sd=1))],warnings={}))

def test_external_result_is_separate_from_account_and_ranking():
    client=TestClient(app);before=client.get('/api/account').json()
    data=client.post('/api/simulation/results/inspect',json=result()).json()
    assert data['dps']['mean']==1000 and data['failed_actions'][0]['reason']=='insufficient_energy'
    assert data['ranking_changed'] is False and 'authenticity' in data['warning']
    assert client.get('/api/account').json()==before

@pytest.mark.parametrize('change',[
    lambda d:d.update(schema_version={'major':'9','minor':'1'}),
    lambda d:d['statistics']['dps'].update(mean=-1),
    lambda d:d['statistics']['dps'].update(mean='1000'),
    lambda d:d['statistics'].update(character_dps=[]),
    lambda d:d['character_details'][0].update(name='<script>'),
    lambda d:d.update(config_file='x'*65537),
    lambda d:d['statistics'].update(iterations=True),
])
def test_unverified_or_invalid_result_shape_rejected(change):
    data=result();change(data)
    with pytest.raises(ValueError):inspect_result(json.dumps(data).encode())
