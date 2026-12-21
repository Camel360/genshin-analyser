import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import Character

client = TestClient(app)
TEAM = ['Xiangling', 'Xingqiu', 'Sucrose']


def test_health_and_local_assets():
    assert client.get('/api/health').json()['application'] == 'Genshin Team Lab'
    assert client.get('/').status_code == 200
    assert client.get('/static/app.js').status_code == 200
    assert client.get('/static/styles.css').status_code == 200
    assert "frame-ancestors 'none'" in client.get('/').headers['content-security-policy']


def test_synthetic_account_is_explicit():
    account = client.get('/api/account').json()
    assert account['kind'] == 'synthetic'
    assert account['character_count'] == 12
    assert account['imported_at'] is None
    assert account['game_version'] is None
    assert len({c['key'] for c in account['characters']}) == 12


@pytest.mark.parametrize('mode', ['synergy', 'damage', 'survivability', 'reaction'])
def test_owned_candidates_and_explicit_calculation_classification(mode):
    response = client.post('/api/preview', json={'team': TEAM, 'mode': mode})
    assert response.status_code == 200
    data = response.json()
    assert data['team'] == TEAM
    assert len(data['results']) == 9
    assert all(row['character']['key'] not in TEAM for row in data['results'])
    assert data['kind'] == 'structured_estimate'
    assert all('partial' in row['damage_estimate']['classification'] for row in data['results'])
    assert all(row['confidence'] for row in data['results'])
    assert all(row['classification']['heuristics'] for row in data['results'])


def test_modes_change_rankings_without_changing_core():
    results = {mode: client.post('/api/preview', json={'team': TEAM, 'mode': mode}).json() for mode in ['synergy', 'damage', 'survivability', 'reaction']}
    orders = {tuple(row['character']['key'] for row in data['results']) for data in results.values()}
    assert len(orders) == 4
    damage_order = [row['character']['key'] for row in results['damage']['results']]
    assert damage_order.index('Bennett') < damage_order.index('Neuvillette')
    assert results['survivability']['results'][0]['character']['key'] == 'Zhongli'
    assert all(data['team'] == TEAM for data in results.values())


@pytest.mark.parametrize('payload', [
    {'team': ['Xiangling', 'Xiangling', 'Sucrose']},
    {'team': ['Unknown', 'Xingqiu', 'Sucrose']},
    {'team': TEAM, 'mode': 'invalid'},
    {'team': TEAM, 'mode': ['damage', 'reaction']},
    {'team': TEAM[:2]},
    {'team': TEAM + ['Bennett']},
    {'team': TEAM, 'extra': 'not accepted'},
])
def test_invalid_inputs(payload):
    assert client.post('/api/preview', json=payload).status_code == 422


def test_malformed_json():
    assert client.post('/api/preview', content='{', headers={'Content-Type': 'application/json'}).status_code == 422


def test_host_validation():
    assert client.get('/api/account', headers={'Host': 'untrusted.example'}).status_code == 400


def test_sample_constellation_bounds():
    record = client.get('/api/account').json()['characters'][0]
    record['constellation'] = 7
    with pytest.raises(ValueError):
        Character.model_validate(record)
