import json
from pathlib import Path
import pytest
from backend.account import build_characters
from backend.good import parse_good
from backend.effects import effects_for, collect_effects
from backend.damage import Event, event_damage
from backend.survival import defense_for, defensive_increment
from backend.stats import talent_param
from backend.models import CombatConditions
from backend.explanations import render_selected_statements, statement_choices, evidence_for, ProviderUnavailable
from backend.recommendations import recommend
from backend.models import Mode
from tools.extend_support_mechanics import build

@pytest.fixture
def roster():
    raw=json.loads(Path('tests/fixtures/synthetic-good-v3.json').read_text())
    for key in ('Jean','Furina'):
        raw['characters'].append(dict(key=key,level=90,ascension=6,constellation=0,talent=dict(auto=9,skill=9,burst=9)))
        raw['weapons'].append(dict(key='FavoniusSword',level=90,ascension=6,refinement=1,location=key))
        for a in raw['artifacts'][:5]: raw['artifacts'].append(a|dict(location=key))
    return {c.key:c for c in build_characters(parse_good(json.dumps(raw).encode()))}

def test_support_data_reproduces_exactly():
    assert build()==json.loads(Path('data/mechanics/supports.json').read_text())

def test_jean_atk_healing_and_c6(roster):
    j=roster['Jean']; active=roster['Sucrose']; stats={k:c.stats for k,c in roster.items()}
    assert j.stats['complete']
    v=j.stats['values']
    expected=(v['atk']*(4.2704+10*.42704)+3132+10*313.2)*(1+v['healing_bonus'])
    assert defense_for(j,active,stats)['healing']==pytest.approx(expected,abs=1)
    j.constellation=6
    result=defense_for(j,active,stats)
    assert result['damage_reduction']==.35 and result['damage_reduction_coverage']==.5
    effects=effects_for(j,[j,active],stats,active.key,None,{'jean_particle_pickup':True})
    assert next(e for e in effects if e.id=='jean_c4').element=='Anemo'
    speed=next(e for e in effects if e.id=='jean_c2')
    hit=Event('reference','Anemo','normal',{'atk':1},1)
    assert event_damage(active,hit,active.stats['values'],[speed],active.key)==event_damage(active,hit,active.stats['values'],[],active.key)

def test_furina_caps_talent_upgrades_and_burst_starter(roster):
    f=roster['Furina']; active=roster['Sucrose']; stats={k:c.stats for k,c in roster.items()}
    def buff(points): return next(e for e in effects_for(f,[f,active],stats,active.key,None,{'furina_fanfare':points}) if e.id=='furina_fanfare')
    assert buff(0).magnitude==0
    assert buff(400).magnitude==pytest.approx(300*.0023)
    f.constellation=1
    assert buff(0).magnitude==pytest.approx(150*.0023)
    assert buff(400).magnitude==pytest.approx(400*.0023)
    event=Event('Let the People Rejoice cast','Hydro','burst',{'hp':1},1)
    assert event_damage(f,event,f.stats['values'],[buff(400)],active.key)==event_damage(f,event,f.stats['values'],[buff(0)],active.key)
    f.constellation=3
    assert buff(400).magnitude==pytest.approx(400*.0029)

def test_furina_incoming_healing_additive_and_arlecchino_block(roster):
    f=roster['Furina']; j=roster['Jean']; active=roster['Sucrose']; stats={k:c.stats for k,c in roster.items()}
    effects=collect_effects([f,j,active],stats,active.key,None,{'furina_fanfare':300})
    base=defense_for(j,active,stats)['healing']; enhanced=defense_for(j,active,stats,effects=effects)['healing']
    assert enhanced/base==pytest.approx((1+j.stats['values']['healing_bonus']+.27)/(1+j.stats['values']['healing_bonus']),abs=.0001)
    increment=defensive_increment(f,[j,active],active,stats,effects=effects)
    assert increment['core_healing_change']==pytest.approx(enhanced-base,abs=.2)
    assert increment['increment_score']>0
    arle=active.model_copy(update={'key':'Arlecchino','name':'Arlecchino'})
    stats[arle.key]=active.stats
    assert defense_for(j,arle,stats,effects=effects)['healing']==0

@pytest.mark.parametrize('conditions',[{'furina_fanfare':401},{'furina_fanfare':True},{'furina_fanfare':1.5},{'jean_particle_pickup':'yes'}])
def test_new_conditions_strict(conditions):
    with pytest.raises(ValueError): CombatConditions.model_validate(conditions)

def test_provider_cannot_render_new_mechanics_or_reused_numbers(roster):
    owned=list(roster.values()); evidence=evidence_for(recommend(owned[:3],owned,Mode.damage),'Bennett')
    choices=statement_choices(evidence)
    for answer in ('Bennett grants 15% Hydro damage.', '{"statement_ids":["s1"],"claim":"fake"}', '{"statement_ids":["invented"]}', '{"statement_ids":["s1","s1"]}'):
        with pytest.raises(ProviderUnavailable): render_selected_statements(answer,choices,evidence,'buffs')
    rendered=render_selected_statements('{"statement_ids":["s1"]}',choices,evidence,'buffs')
    assert choices['s1'] in rendered and 'not simulated' in rendered
