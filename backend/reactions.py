"""ICD-filtered application opportunities, not a fabricated aura/reaction simulator."""
from .mechanics import get_profile

PAIRS={frozenset(pair):name for pair,name in [
    (('Pyro','Hydro'),'Vaporize'),(('Pyro','Cryo'),'Melt'),(('Hydro','Cryo'),'Freeze'),
    (('Hydro','Electro'),'Electro-Charged'),(('Electro','Dendro'),'Quicken'),
    (('Hydro','Dendro'),'Bloom'),(('Pyro','Electro'),'Overloaded'),(('Cryo','Electro'),'Superconduct'),
    (('Pyro','Dendro'),'Burning')]}


def filter_icd(times, hit_rule, seconds):
    """Timer resets the counter; hit-count applications do not reset the timer."""
    if hit_rule is None or seconds is None: return None
    if not times: return []
    applied=[]; started=None; count=0
    for time in sorted(times):
        if seconds==0:
            applied.append(time); continue
        if started is None or time-started>=seconds-1e-9:
            started=time; count=0
        if count%hit_rule==0: applied.append(time)
        count+=1
    return applied


def compatible(element, others, swirl=None):
    names=[]
    for other in others:
        reaction=PAIRS.get(frozenset((element,other)))
        if reaction: names.append(reaction)
        if element=='Anemo' and other==swirl: names.append(other+' Swirl')
    if {'Hydro','Dendro','Electro'}<=(set(others)|{element}): names.append('Hyperbloom possibility (ownership unmodeled)')
    if {'Hydro','Dendro','Pyro'}<=(set(others)|{element}): names.append('Burgeon possibility (ownership unmodeled)')
    return sorted(set(names))


def application_analysis(c, others, normal_attacks, reaction_setup, swirl, driver=None, conditions=None):
    conditions=conditions or {}
    p=get_profile(c.key)
    if not p or not p.applications:
        return {'sources':[],'applications':None,'gauge_units':None,'reaction_names':compatible(c.element,others,swirl),
                'limitations':['No sustained application source implemented; element alone does not establish rate.']}
    result=[]; groups={}; unknown=[]
    for source in p.applications:
        hits=source.hits; duration=source.duration
        normal_trigger=source.trigger in ('normal attacks','normal attack hits')
        blocked=normal_trigger and normal_attacks is False or source.trigger=='reactions' and not reaction_setup
        if c.key=='Beidou' and driver=='RaidenShogun': blocked=True
        times=[]
        if normal_trigger and normal_attacks is None:
            unknown.append(source.id+': normal-attack trigger behavior unknown')
            result.append({'name':source.id,'hits':None,'applications':None,'gauge':source.gauge,'gauge_units':None,'icd_group':source.group,
                'icd':{'hit_rule':source.icd_hits,'timer':source.icd_seconds},'trigger':source.trigger,'source_url':source.source.url})
            continue
        if blocked: hits=0
        elif c.key=='Yelan':
            times=[float(wave) for wave in range(12) for _ in range(3)]; hits=len(times)
        elif c.key=='KukiShinobu':
            ticks=10 if c.constellation>=2 else 8
            times=[0]+[1.5*(i+1) for i in range(ticks)]; hits=len(times); duration=15 if c.constellation>=2 else 12
        elif c.key=='Xingqiu':
            waves=12 if c.constellation>=2 else 10; seq=[2,3,5] if c.constellation>=6 else [2,3]
            times=[float(wave) for wave in range(waves) for _ in range(seq[wave%len(seq)])]; hits=len(times); duration=waves
        elif c.key=='Fischl':
            hits=12 if c.constellation>=6 else 10; duration=hits; times=[float(i) for i in range(hits)]
            if c.constellation>=6 and normal_attacks:
                times+=list(times); hits=len(times)
        elif c.key=='Xiangling':
            from .xiangling_timeline import reference_applications
            times,_,_=reference_applications(c)[source.group];hits=len(times);duration=max(times) if times else 0
        if hits is None or source.gauge is None or source.icd_hits is None or source.icd_seconds is None:
            unknown.append(source.id+': application interval/ICD unknown')
            result.append({'name':source.id,'hits':hits,'applications':None,'gauge':source.gauge,'gauge_units':None,'icd_group':source.group,
                           'icd':{'hit_rule':source.icd_hits,'timer':source.icd_seconds},'trigger':source.trigger,'source_url':source.source.url}); continue
        if not times and hits: times=[i*duration/hits for i in range(hits)]
        bucket=groups.setdefault(source.group,{'times':[],'gauge':source.gauge,'hit_rule':source.icd_hits,'seconds':source.icd_seconds,'name':source.id,'duration':duration,'trigger':source.trigger,'source_url':source.source.url})
        bucket['times']+=times
    for group,row in groups.items():
        applied=filter_icd(row['times'],row['hit_rule'],row['seconds'])
        result.append({'name':row['name'],'hits':len(row['times']),'applications':len(applied),'gauge':row['gauge'],
            'gauge_units':len(applied)*row['gauge'],'icd_group':group,'icd':{'hit_rule':row['hit_rule'],'timer':row['seconds']},
            'assumed_duration':row['duration'],'trigger':row['trigger'],'source_url':row['source_url'],
            'application_times':applied,'classification':'calculated from assumed hit schedule'})
    if c.key=='Yelan' and c.constellation>=2:
        count=6 if normal_attacks else 0 if normal_attacks is False else None
        result.append({'name':'C2 additional arrows','hits':count,'applications':count,'gauge':1,
            'gauge_units':count,'icd_group':'dice_c2','icd':{'hit_rule':1,'timer':0},'trigger':'normal attacks',
            'source_url':'https://keqingmains.com/yelan/','classification':'six assumed arrows; separate no-ICD applications'})
    known=[row for row in result if row['applications'] is not None]
    return {'sources':result,'applications':sum(row['applications'] for row in known) if known else None,
        'gauge_units':sum(row['gauge_units'] for row in known) if known else None,
        'reaction_names':compatible(c.element,others,swirl),'limitations':unknown+[
            'Application opportunities do not equal reactions: gauge consumption, aura decay, ownership and interference are not simulated.',
            'One stationary target. Hit times/counts are action-model assumptions; only listed ICD/gauge facts are researched.',
            'Lunar/Stellar/new reaction variants are not numerically modeled.']}
