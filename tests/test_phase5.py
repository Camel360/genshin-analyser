import copy
import json
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.catalog import load_characters
from backend.comparison import compare_rows
from backend.models import Mode
from backend.recommendations import recommend
from backend.simulation_export import draft_config
from tools.run_gcsim import run_local

client=TestClient(app)
BASE={'team':['Xiangling','Xingqiu','Sucrose'],'mode':'damage'}

def test_comparison_returns_real_metrics_and_ordered_differences():
    result=client.post('/api/compare',json=BASE|{'candidates':['Bennett','Zhongli']})
    assert result.status_code==200
    data=result.json(); assert [c['character']['key'] for c in data['candidates']]==['Bennett','Zhongli']
    gain=next(m for m in data['metrics'] if m['key']=='direct_gain')
    assert gain['delta_from_first'][1]==pytest.approx(gain['values'][1]-gain['values'][0],abs=.1)
    shield=next(m for m in data['metrics'] if m['key']=='shield')
    assert shield['values'][1]>shield['values'][0]
    assert data['team']==BASE['team']

@pytest.mark.parametrize('keys',[['Bennett'],['Bennett']*2,['Bennett','Xiangling'],['Bennett','Unowned'],['Bennett','Zhongli','Fischl','Nahida']])
def test_invalid_comparison_shortlists_rejected(keys):
    assert client.post('/api/compare',json=BASE|{'candidates':keys}).status_code==422

def test_unknown_metrics_stay_unknown_not_zero():
    owned=load_characters(); unknown=owned[3].model_copy(update={'key':'FutureHero','name':'Unknown','roles':[]})
    response=recommend(owned[:3],owned+[unknown],Mode.damage)
    data=compare_rows(response,['Bennett','FutureHero'])
    gain=next(m for m in data['metrics'] if m['key']=='direct_gain')
    assert gain['values'][1] is None and gain['delta_from_first'][1] is None

def test_auto_driver_difference_has_warning_and_lock_removes_it():
    data=client.post('/api/compare',json=BASE|{'candidates':['Bennett','Neuvillette']}).json()
    assert any('different drivers' in w for w in data['warnings'])
    locked=client.post('/api/compare',json=BASE|{'driver':'Sucrose','candidates':['Bennett','Neuvillette']}).json()
    assert not any('different drivers' in w for w in locked['warnings'])

def test_simulation_draft_uses_only_artifact_stats_and_base_talents():
    result=client.post('/api/simulation/draft',json=BASE|{'candidate':'Bennett'}).json()
    assert result['supported'] and result['status']=='draft only; not executed'
    config=result['config']
    assert 'bennett char lvl=90/90 cons=6 talent=3,9,10;' not in config  # params follow talents.
    assert 'talent=3,9,10 +params=' in config
    statline=next(line for line in config.splitlines() if line.startswith('bennett add stats'))
    assert 'hp=4780' in statline and 'atk=311' in statline and 'em=200' in statline
    assert 'hp=12397' not in statline
    assert 'ignore_burst_energy' not in config and '-s' not in config
    assert config.index('bennett burst;') < config.index('xiangling burst;')

def test_simulation_export_blocks_unsupported_and_ambiguous_builds():
    assert not client.post('/api/simulation/draft',json=BASE|{'candidate':'Neuvillette'}).json()['supported']
    owned={c.key:c for c in load_characters()}; party=[owned[k] for k in BASE['team']]+[owned['Bennett']]
    party=copy.deepcopy(party); party[-1].talents=[6,12,13]
    result=draft_config(party,'Sucrose',{'hp_fraction':1})
    assert not result['supported'] and result['config'] is None
    assert any('ambiguous' in e for e in result['errors'])
    assert client.post('/api/simulation/draft',json=BASE|{'candidate':'Xiangling'}).status_code==422

def test_local_simulator_requires_installed_binary_and_private_output(tmp_path):
    with pytest.raises(ValueError,match='installed'): run_local(tmp_path/'missing.exe',tmp_path/'config.txt',tmp_path/'result.json')
    executable=tmp_path/'gcsim.exe'; executable.write_text('not executed')
    config=tmp_path/'config.txt';config.write_text('options iteration=1 duration=20;')
    with pytest.raises(ValueError,match='ignored'): run_local(executable,config,tmp_path/'public.json')
