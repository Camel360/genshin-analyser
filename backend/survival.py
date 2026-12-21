"""Defensive quantities and active-character healing restrictions."""
from .mechanics import get_profile
from .stats import talent_param
from .scoring import RULES


def defense_for(c, active, stats, conditions=None, effects=None):
    conditions=conditions or {}; effects=effects or []
    p=get_profile(c.key)
    if p is None: return {'shield':None,'healing':None,'damage_reduction':None,'interruption':False,'unknown':['Defensive mechanics not implemented.']}
    record=stats[c.key]; values=record.get('values') or {}; hp=values.get('hp'); defense=values.get('def')
    target=(stats[active.key].get('values') or {}) if stats[active.key]['complete'] else {}
    strength=1+target.get('shield_strength',0)
    strength+=sum(e.magnitude or 0 for e in effects if e.stat=='shield_strength' and e.scope=='party')
    profile_active=get_profile(active.key)
    blocked=bool(profile_active and profile_active.blocks_external_healing and c.key!=active.key)
    shield=healing=reduction=0.; unknown=[]; ir=False; details=[]; coverage=dr_coverage=0.; unknown_heal=unknown_shield=unknown_dr=False
    def scaled(slot, ratio, flat, stat):
        r=talent_param(c,slot,ratio); f=talent_param(c,slot,flat)
        return stat*r+f if stat is not None and r is not None and f is not None and record['complete'] else None
    for ability in p.abilities:
        if c.constellation<ability.min_constellation or (c.ascension or 0)<ability.min_ascension: continue
        if ability.scope=='caster' and c.key!=active.key: continue
        amount=None; extra_healing_bonus=0
        if ability.formula=='zhongli_shield':
            base=scaled('skill','param6','param5',hp)
            amount=base*1.5*strength if base is not None else None
            if amount is not None: shield=max(shield,amount); coverage=max(coverage,min(1,ability.duration/20))
            details.append('Jade Shield uses HP scaling ×1.5 all-damage absorption; Fortify stacks/C6 healing excluded.')
        elif ability.formula=='diona_shield':
            base=scaled('skill','param2','param3',hp)
            amount=base*1.75*(1.15 if c.constellation>=2 else 1)*strength if base is not None else None
            shield_duration=5*(talent_param(c,'skill','param6') or 0)
            if amount is not None: shield=max(shield,amount); coverage=max(coverage,min(1,shield_duration/20))
            details.append('Hold skill assumes all five paws connect; C2 +15% shield absorption applied. Cryo absorption bonus excluded for neutral target.')
        elif ability.formula=='noelle_shield':
            base=scaled('skill','param1','param7',defense)
            amount=base*1.5*strength if base is not None else None
            if amount is not None: shield=max(shield,amount); coverage=max(coverage,min(1,ability.duration/20))
        elif ability.formula=='xingqiu_dr':
            base=talent_param(c,'skill','param3')
            amount=base+min(.24,.2*values.get('damage_bonus',{}).get('Hydro',0)) if base is not None and record['complete'] else None
            if amount is not None:
                reduction=max(reduction,amount)
                dr_coverage=min(1,(18 if c.constellation>=2 else ability.duration)/20)
            details.append('Damage reduction excludes Burgeon self-damage and Kazuha shared Hydro bonus.')
        elif ability.formula=='beidou_dr':
            amount=talent_param(c,'burst','param3') if record['complete'] else None
            if amount is not None: reduction=amount; dr_coverage=.75
            details.append('Stormbreaker mitigation lasts 15s; Xingqiu/Beidou damage reduction stacks additively (KQM).')
        elif ability.formula=='beidou_shield':
            amount=hp*.16*strength if hp is not None and record['complete'] else None
            if amount is not None: shield=max(shield,amount); coverage=.75
            details.append('C1 shield uses 16% HP for 15s; Electro-specific absorption excluded for neutral damage.')
        elif ability.formula=='kuki_heal':
            tick=scaled('skill','param2','param3',hp)
            if tick is not None and (c.ascension or 0)>=4: tick+=.75*values['em']
            amount=tick*(10 if c.constellation>=2 else 8) if tick is not None else None
            if amount is not None and (c.ascension or 0)>=1 and conditions.get('hp_fraction',1)<=.5:
                # Added healing bonus is additive to the baseline healing-bonus stat.
                extra_healing_bonus=.15
            details.append('Ring heals every 1.5s: 8 ticks, C2 10. A4 adds 75% EM; low-HP A1 uses the reference HP condition.')
        elif ability.formula=='kokomi_heal':
            tick=scaled('skill','param1','param2',hp); amount=tick*6 if tick is not None else None
            details.append('Six in-range jellyfish healing ticks; Flawless Strategy included. On-field heals/refresh omitted.')
        elif ability.formula=='jean_heal':
            cast=scaled('burst','param3','param4',values.get('atk'))
            tick=scaled('burst','param5','param6',values.get('atk'))
            amount=cast+10*tick if cast is not None and tick is not None else None
            details.append('One party cast heal per recipient plus ten active field ticks; no overheal or Sunfire assumed.')
        elif ability.formula=='escoffier_heal':
            cast=scaled('burst','param2','param3',values.get('atk'))
            ticks=9*1.3824*values.get('atk',0) if (c.ascension or 0)>=1 and record['complete'] else 0
            amount=cast+ticks if cast is not None else None
            details.append('One party cast heal per recipient; nine active A1 ticks. Overhealing/HP trajectory is not inferred.')
        elif ability.formula=='citlali_shield':
            base=scaled('skill','param2','param3',values.get('em'))
            amount=base*strength if base is not None else None
            if amount is not None:shield=max(shield,amount);coverage=1
            details.append('Neutral shield absorption; Cryo-specific 250% absorption and shield break timing are not inferred.')
        elif ability.formula=='unmodeled_vodyanitsa_heal':
            unknown.append('Vodyanitsa Song healing timing/uptime is not implemented; capacity is unknown rather than zero.')
            unknown_heal=True
            continue
        elif ability.formula=='jean_c6':
            amount=.35; reduction=max(reduction,amount); dr_coverage=.5
            details.append('C6 35% reduction for ten in-field seconds; post-field three-hit protection not credited.')
        elif ability.formula=='bennett_heal':
            tick=scaled('burst','param2','param3',hp); amount=tick*12 if tick is not None else None
            details.append('Potential 12 active-character heal ticks while HP <=70%; overhealing and field movement not simulated.')
        elif ability.formula=='barbara_heal':
            amount=scaled('burst','param1','param2',hp)
            details.append('One party burst heal; displayed capacity is for the active character, not four times one heal.')
        elif ability.formula=='barbara_loop':
            tick=scaled('skill','param1','param2',hp); amount=tick*3 if tick is not None else None
            details.append('Three periodic Melody Loop healing ticks assumed; on-field normal-attack heals excluded.')
        elif ability.formula=='diona_heal':
            tick=scaled('burst','param3','param4',hp); amount=tick*6 if tick is not None else None
            details.append('Six in-field ticks assumed; C6 low-HP incoming healing bonus excluded.')
        elif ability.formula=='noelle_heal':
            if c.key!=active.key:
                amount=0.
                details.append('Noelle healing requires her on-field attacks; no healing credited while she stays off-field.')
            else:
                tick=scaled('skill','param2','param8',defense)
                chance=1 if c.constellation>=1 else talent_param(c,'skill','param3')
                amount=tick*10*chance if tick is not None and chance is not None else None
                details.append('Ten on-field healing trigger opportunities assumed; C1 assumes both skill and burst active. Expected healing excludes overheal.')
        elif ability.kind=='interruption': ir=True
        else: continue
        if ability.kind=='heal':
            if blocked:
                details.append(active.name+' cannot receive this external healing during combat.'); amount=0.
            elif amount is not None:
                incoming=sum(e.magnitude or 0 for e in effects if e.stat=='incoming_healing' and e.scope=='party')
                # Incoming and outgoing healing bonuses share the additive healing-bonus term.
                duration=ability.duration or 0
                uptime=min(1,18/duration) if duration else 1
                healing+=amount*(1+values.get('healing_bonus',0)+extra_healing_bonus+incoming*uptime)
                if incoming and uptime<1: details.append('Incoming-healing coverage is prorated over assumed uniform ticks; no health trajectory is simulated.')
        if amount is None and ability.kind in ('heal','shield','mitigation'):
            unknown.append(ability.name+': build/talent data incomplete.')
            if ability.kind=='heal': unknown_heal=True
            if ability.kind=='shield': unknown_shield=True
            if ability.kind=='mitigation': unknown_dr=True
    if not stats[active.key]['complete'] and shield:
        unknown.append('Active character shield-strength stat is incomplete; full shield absorption is unknown.'); shield=None
    return {'shield':round(shield,1) if shield is not None and not unknown_shield else None,'healing':round(healing,1) if not unknown_heal else None,
        'shield_coverage':coverage,'damage_reduction':reduction if not unknown_dr else None,'damage_reduction_coverage':dr_coverage,'interruption':ir,'healing_blocked':blocked,'unknown':unknown,'details':details,
        'classification':'potential capacity; not actual effective healing or survival time'}


def defensive_increment(candidate, core, active, stats, conditions=None, effects=None, baseline_stats=None, baseline_effects=None):
    added=defense_for(candidate,active,stats,conditions,effects)
    existing=[defense_for(c,active,baseline_stats or stats,conditions,baseline_effects) for c in core]
    improved=[defense_for(c,active,stats,conditions,effects) for c in core]
    if any(row['unknown'] for row in existing):
        added['unknown'].append('Core defensive coverage is incomplete; marginal defensive improvement is unknown.')
    base_shield=max(((row['shield'] or 0)*row.get('shield_coverage',0) for row in existing),default=0)
    base_dr=max((row['damage_reduction'] or 0 for row in existing),default=0)
    target=stats[active.key].get('values') or {}
    known=stats[active.key]['complete']
    def weighted_mitigation(rows):
        total=0
        for second in range(20):
            reduction=0
            for row in rows:
                if second<20*row.get('damage_reduction_coverage',0): reduction+=row['damage_reduction'] or 0
            total+=1/max(.05,1-reduction)-1
        return total/20
    base_mitigation=weighted_mitigation(existing)
    dr_gain=target.get('hp',0)*max(0,weighted_mitigation(improved+[added])-base_mitigation) if known else 0
    # Heuristic score uses 25% nominal healing to allow for overheal/field constraints.
    if not known and (added['damage_reduction'] or 0)>0: added['unknown'].append('Active character HP unavailable for mitigation score.')
    after_shield=max(((row['shield'] or 0)*row.get('shield_coverage',0) for row in improved+[added]),default=0)
    core_healing_change=sum(row['healing'] or 0 for row in improved)-sum(row['healing'] or 0 for row in existing)
    score=None if added['unknown'] else max(0,after_shield-base_shield)+RULES.defense_healing_credit*max(0,(added['healing'] or 0)+core_healing_change)+dr_gain
    return added|{'increment_score':round(score,1) if score is not None else None,
        'core_healing_change':round(core_healing_change,1) if score is not None else None,
        'existing_shield':base_shield if not any(row['unknown'] for row in existing) else None,'existing_damage_reduction':base_dr if not any(row['unknown'] for row in existing) else None,
        'score_note':f'Heuristic: uptime-weighted nonstacking shield improvement + {RULES.defense_healing_credit:.0%} potential healing improvement + uptime-weighted DR effective-HP improvement. Unknown coverage makes the score unknown.'}
