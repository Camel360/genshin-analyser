"""Standard energy accounting and reviewed equipment events; no guessed generation."""
import heapq
import json
import re
from typing import Literal,Annotated
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .catalog import metadata,ROOT
from .stats import TALENT_DATA

SOURCE='https://library.keqingmains.com/combat-mechanics/energy'
RULES=json.loads((ROOT/'data/mechanics/energy-rules.json').read_text(encoding='utf-8'))


class EnergyEvent(BaseModel):
    model_config=ConfigDict(extra='forbid')
    time:float=Field(ge=0,le=180,allow_inf_nan=False)
    kind:Literal['switch','burst','particle','orb','flat_energy','nightsoul_burst','crit_hit']
    actor:str=Field(min_length=1,max_length=120)
    element:Literal['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo','Clear']|None=None
    amount:float|None=Field(default=None,gt=0,le=100,allow_inf_nan=False)
    proc_confirmed:bool=Field(default=False,strict=True)
    energy_consumed_at:float|None=Field(default=None,ge=0,le=180,allow_inf_nan=False)

    @model_validator(mode='after')
    def fields(self):
        if self.kind in ('particle','orb'):
            if self.element is None or self.amount is None:raise ValueError('Pickup requires element and count.')
            if self.amount%1:raise ValueError('Confirmed particle/orb counts must be whole numbers.')
        elif self.element is not None:raise ValueError('Only pickups specify an element.')
        if self.kind=='flat_energy' and self.amount is None:raise ValueError('Flat energy requires an amount.')
        if self.amount is not None and self.kind not in ('particle','orb','flat_energy'):raise ValueError('Unexpected energy/count field.')
        if self.proc_confirmed and self.kind!='crit_hit':raise ValueError('Proc confirmation belongs to a CRIT event.')
        if self.energy_consumed_at is not None and (self.kind!='burst' or self.energy_consumed_at<self.time):raise ValueError('Consumption time belongs to a burst and cannot precede its cast.')
        return self


class EnergyRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    team:list[str]=Field(min_length=1,max_length=4)
    initial_energy:dict[str,Annotated[float,Field(strict=True)]|None]=Field(max_length=4)
    initial_active:str=Field(min_length=1,max_length=120)
    events:list[EnergyEvent]=Field(max_length=256)
    end_time:float=Field(ge=0,le=180,allow_inf_nan=False)

    @model_validator(mode='after')
    def setup(self):
        import math
        if len(set(self.team))!=len(self.team) or any(not k or len(k)>120 for k in self.team):raise ValueError('Distinct bounded party keys required.')
        if set(self.initial_energy)!=set(self.team):raise ValueError('Specify initial energy or null for every party member.')
        if any(v is not None and (isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=200) for v in self.initial_energy.values()):raise ValueError('Initial energy is invalid.')
        if self.initial_active not in self.team or any(e.actor not in self.team or e.time>self.end_time for e in self.events):raise ValueError('Events and active character must belong to the party and observation window.')
        return self


def burst_parameter(character,label_prefix):
    info=metadata('characters',character.key) or {}
    labels=info.get('talents',{}).get('combat3',{}).get('attributes',{}).get('labels',[])
    label=next((label for label in labels if label.startswith(label_prefix)),None)
    match=re.search(r'param\d+',label or '')
    slug=character.key.lower() if character.key.startswith('Traveler') else info.get('source_slug')
    values=TALENT_DATA['stats']['talents'].get(slug,{}).get('combat3',{}).get(match[0] if match else '')
    # Zero/nonstandard cost does not establish custom-resource burst readiness.
    return float(values[0]) if values and len(set(values))==1 and values[0]>0 else None


def burst_capacity(character):
    return burst_parameter(character,'Energy Cost|')


def members_from_characters(characters):
    members={}
    for c in characters:
        values=(c.stats or {}).get('values') or {}
        weapons=(c.equipment or {}).get('weapons',[])
        weapon=weapons[0] if len(weapons)==1 else {}
        weapon_info=metadata('weapons',weapon.get('key',''))
        if not weapon_info or weapon_info.get('weaponText','').lower()!=c.weapon_type.lower():weapon={}
        members[c.key]={'element':c.element,'weapon_type':c.weapon_type.lower(),
            'er':values.get('er') if (c.stats or {}).get('complete') else None,
            'capacity':burst_capacity(c),'burst_cooldown':burst_parameter(c,'CD|'),'weapon':weapon.get('key'),
            'refinement':weapon.get('refinement',1),'sets':values.get('sets',{})}
    return members


def analyze_energy(body:EnergyRequest|dict,members:dict):
    body=EnergyRequest.model_validate(body) if isinstance(body,dict) else body
    if set(members)!=set(body.team):raise ValueError('Resolved party does not match the request.')
    energy=dict(body.initial_energy);active=body.initial_active;rows=[];missing=[];cooldowns={}
    for key,value in energy.items():
        cap=members[key]['capacity']
        if value is not None and cap is not None and value>cap:raise ValueError('Initial energy exceeds the character capacity.')
        if value is None or cap is None:
            energy[key]=None;missing.append(key+': initial energy or ordinary resource capacity is unknown.')
    queue=[];serial=0;exile_generation=0;exile_until=-1;amber_heal_generation=0;amber_until={}
    for i,event in enumerate(body.events):heapq.heappush(queue,(event.time,i,serial,event.model_dump()));serial+=1
    def schedule(time,payload):
        nonlocal serial
        if time<=body.end_time:
            heapq.heappush(queue,(time,len(body.events)+serial,serial,payload));serial+=1
    def gain(key,amount,source,time):
        before=energy[key];cap=members[key]['capacity']
        if before is None or cap is None or amount is None:
            energy[key]=None
            missing.append(key+': energy/capacity/ER is unknown; readiness is not inferred.')
            after=None;accepted=None
        else:
            after=min(cap,before+amount);accepted=after-before;energy[key]=after
        rows.append({'time':time,'kind':'energy_gain','actor':key,'source':source,
                     'offered':amount,'accepted':accepted,'before':before,'after':after})
    while queue:
        time,_,_,e=heapq.heappop(queue);kind=e['kind'];key=e['actor'];m=members[key]
        if kind=='switch':active=key;rows.append({'time':time,'kind':kind,'actor':key});continue
        if kind=='consume':
            if energy[key] is not None:energy[key]=max(0,energy[key]-e['amount'])
            rows.append({'time':time,'kind':'energy_consumed','actor':key,'amount':e['amount'],'after':energy[key]})
            continue
        if kind=='tick':
            if e.get('generation') is not None and e['generation']!=exile_generation:continue
            for recipient in e['recipients']:
                collision=any(original.kind=='burst' and original.actor==recipient and
                    (original.energy_consumed_at if original.energy_consumed_at is not None else original.time)==time
                    for original in body.events)
                if collision:
                    missing.append(recipient+': energy refund and burst consumption coincide; same-frame ordering is unresolved.')
                    energy[recipient]=None
                gain(recipient,e['amount'],e['source'],time)
            if e.get('heal_ratio') is not None and e['heal_generation']==amber_heal_generation:
                rows.append({'time':time,'kind':'potential_healing','actor':key,'max_hp_ratio':e['heal_ratio'],
                             'recipients':body.team,'note':'Requires recipient HP, healing bonuses and healing restrictions; not effective healing.'})
            continue
        if kind=='flat_energy':gain(key,e['amount'],'confirmed flat energy',time);continue
        if kind=='burst':
            cap=m['capacity'];before=energy[key]
            status='not_on_field' if key!=active else 'cooldown' if time<cooldowns.get(('burst',key),-1) else 'unknown' if cap is None or before is None or m.get('burst_cooldown') is None else 'accepted' if before>=cap else 'insufficient_energy'
            rows.append({'time':time,'kind':kind,'actor':key,'status':status,'before':before,'cost':cap})
            if status!='accepted':
                if status=='unknown':missing.append(key+': burst resource is unknown; no equipment trigger is inferred.')
                continue
            cooldowns['burst',key]=time+m['burst_cooldown']
            consumed=e.get('energy_consumed_at')
            if consumed is None or consumed==time:energy[key]-=cap
            else:schedule(consumed,{'kind':'consume','actor':key,'amount':cap})
            if m['weapon']=='PrototypeAmber':
                r=m['refinement']
                if time<amber_until.get(key,-1):
                    missing.append(key+': overlapping same-wearer Amber energy regeneration ordering is unresolved.')
                    energy[key]=None
                amber_until[key]=time+6
                amber_heal_generation+=1
                for delay in RULES['PrototypeAmber']['nominal_ticks']:schedule(time+delay,{'kind':'tick','actor':key,'recipients':[key],
                    'amount':RULES['PrototypeAmber']['energy'][r-1],'source':'PrototypeAmber','heal_ratio':RULES['PrototypeAmber']['heal'][r-1],'heal_generation':amber_heal_generation})
            if m['sets'].get('TheExile',0)>=4:
                if time<exile_until:
                    # Nonstacking alone does not establish the overwrite timing.
                    missing.append('Overlapping Exile activations: overwrite/tick ordering is unresolved.')
                    for recipient in body.team:energy[recipient]=None
                exile_generation+=1
                exile_until=time+6
                for delay in RULES['TheExile']['nominal_ticks']:schedule(time+delay,{'kind':'tick','actor':key,
                    'recipients':[p for p in body.team if p!=key],'amount':RULES['TheExile']['energy'],'source':'TheExile','generation':exile_generation})
            continue
        if kind=='nightsoul_burst':
            for recipient in body.team:
                if members[recipient]['sets'].get('ScrollOfTheHeroOfCinderCity',0)>=RULES['ScrollOfTheHeroOfCinderCity']['pieces']:gain(recipient,RULES['ScrollOfTheHeroOfCinderCity']['energy'],'ScrollOfTheHeroOfCinderCity',time)
            continue
        if kind=='crit_hit':
            if not (m['weapon'] or '').startswith('Favonius') or key!=active:continue
            r=m['refinement'];ready=time>=cooldowns.get(('favonius',key),-1)
            if not ready:rows.append({'time':time,'kind':'favonius','actor':key,'status':'cooldown'});continue
            if not e['proc_confirmed'] and r<5:
                missing.append(key+': Favonius probability is unresolved; no proc is assumed.')
                rows.append({'time':time,'kind':'favonius','actor':key,'status':'unconfirmed','chance':RULES['Favonius']['chance'][r-1]});continue
            cooldowns['favonius',key]=time+RULES['Favonius']['cooldown'][r-1]
            rows.append({'time':time,'kind':'particle_generated','actor':key,'source':m['weapon'],'element':'Clear','count':RULES['Favonius']['particles'],
                         'note':'No travel/pickup time inferred. Supply a separate confirmed pickup.'})
            continue
        if kind in ('particle','orb'):
            if key!=active:raise ValueError('Particle collector must be the active character at pickup.')
            for recipient in body.team:
                target=members[recipient];er=target['er']
                base=RULES['particle_clear'] if e['element']=='Clear' else RULES['particle_same'] if target['element']==e['element'] else RULES['particle_other']
                off=1 if recipient==active else RULES['off_field'][str(len(body.team))]
                gain(recipient,None if er is None else e['amount']*base*(RULES['orb_multiplier'] if kind=='orb' else 1)*off*er,'confirmed '+kind,time)
            # Each wearer's cooldown is independent; all eligible weapon users benefit.
            for wearer in body.team:
                if members[wearer]['sets'].get('Scholar',0)<4 or time<cooldowns.get(('scholar',wearer),-1):continue
                if sum(members[p]['sets'].get('Scholar',0)>=4 for p in body.team)>1:
                    missing.append('Multiple Scholar wearers: stacking/cooldown ownership is unresolved.')
                    for recipient in body.team:
                        if members[recipient]['weapon_type'] in ('bow','catalyst'):energy[recipient]=None
                    continue
                cooldowns['scholar',wearer]=time+RULES['Scholar']['cooldown']
                for recipient in body.team:
                    if members[recipient]['weapon_type'] in RULES['Scholar']['weapons']:gain(recipient,RULES['Scholar']['energy'],'Scholar',time)
    casts=[e for e in rows if e['kind']=='burst']
    return {'energy':energy,'events':rows,'missing':sorted(set(missing)),'complete':not missing,'burst_casts':len(casts),
            'rotation_feasible':None if missing or not casts else all(e['status']=='accepted' for e in casts),
            'source':SOURCE,'rules_version':RULES['version'],'classification':'Energy accounting from supplied confirmed events, not an automatically generated rotation',
            'limitations':['No guessed particle generation or travel, random procs, enemy drops or custom resources.',
                'Equal timestamps use supplied input order; generated ticks follow supplied events at that timestamp.',
                'Tick times use nominal 2s intervals; hitlag, Exile first-tick delay and unprovided cast-to-consumption frames are not simulated.',
                'Amber healing follows latest-caster overwrite; effective healing is not computed.',
                'Only reviewed Amber/Favonius/Scroll/Exile/Scholar bindings run; other energy passives remain unmodeled.']}
