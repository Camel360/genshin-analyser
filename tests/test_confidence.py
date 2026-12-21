from backend.catalog import load_characters
from backend.models import Mode
from backend.recommendations import recommend
from backend.stats import baseline_stats
import pytest


def setup():
    roster = {c.key: c for c in load_characters()}
    return roster, [roster[k] for k in ('Xiangling', 'Xingqiu', 'Sucrose')]


def candidate(roster, core, key, mode, **kwargs):
    return next(row for row in recommend(core, list(roster.values()), mode, **kwargs)['results']
                if row['character']['key'] == key)


def test_unknown_driver_does_not_lower_independent_nahida_applications():
    roster, core = setup()
    # A basic record without an executable driver profile, as in an imported roster.
    driver = core[2].model_copy(deep=True, update={'key': 'UnmodeledDriver', 'name': 'Unmodeled driver'})
    roster[driver.key] = driver
    core[2] = driver
    row = candidate(roster, core, 'Nahida', Mode.reaction, driver=driver.key)
    assert row['context']['normal_attacks'] is None
    assert row['reaction']['applications'] == 8
    assert row['confidence_details']['level'] == 'limited'
    damage = candidate(roster, core, 'Nahida', Mode.damage, driver=driver.key)
    assert damage['confidence_details']['level'] == 'low'
    assert any(g['kind'] == 'core' and 'Unmodeled driver' in g['message'] for g in damage['confidence_details']['gaps'])


def test_actual_build_gap_is_named_without_discarding_known_applications():
    roster, core = setup()
    roster['Nahida'].stats['complete'] = False
    roster['Nahida'].stats['unknown'] = ['Missing/conflicting equipped weapon; no default weapon assumed.']
    row = candidate(roster, core, 'Nahida', Mode.reaction)
    assert row['reaction']['applications'] == 8
    assert row['confidence'] == 'Low · incomplete equipped build'
    assert any('Missing/conflicting equipped weapon' in gap['message'] for gap in row['confidence_details']['gaps'])


def test_unknown_normal_triggers_still_lower_coordinated_application_confidence():
    roster, core = setup()
    core[1] = roster['Bennett']
    driver = core[2].model_copy(deep=True, update={'key':'UnmodeledDriver','name':'Unmodeled driver'})
    roster[driver.key] = driver
    core[2] = driver
    row = candidate(roster, core, 'Xingqiu', Mode.reaction, driver=driver.key)
    assert row['confidence_details']['level'] == 'low'
    assert any(g['kind'] == 'application' for g in row['confidence_details']['gaps'])


def test_overall_confidence_exposes_omitted_personal_damage():
    roster, core = setup()
    roster['Nahida'].stats['complete'] = False
    roster['Nahida'].stats['unknown'] = ['Incomplete artifact slots.']
    row = candidate(roster, core, 'Nahida', Mode.synergy)
    assert row['score'] is not None
    assert any(g['kind'] == 'damage' for g in row['confidence_details']['gaps'])
    assert 'missing mechanics/build coverage' not in row['confidence']


@pytest.mark.parametrize('set_key', ['FlowerOfParadiseLost', 'GildedDreams', 'WanderersTroupe', 'Instructor'])
def test_equipped_em_sets_are_calculated_and_no_longer_false_build_gaps(set_key):
    roster, core = setup()
    c = roster['Nahida']
    # Compare the same exported stat lines with and without an active two-piece bonus.
    for index, artifact in enumerate(c.equipment['artifacts']):
        artifact['setKey'] = ['DeepwoodMemories','GladiatorsFinale','NoblesseOblige','EmblemOfSeveredFate','ViridescentVenerer'][index]
    without = baseline_stats(c)
    for artifact in c.equipment['artifacts'][:2]: artifact['setKey'] = set_key
    c.stats = baseline_stats(c)
    assert c.stats['complete']
    assert c.stats['values']['em'] == pytest.approx(without['values']['em'] + 80)
    row = candidate(roster, core, 'Nahida', Mode.reaction)
    assert not any(g['kind'] == 'build' for g in row['confidence_details']['gaps'])
