import pytest
from backend.scoring import RULES, ScoringRules
from backend.catalog import load_characters
from backend.models import Mode
from backend.recommendations import recommend

def test_custom_rules_affect_overall_but_not_damage(monkeypatch):
    owned=load_characters();core=owned[:3]
    initial=recommend(core,owned,Mode.synergy)
    damage=recommend(core,owned,Mode.damage)
    monkeypatch.setattr('backend.recommendations.RULES',RULES.model_copy(update={'overall_damage':10,'overall_defense':0,'overall_reaction':0,'same_element_energy':0,'field_conflict_penalty':0}))
    changed=recommend(core,owned,Mode.synergy)
    assert [r['score'] for r in initial['results']] != [r['score'] for r in changed['results']]
    assert [r['score'] for r in damage['results']]==[r['score'] for r in recommend(core,owned,Mode.damage)['results']]

@pytest.mark.parametrize('change',[{'useful_em_points':-1},{'defense_healing_credit':2},{'overall_damage':float('inf')},{'fake':1}])
def test_invalid_configuration_fails_explicitly(change):
    with pytest.raises(ValueError):ScoringRules.model_validate(RULES.model_dump()|change)
