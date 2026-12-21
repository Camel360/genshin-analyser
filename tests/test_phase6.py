import copy
import json
import urllib.request
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend import explanations as ex
from backend.catalog import load_characters
from backend.models import Mode
from backend.recommendations import recommend
from backend.runtime_cache import active_characters,clear_caches
from backend.storage import AccountStore
from backend.good import parse_good
from tools.check_game_data import check_bundle
from tools import update_game_data as updater

client=TestClient(app)
BASE=dict(team=['Xiangling','Xingqiu','Sucrose'],candidate='Bennett',question='Which buffs reach my driver?')

@pytest.fixture(autouse=True)
def no_configured_models(monkeypatch):
    for key in ['TEAMLAB_ALLOW_CLOUD','TEAMLAB_OPENAI_MODEL','TEAMLAB_OPENAI_API_KEY','TEAMLAB_OLLAMA_MODEL']:monkeypatch.delenv(key,raising=False)

def test_deterministic_explanation_never_calls_provider(monkeypatch):
    monkeypatch.setattr(ex,'_post',lambda *a,**k:pytest.fail('Unexpected network request'))
    result=client.post('/api/explanations',json=BASE).json()
    assert result['provider']=='deterministic' and not result['ranking_changed']
    assert 'Inspiration Field' in result['text'] and 'active' in result['text']
    assert result['sources'] and result['evidence']['candidates'][0]['key']=='Bennett'

def test_summary_excludes_raw_inventory_and_credentials():
    data=client.post('/api/explanations/context',json=BASE).json()
    dumped=json.dumps(data)
    assert not any('"'+key+'"' in dumped for key in ['raw_document','substats','equipment','weapons','api_key','source_slug'])
    assert data['core']==BASE['team'] and 'damage' in data['candidates'][0]

@pytest.mark.parametrize('updates',[{'candidate':'Unowned'},{'candidate':'Xiangling'},{'other_candidate':'Bennett'},{'question':' '},{'question':'x'*601},{'provider':'unknown'}])
def test_invalid_followups_rejected(updates):
    path='/api/explanations'
    assert client.post(path,json=BASE|updates).status_code==422

def test_cloud_requires_per_reply_consent_even_when_configured(monkeypatch):
    monkeypatch.setenv('TEAMLAB_ALLOW_CLOUD','1');monkeypatch.setenv('TEAMLAB_OPENAI_MODEL','test-model');monkeypatch.setenv('TEAMLAB_OPENAI_API_KEY','test-secret')
    monkeypatch.setattr(ex,'_post',lambda *a,**k:pytest.fail('Cloud contacted without consent'))
    assert client.post('/api/explanations',json=BASE|{'provider':'openai'}).status_code==403
    data=client.get('/api/explanations/providers').json()
    assert data['openai_configured'] and 'test-secret' not in json.dumps(data)

def test_optional_cloud_adapter_sends_minimal_payload_and_no_storage(monkeypatch):
    for key,value in [('TEAMLAB_ALLOW_CLOUD','1'),('TEAMLAB_OPENAI_MODEL','test-model'),('TEAMLAB_OPENAI_API_KEY','test-secret')]:monkeypatch.setenv(key,value)
    captured=[]
    def post(url,payload,key=None):
        captured.append((url,payload,key));return {'output':[{'type':'message','content':[{'type':'output_text','text':'{"statement_ids":["s1"]}'}]}]}
    monkeypatch.setattr(ex,'_post',post)
    result=client.post('/api/explanations',json=BASE|{'provider':'openai','cloud_consent':True}).json()
    assert result['provider']=='openai' and 'server-verified statements only' in result['label']
    url,payload,key=captured[0]
    assert url=='https://api.openai.com/v1/responses' and payload['store'] is False
    assert payload['max_output_tokens']==700 and 'tools' not in payload
    assert '"equipment"' not in payload['input'] and key=='test-secret'
    assert 'test-secret' not in json.dumps(result)

def test_numeric_hallucination_and_provider_failure_fall_back(monkeypatch):
    monkeypatch.setenv('TEAMLAB_OLLAMA_MODEL','test-local')
    monkeypatch.setattr(ex,'_post',lambda *a,**k:{'message':{'content':'This team deals 999999999999 DPS.'}})
    result=client.post('/api/explanations',json=BASE|{'provider':'ollama'}).json()
    assert result['provider']=='deterministic' and 'unsupported statement' in result['notice']
    monkeypatch.setattr(ex,'_post',lambda *a,**k:(_ for _ in ()).throw(ValueError('sensitive remote body')))
    result=client.post('/api/explanations',json=BASE|{'provider':'ollama'}).json()
    assert 'sensitive remote body' not in json.dumps(result) and result['provider']=='deterministic'

def test_local_adapter_rejects_cloud_models_and_no_redirects(monkeypatch):
    monkeypatch.setenv('TEAMLAB_OLLAMA_MODEL','model:cloud')
    assert not client.get('/api/explanations/providers').json()['ollama_configured']
    with pytest.raises(ex.ProviderUnavailable):ex.NoRedirect().redirect_request(None,None,None,None,None,None)

def test_provider_capacity_falls_back_without_network(monkeypatch):
    monkeypatch.setenv('TEAMLAB_OLLAMA_MODEL','test-local')
    monkeypatch.setattr(ex,'_post',lambda *a,**k:pytest.fail('Busy provider was contacted'))
    assert ex._slots.acquire(blocking=False) and ex._slots.acquire(blocking=False)
    try:
        result=client.post('/api/explanations',json=BASE|{'provider':'ollama'}).json()
        assert result['provider']=='deterministic' and 'busy' in result['notice']
    finally: ex._slots.release();ex._slots.release()

def test_client_cannot_supply_counterfeit_calculations():
    assert client.post('/api/explanations',json=BASE|{'score':999999}).status_code==422

def test_repeated_explanations_do_not_change_rankings():
    before=client.post('/api/recommendations',json={'team':BASE['team']}).json()
    for question in ['What reaction issues?','What is missing?','What shield or healing?','How does C6 change it?']:
        assert client.post('/api/explanations',json=BASE|{'question':question}).json()['ranking_changed'] is False
    assert client.post('/api/recommendations',json={'team':BASE['team']}).json()==before

def test_unknown_data_and_comparison_followups():
    roster=load_characters();unknown=roster[3].model_copy(update={'key':'FutureHero','name':'Unknown','roles':[]})
    response=recommend(roster[:3],roster+[unknown],Mode.damage)
    evidence=ex.evidence_for(response,'FutureHero')
    text=ex.deterministic_reply(evidence,'What is missing?')
    assert 'unranked' in text and 'not evidence' in text and 'unknown' in text.lower()
    data=client.post('/api/explanations',json=BASE|{'other_candidate':'Neuvillette','question':'Compare trade-offs'}).json()
    assert 'different drivers' in data['text'] and 'different units' in data['text']

def test_cache_invalidates_when_account_changes_and_returns_independent_results(tmp_path):
    clear_caches();store=AccountStore(tmp_path/'accounts.sqlite3')
    _,initial=active_characters(store);assert len(initial)==12
    raw=json.loads(Path('tests/fixtures/synthetic-good-v3.json').read_text(encoding='utf-8'));raw['characters']=raw['characters'][:3]
    store.save(parse_good(json.dumps(raw).encode()))
    _,changed=active_characters(store);assert len(changed)==3
    store.use_demo();_,demo=active_characters(store);assert len(demo)==12
    one=client.post('/api/recommendations',json={'team':BASE['team']}).json();one['results'][0]['score']=999
    two=client.post('/api/recommendations',json={'team':BASE['team']}).json();assert two['results'][0]['score']!=999

def test_bundle_integrity_and_no_unreviewed_source_activation(tmp_path,monkeypatch):
    assert check_bundle()['status']=='ok'
    monkeypatch.setattr(updater,'download',lambda *a:pytest.fail('Unreviewed update downloaded data'))
    with pytest.raises(ValueError,match='review'):updater.update('a'*40,'b'*40)

def test_dry_run_does_not_write_or_activate(tmp_path,monkeypatch):
    before=(Path('data/game/catalog.json')).read_bytes()
    target=tmp_path/'uncreated';monkeypatch.setattr(updater,'TARGET',target)
    def download(repo,commit,path):
        if path.endswith('.gzip'):return (Path('data/game')/(Path(path).name.removeprefix('english-').replace('.min.json.gzip','-371c228c.json.gz'))).read_bytes()
        if '/consts/' in path:return (Path('data/game')/('good-'+Path(path).stem+'-05c37068.ts')).read_bytes()
        if path.endswith('artifact_main.json'):return Path('data/game/artifact-main-05c37068.json').read_bytes()
        if path.endswith('reaction.ts'):
            levels=json.loads(Path('data/game/reaction-level-05c37068.json').read_text(encoding='utf-8'))['level_multipliers']
            crystal=json.loads(Path('data/game/crystallize-levels.json').read_text(encoding='utf-8'))['level_multipliers']
            return ('const transLvlMultis = '+json.dumps(levels).replace('null','Number.NaN')+';\nconst cryLvlMultis = '+json.dumps(crystal).replace('null','Number.NaN')+';').encode()
        pytest.fail('Unexpected public file in dry run: '+path)
    monkeypatch.setattr(updater,'download',download)
    updater.update(dry_run=True)
    assert not target.exists() and Path('data/game/catalog.json').read_bytes()==before
