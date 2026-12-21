"""Xiangling event adapter on the shared combat clock; explicit contacts and assumptions."""
import copy
import json
from dataclasses import replace
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator
from .catalog import ROOT
from .combat_clock import CombatClock,Phase
from .damage import Event,event_damage,resistance_multiplier
from .effects import Effect,eligible
from .stats import talent_param
from .aura_timeline import AuraLedger
from .reaction_reference import reaction_event
from .models import CombatConditions

SPEC=json.loads((ROOT/'data/mechanics/xiangling-timeline.json').read_text(encoding='utf-8'))


class XianglingAction(BaseModel):
    model_config=ConfigDict(extra='forbid')
    frame:int=Field(ge=0,le=21600,strict=True)
    kind:Literal['skill','burst','normal','charged','plunge_collision','plunge_low','plunge_high','pepper_pickup','switch','energy','particle_pickup','application']
    actor:str=Field(default='Xiangling',min_length=1,max_length=120)
    normal_index:int=Field(default=1,ge=1,le=5,strict=True)
    targets:list[str]=Field(default_factory=lambda:['enemy'],min_length=1,max_length=8)
    amount:float|None=Field(default=None,ge=0,le=200,allow_inf_nan=False)
    element:Literal['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo']|None=None
    gauge:float|None=Field(default=None,gt=0,le=8,allow_inf_nan=False)
    # None means the declared stationary contact assumption; [] means no contacts.
    spin_contacts:list[int]|None=Field(default=None,max_length=256)
    guoba_contacts:list[int]|None=Field(default=None,max_length=4)
    killing_contacts:list[int]=Field(default_factory=list,max_length=4)

    @model_validator(mode='after')
    def fields(self):
        if len(set(self.targets))!=len(self.targets) or any(not t or len(t)>60 for t in self.targets):raise ValueError('Distinct bounded targets required.')
        if self.kind in ('energy','particle_pickup') and self.amount is None:raise ValueError('Energy/pickup event requires an amount.')
        if self.kind=='particle_pickup' and (self.element is None or self.amount<1 or self.amount%1):raise ValueError('Pickup requires element and whole particle count.')
        if self.kind=='application' and self.element is None:raise ValueError('Application element required.')
        if self.spin_contacts is not None and self.kind!='burst':raise ValueError('Spin contacts belong to a burst.')
        if self.guoba_contacts is not None and self.kind!='skill':raise ValueError('Guoba contacts belong to a skill.')
        if self.killing_contacts and self.kind!='skill':raise ValueError('Kill contacts belong to Guoba.')
        if self.killing_contacts and any(t not in (self.guoba_contacts if self.guoba_contacts is not None else [self.frame+v for v in SPEC['skill_hitmarks']]) for t in self.killing_contacts):raise ValueError('Killing frames must be Guoba contacts.')
        for times in [self.spin_contacts,self.guoba_contacts]:
            if times is not None and (any(isinstance(t,bool) or t<self.frame or t>21600 for t in times) or times!=sorted(set(times))):raise ValueError('Contacts must be distinct chronological frames after the cast.')
        return self


class SupportWindow(BaseModel):
    model_config=ConfigDict(extra='forbid')
    caster:str=Field(min_length=1,max_length=120)
    effect_id:str=Field(min_length=1,max_length=120)
    start_frame:int=Field(ge=0,le=21600,strict=True)
    end_frame:int=Field(ge=0,le=21600,strict=True)
    @model_validator(mode='after')
    def interval(self):
        if self.end_frame<=self.start_frame:raise ValueError('Buff window must have positive duration.')
        return self


class XianglingPlan(BaseModel):
    model_config=ConfigDict(extra='forbid')
    synthetic_reference:bool=Field(default=False,strict=True)
    team:list[str]=Field(min_length=1,max_length=4)
    actions:list[XianglingAction]=Field(max_length=256)
    end_frame:int=Field(default=1200,ge=0,le=21600,strict=True)
    initial_active:str='Xiangling'
    initial_energy:float=Field(default=80,ge=0,le=80,allow_inf_nan=False)
    allow_instant_reactions:bool=True
    support_buffs_precast:bool=Field(default=False,strict=True)
    support_windows:list[SupportWindow]=Field(default_factory=list,max_length=64)
    conditions:CombatConditions=Field(default_factory=CombatConditions)

    @model_validator(mode='after')
    def setup(self):
        if len(set(self.team))!=len(self.team) or 'Xiangling' not in self.team or self.initial_active not in self.team:raise ValueError('Choose a distinct party including Xiangling.')
        if any(a.actor not in self.team or a.frame>self.end_frame for a in self.actions):raise ValueError('Actions must belong to the party and observation window.')
        if any(a.actor!='Xiangling' and a.kind not in ('switch','application','particle_pickup','pepper_pickup') for a in self.actions):raise ValueError('Other character action adapters are not implemented; supply confirmed applications or swaps.')
        if any(w.caster not in self.team for w in self.support_windows):raise ValueError('Buff sources must belong to the selected party.')
        if self.support_buffs_precast and self.support_windows:raise ValueError('Choose precast assumptions or confirmed support windows, not both.')
        for i,window in enumerate(self.support_windows):
            if any(other.caster==window.caster and other.effect_id==window.effect_id and max(other.start_frame,window.start_frame)<min(other.end_frame,window.end_frame) for other in self.support_windows[:i]):raise ValueError('Overlapping windows for one support effect require a confirmed refresh/overwrite rule.')
        return self


def reference_events(c):
    """Default ranking reference: assumed E at 0 and Q after the skill animation."""
    return [XianglingAction(frame=0,kind='skill'),XianglingAction(frame=39,kind='burst')]


def reference_components(c,driver):
    """Sourced individual hitmarks plus explicitly assumed rotating contacts."""
    skill_times=tuple(t/60 for t in SPEC['skill_hitmarks'])
    q=39/60;capture=q+SPEC['burst_snapshot']/60
    result=[Event('Guoba','Pyro','skill',{'atk':talent_param(c,'skill','param1')},4,True,
                  duration=7.1,cast_time=0,hit_times=skill_times,snapshot_time=0)]
    for i,frame in enumerate(SPEC['burst_swings'],1):
        result.append(Event('Burst swing '+str(i),'Pyro','burst',{'atk':talent_param(c,'burst','param'+str(i))},1,i==3,
                            cast_time=q,hit_times=(q+frame/60,),snapshot_time=capture if i==3 else None))
    count=11 if c.constellation>=4 else 8
    times=tuple(q+(56+i*73)/60 for i in range(count))
    result.append(Event('Pyronado','Pyro','burst',{'atk':talent_param(c,'burst','param4')},count,True,
                        duration=14 if c.constellation>=4 else 10,cast_time=q,hit_times=times,snapshot_time=capture))
    return result


def reference_applications(c):
    q=39/60
    return {'guoba':([t/60 for t in SPEC['skill_hitmarks']],1,0),
            'pyronado_swings':([q+t/60 for t in SPEC['burst_swings']],3,2.5),
            'pyronado':([q+(56+73*i)/60 for i in range(11 if c.constellation>=4 else 8)],1,0)}


def run_xiangling(c,stats,effects,plan:XianglingPlan|dict,conditions=None):
    plan=XianglingPlan.model_validate(plan) if isinstance(plan,dict) else plan
    conditions=conditions or {};build=stats[c.key]
    if not build.get('complete') or any(t>10 for t in c.talents):
        return {'total':None,'events':[],'missing':build.get('unknown',[])+['Complete unambiguous build and base talents <=10 required.']}
    clock=CombatClock(plan.end_frame);rows=[];hits=[];missing=[];snapshots={};auras=AuraLedger();snap_extras={}
    active=plan.initial_active;energy=plan.initial_energy;cooldowns={};busy_until=0;stamina=SPEC['initial_stamina']
    buffs=list(effects);c1={};c2={};pepper_ready=[];spins={};cast_serial=0;proc_counts={}
    def log(kind,**data):rows.append(dict(frame=clock.frame,time=clock.frame/60,kind=kind,**data))
    def active_effects(frame):
        return [e for e in buffs if e.activation_time<=frame/60 and (not e.duration or frame/60<e.activation_time+e.duration)]
    def capture(identity,event):
        frozen=[]
        if identity.startswith('Q'):
            uncertain_end=clock.frame+SPEC['burst_snapshot_upper']-SPEC['burst_snapshot']
            for effect in buffs:
                if effect.id=='xl_c6' or not effect.snapshot_capture:continue
                edges=[effect.activation_time*60]+([((effect.activation_time+effect.duration)*60)] if effect.duration else [])
                if any(clock.frame<t<=uncertain_end for t in edges):missing.append('Buff boundary falls within the source snapshot timing uncertainty: '+effect.name)
        for effect in active_effects(clock.frame):
            if not eligible(effect,c,event,active):continue
            if effect.magnitude is None:
                missing.append('Unknown snapshot contribution: '+effect.name);continue
            # Enemy state and direct buffs never enter character-stat snapshots.
            if effect.snapshot_capture and effect.stat not in ('res_shred','def_reduction','additive_base'):
                elapsed=clock.frame/60-effect.activation_time
                amount=min(effect.cap,effect.magnitude+effect.ramp_per_second*elapsed) if effect.cap is not None else effect.magnitude
                frozen.append(replace(effect,magnitude=amount,duration=0,activation_time=0,ramp_per_second=0,
                                      scope='recipient',recipient=c.key,snapshot_capture=False))
        snapshots[identity]=frozen
        snap_extras[identity]=copy.deepcopy(build['values'])
        log('snapshot',snapshot=identity,effects=[e.id for e in frozen])
    def apply(frame,actor,element,gauge,group,targets,rule=1,timer=0):
        return auras.apply(dict(time=frame/60,actor=actor,element=element,gauge=gauge,group=group,targets=targets,icd_hits=rule,icd_seconds=timer))
    def hit(name,event,targets,snapshot=None,group=None,gauge=1,rule=1,timer=0,guoba=False,spin=None,n5=False,killing=False):
        nonlocal energy
        frame=clock.frame;now=frame/60
        if spin is not None:
            filtered=[]
            for target in targets:
                if frame-spins.get((spin,target),-1000)<SPEC['same_target_spin_lockout']:log('contact_rejected',name=name,target=target,reason='same-target Pyronado contact lockout');continue
                spins[spin,target]=frame;filtered.append(target)
            targets=filtered
            if not targets:return
        contested={target for target in targets if any(a.kind=='application' and a.actor!=c.key and a.frame==frame and target in a.targets for a in plan.actions)} if event.element!='Physical' else set()
        for target in contested:
            missing.append('Cross-actor same-frame elemental application order is unconfirmed on '+target)
            auras.auras[target]={'unknown':True}
        aura_rows=apply(frame,c.key,event.element,gauge,group or name,targets,rule,timer) if event.element!='Physical' else [None]*len(targets)
        for target,aura in zip(targets,aura_rows):
            current=active_effects(frame)
            if snapshot:
                frozen=snapshots.get(snapshot)
                if frozen is None:missing.append('Snapshot not established for '+name);continue
                # Freeze eligible character buffs; retain direct/dynamic modifiers.
                current=[e for e in current if not e.snapshot_capture or e.stat in ('res_shred','def_reduction','additive_base')]
                if name=='Burst swing 3':
                    current += [replace(e,snapshot_capture=False) for e in active_effects(frame) if e.id=='xl_c6']
                current += frozen
            if frame<c1.get(target,-1):current.append(Effect('xl_c1','Guoba C1',c.key,'enemy','res_shred',.15,0,element='Pyro'))
            bounded=[]
            for effect in current:
                if not eligible(effect,c,event,active):continue
                if effect.magnitude is None:
                    missing.append('Unknown contributing effect: '+effect.name);continue
                if effect.max_procs is not None:
                    if len(targets)>1:missing.append('Limited shared charges across simultaneous targets require confirmed consumption ordering.');continue
                    pool=(effect.caster,effect.id,effect.activation_time)
                    if proc_counts.get(pool,0)>=effect.max_procs:continue
                    proc_counts[pool]=proc_counts.get(pool,0)+1
                bounded.append(effect)
            current=bounded
            values=snap_extras[snapshot] if snapshot else build['values']
            direct=event_damage(c,replace(event,snapshot=False,active_at_cast=False),values,current,active,time=now,conditions=conditions)
            reaction=None;reaction_damage=0;applied=aura['applied'] if aura else False
            if aura and aura['status']=='unknown':missing.append('Unsupported aura/coexistence state on '+target);direct=None
            elif aura and aura['reaction'] and plan.allow_instant_reactions:
                reaction=aura['reaction'];em=values['em']
                for e in current:
                    if e.stat=='em' and e.magnitude is not None and eligible(e,c,event,active):em+=e.magnitude
                if 'Vaporize' in reaction or 'Melt' in reaction:direct*=reaction_event(reaction,c.level,em)
                elif reaction=='Overloaded':
                    # Transformative EM is live even for a snapshot attack.
                    live_em=build['values']['em']+sum(e.magnitude for e in active_effects(frame) if e.stat=='em' and e.magnitude is not None and eligible(e,c,event,active))
                    shred=sum(e.magnitude for e in current if e.stat=='res_shred' and e.magnitude is not None and eligible(e,c,event,active))
                    reaction_damage=reaction_event(reaction,c.level,live_em,.1-shred)
                    if len(targets)>1:missing.append('Overloaded area overlap/propagation between multiple targets is not modeled.')
                else:
                    missing.append('Reaction lifecycle damage not implemented: '+reaction);direct=None
            hits.append(dict(frame=frame,time=now,name=name,target=target,element=event.element,category=event.kind,
                snapshot=snapshot,damage=direct,reaction=reaction,reaction_damage=reaction_damage,application=applied))
            if guoba and c.constellation>=1:c1[target]=frame+360
            if n5 and c.constellation>=2 and frame>=c2.get(target,-1):
                c2[target]=frame+120
                clock.schedule(frame+120,Phase.HIT,lambda target=target:hit('Oil Meets Fire',Event('Oil Meets Fire','Pyro','other',{'atk':.75},1),[target],group='xl_c2'))
        if guoba and not killing:log('particle_generated',element='Pyro',count=1,note='No kill assumed unless the contact is marked killing; pickup/travel is supplied separately.')
    def schedule_hit(frame,*args,**kwargs):clock.schedule(frame,Phase.HIT,lambda:hit(*args,**kwargs))
    def action(a):
        nonlocal active,energy,busy_until,stamina,cast_serial
        frame=clock.frame
        if a.kind=='switch':
            if frame<busy_until and a.actor!=active:log('rejected',action='switch',reason='Animation is still locked');return
            active=a.actor;log('switch',actor=active);return
        if a.kind=='energy':energy=min(80,energy+a.amount);log('flat_energy',energy=energy);return
        if a.kind=='particle_pickup':
            if a.actor!=active:log('rejected',action=a.kind,reason='Collector is not active');return
            base=3 if a.element=='Pyro' else 1
            share=1 if active==c.key else {2:.8,3:.7,4:.6}.get(len(plan.team),1)
            energy=min(80,energy+a.amount*base*build['values']['er']*share)
            log('particle_pickup',collector=active,energy=energy);return
        if a.kind=='application':apply(frame,a.actor,a.element,a.gauge,a.actor+'_confirmed',a.targets);return
        if a.kind=='pepper_pickup':
            if a.actor!=active:log('rejected',action=a.kind,reason='Picker is not active');return
            if (c.ascension or 0)<4 or not any(ready<=frame for ready in pepper_ready):log('rejected',action=a.kind,reason='No available Guoba pepper');return
            pepper_ready.remove(next(t for t in pepper_ready if t<=frame))
            buffs[:]=[e for e in buffs if not(e.id=='xl_pepper' and e.recipient==active)]
            buffs.append(Effect('xl_pepper','Guoba pepper',c.key,'recipient','atk_percent',.1,10,recipient=active,snapshot_capture=True,activation_time=frame/60))
            log('pepper_pickup',recipient=active);return
        if active!=c.key or frame<busy_until:log('rejected',action=a.kind,reason='Actor is off field or animation is still locked');return
        if a.kind in ('skill','burst') and frame<cooldowns.get(a.kind,-1):log('rejected',action=a.kind,reason='Cooldown');return
        cast_serial+=1;identity=str(cast_serial);log('cast',action=a.kind,cast=identity)
        if a.kind=='skill':
            cooldowns['skill']=frame+SPEC['skill_cooldown_start']+SPEC['skill_cooldown'];busy_until=frame+SPEC['skill_recovery']
            event=Event('Guoba','Pyro','skill',{'atk':talent_param(c,'skill','param1')},1,active_at_cast=True)
            capture('E'+identity,event)
            contacts=a.guoba_contacts if a.guoba_contacts is not None else [frame+t for t in SPEC['skill_hitmarks']]
            for t in contacts:
                if t>frame+SPEC['guoba_expiry']:raise ValueError('Guoba contact is outside its reference lifetime.')
                schedule_hit(t,'Guoba',event,a.targets,snapshot='E'+identity,group='xl_guoba',guoba=True,killing=t in a.killing_contacts)
            pepper_ready.append(frame+SPEC['guoba_expiry'])
        elif a.kind=='burst':
            if energy<80:log('rejected',action='burst',reason='Insufficient energy');return
            cooldowns['burst']=frame+SPEC['burst_cooldown_start']+SPEC['burst_cooldown'];busy_until=frame+SPEC['burst_recovery']
            clock.schedule(frame+SPEC['burst_energy_frame'],Phase.INPUT,consume_energy)
            event=Event('Pyronado','Pyro','burst',{'atk':talent_param(c,'burst','param4')},1,active_at_cast=True)
            clock.schedule(frame+SPEC['burst_snapshot'],Phase.SNAPSHOT,lambda:capture('Q'+identity,event))
            duration=840 if c.constellation>=4 else 600
            for i,t in enumerate(SPEC['burst_swings'],1):
                swing=Event('Burst swing '+str(i),'Pyro','burst',{'atk':talent_param(c,'burst','param'+str(i))},1,active_at_cast=True)
                schedule_hit(frame+t,swing.name,swing,a.targets,snapshot='Q'+identity if i==3 else None,group='xl_swings',rule=3,timer=2.5)
            contacts=a.spin_contacts if a.spin_contacts is not None else [frame+56+73*i for i in range(11 if c.constellation>=4 else 8)]
            for t in contacts:
                if t<frame+56 or t>frame+56+duration:raise ValueError('Pyronado contact outside its active interval.')
                schedule_hit(t,'Pyronado',event,a.targets,snapshot='Q'+identity,group='xl_pyronado',spin=identity)
            if c.constellation>=6:clock.schedule(frame+56,Phase.INPUT,lambda:buffs.append(Effect('xl_c6','Condensed Pyronado',c.key,'party','damage_bonus',.15,duration/60,element='Pyro',snapshot_capture=True,activation_time=(frame+56)/60)))
        elif a.kind=='normal':
            i=a.normal_index;busy_until=frame+SPEC['normal_recovery'][i-1]
            for offset in SPEC['normal_hitmarks'][i-1]:schedule_hit(frame+offset,'Normal '+str(i),Event('Normal '+str(i),'Physical','normal',{'atk':talent_param(c,'auto','param'+str(i))},1,active_at_cast=True),a.targets,n5=i==5)
        elif a.kind=='charged':
            if stamina<SPEC['charged_stamina']:log('rejected',action=a.kind,reason='Insufficient stamina');return
            stamina-=SPEC['charged_stamina'];busy_until=frame+SPEC['charged_recovery']
            schedule_hit(frame+SPEC['charged_hitmark'],'Charged',Event('Charged','Physical','charged',{'atk':talent_param(c,'auto','param6')},1,active_at_cast=True),a.targets)
        else:
            parameter={'plunge_collision':'param8','plunge_low':'param9','plunge_high':'param10'}[a.kind]
            # Plunge contact frame is explicit; no airborne height/landing time is inferred.
            schedule_hit(frame,a.kind,Event(a.kind,'Physical','plunging',{'atk':talent_param(c,'auto',parameter)},1,active_at_cast=True),a.targets)
    def consume_energy():
        nonlocal energy
        energy=max(0,energy-80);log('energy_consumed',energy=energy)
    for a in plan.actions:clock.schedule(a.frame,Phase.INPUT,lambda a=a:action(a))
    clock.run()
    auras.observe(plan.end_frame/60);missing+=auras.missing
    known=sum(h['damage']+h['reaction_damage'] for h in hits if h['damage'] is not None)
    return {'total':None if missing or any(h['damage'] is None for h in hits) else known,'known_damage':known,
        'events':hits,'log':rows,'energy':energy,'stamina':stamina,'missing':sorted(set(missing)),
        'final_auras':auras.auras,'aura_events':auras.rows,
        'rotation_feasible':None if missing else not any(row['kind']=='rejected' for row in rows),
        'rules_version':SPEC['version'],'classification':'Xiangling timeline with supplied contacts or explicit nominal reference assumptions',
        'assumptions':SPEC['assumptions'],'source_urls':SPEC['sources'],
        'passives':{'guoba_range_multiplier':1.2 if (c.ascension or 0)>=1 else 1,'cooking_duplicate_chance':.12},
        'limitations':['Geometry/contact, hitlag and target survival require supplied observations; no automatic particle travel or pickup.',
            'Other characters require their own action adapters. Their confirmed applications and effect windows can be supplied.',
            'Guoba Swirl, infusion effects, area propagation, enemy shields and automatic equipment trigger lifecycles are not modeled.',
            'Freeze/EC/Burning/Quicken and newer reaction lifecycles remain unavailable in the shared aura ledger.']}
