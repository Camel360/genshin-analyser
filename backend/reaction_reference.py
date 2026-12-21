"""Isolated gauge pair reasoning and conditional per-event damage, never inferred ownership."""
import json
from .catalog import ROOT, MANIFEST
from .damage import Event, resistance_multiplier
from .effects import eligible

LEVEL_DATA=json.loads((ROOT/f"data/game/reaction-level-{MANIFEST['sources']['good']['commit'][:8]}.json").read_text(encoding='utf-8'))
EXTENDED=json.loads((ROOT/'data/game/reaction-extended.json').read_text(encoding='utf-8'))
LEVELS=EXTENDED['level_multipliers']
if LEVELS[:91]!=LEVEL_DATA['level_multipliers']:raise ValueError('Reaction source constants disagree for shared levels; review required.')
CRYSTALLIZE=json.loads((ROOT/'data/game/crystallize-levels.json').read_text(encoding='utf-8'))['level_multipliers']
GAUGE_SOURCE='https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory'
TRANS_SOURCE='https://library.keqingmains.com/combat-mechanics/elemental-effects/transformative-reactions'
ADDITIVE_SOURCE='https://library.keqingmains.com/combat-mechanics/elemental-effects/additive-reactions'
AMP_SOURCE='https://library.keqingmains.com/combat-mechanics/elemental-effects/amplifying-reactions'
# (trigger, aura): reaction, gauge consumed per unit of trigger.
PAIRS={('Pyro','Hydro'):('Reverse Vaporize',.5),('Hydro','Pyro'):('Forward Vaporize',2),
       ('Cryo','Pyro'):('Reverse Melt',.5),('Pyro','Cryo'):('Forward Melt',2),
       ('Dendro','Hydro'):('Bloom',2),('Hydro','Dendro'):('Bloom',.5),
       ('Electro','Dendro'):('Quicken',1),('Dendro','Electro'):('Quicken',1),
       ('Electro','Pyro'):('Overloaded',1),('Pyro','Electro'):('Overloaded',1),
       ('Cryo','Electro'):('Superconduct',1),('Electro','Cryo'):('Superconduct',1)}

def gauge_pairs(c,others,streams):
    rows=[]
    for aura in sorted(others):
        pair=PAIRS.get((c.element,aura))
        if c.element=='Anemo' and aura in ('Pyro','Hydro','Electro','Cryo'): pair=(aura+' Swirl',.5)
        if not pair: continue
        for stream in streams:
            gauge=stream['gauge']
            if gauge is None: continue
            rows.append(dict(source=stream['name'],reaction=pair[0],trigger_element=c.element,aura_element=aura,
                trigger_gauge=gauge,assumed_aura=.8,consumption=gauge*pair[1],remaining=round(max(0,.8-gauge*pair[1]),3),
                consumed=min(.8,gauge*pair[1]),
                aura_lifetime=9.5,note='Isolated application into fresh 1U aura (0.8U after tax). No decay time elapsed; excess trigger does not become a new aura.',source_url=GAUGE_SOURCE))
    return rows

def reaction_event(name,level,em,resistance=.1,bonus=0):
    if not 1<=level<len(LEVELS): return None
    level_value=LEVELS[level]
    factors={'Hyperbloom':3,'Burgeon':3,'Bloom':2,'Overloaded':2.75,'Superconduct':1.5,'Swirl':.6,'Burning tick':.25,'Shattered':3,'Electro-Charged tick':2}
    if name=='Crystallize':return CRYSTALLIZE[level]*(1+(40/9)*em/(1400+em)+bonus) if level<len(CRYSTALLIZE) else None
    if name in factors: return factors[name]*level_value*(1+16*em/(2000+em)+bonus)*resistance_multiplier(resistance)
    if name in ('Aggravate','Spread'):
        return (1.15 if name=='Aggravate' else 1.25)*level_value*(1+5*em/(1200+em)+bonus)
    if name in ('Reverse Vaporize','Reverse Melt','Forward Vaporize','Forward Melt'):
        return (1.5 if name.startswith('Reverse') else 2)*(1+(25/9)*em/(1400+em)+bonus)
    return None

def references_for(c,others,stats,effects,driver,conditions,streams,swirl=None):
    build=stats[c.key]; v=build.get('values') or {}; names=[]; rows=[]
    if c.element=='Electro' and {'Hydro','Dendro'}<=others: names.append('Hyperbloom')
    if c.element=='Pyro' and {'Hydro','Dendro'}<=others: names.append('Burgeon')
    for pair in gauge_pairs(c,others,streams):
        name=pair['reaction']
        if name=='Quicken': name='Aggravate' if c.element=='Electro' else 'Spread'
        names.append(name)
    for name in sorted(set(names)):
        if 'Swirl' in name and name.split()[0]!=swirl: continue
        formula_name='Swirl' if 'Swirl' in name else name
        element={'Hyperbloom':'Dendro','Burgeon':'Dendro','Bloom':'Dendro','Overloaded':'Pyro','Superconduct':'Cryo',
            'Aggravate':'Electro','Spread':'Dendro'}.get(name,name.split()[0] if 'Swirl' in name else c.element)
        em=v.get('em',0); shred=0; bonus=0
        proxy=Event('Conditional reaction',element,'skill',{},1)
        for effect in effects:
            if effect.magnitude is None or not eligible(effect,c,proxy,driver): continue
            if effect.stat=='em': em+=effect.magnitude
            if effect.stat=='res_shred': shred+=effect.magnitude
        if v.get('sets',{}).get('FlowerOfParadiseLost',0)>=4 and name in ('Bloom','Hyperbloom','Burgeon'):
            bonus=.8 if conditions.get('equipment_triggers') else .4
        if v.get('sets',{}).get('ViridescentVenerer',0)>=4 and formula_name=='Swirl': bonus+=.6
        value=reaction_event(formula_name,c.level,em,.1-shred,bonus) if build['complete'] else None
        rows.append(dict(reaction=name,value=round(value,2) if value is not None else None,
            unit='base addition before DMG/CRIT/DEF/RES' if name in ('Aggravate','Spread') else 'hit multiplier' if 'Vaporize' in name or 'Melt' in name else 'damage per hypothetical event',
            em=round(em,1),owner=c.name,source_url=ADDITIVE_SOURCE if name in ('Aggravate','Spread') else AMP_SOURCE if 'Vaporize' in name or 'Melt' in name else TRANS_SOURCE,
            note='Only if this candidate owns the reaction. Not added to ranking or multiplied by application count. Assumed active buffs at t=0; later changes and Nahida C2 reaction crit omitted.'))
    return dict(gauge_pairs=gauge_pairs(c,others,streams),event_references=rows,
        level_source_url=EXTENDED['source_url'],crystallize_source_url='https://github.com/frzyc/genshin-optimizer/blob/'+MANIFEST['sources']['good']['commit']+'/libs/gi/formula/src/data/common/reaction.ts',
        ownership_note='Gauge compatibility does not establish trigger ownership. Core production, skill hitboxes, enemy movement and simultaneous auras can change outcomes. Transformative/additive constants cover 1–100 from the pinned engine; Crystallize above 90 remains unknown.')
