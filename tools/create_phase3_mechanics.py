"""Author the limited researched base-kit layer, with source parameter references."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = json.loads((ROOT / 'data' / 'game' / 'catalog.json').read_text(encoding='utf-8'))
PATHS = {'Bennett':'pyro/bennett', 'Xiangling':'pyro/xiangling', 'Xingqiu':'hydro/xingqiu',
    'Zhongli':'geo/zhongli', 'Sucrose':'anemo/sucrose', 'KaedeharaKazuha':'anemo/kazuha',
    'Fischl':'electro/fischl', 'Nahida':'dendro/nahida', 'Diona':'cryo/diona', 'Barbara':'hydro/barbara',
    'Neuvillette':'hydro/neuvillette', 'RaidenShogun':'electro/raiden-shogun', 'Arlecchino':'pyro/arlecchino', 'Noelle':'geo/noelle'}
profiles = {}


def profile(key, field='off', normals=True, limitations=None):
    source = {'name':'KQM + pinned genshin-db', 'url':'https://library.keqingmains.com/characters/' + PATHS[key],
              'verified_on':'2026-10-12', 'game_version':None, 'status':'reviewed'}
    if key == 'KaedeharaKazuha': source['url'] = 'https://keqingmains.com/kazuha/'
    if key == 'RaidenShogun': source['url'] = 'https://library.keqingmains.com/raiden/'
    p = dict(key=key, field=field, normal_driver=normals, blocks_external_healing=key=='Arlecchino',
             abilities=[], damage=[], applications=[], talent_bonuses=[], source=source,
             limitations=limitations or ['Limited base-kit model; unlisted passives/constellations and new reaction/Hexerei systems are not calculated.'])
    data = CATALOG['characters'][key]
    for c, constellation in (data.get('constellations') or {}).items():
        if not isinstance(constellation, dict): continue
        for slot, label in [('auto','combat1'),('skill','combat2'),('burst','combat3')]:
            if ('Increases the Level of ' + data['talents'][label]['name']) in constellation.get('description','') and 'by 3' in constellation['description']:
                p['talent_bonuses'].append(dict(at=int(c[1:]), talent=slot, amount=3, source_path=c))
    profiles[key] = p
    return p


def ability(p, id, name, kind, scope, formula, trigger, duration=None, cooldown=None, energy=None, c=0, a=0, snapshot='dynamic', limitations=None):
    p['abilities'].append(dict(id=id,name=name,kind=kind,scope=scope,formula=formula,trigger=trigger,
        duration=duration,cooldown=cooldown,energy=energy,min_constellation=c,min_ascension=a,
        snapshot=snapshot,limitations=limitations or [],source=p['source']))


def damage(p,id,talent,params,kind,count=1,snapshot=False,driver=False,normals=False,reactions=False):
    p['damage'].append(dict(id=id,talent=talent,params=params,kind=kind,count=count,snapshot=snapshot,
                            needs_driver=driver,needs_normals=normals,needs_reactions=reactions))


def app(p,id,ability_name,group,gauge,hits,duration,icd_hits,icd_seconds,trigger='ability hits'):
    p['applications'].append(dict(id=id,ability=ability_name,group=group,gauge=gauge,hits=hits,
        duration=duration,icd_hits=icd_hits,icd_seconds=icd_seconds,trigger=trigger,source=p['source']))


p=profile('Bennett')
ability(p,'bennett_atk','Inspiration Field','buff','active','bennett_atk','Burst; inside field; C0 requires HP >70%',12,15,60,
        limitations=['Off-field dynamic attacks do not receive the active-only bonus. Snapshot attacks may capture it at cast.'])
ability(p,'bennett_heal','Inspiration Field healing','heal','active','bennett_heal','Inside burst field; healing at HP <=70%',12,15,60)
ability(p,'bennett_c6','Fire Ventures With Me','buff','active','bennett_c6','Inside field; melee weapon infusion can conflict',12,15,60,c=6)
ability(p,'bennett_battery','Pyro particles','battery','party','qualitative','Skill hits; funneling/catching not simulated')
damage(p,'Passion Overload press','skill',{'atk':'param1'},'skill')
damage(p,'Fantastic Voyage cast','burst',{'atk':'param1'},'burst')
app(p,'Burst cast','Fantastic Voyage','burst',2,1,0,1,0)

p=profile('Zhongli')
ability(p,'zhongli_shield','Jade Shield','shield','active','zhongli_shield','Hold skill; assumes shield survives',20,12)
ability(p,'zhongli_shred','Jade Shield resistance reduction','debuff','enemy','zhongli_shred','Shield intact; opponent within nearby AoE',20,12)
ability(p,'zhongli_ir','Shield interruption protection','interruption','active','qualitative','Shield intact',20,12)
damage(p,'Planet Befall','burst',{'atk':'param1'},'burst')
p['limitations'].append('Planet Befall A4 HP damage addition is omitted; no meteor petrification assumption against bosses.')

p=profile('Xingqiu')
ability(p,'xingqiu_dr','Rain Sword damage reduction','mitigation','active','xingqiu_dr','Rain Swords active; excludes Burgeon self-damage',15,20,80)
ability(p,'xingqiu_ir','Rain Sword interruption resistance','interruption','active','qualitative','Rain Swords active',15,20,80)
ability(p,'xingqiu_c2','Hydro resistance reduction','debuff','enemy','xingqiu_c2','Sword rain hits',4,20,80,c=2)
damage(p,'Fatal Rainscreen','skill',{'atk':'param1'},'skill'); damage(p,'Fatal Rainscreen second strike','skill',{'atk':'param2'},'skill')
damage(p,'Raincutter sword rain','burst',{'atk':'param1'},'burst',25,normals=True)
app(p,'Sword rain','Raincutter','sword_rain',1,25,10,3,2.5,'normal attacks')
p['limitations'].append('C2/C6 rain sequence and duration supported; orbital contact application and small sword-break healing omitted.')

p=profile('Xiangling')
ability(p,'xiangling_battery','Guoba particles','battery','party','qualitative','Guoba hits and particles collected; kill/funneling not simulated')
damage(p,'Guoba flames','skill',{'atk':'param1'},'skill',4,True)
damage(p,'Pyronado','burst',{'atk':'param4'},'burst',8,True)
app(p,'Pyronado','Pyronado','pyronado',1,8,10,1,0)
p['limitations'].append('C4 increases assumed Pyronado hits from 8 to 11; actual hit count depends on positioning. Initial swings/C1 shred/C6 bonus omitted.')

p=profile('Fischl')
damage(p,'Oz bolts','skill',{'atk':'param1'},'skill',10,True)
damage(p,'Oz summon','skill',{'atk':'param2'},'skill',1,True)
app(p,'Oz bolts','Nightrider','oz',1,10,10,4,5)
ability(p,'fischl_battery','Oz Electro particles','battery','party','qualitative','Oz hits; random particle generation not simulated')
p['limitations'].append('C6 30% ATK coordinated damage and +2s supported; shared Oz/C6 ICD modeled. A4 reaction proc/Hexerei effects omitted.')

p=profile('Barbara',field='flex')
ability(p,'barbara_heal','Shining Miracle','heal','party','barbara_heal','Burst; external healing restrictions apply',0,20,80)
ability(p,'barbara_loop','Melody Loop healing','heal','active','barbara_loop','Skill; close range; active character periodic healing',15,32)
app(p,'Melody Loop contact','Let the Show Begin','contact',1,None,15,None,None,'enemy contact')
p['limitations'].append('Contact application rate is unknown; no invented Hydro cadence. Self-Wet can cause freezes; C6 resurrection excluded.')

p=profile('Diona')
ability(p,'diona_shield','Icy Paws hold shield','shield','active','diona_shield','Five paws hit; hold skill; non-Cryo absorption',12,15)
ability(p,'diona_heal','Signature Mix healing','heal','active','diona_heal','Inside field; six healing ticks assumed',12,20,80)
ability(p,'diona_em','Signature Mix C6','buff','active','diona_em','Inside field with HP >50%',12,20,80,c=6)
ability(p,'diona_battery','Cryo particles','battery','party','qualitative','Paws hit; funneling/catching not simulated')
app(p,'Signature Mix field','Signature Mix','field',1,6,12,3,2.5)

p=profile('Sucrose',field='flex')
ability(p,'sucrose_a1','Catalyst Conversion','buff','matching_element','sucrose_a1','Swirl an available element; excludes self',8,a=1)
ability(p,'sucrose_a4','Mollis Favonius','buff','party_others','sucrose_a4','Skill or burst hits',8,a=4,snapshot='snapshot')
ability(p,'sucrose_c6','Chaotic Entropy','buff','party','sucrose_c6','Burst absorbs the selected Swirl element',8,20,80,c=6)
ability(p,'sucrose_cc','Small wind spirit','control','enemy','qualitative','Enemy susceptible to crowd control')
damage(p,'Skill','skill',{'atk':'param1'},'skill')
damage(p,'Burst Anemo ticks','burst',{'atk':'param1'},'burst',3)
app(p,'Skill','Skill','skill',1,1,0,1,0)
p['limitations'].append('Swirl/absorbed damage and C1 additional skill casts/Hexerei effects omitted. No assumption that both core elements are Swirled.')

p=profile('KaedeharaKazuha',field='flex')
ability(p,'kazuha_a4','Poetics of Fuubutsu','buff','party','kazuha_a4','Swirl selected available element; all party members can deal matching damage',8,a=4)
ability(p,'kazuha_c2','Yamaarashi Tailwind','buff','active','kazuha_c2','Inside burst field; caster also gains EM',8,15,60,c=2)
ability(p,'kazuha_cc','Chihayaburu grouping','control','enemy','qualitative','Enemy susceptible to pull')
damage(p,'Chihayaburu press','skill',{'atk':'param1'},'skill')
damage(p,'Kazuha Slash cast','burst',{'atk':'param1'},'burst')
damage(p,'Kazuha Slash Anemo ticks','burst',{'atk':'param2'},'burst',4,True)
app(p,'Skill','Chihayaburu','skill',1,1,0,1,0)
p['limitations'].append('C2 own EM included for A4; C6 on-field package, plunge, absorbed/Swirl damage and double-Swirl setups omitted.')

p=profile('Nahida')
ability(p,'nahida_em','Compassion Illuminated','buff','active','nahida_em','Inside Shrine of Maya; highest party EM; capped at 250',15,13.5,50,a=1)
ability(p,'nahida_c2','The Root of All Fullness','debuff','enemy','nahida_c2','Marked enemy; Quicken assumed only with Electro teammate',8,c=2)
damage(p,'Tri-Karma Purification','skill',{'atk':'param3','em':'param4'},'skill',8,reactions=True)
app(p,'Tri-Karma Purification','All Schemes to Know','karma',1.5,8,20,1,1,'reactions')
p['limitations'].append('2.5s base trigger interval assumed; burst elemental modifiers/A4 damage-crit scaling and C2 Bloom criticals omitted.')

p=profile('RaidenShogun',field='on')
ability(p,'raiden_burst_bonus','Eye of Stormy Judgment','buff','party','raiden_burst_bonus','Burst damage only; per teammate burst energy cost',25,10)
ability(p,'raiden_energy','Musou Isshin restoration','battery','party','qualitative','Burst normals land; exact team ER requirements not solved')
damage(p,'Musou no Hitotachi','burst',{'atk':'param1'},'burst',1,driver=True)
damage(p,'Musou Isshin first hit sample','burst',{'atk':'param5'},'burst',10,driver=True)
p['limitations'].append('C2 60% DEF ignore and A4 ER conversion supported; resolve, other combo hits/C6 cooldown effects omitted.')

p=profile('Neuvillette',field='on',normals=False)
damage(p,'Equitable Judgment ticks','auto',{'hp':'param5'},'charged',24,driver=True)
damage(p,'Raging Waterfall','skill',{'hp':'param1'},'skill')
damage(p,'Burst','burst',{'hp':'param1'},'burst')
damage(p,'Burst waterfalls','burst',{'hp':'param2'},'burst',2)
ability(p,'neuvillette_c1','Venerable Institution','interruption','caster','qualitative','Charged attack; self only',c=1)
p['limitations'].append('Three 8-tick beams assumed; A1 reaction diversity, C2 crit, A4 variable HP bonus and self-heal/drain excluded. Charged-only driver does not trigger Xingqiu sword rain.')

p=profile('Arlecchino',field='on')
p['limitations']=['In-combat external healing is blocked by verified passive. Bond of Life damage model is not implemented; no damage estimate.']
ability(p,'arlecchino_heal_limit','The Balemoon Alone May Know','restriction','caster','qualitative','Combat: can only be healed through own burst')
ability(p,'arlecchino_damage','Masque of the Red Death attacks','damage','caster','unmodeled','On-field Bond of Life attacks; numeric package not implemented')

p=profile('Noelle',field='on')
damage(p,'Breastplate cast','skill',{'def':'param6'},'skill')
ability(p,'noelle_shield','Breastplate','shield','active','noelle_shield','Skill cast; 150% all damage absorption',12,24)
ability(p,'noelle_heal','Breastplate healing','heal','party','noelle_heal','Noelle normal/charged attacks while shield active; C1 guarantees triggers with burst active',12,24)
p['limitations'].append('Burst DEF-to-ATK conversion and C6 damage package are not implemented; only DEF-scaling skill reference, shield and expected on-field healing supported.')

target=ROOT/'data'/'mechanics'/'phase3.json'
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps({'version':'phase3-basekit-v1','profiles':profiles,
    'discrepancies':[{'ability':'Bennett C6','description':'Pinned game description restricts the Pyro bonus to melee weapon types; KQM testing documents that the bonus applies to all weapon types. Infusion remains melee-only.',
        'resolution':'Use researched KQM bonus targeting; infusion conflicts remain unmodeled.', 'source':'https://library.keqingmains.com/characters/pyro/bennett'}],
    'assumptions':['20-second single-target reference window, level-90 enemy with 10% resistance.',
        'Bursts available at the start; enemy stationary, hits land. Energy sustainability is not established.',
        'Fixed component counts are modeling assumptions, not optimized rotations.',
        'Direct damage excludes reaction damage, absorption, new reaction systems and unlisted passives.']},indent=2),encoding='utf-8')
print(f'Authored {len(profiles)} structured profiles.')
