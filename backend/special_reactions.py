"""KQM Lunar/Stellar per-event formulas, separated from application/ownership timelines."""
import itertools
import json
import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .catalog import ROOT
from .damage import resistance_multiplier

SPEC = json.loads((ROOT/'data/mechanics/special-reactions.json').read_text(encoding='utf-8'))
LEVELS = json.loads((ROOT/'data/game/reaction-extended.json').read_text(encoding='utf-8'))['level_multipliers']
Reaction = Literal['Lunar-Charged','Lunar-Bloom','Lunar-Crystallize','Stellar-Conduct','Stellar-Swirl']


class Contributor(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str = Field(min_length=1,max_length=128)
    level: int | None = Field(default=None,ge=1,le=100,strict=True)
    em: float | None = Field(default=None,ge=0,le=1e6,allow_inf_nan=False)
    crit_rate: float | None = Field(default=None,ge=0,le=1,allow_inf_nan=False)
    crit_damage: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)
    scaling_base: float | None = Field(default=None,ge=0,le=1e12,allow_inf_nan=False)
    base_bonus: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)
    reaction_bonus: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)
    additive_base: float | None = Field(default=None,ge=0,le=1e12,allow_inf_nan=False)
    elevation_bonus: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)


class SpecialReactionRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    reaction: Reaction
    kind: Literal['reaction','direct']
    contributors: list[Contributor] = Field(min_length=1,max_length=4)
    crit_mode: Literal['expected','noncrit','crit'] = 'expected'
    resistance: float = Field(default=.1,ge=-5,le=10,allow_inf_nan=False)
    polestar_hits: int | None = Field(default=None,ge=0,le=12,strict=True)
    swirl_phase: Literal['initial','explosion'] = 'initial'
    vortex_level: Literal[1,2] | None = None

    @model_validator(mode='after')
    def distinct_and_direct(self):
        if len({c.key for c in self.contributors})!=len(self.contributors):
            raise ValueError('Contributor identities must be distinct.')
        if self.kind=='direct' and len(self.contributors)!=1:
            raise ValueError('A direct talent hit has exactly one attacker.')
        return self


def em_bonus(em):
    return 6*em/(2000+em)


def polestar_buffs(hits):
    if not isinstance(hits,int) or isinstance(hits,bool) or not 0<=hits<=12:
        raise ValueError('Confirmed Polestar applications must be an integer from 0 to 12.')
    multiplier = SPEC['polestar_multipliers'][hits]
    return {'reaction_multiplier':multiplier,'cryo_electro_damage_bonus':.2*multiplier,'physical_resistance_reduction':.4,
            'recorded_applications':hits,'duration_seconds':4,
            'note':'Confirmed ICD-filtered Cryo/Electro applications in the preceding 4s window; creation hit excluded. No automatic timeline inferred.'}


def moonsign_team_bonus(element,stats):
    """Magnitude for the most recent eligible non-Moonsign Skill/Burst caster, at Gleam 2."""
    stat,factor = ('atk',.00009) if element in ('Pyro','Electro','Cryo') else ('hp',.000006) if element=='Hydro' else ('def',.0001) if element=='Geo' else ('em',.000225) if element in ('Anemo','Dendro') else (None,None)
    if stat is None or stats.get(stat) is None: return None
    value=stats[stat]
    if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or value<0:
        raise ValueError('Moonsign caster stat must be finite and nonnegative.')
    return min(.36,factor*value)


def multiplier(body):
    if body.reaction=='Lunar-Charged': return 3
    if body.reaction=='Lunar-Crystallize': return 1.6
    if body.reaction=='Lunar-Bloom': return 1
    if body.reaction=='Stellar-Conduct':
        return SPEC['polestar_multipliers'][body.polestar_hits] if body.polestar_hits is not None else None
    if body.kind=='direct': return 1
    if body.swirl_phase=='initial': return .75
    return {1:2,2:3}.get(body.vortex_level)


def calculate(body):
    body=SpecialReactionRequest.model_validate(body) if isinstance(body,dict) else body
    source=SPEC['sources']['lunar' if body.reaction.startswith('Lunar') else 'stellar']
    result={'reaction':body.reaction,'kind':body.kind,'value':None,'missing':[],
            'source':source,'classification':'conditional damage per event; not team DPS or inferred reaction count',
            'assumptions':['Contributors/applications and modifier activation are explicitly supplied.',
                'Bonuses are fractions: 0.20 means 20%. Ordinary DMG%, enemy DEF and DEF reduction do not enter this formula.',
                'Shared reaction contributors roll CRIT independently, then realized contributions are ranked in each outcome.']}
    if body.kind=='reaction' and body.reaction in ('Lunar-Bloom','Stellar-Conduct'):
        return result|{'value':0,'note':'The reaction itself deals no damage. Damage from character abilities uses the separate direct formula; resource/field effects are not zeroed.'}
    factor=multiplier(body)
    if factor is None: result['missing'].append('Confirmed Polestar count or Stellar Vortex level required.')
    common=['em','base_bonus','reaction_bonus','additive_base','elevation_bonus']
    common+=['level'] if body.kind=='reaction' else ['scaling_base']
    if body.crit_mode=='expected': common+=['crit_rate','crit_damage']
    elif body.crit_mode=='crit': common+=['crit_damage']
    for c in body.contributors:
        result['missing'] += [c.key+': '+field for field in common if getattr(c,field) is None]
    if result['missing']: return result
    bases=[]
    for c in body.contributors:
        scaling=LEVELS[c.level] if body.kind=='reaction' else c.scaling_base
        base=(factor*scaling*(1+c.base_bonus)*(1+em_bonus(c.em)+c.reaction_bonus)+c.additive_base)
        base*=resistance_multiplier(body.resistance)*(1+c.elevation_bonus)
        bases.append(base)
    if body.kind=='direct':
        c=body.contributors[0]
        crit=1 if body.crit_mode=='noncrit' else 1+c.crit_damage if body.crit_mode=='crit' else 1+c.crit_rate*c.crit_damage
        return result|{'value':bases[0]*crit,'noncrit_value':bases[0],'reaction_multiplier':factor,'contributors':[c.key]}
    states=[]
    for c in body.contributors:
        if body.crit_mode=='expected': states.append([(False,1-c.crit_rate),(True,c.crit_rate)])
        else: states.append([(body.crit_mode=='crit',1)])
    expected=second_moment=crit_probability=0.
    contributions={c.key:0. for c in body.contributors}
    for outcome in itertools.product(*states):
        probability=math.prod(item[1] for item in outcome)
        if not probability: continue
        values=[(bases[i]*(1+(body.contributors[i].crit_damage or 0) if item[0] else 1),i,item[0]) for i,item in enumerate(outcome)]
        values.sort(key=lambda item:-item[0])
        total=0.
        for rank,(value,index,_) in enumerate(values):
            weighted=value*SPEC['contributor_weights'][rank]
            total+=weighted;contributions[body.contributors[index].key]+=probability*weighted
        expected+=probability*total;second_moment+=probability*total*total
        if values[0][2]:crit_probability+=probability
    return result|{'value':expected,'standard_deviation':math.sqrt(max(0,second_moment-expected*expected)),
                   'contributors':contributions,'contributor_weights':SPEC['contributor_weights'],
                   'final_crit_probability':crit_probability,'reaction_multiplier':factor,
                   'ranking_method':'Rank realized damage separately for each CRIT outcome; do not rank averaged individual values.'}
