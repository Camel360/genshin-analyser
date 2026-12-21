"""Effect scope, snapshot eligibility and source-backed magnitude evaluation."""
from dataclasses import dataclass, asdict
from .catalog import metadata
from .mechanics import get_profile
from .stats import talent_param


@dataclass
class Effect:
    id: str
    name: str
    caster: str
    scope: str
    stat: str
    magnitude: float | None
    duration: float
    element: str | None = None
    recipient: str | None = None
    snapshot_capture: bool = False
    stack_group: str | None = None
    trigger: str = ''
    source_url: str = ''
    kind: str = 'buff'
    note: str = ''
    ramp_per_second: float = 0
    cap: float | None = None
    max_procs: int | None = None
    activation_time: float = 0


def value(stats, key, stat):
    record=stats.get(key,{})
    return (record.get('values') or {}).get(stat) if record.get('complete') else None


def safe_product(left,right):
    return left*right if left is not None and right is not None else None


def eligible(effect, actor, component, driver):
    if effect.element and effect.stat in ('damage_bonus','res_shred','crit_damage') and component.element != effect.element: return False
    if effect.id=='citlali_c1_add' and actor.key==effect.caster: return False
    if effect.id=='citlali_c1_add' and component.kind not in ('normal','charged','plunging','skill','burst'):return False
    if effect.scope == 'caster': return actor.key == effect.caster
    if effect.scope == 'recipient': return actor.key == effect.recipient
    if effect.scope == 'party_others': return actor.key != effect.caster
    if effect.scope == 'matching_element': return actor.element == effect.element and actor.key != effect.caster
    if effect.scope == 'active':
        return actor.key == driver or getattr(component,'active_at_cast',False) or (component.snapshot and effect.snapshot_capture)
    return True


def effects_for(c, party, stats, driver, swirl, conditions=None):
    conditions=conditions or {}
    p=get_profile(c.key)
    result=[]
    driver_profile=get_profile(driver)
    normal_triggers=bool(driver_profile and driver_profile.normal_driver)
    if c.key=='Xiangling':
        if c.constellation>=1:
            result.append(Effect('xiangling_c1','Crispy Outside, Tender Inside',c.key,'enemy','res_shred',.15,11,
                element='Pyro',activation_time=126/60,source_url=p.source.url,
                note='Reference Guoba contacts refresh 6s shred; first triggering breath does not receive its own new debuff.'))
        if c.constellation>=6:
            result.append(Effect('xiangling_c6','Condensed Pyronado',c.key,'party','damage_bonus',.15,14,
                element='Pyro',activation_time=(39+56)/60,snapshot_capture=True,source_url=p.source.url,
                note='Reference C6 begins after the Pyronado snapshot; third opening swing may receive it.'))
    for a in p.abilities if p else []:
        if a.kind not in ('buff','debuff') or c.constellation<a.min_constellation or (c.ascension or 0)<a.min_ascension: continue
        stat='unknown'; magnitude=None; element=None; scope=a.scope; capture=False; note=''; group=a.id
        if a.formula=='bennett_atk':
            if c.constellation==0 and conditions.get('hp_fraction',1)<=.7: continue
            ratio=talent_param(c,'burst','param4')
            if ratio is not None and c.constellation>=1: ratio+=.2
            magnitude=safe_product(value(stats,c.key,'base_atk'),ratio); stat='atk_flat'; capture=True
            note='C1 removes ATK health restriction and adds 20% base ATK.' if c.constellation>=1 else 'Offensive estimate assumes active HP >70%; ATK bonus absent below threshold at C0.'
        elif a.formula=='bennett_c6':
            magnitude=.15; stat='damage_bonus'; element='Pyro'; capture=True
            note='Pyro bonus affects all weapon types (KQM correction); melee infusion conflicts are not simulated.'
        elif a.formula=='zhongli_shred': magnitude=.2; stat='res_shred'
        elif a.formula=='xingqiu_c2': magnitude=.15; stat='res_shred'; element='Hydro'
        elif a.formula=='sucrose_a1': magnitude=50 if swirl else None; stat='em'; element=swirl
        elif a.formula=='sucrose_a4': magnitude=safe_product(value(stats,c.key,'em'),.2); stat='em'
        elif a.formula=='sucrose_c6': magnitude=.2 if swirl else None; stat='damage_bonus'; element=swirl; capture=True
        elif a.formula=='kazuha_a4':
            em=value(stats,c.key,'em')
            if em is not None and c.constellation>=2: em+=200
            magnitude=safe_product(em,.0004) if swirl else None; stat='damage_bonus'; element=swirl; capture=True
            note='One selected Swirl element assumed; no automatic double-Swirl.'
        elif a.formula=='kazuha_c2': magnitude=200; stat='em'
        elif a.formula=='nahida_em':
            em_values=[value(stats,member.key,'em') for member in party]
            magnitude=min(250,.25*max(em_values)) if all(v is not None for v in em_values) else None
            stat='em'; note='Uses highest baseline party EM; only the active character inside the field receives it.'
        elif a.formula=='nahida_c2':
            if not any(member.element=='Electro' for member in party): continue
            magnitude=.3; stat='def_reduction'; note='Marked enemy and Quicken setup assumed; Bloom criticals not modeled.'
        elif a.formula=='diona_em':
            if conditions.get('hp_fraction',1)<=.5: continue
            magnitude=200; stat='em'; note='Fixed reference HP >50% inside field.'
        elif a.formula=='yelan_ramp':
            magnitude=.01; stat='damage_bonus'; note='Ramps 3.5 percentage points/s to 50%, active only; does not snapshot.'
        elif a.formula=='yelan_c4': magnitude=.1; stat='hp_percent'; note='One skill hitting one enemy gives one stack; additional skill hits/stacks excluded.'
        elif a.formula=='beidou_shred': magnitude=.15; stat='res_shred'; element='Electro'; note='Short range; initial Stormbreaker hit excluded.'
        elif a.formula=='jean_c4': magnitude=.4; stat='res_shred'; element='Anemo'; note='Field containment assumed; no boss crowd-control credit.'
        elif a.formula=='jean_c2':
            if not conditions.get('jean_particle_pickup'): continue
            magnitude=.15; stat='attack_speed'; note='Confirmed particle pickup. Fixed damage action counts are unchanged; attack speed is not a direct DMG bonus.'
        elif a.formula in ('furina_fanfare','furina_incoming'):
            stacks=min(400 if c.constellation>=1 else 300,max(150 if c.constellation>=1 else 0,conditions.get('furina_fanfare',0)))
            magnitude=safe_product(stacks,talent_param(c,'burst','param5' if a.formula=='furina_fanfare' else 'param6'))
            stat='damage_bonus' if a.formula=='furina_fanfare' else 'incoming_healing'
            note=f'{stacks} confirmed maintained reference Fanfare; no HP-change timeline or automatic max stacks. Burst cast uses C1 starter only.'
        elif a.formula=='raiden_burst_bonus':
            # Separate burst-only stat; each actor uses its own energy cost in damage evaluation.
            magnitude=talent_param(c,'skill','param4'); stat='burst_per_energy'
        elif a.formula=='escoffier_shred':
            count=sum(member.element in ('Hydro','Cryo') for member in party)
            magnitude=[0,.05,.10,.15,.55][count];stat='res_shred';element='Hydro'
            note=f'{count} Hydro/Cryo party members. Skill/Burst hit and continued Skill refresh are reference action assumptions.'
        elif a.formula=='escoffier_c1':
            if len(party)!=4 or any(member.element not in ('Hydro','Cryo') for member in party):continue
            magnitude=.6;stat='crit_damage';element='Cryo'
        elif a.formula=='citlali_shred':
            if not conditions.get('citlali_frozen_or_melt'):continue
            magnitude=.4 if c.constellation>=2 else .2;stat='res_shred';element='Hydro'
        elif a.formula=='citlali_c2_em':
            if not conditions.get('citlali_shield_active'):continue
            magnitude=250;stat='em'
        elif a.formula=='citlali_c1_add':
            if not conditions.get('citlali_skill_cast'):continue
            magnitude=safe_product(value(stats,c.key,'em'),2);stat='additive_base'
            note='First ten initial eligible driver hits; refresh blades are not assumed. Other-party consumption requires a rotation ledger.'
        elif a.formula=='vodyanitsa_shred':
            if not conditions.get('vodyanitsa_horn_hit'):continue
            magnitude=talent_param(c,'skill','param8');stat='res_shred';element='Hydro'
        elif a.formula=='vodyanitsa_c2':
            if not conditions.get('vodyanitsa_horn_hit') or conditions.get('vodyanitsa_vortex_state'):continue
            magnitude=.5;stat='crit_damage';element='Hydro'
            note='Confirmed Horn hit, no Wandering Vortex. Single five-second buff window; refresh is not assumed.'
        else: continue
        if a.formula=='xingqiu_c2' and driver_profile and not normal_triggers: continue
        if a.formula=='xingqiu_c2' and driver_profile is None: magnitude=None; note='Normal-attack trigger behavior is unknown.'
        duration=15 if a.formula=='xingqiu_c2' else a.duration or 0
        if a.formula in ('sucrose_a1','sucrose_a4','nahida_em','diona_em','kazuha_c2'):capture=True
        if a.formula=='xingqiu_c2': note='4s debuff refreshed by 12 assumed waves; final wave at 11s gives modeled coverage through 15s.'
        result.append(Effect(a.id,a.name,c.key,scope,stat,magnitude,duration,element,
            snapshot_capture=capture,stack_group=group,trigger=a.trigger,source_url=a.source.url,kind=a.kind,note=note))
        if a.formula=='yelan_ramp': result[-1].ramp_per_second=.035; result[-1].cap=.5
        if a.formula=='citlali_c1_add':result[-1].max_procs=10
        if a.formula in ('escoffier_shred','vodyanitsa_shred','vodyanitsa_c2','citlali_shred'):
            from dataclasses import replace
            result.append(replace(result[-1],id=a.id+'_second',element='Pyro' if a.formula=='citlali_shred' else 'Cryo',stack_group=group+'_second'))
    v=(stats.get(c.key) or {}).get('values') or {}
    sets=v.get('sets',{})
    source='https://github.com/theBowja/genshin-db-dist/tree/371c228cabc9e182995919e595d67409823a0bbe'
    if sets.get('NoblesseOblige',0)>=4:
        result.append(Effect('noblesse','Noblesse Oblige 4-piece',c.key,'party','atk_percent',.2,12,
            snapshot_capture=True,stack_group='noblesse',trigger='Burst cast; nonstacking party ATK',source_url=source))
    if sets.get('ViridescentVenerer',0)>=4 and c.element=='Anemo':
        result.append(Effect('vv','Viridescent Venerer 4-piece',c.key,'enemy','res_shred',.4 if swirl else None,10,
            element=swirl,stack_group='vv_'+str(swirl),trigger='On-field Swirl of selected element',source_url=source))
    if sets.get('DeepwoodMemories',0)>=4:
        result.append(Effect('deepwood','Deepwood Memories 4-piece',c.key,'enemy','res_shred',.3,8,
            element='Dendro',stack_group='deepwood',trigger='Skill or burst hits; off-field trigger permitted',source_url=source))
    if v.get('weapon_key')=='ThrillingTalesOfDragonSlayers':
        recipient=driver if driver!=c.key else next((member.key for member in party if member.key!=c.key),None)
        result.append(Effect('ttds','Thrilling Tales of Dragon Slayers',c.key,'recipient','atk_percent',.24+.06*((c.refinement or 1)-1),10,
            recipient=recipient,snapshot_capture=True,stack_group='ttds',trigger='Switch from caster to this one recipient; 20s cooldown',source_url=source,
            note='Switch order assumed; the bonus does not affect every teammate.'))
    if v.get('weapon_key')=='StarcallersWatch' and conditions.get('starcaller_shield_created'):
        result.append(Effect('starcaller','Mirror of Night',c.key,'active','damage_bonus',.28+.07*((c.refinement or 1)-1),15,
            stack_group='starcaller',trigger='Confirmed equipping character creates shield; 14s proc cooldown',source_url=source))
    if sets.get('ScrollOfTheHeroOfCinderCity',0)>=4:
        for reaction_element in set(conditions.get('scroll_reaction_elements',[])):
            if c.element not in conditions.get('scroll_reaction_elements',[]):continue
            result.append(Effect('scroll_'+reaction_element,'Scroll of the Hero of Cinder City',c.key,'party','damage_bonus',.12,15,
                element=reaction_element,stack_group='scroll_'+reaction_element,trigger='Confirmed wearer reaction involving these elements',source_url=source))
            if conditions.get('scroll_nightsoul'):
                result.append(Effect('scroll_ns_'+reaction_element,'Scroll Nightsoul bonus',c.key,'party','damage_bonus',.28,20,
                    element=reaction_element,stack_group='scroll_ns_'+reaction_element,trigger='Same confirmed reaction in wearer Nightsoul Blessing',source_url=source))
    if conditions.get('equipment_triggers') and sets.get('Instructor',0)>=4:
        result.append(Effect('instructor','Instructor 4-piece',c.key,'party','em',120,8,stack_group='instructor',
            trigger='Wearer triggers reaction while on field; explicit setup assumption',source_url=source))
    if conditions.get('equipment_triggers') and sets.get('TenacityOfTheMillelith',0)>=4:
        for stat,magnitude in [('atk_percent',.2),('shield_strength',.3)]:
            result.append(Effect('tenacity_'+stat,'Tenacity 4-piece '+stat,c.key,'party',stat,magnitude,20,stack_group='tenacity_'+stat,
                snapshot_capture=stat=='atk_percent',trigger='Skill hits refresh 3s buff; continuous refresh explicitly assumed',source_url=source))
    return result


def collect_effects(party, stats, driver, swirl, conditions=None):
    effects=[effect for c in party for effect in effects_for(c,party,stats,driver,swirl,conditions)]
    groups={}
    for effect in effects:
        key=effect.stack_group or f'{effect.caster}:{effect.id}'
        existing=groups.get(key)
        if existing is None or (effect.magnitude is not None and (existing.magnitude is None or effect.magnitude>existing.magnitude)):
            groups[key]=effect
    return list(groups.values())


def public_effect(effect, party, driver):
    recipients=[]
    for actor in party:
        if effect.id=='citlali_c1_add' and actor.key==effect.caster:continue
        if effect.scope=='enemy': recipients.append(actor.name)
        elif effect.scope=='active' and actor.key==driver: recipients.append(actor.name)
        elif effect.scope=='caster' and actor.key==effect.caster: recipients.append(actor.name)
        elif effect.scope=='recipient' and actor.key==effect.recipient: recipients.append(actor.name)
        elif effect.scope=='party': recipients.append(actor.name)
        elif effect.scope=='party_others' and actor.key!=effect.caster: recipients.append(actor.name)
        elif effect.scope=='matching_element' and actor.element==effect.element and actor.key!=effect.caster: recipients.append(actor.name)
    computed=effect.id in ('bennett_atk','sucrose_a4','kazuha_a4','nahida_em','furina_fanfare','furina_incoming')
    return asdict(effect)|{'recipients':recipients,'classification':('calculated magnitude from researched formula' if computed else 'verified magnitude, conditional activation') if effect.magnitude is not None else 'unknown',
                           'scope_note':'Snapshot-capable components can capture this at cast; instant casts assume the caster enters the field.' if effect.snapshot_capture else 'Scope follows the stated target; dynamic off-field hits are not treated as active. Instant casts assume the caster enters the field.'}
