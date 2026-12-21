"""Conservative chronological gauge ledger. Unimplemented coexistence poisons that target."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator
from .reaction_reference import PAIRS,GAUGE_SOURCE

Element=Literal['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo']


class ApplicationEvent(BaseModel):
    model_config=ConfigDict(extra='forbid')
    time:float=Field(ge=0,le=360,allow_inf_nan=False)
    actor:str=Field(min_length=1,max_length=120)
    group:str=Field(min_length=1,max_length=120)
    element:Element
    gauge:float|None=Field(default=None,gt=0,le=8,allow_inf_nan=False)
    targets:list[str]=Field(min_length=1,max_length=8)
    icd_hits:int|None=Field(default=None,ge=1,le=100,strict=True)
    icd_seconds:float|None=Field(default=None,ge=0,le=60,allow_inf_nan=False)

    @model_validator(mode='after')
    def target_ids(self):
        if len(set(self.targets))!=len(self.targets) or any(not t or len(t)>60 for t in self.targets):raise ValueError('Targets require distinct bounded identities.')
        return self


class TimelineRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    events:list[ApplicationEvent]=Field(max_length=256)
    end_time:float=Field(ge=0,le=180,allow_inf_nan=False)
    lunar_bloom_enabled:bool=Field(default=False,strict=True)

    @model_validator(mode='after')
    def chronology(self):
        if any(e.time>self.end_time for e in self.events):raise ValueError('Events must precede the observation time.')
        groups={}
        for e in self.events:
            signature=(e.element,e.icd_hits,e.icd_seconds)
            key=(e.actor,e.group)
            if key in groups and groups[key]!=signature:raise ValueError('A shared ICD group must use consistent element and ICD parameters.')
            groups[key]=signature
        return self


class AuraLedger:
    """Incremental shared target/ICD state for a bounded chronological simulation."""
    def __init__(self,lunar_bloom_enabled=False,limit=4096):
        self.auras={};self.icd={};self.rows=[];self.missing=[];self.groups={}
        self.lunar_bloom_enabled=lunar_bloom_enabled;self.last_time=0.;self.count=0;self.limit=limit

    def decay(self,target,time):
        aura=self.auras.get(target)
        if not aura or aura.get('unknown'):return
        aura['gauge']=max(0,aura['gauge']-(time-aura['time'])/aura['seconds_per_unit'])
        aura['time']=time
        if aura['gauge']<=1e-9:self.auras[target]=None

    def apply(self,event,index=None):
        event=ApplicationEvent.model_validate(event) if isinstance(event,dict) else event
        if event.time<self.last_time:raise ValueError('Aura events must be chronological.')
        if self.count>=self.limit:raise ValueError('Aura timeline event limit exceeded.')
        signature=(event.element,event.icd_hits,event.icd_seconds);key=(event.actor,event.group)
        if key in self.groups and self.groups[key]!=signature:raise ValueError('Inconsistent shared ICD group.')
        self.groups[key]=signature;self.last_time=event.time
        index=self.count if index is None else index;self.count+=1
        auras=self.auras;icd=self.icd;rows=self.rows;missing=self.missing;decay=self.decay
        start=len(rows)
        for target in event.targets:
            decay(target,event.time)
            row={'event':index,'time':event.time,'target':target,'actor':event.actor,'element':event.element,
                 'reaction':None,'trigger_actor':None,'owner':None,'applied':False,'status':'calculated','aura_before':dict(auras[target]) if auras.get(target) else None}
            key=(event.actor,event.group,target)
            state=icd.setdefault(key,{'start':None,'hits':0})
            if event.gauge is None or event.icd_hits is None or event.icd_seconds is None:
                auras[target]={'unknown':True};row['status']='unknown'
                missing.append(f'Event {index}, target {target}: gauge/ICD is unknown; later aura states cannot be established.')
            else:
                if state['start'] is None or event.time-state['start']>=event.icd_seconds-1e-9:
                    state.update(start=event.time,hits=0)
                apply=event.icd_seconds==0 or state['hits']%event.icd_hits==0
                state['hits']+=1;row['applied']=apply
                if apply:
                    aura=auras.get(target)
                    if aura and aura.get('unknown'):row['status']='unknown'
                    elif aura is None:
                        if event.element not in ('Anemo','Geo'):
                            auras[target]={'element':event.element,'gauge':.8*event.gauge,
                                'seconds_per_unit':(2.5*event.gauge+7)/(.8*event.gauge),'time':event.time}
                    elif aura['element']==event.element:
                        changed=.8*event.gauge>aura['gauge']
                        aura['gauge']=max(aura['gauge'],.8*event.gauge)
                        if changed and event.element=='Pyro':aura['seconds_per_unit']=(2.5*event.gauge+7)/(.8*event.gauge)
                    else:
                        pair=PAIRS.get((event.element,aura['element']))
                        if pair and pair[0]=='Quicken':pair=None # Different decay and coexistence rules; not a simple consumed aura.
                        if event.element in ('Anemo','Geo') and aura['element'] in ('Pyro','Hydro','Cryo','Electro'):
                            pair=(aura['element']+(' Swirl' if event.element=='Anemo' else ' Crystallize'),.5)
                        if pair:
                            reaction,cost=pair
                            row['reaction']='Lunar-Bloom' if reaction=='Bloom' and self.lunar_bloom_enabled else reaction
                            row['trigger_actor']=event.actor
                            row['owner']=None if row['reaction']=='Lunar-Bloom' else event.actor
                            row['consumed']=min(aura['gauge'],event.gauge*cost)
                            aura['gauge']=max(0,aura['gauge']-event.gauge*cost)
                            if aura['gauge']<=1e-9:auras[target]=None
                        elif event.element in ('Anemo','Geo') and aura['element']=='Dendro':pass
                        else:
                            row['status']='unknown';auras[target]={'unknown':True}
                            missing.append(f'Event {index}, target {target}: {event.element}/{aura["element"]} coexistence/secondary aura is not implemented. No guessed state is propagated.')
            row['aura_after']=dict(auras[target]) if auras.get(target) else None
            rows.append(row)
        return rows[start:]

    def observe(self,time):
        if time<self.last_time:raise ValueError('Observation cannot precede processed events.')
        for target in self.auras:self.decay(target,time)
        self.last_time=time
        return self.auras


def analyze_timeline(body:TimelineRequest|dict)->dict:
    body=TimelineRequest.model_validate(body) if isinstance(body,dict) else body
    ledger=AuraLedger(body.lunar_bloom_enabled)
    for index,event in sorted(enumerate(body.events),key=lambda pair:(pair[1].time,pair[0])):ledger.apply(event,index)
    ledger.observe(body.end_time)
    return {'events':ledger.rows,'final_auras':ledger.auras,'missing':sorted(set(ledger.missing)),'complete':not ledger.missing,
        'source':GAUGE_SOURCE,'classification':'conditional gauge trace from supplied event order; not a full combat or damage simulation',
        'ownership_scope':'Ordinary trigger ownership only. Lunar-Bloom core creation does not establish ownership of character direct Lunar damage.',
        'limitations':['Input gauges/ICD/hit targets and Lunar-Bloom enablement must be researched or explicitly supplied assumptions.',
            'Equal timestamps use supplied input order, which is not proof of in-game same-frame ordering.',
            'No automatic Swirl spread, enemy shields/innate auras, Freeze/EC/Burning/Quicken coexistence, core explosion timing or damage totals.',
            'Targets have separate aura/ICD state. Unknown interactions invalidate subsequent aura state on that target.']}
