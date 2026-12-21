"""Baseline equipped stats from pinned curves; unsupported contributions remain explicit."""
import gzip
import json
import re
from collections import Counter
from .catalog import ROOT, metadata, MANIFEST

DATA = ROOT / 'data' / 'game'
DB_COMMIT=MANIFEST['sources']['genshin_db']['commit'][:8]
GO_COMMIT=MANIFEST['sources']['good']['commit'][:8]
CHAR_DATA = json.loads(gzip.decompress((DATA / f'characters-{DB_COMMIT}.json.gz').read_bytes()))
WEAPON_DATA = json.loads(gzip.decompress((DATA / f'weapons-{DB_COMMIT}.json.gz').read_bytes()))
TALENT_DATA = json.loads(gzip.decompress((DATA / f'talents-{DB_COMMIT}.json.gz').read_bytes()))
MAIN_STATS = json.loads((DATA / f'artifact-main-{GO_COMMIT}.json').read_text(encoding='utf-8'))
PROP = {'FIGHT_PROP_HP_PERCENT':'hp_', 'FIGHT_PROP_ATTACK_PERCENT':'atk_', 'FIGHT_PROP_DEFENSE_PERCENT':'def_',
    'FIGHT_PROP_ELEMENT_MASTERY':'eleMas', 'FIGHT_PROP_CHARGE_EFFICIENCY':'enerRech_',
    'FIGHT_PROP_CRITICAL':'critRate_', 'FIGHT_PROP_CRITICAL_HURT':'critDMG_', 'FIGHT_PROP_HEAL_ADD':'heal_',
    'FIGHT_PROP_PHYSICAL_ADD_HURT':'physical_dmg_', 'FIGHT_PROP_FIRE_ADD_HURT':'pyro_dmg_',
    'FIGHT_PROP_WATER_ADD_HURT':'hydro_dmg_', 'FIGHT_PROP_ICE_ADD_HURT':'cryo_dmg_',
    'FIGHT_PROP_ELEC_ADD_HURT':'electro_dmg_', 'FIGHT_PROP_WIND_ADD_HURT':'anemo_dmg_',
    'FIGHT_PROP_ROCK_ADD_HURT':'geo_dmg_', 'FIGHT_PROP_GRASS_ADD_HURT':'dendro_dmg_'}
STAT_KEYS = set(MAIN_STATS['5']) | {'def','shield_strength','skill_dmg','burst_dmg','normal_dmg','charged_dmg','general_dmg'}


def two_piece(record):
    text = record.get('effect2Pc', '').strip()
    patterns = [(r'ATK \+([\d.]+)%\.?', 'atk_', .01), (r'HP \+([\d.]+)%\.?', 'hp_', .01),
        (r'DEF \+([\d.]+)%\.?','def_',.01), (r'Energy Recharge \+([\d.]+)%\.?','enerRech_',.01),
        (r'Elemental Mastery \+([\d.]+)\.?','eleMas',1),
        (r'Increases Elemental Mastery by ([\d.]+)\.','eleMas',1),
        (r'Increases Elemental Skill DMG by ([\d.]+)%\.','skill_dmg',.01),
        (r'Physical DMG(?: is increased by|) (?:\+)?([\d.]+)%\.?','physical_dmg_',.01),
        (r'Healing (?:Bonus|Effectiveness) \+([\d.]+)%\.?','heal_',.01),
        (r'Elemental Burst DMG \+([\d.]+)%\.?','burst_dmg',.01),
        (r'Elemental Skill DMG \+([\d.]+)%\.?','skill_dmg',.01),
        (r'CRIT Rate \+([\d.]+)%\.?','critRate_',.01)]
    for pattern, key, factor in patterns:
        match = re.fullmatch(pattern, text)
        if match: return {key:float(match[1])*factor}
    match = re.fullmatch(r'(Pyro|Hydro|Cryo|Electro|Anemo|Geo|Dendro|Physical) DMG Bonus \+([\d.]+)%\.?', text)
    if match: return {match[1].lower()+'_dmg_':float(match[2])*.01}
    match = re.fullmatch(r'Gain a ([\d.]+)% Geo DMG Bonus\.', text)
    if match: return {'geo_dmg_':float(match[1])*.01}
    # Exact reviewed exceptional descriptions, not a general talent text parser.
    special = {'MaidenBeloved':{'heal_':.15}, 'TenacityOfTheMillelith':{'hp_':.2},
        'MarechausseeHunter':{'normal_dmg':.15,'charged_dmg':.15}, 'GoldenTroupe':{'skill_dmg':.2},
        'RetracingBolide':{'shield_strength':.35}, 'ScrollOfTheHeroOfCinderCity':{}}
    return special.get(record.get('good_key'))


def baseline_stats(c):
    info = metadata('characters', c.key)
    unknown = []
    notes = ['Baseline stats exclude unsupported/conditional weapon passives, 4-piece effects and unlisted character passives.']
    if not info or c.ascension is None or not c.equipment:
        return {'values':None,'complete':False,'unknown':['Numeric equipment or character metadata unavailable.'],'notes':notes}
    slug = info['source_slug']
    source = CHAR_DATA['stats']['characters'].get(slug)
    curve = CHAR_DATA['curve']['characters'].get(str(c.level))
    if not source or not curve:
        return {'values':None,'complete':False,'unknown':['Character level curve unavailable.'],'notes':notes}
    modifiers = {key:0.0 for key in STAT_KEYS}
    base = {stat:source['base'][stat]*curve[source['curve'][stat]]+source['promotion'][c.ascension][stat]
            for stat in ('hp','attack','defense')}
    modifiers['critRate_'] = source['base'].get('critrate', .05)
    modifiers['critDMG_'] = source['base'].get('critdmg', .5)
    modifiers['enerRech_'] = 1.0
    specialized = source.get('specialized')
    promotion_value = source['promotion'][c.ascension].get('specialized', 0)
    if promotion_value:
        if specialized in PROP: modifiers[PROP[specialized]] += promotion_value
        else: unknown.append('Unknown character ascension stat.')
    weapons = c.equipment['weapons']
    weapon_attack = None
    weapon_key = None
    if len(weapons) != 1 or c.weapon_level is None:
        unknown.append('Missing/conflicting equipped weapon; no default weapon assumed.')
    else:
        weapon = weapons[0]; weapon_key=weapon['key']; w_info=metadata('weapons', weapon_key)
        ws = WEAPON_DATA['stats']['weapons'].get(w_info['source_slug']) if w_info else None
        wc = WEAPON_DATA['curve']['weapons'].get(str(weapon['level']))
        if ws and wc:
            weapon_attack = ws['base']['attack']*wc[ws['curve']['attack']]+ws['promotion'][weapon['ascension']]['attack']
            if ws['base'].get('specialized'):
                key=PROP.get(ws.get('specialized'))
                if key: modifiers[key] += ws['base']['specialized']*wc[ws['curve']['specialized']]
                else: unknown.append('Unknown weapon secondary stat.')
        else: unknown.append('Weapon curve unavailable.')
    artifacts = c.equipment['artifacts']
    slot_counts=Counter(a['slotKey'] for a in artifacts)
    if any(slot_counts[slot] != 1 for slot in ('flower','plume','sands','goblet','circlet')):
        unknown.append('Incomplete or ambiguous artifact slots; omitted stats are not assumed zero.')
    for a in artifacts:
        if slot_counts[a['slotKey']] != 1: continue
        values=MAIN_STATS.get(str(a['rarity']),{}).get(a['mainStatKey'])
        if values and a['level'] < len(values): modifiers[a['mainStatKey']] += values[a['level']]
        else: unknown.append('Unknown artifact main-stat magnitude.')
        for sub in a['substats']:
            if sub['key']=='' and sub['value']==0: continue  # GOOD empty substat placeholder.
            if sub['key'] in modifiers:
                modifiers[sub['key']] += sub['value']/100 if sub['key'].endswith('_') else sub['value']
            else: unknown.append('Unknown artifact substat: '+sub['key'])
        # astralMark is an inventory favorite marker, not a combat-stat effect.
    sets=Counter(a['setKey'] for a in artifacts if slot_counts[a['slotKey']] == 1)
    for key, count in sets.items():
        if count < 2: continue
        set_info=metadata('artifacts',key)
        bonuses=two_piece(set_info) if set_info else None
        if bonuses is not None:
            for stat,value in bonuses.items(): modifiers[stat] += value
            if key=='ScrollOfTheHeroOfCinderCity':notes.append('Scroll 2-piece affects conditional Energy, not baseline stat lines; Energy readiness is not inferred.')
        else: unknown.append('Unsupported 2-piece stat effect: '+key)
    # Source-described unconditional passive relevant to modeled package.
    if c.key == 'Xingqiu' and c.ascension >= 4: modifiers['hydro_dmg_'] += .2
    if c.key=='Citlali' and c.constellation>=2:modifiers['eleMas']+=125
    if c.key == 'SangonomiyaKokomi':
        modifiers['heal_']+=.25
        modifiers['critRate_']-=1
    refinement=c.refinement or 1
    if weapon_key=='StarcallersWatch':modifiers['eleMas']+=100+25*(refinement-1)
    if weapon_key=='SymphonistOfScents':modifiers['atk_']+=.12+.03*(refinement-1)
    if weapon_key in ('PrimordialJadeCutter','AquaSimulacra','StaffOfHoma'):
        modifiers['hp_']+=({'PrimordialJadeCutter':.2+.05*(refinement-1),
            'AquaSimulacra':.16+.04*(refinement-1),'StaffOfHoma':.2+.05*(refinement-1)})[weapon_key]
    if c.key == 'RaidenShogun' and c.ascension >= 4: modifiers['electro_dmg_'] += max(0,modifiers['enerRech_']-1)*.4
    values={'base_hp':base['hp'],'base_atk':base['attack']+weapon_attack if weapon_attack is not None else None,
        'atk_percent':modifiers['atk_'],'base_def':base['defense'],'hp':base['hp']*(1+modifiers['hp_'])+modifiers['hp'],
        'atk':(base['attack']+weapon_attack)*(1+modifiers['atk_'])+modifiers['atk'] if weapon_attack is not None else None,
        'def':base['defense']*(1+modifiers['def_'])+modifiers['def'],'em':modifiers['eleMas'],
        'crit_rate':modifiers['critRate_'],'crit_damage':modifiers['critDMG_'],'er':modifiers['enerRech_'],
        'healing_bonus':modifiers['heal_'],'shield_strength':modifiers['shield_strength'],
        'damage_bonus':{element:modifiers[element.lower()+'_dmg_']+modifiers['general_dmg'] for element in ('Pyro','Hydro','Cryo','Electro','Anemo','Geo','Dendro','Physical')},
        'kind_bonus':{kind:modifiers[kind+'_dmg'] for kind in ('normal','charged','skill','burst')},
        'weapon_key':weapon_key,'sets':dict(sets)}
    if weapon_key=='PrimordialJadeCutter' and values['atk'] is not None: values['atk']+=values['hp']*(.012+.003*(refinement-1))
    if weapon_key=='StaffOfHoma' and values['atk'] is not None: values['atk']+=values['hp']*(.008+.002*(refinement-1))
    if sets.get('EmblemOfSeveredFate',0)>=4: values['kind_bonus']['burst'] += min(.75,.25*values['er'])
    if sets.get('GoldenTroupe',0)>=4:
        values['kind_bonus']['skill'] += .25
        notes.append('Golden Troupe extra off-field 25% is applied per eligible damage component.')
    return {'values':values,'complete':not unknown,'unknown':sorted(set(unknown)),'notes':notes,
        'source':'Pinned genshin-db level curves, GO main stats, exported substats, reviewed simple 2-piece effects.'}


def talent_level(c, slot):
    from .mechanics import get_profile
    index={'auto':0,'skill':1,'burst':2}[slot]
    level=c.talents[index]
    # GOOD canonical base talents are <=10. Larger exports are ambiguous: never double-add.
    if level>10: return level, 'Exported value above 10 treated as effective talent; encoding is ambiguous.'
    p=get_profile(c.key)
    if p:
        level+=sum(b['amount'] for b in p.talent_bonuses if b['talent']==slot and c.constellation>=b['at'])
    else:
        from .capabilities import talent_upgrades
        info=metadata('characters',c.key)
        if info:level+=sum(b['amount'] for b in talent_upgrades(info) if b['talent']==slot and c.constellation>=b['at'])
    return min(15,level),None


def talent_param(c, slot, parameter, extra_levels=0):
    info=metadata('characters',c.key)
    if not info: return None
    slug=c.key.lower() if c.key.startswith('Traveler') else info['source_slug']
    data=TALENT_DATA['stats']['talents'].get(slug,{}).get({'auto':'combat1','skill':'combat2','burst':'combat3'}[slot],{})
    values=data.get(parameter)
    level,_=talent_level(c,slot)
    level=min(15,level+extra_levels)
    return values[level-1] if values and level <= len(values) else None
