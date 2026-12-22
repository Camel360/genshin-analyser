"""Reproduce reviewed support additions, using public data only."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def build():
    document = json.loads((ROOT/'data/mechanics/phase4.json').read_text(encoding='utf-8'))
    catalog = json.loads((ROOT/'data/game/catalog.json').read_text(encoding='utf-8'))
    document = copy.deepcopy(document)
    def profile(key, path):
        source = dict(name='Reviewed combat mechanics', url=path if path.startswith('https://') else 'https://library.keqingmains.com/characters/'+path,
                      verified_on='2026-10-12', game_version=None, status='reviewed')
        p = dict(key=key, field='off', normal_driver=True, abilities=[], damage=[], applications=[],
                 talent_bonuses=[], limitations=[], source=source)
        for name, record in catalog['characters'][key]['constellations'].items():
            if not isinstance(record, dict): continue
            for slot, label in [('skill','combat2'),('burst','combat3')]:
                title = catalog['characters'][key]['talents'][label]['name']
                if 'Increases the Level of '+title in record.get('description','') and 'by 3' in record['description']:
                    p['talent_bonuses'].append(dict(at=int(name[1:]),talent=slot,amount=3,source_path=name))
        document['profiles'][key] = p
        return p
    def ability(p, id, name, kind, scope, duration, trigger, c=0):
        p['abilities'].append(dict(id=id,name=name,kind=kind,scope=scope,formula=id,duration=duration,
                                  trigger=trigger,min_constellation=c,source=p['source']))
    def damage(p, id, slot, stat, param):
        p['damage'].append(dict(id=id,talent=slot,params={stat:param},kind=slot,count=1))
    def app(p, id, gauge):
        p['applications'].append(dict(id=id,ability=id,group=id,gauge=gauge,hits=1,duration=0,
                                    icd_hits=1,icd_seconds=0,source=p['source']))
    p = profile('Jean','anemo/jean')
    damage(p,'Gale Blade tap','skill','atk','param1')
    damage(p,'Dandelion Breeze cast','burst','atk','param1')
    ability(p,'jean_heal','Dandelion Breeze healing','heal','party',10,'Party cast heal plus ten in-field active ticks')
    ability(p,'jean_c4','Lands of Dandelion','debuff','enemy',10,'Enemy remains inside Dandelion Field',4)
    ability(p,'jean_c6','Lion’s Fang','mitigation','active',10,'Active character remains inside the field',6)
    ability(p,'jean_c2','People’s Aegis','buff','party',15,'Explicitly confirmed Jean particle pickup',2)
    app(p,'Gale Blade tap',2); app(p,'Dandelion Breeze cast',2)
    p['limitations'] = ['Tap skill and burst cast only; hold C1, field boundary damage, normal-heal procs, fall damage and Sunfire omitted.',
        'C2 attack speed is reported but fixed action counts are not increased. C6 post-field protection and A4 energy refund are not simulated.',
        'Party cast healing is per recipient; active field healing assumes ten ticks. ATK buffs to healing are not incorporated.']
    p = profile('Furina','hydro/furina')
    damage(p,'Ousia Bubble','skill','hp','param1')
    damage(p,'Let the People Rejoice cast','burst','hp','param1')
    ability(p,'furina_fanfare','Universal Revelry','buff','party',18,'Confirmed maintained Fanfare; C1 starter and cap respected')
    ability(p,'furina_incoming','Universal Revelry healing bonus','buff','party',18,'Same confirmed Fanfare; incoming healing only')
    app(p,'Ousia Bubble',1); app(p,'Let the People Rejoice cast',1)
    for name, rule, timer in [('Usher',2,30),('Chevalmarin',2,30),('Crabaletta',1,0)]:
        p['applications'].append(dict(id=name,ability=name,group=name,gauge=1,hits=None,duration=20,
                                    icd_hits=rule,icd_seconds=timer,source=p['source']))
    p['limitations'] = ['Cast-only personal package: Salon attacks and sustained Hydro applications remain unknown, not zero facts.',
        'Reference assumes Ousia. Pneuma healing, HP drain, A1/A4, C2 overflow HP, C4 energy and C6 attacks/healing are not simulated.',
        'Fanfare is a confirmed maintained reference condition, not inferred from a healer or fixed HP. Burst cast uses only C1 starter stacks.']
    p=profile('Skirk','https://keqingmains.com/q/skirk-quickguide/')
    p['source']['verified_on']='2026-10-13'
    p['field']='on'
    # Explicit 3 N5 strings, not a simulated optimum, and no automatic Void Rift stacks.
    for index in range(1,8):
        p['damage'].append(dict(id='Seven-Phase hit '+str(index),talent='skill',params={'atk':'param'+str(index)},
            kind='normal',count=3,needs_driver=True))
    p['limitations']=['Reference assumes three complete N5 strings in Seven-Phase Flash, not an optimal rotation.',
        'Void Rift, Serpent Subtlety, C1/C4/C6, C2 resource changes and burst-only/split damage remain unmodeled. C2 ATK requires confirmed special Burst use.',
        'Skirk A4 uses only explicitly confirmed teammate-hit identities; no automatic maximum stacks.']
    p=profile('Escoffier','https://keqingmains.com/q/escoffier-quickguide/')
    p['source']['verified_on']='2026-10-13'
    damage(p,'Low-Temperature Cooking cast','skill','atk','param1')
    p['damage'].append(dict(id='Frosty Parfait',talent='skill',params={'atk':'param2'},kind='skill',count=20))
    damage(p,'Scoring Cuts cast','burst','atk','param1')
    ability(p,'escoffier_shred','Inspiration-Immersed Seasoning','debuff','enemy',20,'Skill/Burst hits before driver; Skill refreshes 12s debuff')
    p['abilities'][-1]['min_ascension']=4
    ability(p,'escoffier_c1','Pre-Dinner Dance','buff','party',15,'Skill/Burst cast; exactly four Hydro/Cryo party members',1)
    p['abilities'][-1]['min_ascension']=4
    ability(p,'escoffier_heal','Scoring Cuts + Rehab Diet','heal','party',9,'One party burst heal and nine active-character A1 ticks')
    p['limitations']=['One tap skill, twenty one-second Parfait hits and one burst are assumed; energy and misses remain unsolved.',
        'C2 additive stacks, C4 burst recovery and C6 healing remain unmodeled. A4 refresh assumes hits throughout the reference.']
    p=profile('Citlali','https://keqingmains.com/q/citlali-quickguide/')
    p['source']['verified_on']='2026-10-13'
    damage(p,'Obsidian Tzitzimitl cast','skill','atk','param1')
    # A4 Ice Storm EM term handled by the damage dispatcher.
    damage(p,'Ice Storm','burst','atk','param1')
    ability(p,'citlali_shred','Mamaloaco’s Frigid Rain','debuff','enemy',12,'Explicitly confirmed Frozen/Melt while Itzpapa is present')
    p['abilities'][-1]['min_ascension']=1
    ability(p,'citlali_c2_em','Heart Devourer’s Travail','buff','active',20,'Explicitly confirmed active Opal Shield/Itzpapa',2)
    ability(p,'citlali_c1_add','Opalstar Vestments','buff','active',20,'Explicitly confirmed Skill cast; first ten eligible driver damage hits',1)
    ability(p,'citlali_shield','Opal Shield','shield','active',20,'Skill cast')
    p['limitations']=['Skill cast and Ice Storm only; Frostfall Storm, skulls, Nightsoul point flow and C4/C6 are omitted.',
        'Frozen/Melt and Nightsoul/Scroll activation must be confirmed; Cryo element alone does not prove them.',
        'C1 uses only its ten initial blades; refresh blades and other characters consuming stacks are not inferred.']
    p=profile('Vodyanitsa','https://github.com/frzyc/genshin-optimizer/blob/05c370688e1acb500e7eb92e1c737d48150ab595/libs/gi/formula/src/data/char/Vodyanitsa.ts')
    p['source']['verified_on']='2026-10-13'
    damage(p,'Rechitativ cast','skill','hp','param1')
    damage(p,'Koda cast','burst','hp','param1')
    ability(p,'vodyanitsa_shred','Rechitativ resistance reduction','debuff','enemy',6,'Explicitly confirmed Horn hit')
    ability(p,'vodyanitsa_c2','Two Voices in Black and White','buff','active',5,'Confirmed Horn hit; no Wandering Vortex state',2)
    ability(p,'unmodeled_vodyanitsa_heal','Song of Ages Past healing','heal','active',None,'Skill Song state; healing timing/uptime not yet implemented')
    p['limitations']=['Pinned GO formula-source facts; release completeness and independent KQM corroboration remain unknown.',
        'Horn/song sustain, A4 finite additive stacks, C1/C4/C6 and Wandering Vortex are omitted.',
        'C2 is a five-second non-Vortex window, not automatically maintained for the whole rotation.']
    p=document['profiles']['Xiangling']
    p['source']['verified_on']='2026-10-16'
    for group,name,hits,duration,rule,timer in [('guoba','Guoba',4,7.1,1,0),('pyronado_swings','Burst opening swings',3,1.6,3,2.5)]:
        p['applications'].append(dict(id=name,ability=name,group=group,gauge=1,hits=hits,duration=duration,
            icd_hits=rule,icd_seconds=timer,source=p['source']))
    p['limitations']=['Xiangling uses sourced individual Guoba/opening hitmarks and a delayed Pyronado snapshot.',
        'Eight/eleven spin contacts are explicit reference assumptions; movement, hitlag and target contact can change counts.',
        'C1/C6 timing is included in the ranking reference. Full action-plan endpoint supports attacks, C2 and pepper pickup.',
        'Other-character generated rotations, unsupported aura coexistence and general equipment lifecycles remain incomplete.']
    document['version'] = 'support-expansion-v2'
    return document

if __name__ == '__main__':
    (ROOT/'data/mechanics/supports.json').write_text(json.dumps(build(),indent=2),encoding='utf-8', newline='\n')
    print('Authored 24 partial researched profiles.')
