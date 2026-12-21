"""Local gcsim draft export; no binary execution, account upload or simulated-result claim."""
from collections import Counter,defaultdict
from .stats import MAIN_STATS
from .capabilities import REGISTRY

REVIEWED_ACTIONS={'Bennett','Xiangling','Xingqiu','Sucrose','Fischl','Zhongli','Yelan'}
CHARS=REGISTRY['mappings']['characters']
WEAPONS={k:k.lower() for k in ['TheCatch','FavoniusLance','FavoniusSword','FavoniusWarbow','SacrificialSword','SacrificialFragments',
    'ThrillingTalesOfDragonSlayers','BlackTassel','AquaSimulacra','StaffOfHoma','PrimordialJadeCutter','TheStringless','MappaMare','PrototypeRancour','IronSting','SapwoodBlade']}
SETS={k:k.lower() for k in ['GladiatorsFinale','NoblesseOblige','ViridescentVenerer','EmblemOfSeveredFate','TenacityOfTheMillelith',
    'HeartOfDepth','GoldenTroupe','WanderersTroupe','GildedDreams','DeepwoodMemories','MarechausseeHunter','BlizzardStrayer',
    'ThunderingFury','CrimsonWitchOfFlames','FlowerOfParadiseLost','MaidenBeloved','RetracingBolide','OceanHuedClam','Instructor']}
WEAPONS=REGISTRY['mappings']['weapons']
SETS=REGISTRY['mappings']['artifacts']
STATS={'hp':'hp','hp_':'hp%','atk':'atk','atk_':'atk%','def':'def','def_':'def%','eleMas':'em','enerRech_':'er','critRate_':'cr','critDMG_':'cd','heal_':'heal',
       **{element.lower()+'_dmg_':element.lower()+'%' for element in ['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo']},'physical_dmg_':'phys%'}

def draft_config(party,driver,conditions,build_only=False):
    errors=[]; lines=['# Team Lab gcsim DRAFT — not a validated rotation or result',
        '# Actual artifact values only. Character/weapon/set bonuses are calculated by gcsim.',
        '# Bursts begin ready. One stationary level-90 target. One support setup then driver attacks.',
        '# Reference stacks/item toggles are not forced; gcsim applies its own mechanics.',
        'options iteration=100 duration=20 workers=1;','target lvl=90 resist=0.1 pos=0,0 radius=2;']
    for c in party:
        if c.key.startswith('Traveler'):errors.append(c.name+': Traveler gender is not identified by this GOOD key; choose a researched external setup explicitly.');continue
        if not build_only and c.key not in REVIEWED_ACTIONS: errors.append(c.name+': build mapping exists but no reviewed action template.');continue
        if c.key not in CHARS: errors.append(c.name+': no reviewed export mapping.'); continue
        if c.ascension is None: errors.append(c.name+': ascension unavailable.'); continue
        if any(t>10 for t in c.talents): errors.append(c.name+': exported talents above 10 have ambiguous base/effective encoding.'); continue
        if not c.equipment or len(c.equipment['weapons'])!=1: errors.append(c.name+': one unambiguous equipped weapon required.'); continue
        artifacts=c.equipment['artifacts']; counts=Counter(a['slotKey'] for a in artifacts)
        if any(counts[slot]!=1 for slot in ['flower','plume','sands','goblet','circlet']): errors.append(c.name+': five unambiguous artifact slots required.'); continue
        weapon=c.equipment['weapons'][0]
        if weapon['key'] not in WEAPONS: errors.append(c.name+': weapon has no reviewed export mapping.'); continue
        if any(a['setKey'] not in SETS for a in artifacts): errors.append(c.name+': artifact set has no reviewed export mapping.'); continue
        name=CHARS[c.key]; cap=100 if c.level>90 else [20,40,50,60,70,80,90][c.ascension]
        hp=round(100*conditions['hp_fraction'])
        lines.append(f'{name} char lvl={c.level}/{cap} cons={c.constellation} talent='+','.join(map(str,c.talents))+f' +params=[start_hp%={hp}];')
        wcap=[20,40,50,60,70,80,90][weapon['ascension']]
        lines.append(f'{name} add weapon="{WEAPONS[weapon["key"]]}" refine={weapon["refinement"]} lvl={weapon["level"]}/{wcap};')
        for key,count in sorted(Counter(a['setKey'] for a in artifacts).items()): lines.append(f'{name} add set="{SETS[key]}" count={count};')
        sums=defaultdict(float)
        for artifact in artifacts:
            main=MAIN_STATS.get(str(artifact['rarity']),{}).get(artifact['mainStatKey'])
            if not main or artifact['mainStatKey'] not in STATS or artifact['level']>=len(main):
                errors.append(c.name+': artifact has unsupported main/extension stats.'); continue
            sums[STATS[artifact['mainStatKey']]]+=main[artifact['level']]
            for sub in artifact['substats']:
                if sub['key']=='' and sub['value']==0: continue
                if sub['key'] not in STATS: errors.append(c.name+': unsupported artifact substat.'); continue
                sums[STATS[sub['key']]]+=sub['value']/100 if sub['key'].endswith('_') else sub['value']
        lines.append(f'{name} add stats '+' '.join(f'{key}={value:.8g}' for key,value in sorted(sums.items()))+';')
    if driver not in CHARS: errors.append('Driver has no reviewed export mapping.')
    if errors: return dict(supported=False,errors=sorted(set(errors)),config=None,status='blocked export; no substituted builds')
    lines.append(f'active {CHARS[driver]};')
    if build_only:
        return dict(supported=True,errors=[],config='\n'.join(lines)+'\n# Add a researched rotation; no actions supplied.\n',
            status='build export only; rotation required',engine_commit=REGISTRY['engine_commit'],
            assumptions=['Actual exported equipment only; broad engine identity/setup coverage does not establish rotation support.'])
    # Stable simple setup template: persistent defense/ATK before snapshot damage.
    order={'Zhongli':0,'Bennett':1,'Fischl':2,'Yelan':3,'Xingqiu':4,'Sucrose':5,'Xiangling':6}
    for c in sorted(party,key=lambda member:order[member.key]):
        name=CHARS[c.key]
        if c.key=='Zhongli': lines.append(f'{name} skill[hold=1];')
        else: lines.append(f'{name} skill;')
        if c.key not in ('Zhongli','Fischl'): lines.append(f'{name} burst;')
        lines.append('wait(60);')  # Comfortable one-second swap allowance, not frame-perfect chaining.
    lines.append(f'for let i=0; i<15; i=i+1 {{ {CHARS[driver]} attack; }}')
    return dict(supported=True,errors=[],config='\n'.join(lines)+'\n',status='draft only; not executed',
        assumptions=['One support setup with one-second swap allowance, then up to 15 driver attacks before the 20s limit; not an optimized or sustained rotation. Defense/ATK support casts precede snapshot damage casts.',
            'Starting HP uses the scenario value but changes naturally in gcsim.',
            'Driver/cast order, energy, buffs, snapshot timing and reactions differ from Team Lab reference estimates.',
            'Export contains only this four-character build; keep it local unless you choose to share it.'],
        source='https://docs.gcsim.app/guides/understanding_config_files/')
