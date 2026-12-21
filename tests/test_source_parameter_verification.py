"""Ensure the cross-source checker detects disagreement rather than self-testing."""
import copy
from tools.verify_source_parameters import compare_sources


def fixture():
    # Use independent minimal extraction-shaped data, no cached source dependency.
    return {'char': {'skillParam': {}, 'data': {}}, 'weapon': {'data': {}}}


def test_missing_sources_cannot_be_reported_as_validated():
    report=compare_sources(fixture())
    assert report['checks']==0 and report['missing']
    assert all(row['combat_correctness']=='unverified' for row in report['characters'].values())
    assert all(row['passive_correctness']=='unverified' for row in report['weapons'].values())


def test_numeric_mismatch_is_retained_with_identity_and_level():
    from backend.stats import WEAPON_DATA
    from backend.catalog import GAME_DATA
    key='TheCatch';db=WEAPON_DATA['stats']['weapons'][GAME_DATA['weapons'][key]['source_slug']]
    port={'mainStat':{'base':db['base']['attack']},
          'ascensionBonus':{'atk':[p['attack'] for p in db['promotion']]}}
    good=fixture();good['weapon']['data'][key]=port
    assert compare_sources(good)['mismatches']==[]
    bad=copy.deepcopy(good);bad['weapon']['data'][key]['ascensionBonus']['atk'][3]+=1
    assert compare_sources(bad)['mismatches']==[{'identity':key,'parameter':'ascension3.attack',
        'genshin_db':db['promotion'][3]['attack'],'optimizer':db['promotion'][3]['attack']+1}]
