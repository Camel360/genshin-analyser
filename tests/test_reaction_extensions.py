import pytest
from backend.reaction_reference import reaction_event

def test_current_shatter_and_single_ec_tick_coefficients():
    assert reaction_event('Shattered',90,0)==pytest.approx(3*1446.8535*.9)
    assert reaction_event('Electro-Charged tick',90,0)==pytest.approx(2*1446.8535*.9)

def test_crystallize_is_shield_not_damage_and_no_resistance_multiplier():
    assert reaction_event('Crystallize',90,0)==pytest.approx(1851.0603)
    assert reaction_event('Crystallize',90,1400,resistance=.9)==pytest.approx(1851.0603*(1+20/9))
    assert reaction_event('Crystallize',100,0) is None
