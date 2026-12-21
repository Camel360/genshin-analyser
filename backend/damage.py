"""Direct damage reference model, deliberately separate from full combat simulation."""
from dataclasses import dataclass
from .catalog import metadata
from .effects import eligible
from .mechanics import get_profile
from .stats import talent_param
from .equipment import item_damage_bonus

WINDOW=20.0


@dataclass
class Event:
    name: str
    element: str
    kind: str
    scaling: dict[str,float]
    count: float
    snapshot: bool=False
    duration: float=0
    active_at_cast: bool=False
    cast_time: float=0
    hit_times: tuple[float,...]|None=None
    snapshot_time: float|None=None


def resistance_multiplier(resistance):
    if resistance<0: return 1-resistance/2
    if resistance<.75: return 1-resistance
    return 1/(1+4*resistance)


def defense_multiplier(level, enemy_level=90, reduction=0, ignore=0):
    return (level+100)/((level+100)+(enemy_level+100)*(1-reduction)*(1-ignore))


def burst_cost(c):
    import re
    info=metadata('characters',c.key)
    if not info: return None
    labels=(info.get('talents') or {}).get('combat3',{}).get('attributes',{}).get('labels',[])
    label=next((label for label in labels if label.startswith('Energy Cost|')),None)
    match=re.search(r'param\d+',label or '')
    return talent_param(c,'burst',match[0]) if match else None


def events_for(c, driver, normal_attacks, reaction_setup, conditions=None):
    conditions=conditions or {}
    if c.key=='Xiangling':
        if any(t>10 for t in c.talents):return None,['Base talent levels above 10 are ambiguous; Xiangling coefficients unavailable.']
        from .xiangling_timeline import reference_components
        return reference_components(c,driver),[]
    p=get_profile(c.key)
    if p is None: return None,['Damage mechanics not implemented.']
    if c.key=='Skirk' and conditions.get('skirk_playstyle')=='burst_only':return None,['Skirk burst-only damage/resources are not implemented; excluded rather than counted as zero.']
    if not p.damage: return None,['No personal damage package implemented.']
    events=[]; missing=[]
    for component in p.damage:
        if component.needs_driver and c.key!=driver: continue
        if component.needs_normals and normal_attacks is False: continue
        if component.needs_normals and normal_attacks is None:
            missing.append('Normal-attack trigger behavior unknown; coordinated component omitted.'); continue
        if component.needs_reactions and not reaction_setup: continue
        count=component.count
        if c.key=='Yelan' and component.kind=='skill' and c.constellation>=1: count=2
        if c.key=='Beidou' and component.needs_normals and driver=='RaidenShogun': continue
        if c.key=='KukiShinobu' and component.id=='Grass Ring ticks': count=10 if c.constellation>=2 else 8
        if c.key=='KukiShinobu' and component.kind=='burst': count=12 if conditions.get('hp_fraction',1)<=.5 else 7
        if c.key=='Xiangling' and component.id=='Pyronado' and c.constellation>=4: count=11
        if c.key=='Fischl' and component.id=='Oz bolts' and c.constellation>=6: count=12
        if c.key=='Xingqiu' and component.needs_normals:
            waves=12 if c.constellation>=2 else 10
            sequence=[2,3,5] if c.constellation>=6 else [2,3]
            count=sum(sequence[i%len(sequence)] for i in range(waves))
        extra=conditions.get('_skill_level_bonus',0) if component.talent=='skill' else 0
        scaling={stat:talent_param(c,component.talent,param,extra) for stat,param in component.params.items()}
        if any(value is None for value in scaling.values()):
            missing.append('Talent coefficients unavailable for '+component.id); continue
        if c.key=='Zhongli' and component.id=='Planet Befall' and (c.ascension or 0)>=4: scaling['hp']=.33
        if c.key=='Beidou' and component.kind=='skill': scaling['atk']+=(talent_param(c,'skill','param4') or 0)*conditions.get('counter_charges',0)
        duration=0.0
        if count>1:
            duration={'Xiangling':14 if c.constellation>=4 and component.kind=='burst' else 7,
                'Xingqiu':12 if c.constellation>=2 else 10,'Fischl':12 if c.constellation>=6 else 10,
                'Sucrose':8 if c.constellation>=2 else 6,'KaedeharaKazuha':8,'Nahida':20,
                'RaidenShogun':7,'Neuvillette':9 if component.kind=='charged' else 0,'Yelan':12 if component.kind=='burst' else 10,
                'KukiShinobu':3.5 if component.kind=='burst' and conditions.get('hp_fraction',1)<=.5 else 2 if component.kind=='burst' else 15 if c.constellation>=2 else 12,
                'Beidou':12,'SangonomiyaKokomi':12,'Skirk':10}.get(c.key,20)
        events.append(Event(component.id,c.element,component.kind,scaling,count,component.snapshot,duration,duration==0))
    if c.key=='Fischl' and c.constellation>=6 and normal_attacks:
        events.append(Event('Oz C6 coordinated attacks','Electro','skill',{'atk':.3},12,True,12))
    if c.key=='Yelan' and c.constellation>=2 and normal_attacks:
        events.append(Event('Taking All Comers C2 arrows','Hydro','burst',{'hp':.14},6,False,12))
    if c.key=='KukiShinobu' and c.constellation>=4 and normal_attacks:
        events.append(Event('Thundergrass C4 marks','Electro','skill',{'hp':.097},3,False,15))
    if c.key=='Noelle' and c.key==driver:
        for index in range(1,5):
            coefficient=talent_param(c,'auto','param'+str(index))
            if coefficient is not None: events.append(Event('Sweeping Time N'+str(index),'Geo','normal',{'atk':coefficient},4,False,12))
    if normal_attacks is None and c.constellation>=2 and c.key in ('Fischl','Yelan','KukiShinobu'):
        missing.append('Conditional constellation attacks omitted because driver trigger behavior is unknown.')
    return events,missing


def event_damage(c, event, values, effects, driver, time=0, conditions=None):
    conditions=conditions or {}
    atk_flat=atk_percent=hp_percent=em_flat=bonus=shred=def_reduction=additive=critical_bonus=critical_rate_bonus=0.0
    for effect in effects:
        if effect.id=='beidou_c6' and c.key==effect.caster and event.name=='Stormbreaker cast': continue
        if effect.magnitude is None or not eligible(effect,c,event,driver): continue
        evaluation_time=(event.snapshot_time if event.snapshot_time is not None else event.cast_time) if event.snapshot and effect.snapshot_capture else time
        if effect.id=='xiangling_c6' and c.key=='Xiangling' and event.name=='Burst swing 3':evaluation_time=time
        if effect.id=='xiangling_c1' and c.key=='Xiangling' and event.name=='Guoba' and abs(time-effect.activation_time)<1e-9:continue
        elapsed=evaluation_time-effect.activation_time
        if elapsed<0 or effect.duration and elapsed>=effect.duration: continue
        amount=min(effect.cap,effect.magnitude+effect.ramp_per_second*elapsed) if effect.cap is not None else effect.magnitude
        if effect.id=='furina_fanfare' and c.key==effect.caster and event.name=='Let the People Rejoice cast':
            amount=(150 if c.constellation>=1 else 0)*(talent_param(c,'burst','param5') or 0)
        if effect.stat=='atk_flat': atk_flat+=amount
        elif effect.stat=='atk_percent': atk_percent+=amount
        elif effect.stat=='hp_percent': hp_percent+=amount
        elif effect.stat=='em': em_flat+=amount
        elif effect.stat=='damage_bonus': bonus+=amount
        elif effect.stat=='res_shred': shred+=amount
        elif effect.stat=='def_reduction': def_reduction+=amount
        elif effect.stat=='additive_base':additive+=amount
        elif effect.stat=='crit_damage':critical_bonus+=amount
        elif effect.stat=='crit_rate':critical_rate_bonus+=amount
        elif effect.stat=='burst_per_energy' and event.kind=='burst': bonus+=amount*(burst_cost(c) or 0)
    scaling={'atk':values['atk']+atk_flat+values['base_atk']*atk_percent,
        'hp':values['hp']+values['base_hp']*hp_percent,'def':values['def'],'em':values['em']+em_flat}
    refinement=c.refinement or 1
    if values['weapon_key']=='SymphonistOfScents' and c.key!=driver and not event.active_at_cast:
        scaling['atk']+=values['base_atk']*(.12+.03*(refinement-1))
    azurelight=c.key=='Skirk' and values['weapon_key']=='Azurelight' and event.kind=='normal' and time<12
    if azurelight:scaling['atk']+=values['base_atk']*(.48+.12*(refinement-1))
    if c.key=='Skirk' and c.constellation>=2 and conditions.get('skirk_special_burst_used') and event.kind=='normal' and time<12.5:
        scaling['atk']+=values['base_atk']*.7
    if c.key=='Noelle' and c.key==driver and event.kind=='normal':
        scaling['atk']+=values['def']*((talent_param(c,'burst','param3') or 0)+(.5 if c.constellation>=6 else 0))
    base=sum(scaling[stat]*coefficient for stat,coefficient in event.scaling.items())+additive
    if c.key=='Citlali' and event.name=='Ice Storm' and (c.ascension or 0)>=4:base+=12*scaling['em']
    if c.key=='KukiShinobu' and event.kind=='skill' and (c.ascension or 0)>=4 and event.name!='Thundergrass C4 marks': base+=.25*scaling['em']
    crit=values['crit_rate']+critical_rate_bonus; crit_damage=values['crit_damage']+critical_bonus
    if azurelight:crit_damage+=.4+.1*(refinement-1)
    kind_bonus=values['kind_bonus'].get(event.kind,0)
    kind_bonus+=item_damage_bonus(c,event,values,conditions)
    if c.key=='Skirk' and values['sets'].get('FinaleOfTheDeepGalleries',0)>=4 and event.kind=='normal':
        kind_bonus+=.6 # This reference contains only normal damage; no regular Burst damage lockout.
    if c.key=='Nahida' and event.name=='Tri-Karma Purification' and (c.ascension or 0)>=4:
        extra=max(0,scaling['em']-200); kind_bonus+=min(.8,.001*extra); crit+=min(.24,.0003*extra)
    multiplier=1
    if c.key=='Skirk' and (c.ascension or 0)>=4 and event.kind=='normal':
        sources=set(conditions.get('skirk_crossing_sources',[]))
        # Only actual Hydro/Cryo teammates can activate one stack each; duplicates do not add stacks.
        valid=[key for key in sources if key!=c.key and key in (conditions.get('_party_keys') or []) and
               metadata('characters',key) and metadata('characters',key)['elementText'] in ('Hydro','Cryo')]
        multiplier=[1,1.1,1.2,1.7][min(3,len(valid))]
    if c.key=='Neuvillette':
        if (c.ascension or 0)>=4: bonus+=min(.3,max(0,conditions.get('hp_fraction',1)-.3)*.6)
        if event.kind=='charged' and (c.ascension or 0)>=1:
            stacks=min(3,conditions.get('draconic_stacks',0)+int(c.constellation>=1))
            multiplier=[1,1.1,1.25,1.6][stacks]
            if c.constellation>=2: crit_damage+=.14*stacks
    if values['weapon_key']=='TheCatch' and event.kind=='burst':
        r=c.refinement or 1; kind_bonus+=.16+.04*(r-1); crit+=.06+.015*(r-1)
    if values['weapon_key']=='TheStringless' and event.kind in ('skill','burst'): kind_bonus+=.24+.06*((c.refinement or 1)-1)
    if values['sets'].get('GoldenTroupe',0)>=4 and c.key!=driver and event.kind=='skill': kind_bonus+=.25
    ignore=conditions.get('_timeline_def_ignore',0)
    ignore=.6 if c.key=='RaidenShogun' and c.constellation>=2 and event.kind=='burst' else ignore
    return base*multiplier*(1+values['damage_bonus'].get(event.element,0)+kind_bonus+bonus)*(1+min(1,max(0,crit))*crit_damage)*defense_multiplier(c.level,reduction=min(.9,def_reduction),ignore=ignore)*resistance_multiplier(.1-shred)


def modeled_damage(c, stats, effects, driver, normal_attacks, reaction_setup, conditions=None):
    return modeled_party_damage([c],stats,effects,driver,normal_attacks,reaction_setup,conditions)[c.key]


def modeled_party_damage(party, stats, effects, driver, normal_attacks, reaction_setup, conditions=None):
    """One shared consumable pool per caster/effect across supplied reference hits.

    The reference schedules are assumed, not verified full rotations. Competing
    actors at an identical timestamp have unknown frame priority; omit that
    limited-use contribution instead of awarding charges by party-list order.
    """
    prepared={}; results={}; hits=[]
    for c in party:
        build=stats[c.key]
        events,missing=events_for(c,driver,normal_attacks,reaction_setup,conditions)
        if not build['complete'] or events is None:
            results[c.key]={'total':None,'events':[],'missing':build['unknown']+missing}
            continue
        unknown=[effect.name for effect in effects if effect.magnitude is None and
                 any(eligible(effect,c,event,driver) for event in events)]
        prepared[c.key]=(c,build,events,[0. for _ in events],
                         missing+['Excluded unknown buff: '+name for name in unknown])
        hits.extend(((event.hit_times[i] if event.hit_times is not None else event.cast_time+i*event.duration/max(1,event.count)),c.key,index,i)
                    for index,event in enumerate(events) for i in range(int(event.count)))
    hits.sort(); proc_counts={}; ambiguous=set()
    # A guessed same-frame order could change which character spends a shared
    # charge. Once encountered the remaining pool is unresolved for this run.
    from itertools import groupby
    for time,group in groupby(hits,key=lambda hit:hit[0]):
        batch=list(group)
        for effect in effects:
            if effect.max_procs is None or effect.magnitude is None:continue
            pool=(effect.caster,effect.id)
            if proc_counts.get(pool,0)>=effect.max_procs:continue
            if time<effect.activation_time or effect.duration and time>=effect.activation_time+effect.duration:continue
            eligible_hits=[key for _,key,index,_ in batch if eligible(effect,prepared[key][0],prepared[key][2][index],driver)]
            actors=set(eligible_hits)
            available=effect.max_procs-proc_counts.get(pool,0)
            different_values=False
            if len(actors)==1 and len(eligible_hits)>available:
                # Even one actor may have simultaneous components with different
                # charge value (e.g. different talent/CRIT/DMG multipliers).
                # Equal additive increments can safely share a bounded pool.
                increments=[]
                other=[e for e in effects if e is not effect and e.max_procs is None]
                for _,key,index,_ in batch:
                    c,build,events,_,_=prepared[key];event=events[index]
                    if not eligible(effect,c,event,driver):continue
                    increments.append(event_damage(c,event,build['values'],other+[effect],driver,time,conditions)-
                                      event_damage(c,event,build['values'],other,driver,time,conditions))
                different_values=bool(increments and max(increments)-min(increments)>1e-7)
            if len(eligible_hits)>available and (len(actors)>1 or different_values):
                ambiguous.add(pool)
                for key in actors:
                    note='Shared charge ordering unknown: '+effect.name+'; contribution omitted.'
                    if note not in prepared[key][4]:prepared[key][4].append(note)
        for _,key,index,_ in batch:
            c,build,events,totals,missing=prepared[key];event=events[index];hit_effects=[]
            for effect in effects:
                if effect.max_procs is not None:
                    pool=(effect.caster,effect.id)
                    if effect.magnitude is None or not eligible(effect,c,event,driver):continue
                    if pool in ambiguous:
                        note='Shared charge ordering unknown: '+effect.name+'; contribution omitted.'
                        if note not in missing:missing.append(note)
                        continue
                    if proc_counts.get(pool,0)>=effect.max_procs:continue
                    if time<effect.activation_time or effect.duration and time>=effect.activation_time+effect.duration:continue
                    proc_counts[pool]=proc_counts.get(pool,0)+1
                hit_effects.append(effect)
            totals[index]+=event_damage(c,event,build['values'],hit_effects,driver,time=time,conditions=conditions)
    for key,(c,build,events,totals,missing) in prepared.items():
        rows=[{'name':event.name,'element':event.element,'kind':event.kind,'count':event.count,
               'scaling':event.scaling,'snapshot':event.snapshot,'assumed_duration':event.duration,
               'damage':round(totals[index],1)} for index,event in enumerate(events)]
        results[key]={'total':sum(row['damage'] for row in rows),'events':rows,'missing':missing}
    return results
