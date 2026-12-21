"""Reviewed item and party conditions; explicit assumptions never mutate exported builds."""
import copy

SOURCE='https://github.com/theBowja/genshin-db-dist/tree/371c228cabc9e182995919e595d67409823a0bbe'

def contextual_stats(party, stats, conditions):
    # Only these party members can contribute. Copying the full inventory for every
    # candidate made this step quadratic in roster size.
    result=copy.deepcopy({c.key:stats[c.key] for c in party})
    for c in party:
        record=result[c.key]
        if not record['complete']: continue
        v=record['values']; sets=v['sets']; r=c.refinement or 1
        if c.key=='Yelan' and (c.ascension or 0)>=1:
            diversity=len({member.element for member in party})
            v['hp']+=v['base_hp']*[0,.06,.12,.18,.3][diversity]
            record['notes'].append(f'Turn Control uses {diversity} elemental types in this party.')
        if conditions.get('equipment_triggers') and sets.get('GildedDreams',0)>=4:
            same=sum(member.element==c.element for member in party if member.key!=c.key)
            v['atk']+=v['base_atk']*.14*same
            v['em']+=50*(len(party)-1-same)
            record['notes'].append('Gilded Dreams wearer reaction and refresh assumed; party-dependent ATK/EM applied.')
        if v['weapon_key']=='StaffOfHoma' and conditions.get('hp_fraction',1)<.5:
            v['atk']+=v['hp']*(.01+.002*(r-1))
            record['notes'].append('Homa below-50% HP bonus enabled by fixed reference HP.')
        if sets.get('MarechausseeHunter',0)>=4:
            v['crit_rate']+=.12*conditions.get('marechaussee_stacks',0)
            record['notes'].append('Marechaussee uses explicit confirmed HP-change stacks, assumed maintained.')
    return result


def item_damage_bonus(c,event,v,conditions):
    r=c.refinement or 1; bonus=0
    if conditions.get('equipment_triggers'):
        if v['weapon_key']=='MappaMare': bonus+=2*(.08+.02*(r-1))
        if v['weapon_key']=='AquaSimulacra': bonus+=.2+.05*(r-1)
        if v['sets'].get('HeartOfDepth',0)>=4 and event.kind in ('normal','charged'): bonus+=.3
    return bonus


def equipment_notes(c,record,conditions):
    v=record.get('values') or {}; sets=v.get('sets',{})
    notes=list(record.get('notes',[]))
    if conditions.get('equipment_triggers'):
        notes.append('Conditional item switch: wearer reaction/refresh for Gilded/Instructor/Mappa, nearby enemy for Aqua, skill-hit refresh for Tenacity and skill cast for Heart of Depth. These are assumed, not inferred.')
    elif any(sets.get(k,0)>=4 for k in ('GildedDreams','Instructor','TenacityOfTheMillelith','HeartOfDepth')) or v.get('weapon_key') in ('MappaMare','AquaSimulacra'):
        notes.append('Conditional item effects disabled; enable confirmed triggers in Reference combat setup.')
    if (v.get('weapon_key') or '').startswith('Favonius'):
        notes.append('Favonius requires on-field CRIT and cooldown; particle procs are not guaranteed or counted as burst readiness.')
    if (v.get('weapon_key') or '').startswith('Sacrificial'):
        notes.append('Sacrificial reset chance and field time are not assumed; no automatic extra cast.')
    if v.get('weapon_key')=='Azurelight' and c.key=='Skirk':notes.append('Seven-Phase normal reference follows Skill use, with Skirk at 0 Energy: Azurelight ATK/CRIT DMG applies for 12s. Burst-only damage remains unknown.')
    if sets.get('FinaleOfTheDeepGalleries',0)>=4 and c.key=='Skirk':notes.append('Finale normal bonus uses the normal-only, 0-Energy Skirk reference; regular Burst damage and its 6s mutual lockout require a different rotation.')
    if v.get('weapon_key')=='SymphonistOfScents':notes.append('Symphonist unconditional ATK is in baseline; extra off-field ATK applies to off-field events. Sweet Echoes healing-trigger buffs remain unknown.')
    return notes
