"""Reproduce authored Phase 4 facts without opening any account data."""
import copy
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
base=json.loads((ROOT/'data/mechanics/phase3.json').read_text(encoding='utf-8'))
profiles=copy.deepcopy(base['profiles'])
catalog=json.loads((ROOT/'data/game/catalog.json').read_text(encoding='utf-8'))

def source(path):
    return dict(name='KQM researched mechanics + pinned talent coefficients',url='https://library.keqingmains.com/characters/'+path,
                verified_on='2026-10-12',game_version=None,status='reviewed')

def profile(key,path,field='off'):
    p=dict(key=key,field=field,normal_driver=True,blocks_external_healing=False,abilities=[],damage=[],applications=[],talent_bonuses=[],
           source=source(path),limitations=['Partial researched package; unlisted constellations, newer combat systems and energy sustainability remain unsupported.'])
    c=catalog['characters'][key]
    for name,record in c['constellations'].items():
        if not isinstance(record,dict): continue
        for slot,label in [('auto','combat1'),('skill','combat2'),('burst','combat3')]:
            if 'Increases the Level of '+c['talents'][label]['name'] in record.get('description','') and 'by 3' in record['description']:
                p['talent_bonuses'].append(dict(at=int(name[1:]),talent=slot,amount=3,source_path=name))
    profiles[key]=p
    return p

def ability(p,id,name,kind,scope,formula,trigger,duration=None,c=0,a=0):
    p['abilities'].append(dict(id=id,name=name,kind=kind,scope=scope,formula=formula,trigger=trigger,duration=duration,
        min_constellation=c,min_ascension=a,source=p['source']))

def damage(p,id,talent,params,kind,count=1,snapshot=False,normals=False,driver=False):
    p['damage'].append(dict(id=id,talent=talent,params=params,kind=kind,count=count,snapshot=snapshot,needs_normals=normals,needs_driver=driver))

def application(p,id,group,gauge,hits,duration,icd_hits=3,icd_seconds=2.5,trigger='ability hits'):
    p['applications'].append(dict(id=id,ability=id,group=group,gauge=gauge,hits=hits,duration=duration,icd_hits=icd_hits,
        icd_seconds=icd_seconds,trigger=trigger,source=p['source']))

p=profile('Yelan','hydro/yelan')
damage(p,'Lingering Lifeline','skill',{'hp':'param1'},'skill')
damage(p,'Depth-Clarion cast','burst',{'hp':'param1'},'burst')
damage(p,'Exquisite Throw','burst',{'hp':'param2'},'burst',36,normals=True)
ability(p,'yelan_a1','Turn Control','buff','caster','yelan_hp','Party elemental diversity; additive HP%',a=1)
ability(p,'yelan_a4','Adapt With Ease','buff','active','yelan_ramp','Burst active: 1% +3.5% per second, cap 50%; cannot snapshot',15,a=4)
application(p,'Exquisite Throw','dice',1,36,12,3,2,'normal attacks')
p['limitations']+=['12 three-arrow waves assumed. C1 second skill, C2 extra arrows and C4 single-target HP stack supported. C6 special Breakthrough package omitted.']
ability(p,'yelan_c4','Bait-and-Switch','buff','party','yelan_c4','One Lifeline hits the single modeled enemy: one 10% HP stack',25,c=4)

p=profile('KukiShinobu','electro/kuki-shinobu')
damage(p,'Sanctifying Ring cast','skill',{'atk':'param1'},'skill')
damage(p,'Grass Ring ticks','skill',{'atk':'param4'},'skill',8)
damage(p,'Gyoei burst ticks','burst',{'hp':'param1'},'burst',7,True)
ability(p,'kuki_heal','Grass Ring healing','heal','active','kuki_heal','Ring ticks every 1.5s; C2 extends 12s to 15s',12)
ability(p,'kuki_a4','Heart\'s Repose','passive','caster','kuki_a4','Skill damage +25% EM; healing +75% EM',a=4)
ability(p,'kuki_a1','Breaking Free','passive','caster','kuki_a1','HP <=50% grants 15% healing bonus',a=1)
application(p,'Ring cast and ticks','ring',1,9,12)
p['limitations']+=['C2 tick count and C4 9.7% HP marks included with normal-hit triggers; C6 lethal-damage protection/low-HP EM excluded. Low-HP burst assumes 12 ticks; FPS can alter it. Hyperbloom ownership is only a conditional reference.']

p=profile('Beidou','electro/beidou')
damage(p,'Tidecaller','skill',{'atk':'param3'},'skill')
damage(p,'Stormbreaker cast','burst',{'atk':'param1'},'burst',snapshot=True)
damage(p,'Stormbreaker discharges','burst',{'atk':'param2'},'burst',12,True,normals=True)
ability(p,'beidou_dr','Thunderbeast mitigation','mitigation','active','beidou_dr','Burst active; normal/charged HIT trigger required for discharges',15)
ability(p,'beidou_c1','Sea Beast shield','shield','active','beidou_shield','Burst cast; 16% HP, neutral-damage absorption',15,c=1)
ability(p,'beidou_c6','Bane of Evil','debuff','enemy','beidou_shred','Within short range while burst active; excludes initial burst hit',15,c=6)
application(p,'Stormbreaker discharges','discharges',1,12,12,trigger='normal attack hits')
p['limitations']+=['Single target: no bounce amplification; C2 extra bounces need multiple targets and add no hits here. Raiden burst attacks do not trigger Stormbreaker. Tidecaller counter charges are an explicit assumption. C4 retaliation excluded.']

p=profile('SangonomiyaKokomi','hydro/sangonomiya-kokomi',field='flex')
damage(p,'Bake-Kurage ripples','skill',{'atk':'param3'},'skill',6,True)
damage(p,'Nereid cast','burst',{'hp':'param1'},'burst')
ability(p,'kokomi_heal','Bake-Kurage healing','heal','active','kokomi_heal','Six in-range jellyfish ticks; burst refresh timing not assumed',12)
ability(p,'kokomi_crit','Flawless Strategy','passive','caster','kokomi_crit','Unconditional +25% healing bonus and -100% CRIT Rate')
application(p,'Bake-Kurage ripples','jellyfish',1,6,12,1,0)
p['limitations']+=['Off-field six-tick jellyfish package and burst cast. On-field burst HP additions, Song of Pearls, C1 fish and jellyfish refresh are omitted; driver remains a normal-attacking reference.']

# Existing profiles: documented conditions rather than inferred full rotations.
for key,formula,name,trigger,a in [
    ('Zhongli','zhongli_a4','Dominance of Earth','Meteor adds 33% Max HP',4),
    ('Nahida','nahida_a4','Awakening Elucidated','Tri-Karma: EM above 200 grants up to 80% DMG and 24% CRIT Rate',4),
    ('Neuvillette','neuv_conditions','Draconic Glories / HP bonus','User-confirmed reaction stacks and fixed reference HP; C1/C2 applied',1),
    ('Noelle','noelle_conversion','Sweeping Time','On-field normal package; talent DEF conversion plus C6 50% DEF',0)]:
    ability(profiles[key],formula,name,'passive','caster',formula,trigger,a=a)
profiles['Zhongli']['limitations']=[s for s in profiles['Zhongli']['limitations'] if 'Planet Befall A4' not in s]+['Meteor A4 HP addition included; no petrification credit against bosses.']
profiles['Nahida']['limitations']=[s for s in profiles['Nahida']['limitations'] if 'A4' not in s]+['A4 Tri-Karma EM bonuses included dynamically. Burst elemental modifiers, A1 recursive EM and C2 Bloom crit remain excluded.']
profiles['Neuvillette']['limitations']=[s for s in profiles['Neuvillette']['limitations'] if 'A1' not in s]+['Confirmed reaction stacks, C1/C2 and fixed-HP A4 included. Self-drain/healing timeline and C6 extra beams remain excluded.']
profiles['Noelle']['limitations']=[s for s in profiles['Noelle']['limitations'] if 'Burst DEF' not in s]+['Four N1–N4 strings over 12s assumed with burst DEF conversion/C6. C4 shield-break damage and kill duration extensions omitted.']

out=base|dict(version='phase4-advanced-v1',profiles=profiles)
out['assumptions']+=['Reference HP is a fixed user condition, not a shared damage/healing trajectory.',
    'Conditional equipment triggers and stacks must be enabled explicitly; no automatic max-stack assumption.',
    'Gauge pair analysis is an isolated application into an assumed 1U aura, not a full team aura timeline.']
out['discrepancies'].append(dict(ability='Reaction coefficients',description='Pinned GO formula has older Overloaded/Superconduct coefficients; current KQM research lists 2.75 / 1.5.',
    resolution='Use current researched coefficients; retain only verified pinned level-1–90 multiplier data. Levels above 90 remain unknown.',source='https://library.keqingmains.com/combat-mechanics/elemental-effects/transformative-reactions'))
(ROOT/'data/mechanics/phase4.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('Authored 18 partial profiles.')
