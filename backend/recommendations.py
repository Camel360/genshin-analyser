"""Account-aware, deterministic fourth-slot evaluation with explicit partial coverage."""
from .damage import modeled_party_damage, burst_cost
from .effects import collect_effects, public_effect, value
from .good import location_for
from .mechanics import DOCUMENT, PROFILES, VERSION, get_profile
from .models import Mode
from .reactions import application_analysis, compatible
from .survival import defensive_increment
from .equipment import contextual_stats, equipment_notes
from .reaction_reference import references_for
from .models import CombatConditions
from .catalog import MANIFEST
from .scoring import RULES, VERSION as SCORING_VERSION
from .confidence import assess
from .party_synergy import assess_party, driver_info


def choose_driver(core, candidate=None, requested=None, conditions=None):
    if requested: return requested
    burst_only=(conditions or {}).get('skirk_playstyle')=='burst_only'
    source_driver=next((c.key for c in core if driver_info(c.key) and driver_info(c.key)['field']=='on' and not (c.key=='Skirk' and burst_only)),None)
    if source_driver: return source_driver
    on=next((c.key for c in core if get_profile(c.key) and get_profile(c.key).field=='on' and not (c.key=='Skirk' and burst_only)),None)
    if on: return on
    if candidate and get_profile(candidate.key) and get_profile(candidate.key).field=='on': return candidate.key
    return next((c.key for c in core if get_profile(c.key) and get_profile(c.key).field=='flex'),core[0].key)


def scenario(party, driver, requested_swirl=None, conditions=None):
    active=next(c for c in party if c.key==driver)
    p=get_profile(active.key)
    normals=p.normal_driver if p else (driver_info(active.key) or {}).get('normal_driver')
    if active.key=='Skirk' and (conditions or {}).get('skirk_playstyle')=='burst_only':normals=False
    elements={c.element for c in party}
    swirl=requested_swirl if requested_swirl in elements else None
    if requested_swirl is None:
        swirl=active.element if active.element in ('Pyro','Hydro','Electro','Cryo') else next((c.element for c in party if c.element in ('Pyro','Hydro','Electro','Cryo')),None)
    reactions=any(compatible(c.element,elements-{c.element},swirl) for c in party)
    return {'driver':driver,'driver_name':active.name,'normal_attacks':normals,'swirl_element':swirl,'reaction_setup':reactions}


def calculation_conditions(party,conditions):
    skill_bonus=int(len(party)==4 and any(c.key=='Skirk' for c in party) and
                    {'Hydro','Cryo'} <= {c.element for c in party} <= {'Hydro','Cryo'})
    sources=list(conditions.get('skirk_crossing_sources',[]))
    if len(party)==4 and conditions.get('skirk_fourth_hit') and party[-1].element in ('Hydro','Cryo') and party[-1].key!='Skirk':sources.append(party[-1].key)
    return conditions | {'_party_keys':[c.key for c in party],'_skill_level_bonus':skill_bonus,'skirk_crossing_sources':sources}


def recommend(core, owned, mode, driver=None, swirl_element=None, conditions=None):
    conditions=CombatConditions.model_validate(conditions or {}).model_dump()
    stats={c.key:c.stats or {'values':None,'complete':False,'unknown':['Build unavailable.']} for c in owned}
    base_driver=choose_driver(core,requested=driver,conditions=conditions)
    base_context=scenario(core,base_driver,swirl_element,conditions)
    base_stats=contextual_stats(core,stats,conditions)
    base_effects=collect_effects(core,base_stats,base_driver,base_context['swirl_element'],conditions)
    baseline=modeled_party_damage(core,base_stats,base_effects,base_driver,base_context['normal_attacks'],base_context['reaction_setup'],calculation_conditions(core,conditions))
    selected={location_for(c.key) for c in core}
    rows=[]
    for c in owned:
        if location_for(c.key) in selected: continue
        p=get_profile(c.key); party=core+[c]
        actual_driver=choose_driver(core,c,driver,conditions); context=scenario(party,actual_driver,swirl_element,conditions)
        compatibility=assess_party(core,c,actual_driver)
        active=next(member for member in party if member.key==actual_driver)
        party_stats=contextual_stats(party,stats,conditions)
        effects=collect_effects(party,party_stats,actual_driver,context['swirl_element'],conditions)
        party_damage=modeled_party_damage(party,party_stats,effects,actual_driver,context['normal_attacks'],context['reaction_setup'],calculation_conditions(party,conditions))
        comparison=[]
        for member in core:
            after=party_damage[member.key]
            profile=get_profile(member.key)
            if profile:after['missing']+=profile.limitations
            before=baseline[member.key]
            comparison.append({'key':member.key,'name':member.name,'before':before['total'],'after':after['total'],
                'delta':round(after['total']-before['total'],1) if before['total'] is not None and after['total'] is not None else None,
                'events':after['events'],'missing':after['missing']})
        personal=party_damage[c.key]
        supported=[row for row in comparison if row['delta'] is not None]
        damage_gain=sum(row['delta'] for row in supported)+(personal['total'] or 0) if p and supported else None
        # Baseline defensive comparison uses the same active character, even when Auto changes driver.
        defense_base=contextual_stats(core+[active] if active.key not in {m.key for m in core} else core,stats,conditions)
        defense=defensive_increment(c,core,active,party_stats,conditions,effects,defense_base,base_effects)
        reaction=application_analysis(c,{member.element for member in core},context['normal_attacks'],context['reaction_setup'],context['swirl_element'],actual_driver,conditions)
        reaction.update(references_for(c,{member.element for member in core},party_stats,effects,actual_driver,conditions,reaction['sources'],context['swirl_element']))
        public=[public_effect(effect,party,actual_driver) for effect in effects if effect.caster==c.key]
        useful_em=0.
        for effect in public:
            if effect['stat']!='em' or effect['magnitude'] is None: continue
            targets=[member for member in core if member.name in effect['recipients'] and compatible(member.element,{t.element for t in party if t.key!=member.key},context['swirl_element'])]
            if targets: useful_em+=effect['magnitude']*min(1,effect['duration']/20)
        reaction_score=None
        if p and (reaction['gauge_units'] is not None or useful_em):
            reaction_score=(reaction['gauge_units'] or 0)*RULES.reaction_gauge_points*int(bool(reaction['reaction_names']))+RULES.useful_em_points*useful_em
            if any(member.key=='Nefer' for member in core) and any(member.element=='Hydro' for member in core):
                reaction_score=(reaction['gauge_units'] or 0)*RULES.reaction_gauge_points*int(c.element in ('Hydro','Dendro'))+RULES.useful_em_points*useful_em
                reaction['focus']='Lunar-Bloom'
                reaction['limitations'].append('Lunar-Bloom focus: other elements receive no application-synergy credit merely for enabling a different reaction. Actual Dew generation remains unknown.')
        core_elements={member.element for member in core}
        interference=[]
        if {'Pyro','Hydro'}<=core_elements and c.element=='Dendro':
            if reaction_score is not None: reaction_score*=RULES.dendro_vaporize_retained
            interference.append(f'Adding Dendro can consume a Vaporize aura through Bloom/Burning. The configured reaction heuristic retains {RULES.dendro_vaporize_retained:.0%} of reaction points; actual ownership/aura behavior is not simulated.')
        reaction['interference']=interference
        battery=bool(p and any(a.kind=='battery' for a in p.abilities))
        matching_energy=sum(member.element==c.element and (burst_cost(member) or 0)>0 for member in core) if battery else 0
        conflict=bool(p and p.field=='on' and actual_driver!=c.key)
        if mode==Mode.damage: score=damage_gain; score_label='estimated direct DMG gain / 20s'
        elif mode==Mode.survivability: score=defense['increment_score']; score_label='defensive model points'
        elif mode==Mode.reaction: score=reaction_score; score_label='application synergy points'
        else:
            score=(RULES.overall_damage*(damage_gain or 0)/1000+RULES.overall_defense*(defense['increment_score'] or 0)/1000+RULES.overall_reaction*(reaction_score or 0)+RULES.same_element_energy*matching_energy-RULES.field_conflict_penalty*int(conflict)) if p else None
            score_label='overall heuristic points'
        benefits=[]
        if damage_gain is not None:
            benefits.append(f'Estimated {damage_gain:+,.0f} direct damage change for the supported action model, including gains/losses to the core.')
        for effect in public:
            if effect['magnitude'] is not None:
                targets=', '.join(effect['recipients']) or 'cast/snapshot recipients only'
                labels={'atk_flat':'flat ATK','atk_percent':'ATK','hp_percent':'HP','shield_strength':'shield strength','em':'Elemental Mastery','damage_bonus':'damage bonus',
                    'res_shred':'enemy resistance reduction','def_reduction':'enemy DEF reduction','burst_per_energy':'burst damage bonus per energy','crit_damage':'elemental CRIT DMG','additive_base':'additive base damage per eligible hit'}
                magnitude=f"{effect['magnitude']*100:.1f}%" if effect['stat'] in ('atk_percent','hp_percent','shield_strength','damage_bonus','res_shred','def_reduction','burst_per_energy','incoming_healing','attack_speed','crit_damage') else f"{effect['magnitude']:,.0f}"
                element_note=f" for {effect['element']} damage" if effect.get('element') and effect['stat'] in ('damage_bonus','res_shred','crit_damage') else ''
                special_note=' Ordinary DMG bonus does not increase direct Lunar/Stellar damage.' if effect['stat']=='damage_bonus' and any(member.key=='Nefer' for member in core) else ''
                benefits.append(f"{effect['name']}: {magnitude} {labels.get(effect['stat'],effect['stat'])}{element_note}; recipients {targets} under the stated conditions.{special_note}")
        if defense.get('shield'): benefits.append(f"Modeled shield absorption {defense['shield']:,.0f}; shields do not stack; assumed coverage {defense['shield_coverage']:.0%}.")
        if defense.get('healing'): benefits.append(f"Potential active-character healing {defense['healing']:,.0f} in the reference window; overhealing not simulated.")
        if reaction['applications'] is not None: benefits.append(f"{sum(s['hits'] or 0 for s in reaction['sources'])} modeled elemental hits produce {reaction['applications']} ICD-filtered application opportunities, not guaranteed reactions.")
        if matching_energy: benefits.append('Same-element particle support can help a selected teammate; exact energy requirements remain unsolved.')
        if mode==Mode.survivability and defense['increment_score'] is not None:
            benefits.insert(0,f"Estimated defensive improvement: {defense['increment_score']:,.0f} heuristic points from supported shield, healing and mitigation capacity.")
        if mode==Mode.reaction and reaction_score is not None:
            benefits.insert(0,f"{reaction['applications'] if reaction['applications'] is not None else 'Unknown'} application opportunities; {reaction_score:,.1f} heuristic synergy points including compatible reactions and useful EM sharing.")
        drawbacks=(p.limitations if p else ['No researched capability profile. This candidate is unranked rather than assigned fake zero stats.'])+stats[c.key]['unknown']+defense.get('unknown',[])
        if conflict: drawbacks.append('On-field package excluded because it competes with the selected driver. Instant supported casts may still contribute.')
        if context['normal_attacks'] is False: drawbacks.append('This driver model has no normal-attack triggers; sword rain/Oz C6 coordinated attacks are excluded.')
        if context['normal_attacks'] is None: drawbacks.append('Normal-attack trigger behavior is unknown; conditional coordinated components are omitted with reduced confidence.')
        if defense.get('healing_blocked'): drawbacks.append(active.name+' cannot receive external healing in combat; other teammates may still benefit.')
        if damage_gain is not None:
            drawbacks.append(f'Direct damage coverage: {len(supported)}/3 core members have modeled actions. Reaction damage, omitted personal packages and unlisted effects may change rankings.')
        if personal['total'] is None: drawbacks.append('Candidate personal damage is unknown/omitted; any damage gain shown is supported-core buff gain only.')
        drawbacks+=reaction['limitations']+interference+equipment_notes(c,party_stats[c.key],conditions)+personal['missing']+[f['message'] for f in compatibility['findings']]
        confidence=assess(c,p,core,stats,mode,score,context,comparison,personal,reaction,defense,public)
        references=[{'name':'KQM damage formula','url':'https://library.keqingmains.com/damage/'},
            {'name':'KQM ICD mechanics','url':'https://library.keqingmains.com/combat-mechanics/internal-cooldown'},
            {'name':'KQM gauge theory','url':'https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory'},
            {'name':'KQM damage reduction','url':'https://library.keqingmains.com/combat-mechanics/damage/shields'}]
        if p: references.append(p.source.model_dump())
        for finding in compatibility['findings']:
            if not any(r['url']==finding['source'] for r in references): references.append({'name':finding['category'],'url':finding['source']})
        for effect in public:
            if not any(r['url']==effect['source_url'] for r in references): references.append({'name':effect['name'],'url':effect['source_url']})
        from .party_timeline import KEYS as TIMELINE_KEYS
        rows.append({'contact_timeline':{'available':c.key in TIMELINE_KEYS,'affects_default_score':False,'note':'Contact adapters do not certify automatic full-kit rotation coverage; default reference ranking remains separate.'},'character':c.model_dump(),'score':round(score,1) if score is not None else None,'score_label':score_label,
            'benefits':benefits,'drawbacks':sorted(set(drawbacks)),'confidence':confidence['label'],'confidence_details':confidence,
            'damage_estimate':{'gain':round(damage_gain,1) if damage_gain is not None else None,'window_seconds':20,
                'personal':personal['total'],'core_comparison':comparison,'personal_events':personal['events'],'coverage':len(supported),
                'classification':'partial direct-damage estimate; not simulated total-team DPS'},
            'defense':defense,'reaction':reaction,'effects':public,'references':references,'context':context,'conditions':conditions,
            'contextual_stats':party_stats[c.key], 'party_compatibility':compatibility,
            'assessment':'evaluated' if score is not None else 'insufficient_data','mechanics_version':VERSION,
            'contributions':{'modeled_damage_gain':round(damage_gain,1) if damage_gain is not None else None,
                'defensive_capacity':defense['increment_score'],'reaction_opportunities':reaction_score,
                'same_element_energy_connections':matching_energy,'field_conflict':conflict},
            'classification':{'facts':'source-backed abilities/ICD/scopes','calculations':'baseline stats and supported action quantities',
                              'heuristics':'assumed actions, overall/defense/reaction scoring'}})
    rows.sort(key=lambda row:(row['party_compatibility']['priority'],row['score'] is None,-(row['score'] or 0),row['character']['name']))
    return {'mode':mode,'team':[c.key for c in core],'kind':'structured_estimate','mechanics_version':VERSION,'data_version':MANIFEST['data_version'],'scoring_version':SCORING_VERSION,'scoring_rules':RULES.model_dump(),
        'assumptions':DOCUMENT['assumptions']+['Support triggers assumed before reference actions; one Swirl element, no automatic double-Swirl.',
            'Composition conflicts and field competition are screened before partial numeric scores; tradeoffs remain visible rather than receiving arbitrary damage penalties.',
            'Damage/healing use different conditional health states; actual effective healing and energy sustainability are not simulated.'],
        'context':base_context,'conditions':conditions,'results':rows,'coverage':{'structured_profiles':len(PROFILES),'owned_supported':sum(c.key in PROFILES for c in owned),'owned_total':len(owned)}}
