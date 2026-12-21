import copy
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from backend.main import app
from backend.special_reactions import calculate,polestar_buffs,moonsign_team_bonus,SpecialReactionRequest


def contributor(key='one',**changes):
    return dict(key=key,level=90,em=0.,crit_rate=0.,crit_damage=1.,scaling_base=1000.,
                base_bonus=0.,reaction_bonus=0.,additive_base=0.,elevation_bonus=0.)|changes


def request(reaction='Lunar-Charged',kind='reaction',**changes):
    return dict(reaction=reaction,kind=kind,contributors=[contributor()])|changes


def test_direct_lunar_separates_three_bonus_classes_and_additive_position():
    body=request(kind='direct',contributors=[contributor(base_bonus=.2,reaction_bonus=.3,additive_base=40.,elevation_bonus=.1,crit_rate=.5)])
    assert calculate(body)['value']==pytest.approx(7009.2)


def test_single_contributor_reaction_uses_absolute_sixty_percent_weight():
    assert calculate(request())['value']==pytest.approx(1446.8535*3*.6*.9)
    assert calculate(request('Lunar-Crystallize'))['value']==pytest.approx(1446.8535*1.6*.6*.9)


def test_four_equal_noncrit_contributors_use_full_weight_sum():
    body=request(contributors=[contributor(str(i)) for i in range(4)])
    result=calculate(body)
    assert result['value']==pytest.approx(1446.8535*3*.9)
    assert sum(result['contributors'].values())==pytest.approx(result['value'])


def test_expected_crit_ranks_each_realized_outcome_not_mean_contributions():
    body=request(resistance=0.,contributors=[contributor(str(i),crit_rate=.5) for i in range(2)])
    result=calculate(body)
    assert result['value']==pytest.approx(1446.8535*4.275)
    assert result['value']!=pytest.approx(1446.8535*4.05)
    assert result['final_crit_probability']==pytest.approx(.75)


@pytest.mark.parametrize('reaction',['Lunar-Charged','Lunar-Bloom','Lunar-Crystallize','Stellar-Swirl','Stellar-Conduct'])
def test_direct_damage_is_independent_of_level_with_fixed_attacker_stats(reaction):
    body=request(reaction,'direct',polestar_hits=12)
    before=calculate(body)['value']
    body['contributors'][0]['level']=10
    assert calculate(body)['value']==before


def test_stellar_swirl_phase_and_vortex_level():
    initial=calculate(request('Stellar-Swirl',swirl_phase='initial'))['value']
    one=calculate(request('Stellar-Swirl',swirl_phase='explosion',vortex_level=1))['value']
    two=calculate(request('Stellar-Swirl',swirl_phase='explosion',vortex_level=2))['value']
    assert one/initial==pytest.approx(2/.75)
    assert two/one==pytest.approx(1.5)
    assert calculate(request('Stellar-Swirl',swirl_phase='explosion'))['value'] is None


def test_polestar_table_includes_zero_to_one_discontinuity():
    assert polestar_buffs(0)['reaction_multiplier']==1
    assert polestar_buffs(1)['reaction_multiplier']==1.45
    assert polestar_buffs(12)['cryo_electro_damage_bonus']==pytest.approx(.4)
    body=request('Stellar-Conduct','direct',polestar_hits=0)
    value=calculate(body)['value'];body['polestar_hits']=1
    assert calculate(body)['value']/value==pytest.approx(1.45)
    assert calculate(request('Stellar-Conduct','direct'))['value'] is None


@pytest.mark.parametrize('reaction',['Lunar-Bloom','Stellar-Conduct'])
def test_reactions_with_no_immediate_damage_are_distinct_from_direct_talents(reaction):
    result=calculate(request(reaction))
    assert result['value']==0 and 'separate direct formula' in result['note']


def test_missing_bonus_does_not_silently_become_zero():
    body=request();body['contributors'][0].pop('base_bonus')
    result=calculate(body)
    assert result['value'] is None and 'one: base_bonus' in result['missing']


def test_generic_damage_def_and_invalid_inputs_are_rejected():
    for field in ['ordinary_damage_bonus','enemy_defense','defense_reduction']:
        with pytest.raises(ValidationError):SpecialReactionRequest.model_validate(request(**{field:1}))
    with pytest.raises(ValidationError):SpecialReactionRequest.model_validate(request(contributors=[contributor(em=float('inf'))]))
    with pytest.raises(ValidationError):SpecialReactionRequest.model_validate(request(polestar_hits=13))
    with pytest.raises(ValidationError):SpecialReactionRequest.model_validate(request(contributors=[contributor(),contributor()]))


def test_special_endpoint_is_separate_from_account_and_rankings():
    client=TestClient(app);before=client.get('/api/account').json()
    response=client.post('/api/formulas/special',json=request())
    assert response.status_code==200 and response.json()['value']>0
    assert client.get('/api/account').json()==before
    assert client.get('/api/formulas/special/spec').json()['contributor_weights']==[.6,.3,.05,.05]


@pytest.mark.parametrize('element,stat,value',[('Pyro','atk',4000),('Hydro','hp',60000),('Geo','def',3600),('Dendro','em',1600)])
def test_moonsign_bonus_category_caps_and_unknowns(element,stat,value):
    assert moonsign_team_bonus(element,{stat:value})==pytest.approx(.36)
    assert moonsign_team_bonus(element,{stat:value/2})==pytest.approx(.18)
    assert moonsign_team_bonus(element,{stat:value*2})==pytest.approx(.36)
    assert moonsign_team_bonus(element,{}) is None
