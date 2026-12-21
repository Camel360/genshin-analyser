import copy
import hashlib
from fastapi.testclient import TestClient
from backend.main import app
from backend.catalog import GAME_DATA
from backend.kit_coverage import ACCEPTANCE,required_components,character_coverage,roster_coverage,evidence_errors


def test_every_combat_identity_requires_every_source_talent_and_c1_c6():
    report=roster_coverage()
    assert report['combat_identities']==127
    assert set(report['noncombat_identities'])=={'Manekin','Manekina'}
    assert report['fully_validated']==0 and report['not_full']==127
    for key,info in GAME_DATA['characters'].items():
        requirements=required_components(key)
        if not requirements:continue
        assert {'attacks.normal','attacks.charged','attacks.plunging','rotation.ranking','rotation.repeat'}<=requirements.keys()
        assert {'constellation.c'+str(i) for i in range(1,7)}<=requirements.keys()
        assert {'talent.'+identity for identity,row in (info.get('talents') or {}).items() if isinstance(row,dict) and row.get('name')}<=requirements.keys()


def test_finite_evaluation_or_partial_profile_cannot_establish_full_acceptance():
    document=copy.deepcopy(ACCEPTANCE);document['game_version']='test-version'
    document['characters']['Jean']={key:{'status':'independently_validated','finite_checks':100000,'independent_oracle':False}
                                  for key in required_components('Jean')}
    row=character_coverage('Jean',document)
    assert row['reference_profile']=='partial' and not row['full_kit_and_rotation']
    assert row['validated_requirements']==0


def test_tampered_and_private_evidence_cannot_certify_mechanics(tmp_path):
    for directory in ['backend','tests','tests/fixtures','data/accounts']:(tmp_path/directory).mkdir(parents=True,exist_ok=True)
    for path in ['backend/fixture.py','tests/test_fixture.py','tests/fixtures/oracle.json']:(tmp_path/path).write_text('fixture')
    digest=hashlib.sha256(b'fixture').hexdigest()
    record={'status':'independently_validated','independent_oracle':True,'source_urls':['https://example.com/reviewed'],
        'implementation':[{'path':'backend/fixture.py','sha256':digest}],
        'tests':[{'path':'tests/test_fixture.py','sha256':digest}],
        'oracle':[{'path':'tests/fixtures/oracle.json','sha256':digest}]}
    assert evidence_errors(record,tmp_path)==[]
    (tmp_path/'backend/fixture.py').write_text('modified')
    assert 'implementation evidence hash mismatch.' in evidence_errors(record,tmp_path)
    record['oracle'][0]['path']='data/accounts/private.json'
    assert 'oracle evidence unavailable or private.' in evidence_errors(record,tmp_path)
    record['oracle'][0]['path']='../../elsewhere'
    assert 'oracle evidence path invalid.' in evidence_errors(record,tmp_path)


def test_read_only_api_reports_actual_completion_without_changing_account():
    client=TestClient(app);before=client.get('/api/account').json()
    report=client.get('/api/data/coverage').json()['full_kit_coverage']
    assert report['fully_validated']==0 and len(report['characters'])==129
    jean=client.get('/api/data/characters/Jean').json()['structured_capabilities']['full_kit_coverage']
    assert not jean['full_kit_and_rotation'] and jean['required_requirements']>20
    assert client.get('/api/account').json()==before
