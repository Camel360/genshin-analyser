"""Read-only shared party contact timeline. Missing temporal evidence is explicit.

Cast/contact separation avoids inventing hit marks or pretending that a conditional
formula is a rotation. All coefficients and magnitudes resolve from server data.
"""
import copy
import json
import math
from collections import Counter
from dataclasses import replace
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator
from .catalog import ROOT
from .combat_clock import CombatClock,Phase
from .aura_timeline import AuraLedger
from .timeline_resources import TimedPool
from .damage import Event,event_damage
from .effects import Effect,eligible
from .stats import talent_param
from .special_reactions import calculate as special_damage,moonsign_team_bonus
from .reaction_reference import reaction_event

SPEC=json.loads((ROOT/'data/mechanics/party-timeline.json').read_text(encoding='utf-8'))
KEYS=set(SPEC['characters'])


class PartyEvent(BaseModel):
    model_config=ConfigDict(extra='forbid')
    frame:int=Field(ge=0,le=21600,strict=True)
    actor:str=Field(min_length=1,max_length=120)
    kind:Literal['cast','contact','switch','energy','particle','collision','puffer','nightsoul_burst','nightsoul_spend','seed_absorb','dew','decoding_change','polestar','stellar_swirl','lunar_bloom','interference','exit']
    ability:str=Field(default='',max_length=60)
    targets:list[str]=Field(default_factory=lambda:['enemy'],min_length=1,max_length=8)
    amount:float|None=Field(default=None,ge=-200,le=200,allow_inf_nan=False)
    slot:int=Field(default=1,ge=1,le=3,strict=True)
    neighbors:list[int]=Field(default_factory=list,max_length=2)
    element:Literal['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo','Clear']|None=None
    @model_validator(mode='after')
    def valid(self):
        if len(set(self.targets))!=len(self.targets) or any(not t or len(t)>60 for t in self.targets):raise ValueError('Distinct bounded targets required.')
        if len(set(self.neighbors))!=len(self.neighbors) or any(isinstance(n,bool) or n not in (1,2,3) or n==self.slot for n in self.neighbors):raise ValueError('Supply distinct adjacent Sakura slot identities.')
        if self.kind in ['energy','particle','nightsoul_spend','seed_absorb','dew','decoding_change'] and self.amount is None:raise ValueError('This confirmed resource event requires an amount.')
        if self.kind in ['particle','seed_absorb','dew'] and (self.amount<0 or self.amount%1):raise ValueError('Whole nonnegative resource count required.')
        if self.kind=='particle' and self.element is None:raise ValueError('Particle element required.')
        return self


class PartyPlan(BaseModel):
    model_config=ConfigDict(extra='forbid')
    team:list[str]=Field(min_length=1,max_length=4)
    events:list[PartyEvent]=Field(max_length=256)
    end_frame:int=Field(default=1200,ge=0,le=21600,strict=True)
    initial_active:str
    initial_energy:dict[str,float]=Field(default_factory=dict)
    initial_fighting_spirit:float=Field(default=0,ge=0,le=200,allow_inf_nan=False)
    synthetic_reference:bool=Field(default=False,strict=True)
    @model_validator(mode='after')
    def valid(self):
        if len(set(self.team))!=len(self.team) or not set(self.team)<=KEYS:raise ValueError('Choose distinct supported party characters.')
        if self.initial_active not in self.team or any(e.actor not in self.team or e.frame>self.end_frame for e in self.events):raise ValueError('Events and active character must belong to this party and observation window.')
        if set(self.initial_energy)-set(self.team) or any(not math.isfinite(v) or not 0<=v<=200 for v in self.initial_energy.values()):raise ValueError('Initial energy must be finite, bounded and party-local.')
        return self


def catalog():
    return {'version':SPEC['version'],'characters':SPEC['characters'],'limitations':SPEC['limitations']}


class PartyTimeline:
    def __init__(self,party,plan):
        self.plan=PartyPlan.model_validate(plan) if isinstance(plan,dict) else plan
        self.party={c.key:c for c in party};self.clock=CombatClock(self.plan.end_frame)
        self.active=self.plan.initial_active;self.log=[];self.hits=[];self.missing=[]
        self.effects=[];self.pools={};self.state={};self.previous=0;self.dew=0;self.moonridge=0;self.lb_seen=set()
        self.moonsign=min(2,sum(k in self.party for k in ['Nefer','Lauma','Columbina']))
        self.aura=AuraLedger(lunar_bloom_enabled=bool(self.moonsign));self.marked={}
        self.pale=TimedPool();self.veils=TimedPool(5 if self.party.get('Nefer') and self.party['Nefer'].constellation>=2 else 3)
        self.wave=TimedPool(3);self.lunacy=TimedPool(3);self.moon_bonus=0;self.polestar_until=0;self.swirl_until=0
        self.particle_cd={};self.shared_ties=set();self.external_reactions=set()
        for c in party:
            self.state[c.key]={'energy':self.plan.initial_energy.get(c.key,0),'cooldowns':{},'field':0,'burst':0,
                'shadow':0,'performances':0,'performance':{},'moon_song':0,'conversion':0,'converted':False,
                'surf':False,'nightsoul':0,'momentum':0,'puffers':0,'puffer_available':0,'first_bite':False,
                'fighting_spirit':self.plan.initial_fighting_spirit if c.key=='Mavuika' else 0,
                'mode':'','burst_spirit':0,'sakura':{},'charges':2 if c.key=='Nefer' else 3,'recharges':[],'bolts':0,
                'extra':{},'gravity':0,'gravity_type':None,'gravity_budget':0,'gravity_hits':0,'omen_until':0,
                'decoding':0,'beam_count':0,'tactics':TimedPool(10),'splendor':TimedPool(6),'double':0,'coda':0,'upgraded':0}
            if not c.stats.get('complete') or any(t>10 for t in c.talents):self.gap(c.key+': incomplete build or ambiguous base talent encoding.')
            if self.state[c.key]['energy']>self.cost(c):raise ValueError('Initial energy exceeds '+c.key+' burst capacity.')

    def gap(self,text):
        if text not in self.missing:self.missing.append(text)

    def record(self,kind,**data):self.log.append({'frame':self.clock.frame,'time':self.clock.frame/60,'kind':kind,**data})
    def param(self,c,slot,p):
        value=talent_param(c,slot,'param'+str(p))
        if value is None:raise ValueError('Missing source parameter for '+c.key)
        return value
    def cost(self,c):
        p=SPEC['characters'][c.key]['burst_cost']
        return self.param(c,'burst',p) if p else 0
    def add_effect(self,id,caster,stat,magnitude,duration,scope='party',element=None,recipient=None):
        self.effects=[e for e in self.effects if (e.id,e.caster,e.recipient)!=(id,caster,recipient)]
        self.effects.append(Effect(id,id,caster,scope,stat,magnitude,duration/60,element=element,recipient=recipient,activation_time=self.clock.frame/60))
    def effects_now(self):
        result=[e for e in self.effects if e.activation_time<=self.clock.frame/60<e.activation_time+e.duration]
        return [replace(e,magnitude=e.magnitude*max(0,1-(self.clock.frame/60-e.activation_time)/20)) if e.id=='mavuika_a4' and self.party['Mavuika'].constellation<4 else e for e in result]
    def _values_without_nahida(self,c):
        v=copy.deepcopy(c.stats['values']);s=self.state[c.key];f=self.clock.frame
        if c.key=='Nefer':
            if s.get('veil_em_until',0)>f:v['em']+=200 if c.constellation>=2 else 100
        if c.key=='Nahida' and c.constellation>=4:
            n=sum(expiry>f for expiry in self.marked.values())
            if n:v['em']+=[0,100,120,140,160][min(4,n)]
        if c.key=='Columbina':
            v['crit_rate']+=.05*self.lunacy.live(f)
            if s.get('brilliance',0)>f:v['hp']+=v['base_hp']*.4
        if c.key=='Mavuika' and s['nightsoul']>0 and c.constellation>=2:
            v['base_atk']+=200;v['atk']+=200*(1+v.get('atk_percent',0))
        if c.key=='Odette' and c.constellation>=2:v['atk']+=v['base_atk']*.07*s['splendor'].live(f)
        if 'Odette' in self.party and c.key!='Odette':
            odette=self.party['Odette'];os=self.state['Odette']
            if odette.constellation>=2 and os['double']>f:v['atk']+=v['base_atk']*.07*os.get('shared_splendor',0)
        for e in self.effects_now():
            if e.stat=='em' and (e.scope=='party' or e.scope=='active' and c.key==self.active or e.scope=='recipient' and e.recipient==c.key):v['em']+=e.magnitude
        if c.key=='Sandrone' and (c.ascension or 0)>=4:
            attack=v['atk']
            probe=Event('ATK conversion','Cryo','other',{},1)
            for effect in self.effects_now():
                if eligible(effect,c,probe,self.active):
                    if effect.stat=='atk_percent':attack+=v['base_atk']*effect.magnitude
                    elif effect.stat=='atk_flat':attack+=effect.magnitude
            v['em']+=min(160,.08*attack)
        return v

    def values(self,c):
        values=self._values_without_nahida(c)
        if 'Nahida' in self.party:
            nahida=self.party['Nahida']
            if self.state['Nahida']['burst']>self.clock.frame and (nahida.ascension or 0)>=1 and c.key==self.active:
                values['em']+=min(250,.25*max(self._values_without_nahida(member)['em'] for member in self.party.values()))
        return values

    def advance(self):
        f=self.clock.frame;dt=(f-self.previous)/60;self.previous=f
        previous=f-round(dt*60)
        for key,s in self.state.items():
            if key=='Mualani' and s['surf']:
                s['last_ns']=s['nightsoul'];s['nightsoul']=max(0,s['nightsoul']-dt*10)
                if not s['nightsoul']:s['surf']=False;s['cooldowns']['skill']=previous+round((s.get('last_ns',dt*10)/10)*60)+360
            if key=='Mavuika' and s['nightsoul']>0 and s['burst']<=f:
                rate=5 if s['mode']=='ring' else 11 if s['mode']=='bike_charged' else 9
                spent=min(s['nightsoul'],max(0,(f-max(previous,s['burst']))/60)*rate);s['nightsoul']-=spent;self.spirit(spent,max(previous,s['burst'])+round(spent/rate*60))
            if key in ['YaeMiko','Nefer']:
                s['sakura']={slot:data for slot,data in s['sakura'].items() if data['expires']>f}
                ready=[t for t in s['recharges'] if t<=f];s['charges']=min(2 if key=='Nefer' else 3,s['charges']+len(ready));s['recharges']=[t for t in s['recharges'] if t>f]

    def spirit(self,amount,activation_frame=None):
        if 'Mavuika' not in self.party or amount<=0:return
        c=self.party['Mavuika'];s=self.state[c.key]
        s['fighting_spirit']=min(200,s['fighting_spirit']+amount*(1.25 if c.constellation>=1 else 1))
        if c.constellation>=1:
            self.add_effect('mavuika_c1',c.key,'atk_percent',.4,480,'caster')
            if activation_frame is not None:self.effects[-1]=replace(self.effects[-1],activation_time=activation_frame/60)

    def reject(self,event,reason):self.record('rejected',actor=event.actor,ability=event.ability,reason=reason)
    def spend_energy(self,c):
        s=self.state[c.key];cost=self.cost(c)
        if s['energy']<cost:return False
        s['energy']-=cost;return True

    def cast(self,e):
        c=self.party[e.actor];s=self.state[c.key];f=self.clock.frame;ability=e.ability
        if self.active!=c.key:return self.reject(e,'Caster is off field.')
        if ability not in ['skill','hold','burst','performance','cleanse','coda','decoding','bike','ring']:raise ValueError('Unknown cast mode.')
        modes={'Nefer':['skill','burst','performance'],'Lauma':['skill','hold','burst'],'Columbina':['skill','burst','cleanse'],'Nahida':['skill','hold','burst'],'Mualani':['skill','burst'],'Mavuika':['skill','hold','burst','bike','ring'],'Sandrone':['skill','burst','decoding'],'Odette':['skill','burst','coda'],'YaeMiko':['skill','burst']}
        if ability not in modes[c.key]:raise ValueError('Cast mode does not belong to this character.')
        base='skill' if ability in ['skill','hold'] else ability
        if f<s['cooldowns'].get(base,0):return self.reject(e,'Cooldown.')
        if ability=='burst':
            if c.key=='Mavuika':
                if s['fighting_spirit']<100:return self.reject(e,'At least 100 Fighting Spirit required.')
                s['burst_spirit']=s['fighting_spirit'];s['fighting_spirit']=0;s['mode']='bike';s['nightsoul']=max(10,s['nightsoul'])
            elif not self.spend_energy(c):return self.reject(e,'Insufficient energy.')
            s['cooldowns']['burst']=f+round(self.param(c,'burst',SPEC['characters'][c.key]['burst_cd'])*60)
            s['burst']=f+1200
            s['burst_budget']={'Nefer':{'burst1':1,'burst2':1},'Lauma':{},'Columbina':{'burst':1},'Nahida':{},'Mualani':{'burst':1},'Mavuika':{'burst':1},'Sandrone':{'bombardment':3,'ray':1},'Odette':{'burst_slash':3,'burst_final':1},'YaeMiko':{'burst':1}}[c.key].copy()
            if c.key=='Nefer':s['burst_veils']=self.veils.live(f);self.veils.clear()
            if c.key=='Lauma':
                self.pale.add(18,f,round(self.param(c,'burst',5)*60),'burst');s.update(conversion=f+900,converted=False)
                self.convert_song(c)
            elif c.key=='Columbina':s['burst']=f+round(self.param(c,'burst',3)*60)
            elif c.key=='Nahida':
                elements=Counter(member.element for member in self.party.values());extra=int(c.constellation>=1)
                hydro=min(2,elements['Hydro']+extra);electro=min(2,elements['Electro']+extra);pyro=min(2,elements['Pyro']+extra)
                s['burst']=f+round((self.param(c,'burst',7)+(self.param(c,'burst',4+hydro) if hydro else 0))*60)
                s['tri_interval']=self.param(c,'skill',5)-(self.param(c,'burst',2+electro) if electro else 0)
                s['tri_bonus']=self.param(c,'burst',pyro) if pyro else 0
                s['c6_until']=f+600;s['c6_remaining']=6 if c.constellation>=6 else 0
            elif c.key=='Mualani':s['burst_waves']=self.wave.live(f);self.wave.clear()
            elif c.key=='Mavuika':
                s['burst']=f+420
                amount=min(.4,.002*s['burst_spirit'])+(.1 if c.constellation>=4 else 0)
                self.add_effect('mavuika_a4',c.key,'damage_bonus',amount,1200,'active')
            elif c.key=='Sandrone':s['burst_tactics']=s['tactics'].live(f);s['tactics'].clear()
            elif c.key=='Odette':s['double']=f+round(self.param(c,'burst',5)*60);s['coda']=f+360;self.splendor(c)
            elif c.key=='YaeMiko':
                s['bolts']=len(s['sakura']);s['sakura']={}
                if (c.ascension or 0)>=1:
                    for _ in range(min(s['bolts'],len(s['recharges']))):s['recharges'].pop(0);s['charges']=min(3,s['charges']+1)
        elif ability in ['skill','hold']:
            if c.key=='Lauma' and ability=='hold' and self.dew+self.moonridge<1:return self.reject(e,'Lauma hold requires Verdant Dew.')
            if c.key in ['YaeMiko','Nefer']:
                if s['charges']<=0:return self.reject(e,'No Sakura skill charge.')
                s['charges']-=1;s['recharges'].append(max([f]+s['recharges'])+round(self.param(c,'skill',6 if c.key=='YaeMiko' else 12)*60))
                if c.key=='YaeMiko':s['sakura'][e.slot]={'expires':f+840,'neighbors':e.neighbors}
            else:s['cooldowns']['skill']=f+round(self.param(c,'skill',(8 if c.key=='Nahida' and ability=='hold' else SPEC['characters'][c.key]['skill_cd']))*60)
            s['initial_hits']={ability:1}
            if c.key=='Sandrone':s['initial_hits']={'prism1':1,'prism2':1};s['prism_power']=s['decoding']
            if c.key=='Nefer':
                s['shadow']=f+round(self.param(c,'skill',4)*60);s['performances']=0
                if c.constellation>=2 and (c.ascension or 0)>=1:self.veils.add(2,f,840,'skill')
            elif c.key=='Lauma':
                s['field']=f+round(self.param(c,'skill',6)*60);s['c6_count']=0;self.pale.clear('lauma_c6');s['a1']=f+1200;s['threads']=f+1200
                if ability=='hold':
                    count=min(3,int(self.dew+self.moonridge));self.consume_dew(count);s['hold_dew']=count;s['moon_song']=count;s['moon_until']=f+900;self.convert_song(c)
            elif c.key=='Columbina':s['field']=f+round(self.param(c,'skill',9)*60);s['gravity']=0
            elif c.key=='Nahida':s['pending_marks']=list(e.targets)
            elif c.key=='Mualani':
                s.update(surf=True,nightsoul=60,momentum=2 if c.constellation>=2 else 0,puffers=0,puffer_available=0,first_bite=False)
                s['cooldowns']['skill']=21601
            elif c.key=='Mavuika':s.update(nightsoul=120 if c.constellation>=1 else 80,mode='bike' if ability=='hold' else 'ring')
            elif c.key=='Sandrone':s['hover']=f+360
            elif c.key=='Odette':s['double']=f+round(self.param(c,'skill',11)*60);s['coda']=f+360;self.splendor(c)
        elif ability=='performance':
            if c.key!='Nefer' or s['shadow']<=f or s['performances']>=3 or self.dew+self.moonridge<1:return self.reject(e,'Phantasm Performance requires Shadow Dance and one Verdant Dew.')
            self.consume_dew(1);s['performances']+=1;s['performance']={name:1 for name in ['phantasm1','phantasm2','shade1','shade2','shade3']}
        elif ability=='cleanse':
            if c.key!='Columbina' or self.dew+self.moonridge<1:return self.reject(e,'Moondew Cleanse requires one Verdant Dew.')
            self.consume_dew(1);s['cleanse_remaining']=3
        elif ability=='coda':
            if c.key!='Odette' or s['coda']<=f:return self.reject(e,'Special skill window inactive.')
            s['upgraded']=f+1200;s['coda']=0;s['coda_hits']=3;s['coda_final']=1
        elif ability=='decoding':
            if c.key!='Sandrone' or s['decoding']>=100:return self.reject(e,'Decoding is unavailable in Power Overdrive.')
            s['mode']='decoding';s['beam_count']=0
        elif ability in ['bike','ring']:
            if c.key!='Mavuika' or not s['nightsoul']:return self.reject(e,'Armaments are inactive.')
            s['mode']=ability
        if self.moonsign>=2 and c.key not in ['Nefer','Lauma','Columbina'] and ability in ['skill','hold','burst']:
            self.moon_bonus=moonsign_team_bonus(c.element,self.values(c))
        self.record('cast',actor=c.key,ability=ability)

    def splendor(self,c):
        state=self.state[c.key];state['splendor'].clear();state['shared_splendor']=0
        if (c.ascension or 0)<1:return
        state['splendor'].add(6 if c.constellation>=1 else 4,self.clock.frame,21600,'summon')
        generation=self.clock.frame;state['splendor_generation']=generation
        def transfer():
            self.advance();f=self.clock.frame
            if state.get('splendor_generation')!=generation or state['double']<=f:return
            if self.active!=c.key:
                count=min(2 if c.constellation>=1 else 1,state['splendor'].live(f))
                if c.constellation<6:state['splendor'].consume(count,f)
                state['shared_splendor']=min(6 if c.constellation>=1 else 4,state['shared_splendor']+count)
            self.clock.schedule(f+60,Phase.INPUT,transfer)
        self.clock.schedule(generation+60,Phase.INPUT,transfer)
    def convert_song(self,c):
        s=self.state[c.key];f=self.clock.frame
        if s['conversion']>f and not s['converted'] and s['moon_song'] and s.get('moon_until',f+1)>f:
            self.pale.add(s['moon_song']*6,f,round(self.param(c,'burst',5)*60),'moon_song');s['moon_song']=0;s['converted']=True

    def handle(self,e):
        self.advance();c=self.party[e.actor];s=self.state[c.key];f=self.clock.frame
        if e.kind=='cast':return self.cast(e)
        if e.kind=='contact':return self.hit(e)
        if e.kind=='switch':
            old=self.active;self.active=e.actor
            if old=='Mualani':self.state[old]['surf']=False;self.state[old]['cooldowns']['skill']=f+360
            if old=='Nefer':self.state[old]['shadow']=0;self.state[old]['c4_linger']=f+270
        elif e.kind=='energy':s['energy']=min(self.cost(c),max(0,s['energy']+e.amount))
        elif e.kind=='particle':
            if e.actor!=self.active:return self.reject(e,'Particle collector is not active.')
            for key,member in self.party.items():
                base=2 if e.element=='Clear' else 3 if e.element==member.element else 1
                share=1 if key==self.active else {1:1,2:.8,3:.7,4:.6}[len(self.party)]
                self.state[key]['energy']=min(self.cost(member),self.state[key]['energy']+base*e.amount*member.stats['values']['er']*share)
        elif e.kind=='dew':self.dew=min(3,self.dew+e.amount)
        elif e.kind=='seed_absorb':
            if c.key!='Nefer' or self.moonsign<2 or (c.ascension or 0)<1 or s['shadow']<=f:return self.reject(e,'Seed conversion/absorption unavailable.')
            accepted=self.veils.add(int(e.amount),f,840 if c.constellation>=2 else 540,'absorbed')
            if accepted<e.amount:self.gap('Nefer Veil saturation refresh/overwrite order requires source verification.')
            if self.veils.live(f)>=(5 if c.constellation>=2 else 3):s['veil_em_until']=f+480
        elif e.kind=='collision':
            if c.key!='Mualani' or not s['surf'] or self.active!=c.key:return self.reject(e,'Wave Momentum requires active surfing.')
            target=e.targets[0];last=s.get('collision_'+target,-10000)
            if f-last<42:return self.reject(e,'Per-target collision cooldown.')
            s['collision_'+target]=f;s['momentum']=min(3,s['momentum']+1)
        elif e.kind=='puffer':
            if c.key!='Mualani' or not s['surf'] or not s['puffer_available'] or self.active!=c.key:return self.reject(e,'No available Puffer for active Mualani.')
            s['puffer_available']-=1;s['puffers']+=1;s['nightsoul']=min(60,s['nightsoul']+20)
            if c.constellation>=2:s['momentum']=min(3,s['momentum']+1)
            if c.constellation>=4:s['energy']=min(self.cost(c),s['energy']+8)
            if c.constellation>=2 and s['puffers']==2:
                self.gap('Mualani C2 additional 12 Nightsoul over 2s: exact tick offsets require verified scheduling.')
        elif e.kind=='nightsoul_spend':
            if e.amount<0:raise ValueError('Nightsoul consumption cannot be negative.')
            if c.key not in ['Mualani','Mavuika'] or e.amount>s['nightsoul']:return self.reject(e,'Additional consumption requires sufficient active Nightsoul points.')
            s['nightsoul']-=e.amount;self.spirit(e.amount)
        elif e.kind=='nightsoul_burst':
            if 'Mualani' in self.party:self.wave.add(1,f,1200,'nightsoul')
            if 'Mavuika' in self.party:self.add_effect('mavuika_a1','Mavuika','atk_percent',.3,600,'caster')
        elif e.kind=='decoding_change':
            if c.key!='Sandrone':raise ValueError('Decoding Power belongs to Sandrone.')
            previous=s['decoding'];s['decoding']=min(100,max(0,previous+e.amount))
            lost=previous-s['decoding']
            if lost>0:
                progress=s.get('repair_progress',0)+lost;s['tactics'].add(int(progress//10),f,3600,'repair');s['repair_progress']=progress%10
        elif e.kind=='polestar':
            if not any(k in self.party for k in ['Sandrone','Odette']):return self.reject(e,'No supported Stellar enabler.')
            if e.amount is not None and (not 0<=e.amount<=12 or e.amount%1):raise ValueError('Confirmed Polestar count must be an integer from 0 to 12.')
            self.polestar_until=f+240;self.polestar_hits=int(e.amount) if e.amount is not None else None
        elif e.kind=='stellar_swirl':self.swirl_until=f+480
        elif e.kind=='interference':
            if c.key!='Columbina' or s['field']<=f or e.ability not in ['Lunar-Bloom','Lunar-Charged','Lunar-Crystallize']:return self.reject(e,'Confirm a valid active Gravity Interference.')
            self.gap('Gravity Interference activation is an observed event, not automatically verified Gravity accumulation.')
            s['gravity_budget']=5 if e.ability=='Lunar-Bloom' else 1;s['gravity_type']=e.ability
            self.lunacy.add(1,f,600,'interference')
            if c.constellation>=1 and self.moonsign>=2:
                if e.ability=='Lunar-Charged':self.state[self.active]['energy']=min(self.cost(self.party[self.active]),self.state[self.active]['energy']+6)
                elif e.ability=='Lunar-Crystallize':self.record('potential_shield',actor=c.key,recipient=self.active,amount=.12*self.values(c)['hp'],duration=8)
                else:self.record('interruption_resistance',actor=c.key,recipient=self.active,duration=8)
            if c.constellation>=2:
                s['brilliance']=f+480
                if self.moonsign>=2 and e.ability=='Lunar-Bloom':self.add_effect('columbina_c2_em',c.key,'em',.0035*self.values(c)['hp'],480,'active')
                if self.moonsign>=2 and e.ability=='Lunar-Charged':self.add_effect('columbina_c2_atk',c.key,'atk_flat',.01*self.values(c)['hp'],480,'active')
            s['c4_extra']=0
            if c.constellation>=4 and f>=s.get('c4_bonus_cd',0):s['c4_extra']=.025 if e.ability=='Lunar-Bloom' else .125;s['c4_bonus_cd']=f+900
            if c.constellation>=4:s['energy']=min(self.cost(c),s['energy']+4)
        elif e.kind=='lunar_bloom':
            if not self.moonsign:return self.reject(e,'No Lunar-Bloom enabler.')
            self.on_lunar_bloom(e.actor,e.targets)
        elif e.kind=='exit':
            s['surf']=False;s['shadow']=0;s['mode']='';s['nightsoul']=0
            if c.key=='Mualani':s['cooldowns']['skill']=f+360
        self.record(e.kind,actor=e.actor,amount=e.amount)

    def consume_dew(self,count):
        regular=min(count,self.dew);self.dew-=regular;self.moonridge-=count-regular

    def on_lunar_bloom(self,actor,targets):
        f=self.clock.frame
        if (f,actor) in self.lb_seen:return
        self.lb_seen.add((f,actor))
        if f<getattr(self,'dew_until',-1):
            self.gap('Overlapping Verdant Dew refill needs continuous source-verified progress; supply observed Dew instead.')
        else:
            self.dew_until=f+150
            def gain():
                self.advance();self.dew=min(3,self.dew+1);self.record('verdant_dew_generated',amount=1)
            self.clock.schedule(f+150,Phase.INPUT,gain)
        if 'Columbina' in self.party:
            col=self.party['Columbina'];state=self.state[col.key]
            if (col.ascension or 0)>=4 and state['burst']>f:
                if f>=state.get('moonridge_window',0):state['moonridge_window']=f+1080;state['moonridge_gained']=0
                if col.constellation>=6:
                    for element in ['Hydro','Dendro']:self.add_effect('columbina_c6_'+element,col.key,'crit_damage',.8,480,element=element)
                if state.get('moonridge_gained',0)<3:
                    self.moonridge=min(3,self.moonridge+1);state['moonridge_gained']=state.get('moonridge_gained',0)+1
        self.gravity('Lunar-Bloom')
        if 'Lauma' in self.party:
            c=self.party['Lauma'];s=self.state[c.key]
            if c.constellation>=1 and s.get('threads',0)>f and f>=s.get('heal_cd',0):
                amount=5*self.values(c)['em'];s['heal_cd']=f+114
                self.record('potential_healing',actor='Lauma',recipient=self.active,amount=amount)

    def gravity(self,kind):
        if 'Columbina' not in self.party:return
        c=self.party['Columbina'];s=self.state[c.key];f=self.clock.frame
        if s['field']<=f:return
        s['omen_until']=f+120;s['gravity_type']=kind
        self.gap('Columbina continuous Gravity attribution/tie ordering is not independently verified; Gravity Interference requires confirmed contacts and activation.')

    def radiance(self):
        return 'Stellar-Conduct' if self.polestar_until>self.clock.frame else 'Stellar-Swirl' if self.swirl_until>self.clock.frame else None

    def hit(self,e,override=None,generated=False):
        c=self.party[e.actor];s=self.state[c.key];f=self.clock.frame;name=e.ability
        definition=copy.deepcopy(override or SPEC['characters'][c.key]['attacks'].get(name))
        if definition is None:raise ValueError('Unknown source attack for '+c.key+': '+name)
        if not c.stats.get('complete') or any(t>10 for t in c.talents):return
        required=definition.get('requires')
        checks={'shadow':s['shadow']>f,'field':s['field']>f,'burst':s['burst']>f,'surf':s['surf'],
                'ring':s['nightsoul']>0 and s['mode']=='ring','bike':s['nightsoul']>0 and s['mode'].startswith('bike'),
                'double':s['double']>f,'mark':any(self.marked.get(t,0)>f for t in e.targets),
                'sakura':e.slot in s['sakura'],'hold':bool(s.get('hold_dew',0)),
                'performance':s['performance'].get(name,0)>0,'cleanse':s.get('cleanse_remaining',0)>0,
                'interference':s['gravity_budget']>0,'coda':s.get('coda_hits',0)>0 or s.get('coda_final',0)>0,
                'thunderbolt':s['bolts']>0,'extra':s['extra'].get(name,0)>0}
        if c.constellation<definition.get('constellation',0):return self.reject(e,'Constellation gate is not met.')
        if required and not checks.get(required,False):return self.reject(e,'Required '+required+' state/resource is unavailable.')
        if definition['kind'] in ['normal','charged','plunging'] and self.active!=c.key and not generated:return self.reject(e,'Attack requires the actor on field.')
        if required=='extra':s['extra'][name]-=1
        if name in ['skill','hold','prism1','prism2'] and definition['slot']=='skill':
            if s.get('initial_hits',{}).get(name,0)<=0:return self.reject(e,'No unused cast contact allowance.')
            s['initial_hits'][name]-=1
        if definition['slot']=='burst' and name!='thunderbolt':
            if s.get('burst_budget',{}).get(name,0)<=0:return self.reject(e,'Burst contact allowance exhausted or cast missing.')
            s['burst_budget'][name]-=1
        scaling={stat:self.param(c,definition['slot'],p) for stat,p in definition.get('params',{}).items()}
        scaling.update(definition.get('literal',{}));special=definition.get('special');v=self.values(c);modifiers=[];radiance=self.radiance()
        if c.key=='Nefer':
            if name=='c6_extra':scaling['em']=(scaling['em']+.6)*(1+.08*self.veils.live(f) if self.moonsign>=2 else 1)
            veils=self.veils.live(f) if self.moonsign>=2 and (c.ascension or 0)>=1 else 0
            if name.startswith(('phantasm','shade')):
                if name.startswith('phantasm') and s['performance'].get(name,0)<=0:return self.reject(e,'No performance contact allowance.')
                s['performance'][name]=max(0,s['performance'].get(name,0)-1)
                multiplier=1+.08*veils
                if name.startswith('shade') and c.constellation>=1:scaling['em']+=.6
                if name=='phantasm2' and c.constellation>=6:
                    scaling={'em':.85+.6};special='Lunar-Bloom'
                scaling={stat:value*multiplier for stat,value in scaling.items()}
            if name.startswith('burst'):
                modifier=s.get('burst_veils',0)*self.param(c,'burst',5)
                modifiers.append(Effect('nefer_burst_veils','Absorbed Veils',c.key,'caster','damage_bonus',modifier,0))
        elif c.key=='Lauma':
            if name.startswith('normal') and c.constellation>=6 and self.pale.live(f)>0:
                self.pale.consume(1,f);scaling={'em':1.5};special='Lunar-Bloom';definition['applies']=False;definition['kind']='other'
            if name=='hold_lunar':scaling['em']*=s['hold_dew'];s['hold_dew']=0
            if (c.ascension or 0)>=4 and definition['kind']=='skill':modifiers.append(Effect('lauma_a4','Lauma skill bonus',c.key,'caster','damage_bonus',min(.32,.0004*v['em']),0))
        elif c.key=='Columbina':
            if name=='cleanse':s['cleanse_remaining']-=1
            if name.startswith('gravity_'):s['gravity_budget']-=1
        elif c.key=='Nahida':
            if name in ['tri_karma','karmic_oblivion']:
                if s['burst']>f:modifiers.append(Effect('nahida_field','Shrine Pyro bonus',c.key,'caster','damage_bonus',s.get('tri_bonus',0),0))
                if name=='karmic_oblivion' and (c.ascension or 0)>=4:
                    excess=max(0,v['em']-200)
                    modifiers += [Effect('nahida_a4_bonus','A4',c.key,'caster','damage_bonus',min(.8,.001*excess),0),Effect('nahida_a4_crit','A4',c.key,'caster','crit_rate',min(.24,.0003*excess),0)]
        elif c.key=='Mualani':
            if name=='bite':
                if f<s.get('bite_cd',0):return self.reject(e,'Shark bite cooldown.')
                momentum=s['momentum'];scaling['hp']+=momentum*self.param(c,'skill',2)
                if momentum>=3:
                    scaling['hp']+=self.param(c,'skill',3)
                    if c.constellation>=1 and (not s['first_bite'] or c.constellation>=6):scaling['hp']+=.66;s['first_bite']=True
                    if (c.ascension or 0)>=1 and s['puffers']+s['puffer_available']<2:s['puffer_available']+=1
                s['momentum']=0;s['bite_cd']=f+108
                if len(e.targets)>1:
                    self.gap('Mualani Shark Missiles require marked-target and travel bindings; multi-target bite is not a complete total.')
                    scaling['hp']*=max(.72,1-.14*(len(e.targets)-1))
            elif name=='burst':
                if (c.ascension or 0)>=4:scaling['hp']+=.15*s.get('burst_waves',0)
                if c.constellation>=4:modifiers.append(Effect('mualani_c4','Mualani C4',c.key,'caster','damage_bonus',.75,0))
        elif c.key=='Mavuika':
            if name=='burst':scaling['atk']+=s['burst_spirit']*self.param(c,'burst',3)+(1.2 if c.constellation>=2 else 0)
            elif name.startswith('bike_normal'):
                if s['burst']>f:scaling['atk']+=s['burst_spirit']*self.param(c,'burst',4)
                if c.constellation>=2:scaling['atk']+=.6
            elif name in ['bike_charged','bike_final']:
                s['mode']='bike_charged'
                if s['burst']>f:scaling['atk']+=s['burst_spirit']*self.param(c,'burst',5)
                if c.constellation>=2:scaling['atk']+=.9
        elif c.key=='Sandrone':
            if name=='beam':
                if s['mode']!='decoding' or s['decoding']>=100:return self.reject(e,'Condensed beam requires Decoding mode below its limit.')
                s['beam_count']+=1
                if radiance:
                    special=radiance;scaling={'atk':self.param(c,'auto',6 if radiance=='Stellar-Conduct' else 11)}
                if c.constellation>=2 and radiance:
                    v['crit_damage']+=.4+.2*min(3,s['beam_count'])
                self.gap('Sandrone continuous Decoding gain/decay is not source-verified; confirmed changes are required.')
            elif name=='prism2' and radiance:
                special=radiance;scaling={'atk':self.param(c,'skill',2 if radiance=='Stellar-Conduct' else 4)}
                if (c.ascension or 0)>=1 and s.get('prism_power',0)>50:scaling['atk']*=4
            elif name=='ray' and radiance:
                special=radiance;scaling={'atk':self.param(c,'burst',3 if radiance=='Stellar-Conduct' else 6)}
                if (c.ascension or 0)>=1:scaling['atk']*=1+.1*s.get('burst_tactics',0)
        elif c.key=='Odette':
            if name=='coda_dot':
                if not s.get('coda_hits'):return self.reject(e,'Coda DoT budget exhausted.')
                s['coda_hits']-=1
            elif name=='coda_final':
                if not s.get('coda_final'):return self.reject(e,'Coda final contact already used.')
                s['coda_final']=0;special=radiance or 'Stellar-Conduct';scaling={'atk':self.param(c,'skill',3 if special=='Stellar-Conduct' else 4)}
        elif c.key=='YaeMiko':
            if name=='sakura':
                summon=s['sakura'][e.slot];neighbors=sum(slot in s['sakura'] for slot in summon['neighbors'])
                level=min(4 if c.constellation>=2 else 3,1+int(c.constellation>=2)+neighbors)
                scaling={'atk':self.param(c,'skill',level)}
                if (c.ascension or 0)>=4:modifiers.append(Effect('yae_a4','Enlightened Blessing',c.key,'caster','damage_bonus',.0015*v['em'],0))
            elif name=='thunderbolt':s['bolts']-=1
        event=Event('Tri-Karma Purification' if name=='tri_karma' else name,definition['element'],definition['kind'],scaling,1)
        current=[effect for effect in self.effects_now() if effect.stat!='em']+modifiers
        if 'Nefer' in self.party and self.party['Nefer'].constellation>=4:
            shadow=self.state['Nefer']['shadow'];linger=self.state['Nefer'].get('c4_linger',0)
            if shadow>0 and f<shadow+270 or linger>f:current.append(Effect('nefer_c4','Shadow Dance Dendro reduction','Nefer','enemy','res_shred',.2,0,element='Dendro'))
        if 'Mavuika' in self.party and self.state['Mavuika']['nightsoul']>0 and (self.state['Mavuika']['mode']=='ring' and self.party['Mavuika'].constellation>=2 or self.party['Mavuika'].constellation>=6):
            current.append(Effect('mavuika_c2','Mavuika ring DEF reduction','Mavuika','enemy','def_reduction',.2,0))
        for target in e.targets:
            if event.element!='Physical' and definition.get('applies',True):
                competing=[other for other in self.plan.events if other.kind=='contact' and other.frame==f and other.actor!=c.key and target in other.targets and SPEC['characters'][other.actor]['attacks'].get(other.ability,{}).get('element')!='Physical']
                if competing:
                    self.gap('Cross-actor same-frame application ordering is unresolved on '+target);self.aura.auras[target]={'unknown':True}
            aura=None;damage=None;reaction=None
            if event.element!='Physical' and definition.get('applies',True):
                icd=definition.get('icd');gauge=definition.get('gauge')
                # Independent special direct hits do not inherit invented application.
                if gauge is not None and icd is not None:
                    group=definition.get('icd_group') or ('normal' if name.startswith('normal') else name)
                    aura=self.aura.apply(dict(time=f/60,actor=c.key,group=group,element=event.element,gauge=gauge,icd_hits=icd[0],icd_seconds=icd[1],targets=[target]))[0]
                    reaction=aura['reaction']
                else:
                    self.gap(c.key+'/'+name+': gauge and/or ICD not independently established; contact damage is conditional.')
                    self.aura.auras[target]={'unknown':True}
            if special:
                damage=self.special(c,event,v,current,special,target,name)
                self.gravity(special) if special.startswith('Lunar') else None
            else:
                conditions={'_timeline_def_ignore':.6 if c.key=='YaeMiko' and c.constellation>=6 and name=='sakura' else 0}
                target_effects=[effect for effect in current if effect.scope!='enemy' or effect.recipient is None or effect.recipient==target]
                if 'Odette' in self.party and self.party['Odette'].constellation>=2 and self.state['Odette']['double']>f and self.radiance() and event.element in (['Cryo','Electro'] if self.radiance()=='Stellar-Conduct' else ['Cryo','Anemo']):
                    target_effects.append(Effect('odette_c2','Odette resistance reduction','Odette','enemy','res_shred',.2,0,element=event.element))
                damage=event_damage(c,event,v,target_effects,self.active,f/60,conditions)
                if aura and aura['status']=='unknown':damage=None
                elif reaction and ('Vaporize' in reaction or 'Melt' in reaction):damage*=reaction_event(reaction,c.level,v['em'])
                elif reaction=='Overloaded':damage+=reaction_event(reaction,c.level,v['em'],.1)
                elif reaction=='Lunar-Bloom':self.on_lunar_bloom(c.key,[target])
                elif reaction:
                    self.gap('Reaction lifecycle unavailable: '+reaction);damage=None
            self.hits.append({'frame':f,'time':f/60,'actor':c.key,'ability':name,'target':target,'element':event.element,'pipeline':special or 'ordinary','damage':damage,'reaction':reaction,'application':aura['applied'] if aura else False if not definition.get('applies',True) else None})
            if c.key=='Nahida' and name in ['skill','hold']:self.marked[target]=f+round(self.param(c,'skill',6)*60)
            if c.key=='Lauma' and name in ['skill','hold','sanctuary','hold_lunar']:
                for element in ['Dendro','Hydro']:self.add_effect('lauma_res_'+target+element,c.key,'res_shred',self.param(c,'skill',8),600,'enemy',element,recipient=target)
            if c.key=='YaeMiko' and name=='sakura' and c.constellation>=4:self.add_effect('yae_c4',c.key,'damage_bonus',.2,300,element='Electro')
            if reaction and not (c.key=='Nahida' and name in ['skill','hold','tri_karma','karmic_oblivion']):self.trigger_nahida(target)
        if c.key=='YaeMiko' and name=='thunderbolt' and c.constellation>=1:s['energy']=min(self.cost(c),s['energy']+8)
        if event.kind=='normal' and f>=getattr(self,'spirit_normal_cd',0):self.spirit(1.5);self.spirit_normal_cd=f+6
        if event.kind in ['normal','charged']:
            if c.key=='Nahida' and c.constellation>=6 and s.get('c6_until',0)>f and s.get('c6_remaining',0)>0 and f>=s.get('c6_cd',0):
                s['c6_remaining']-=1;s['c6_cd']=f+12
                targets=[t for t,expiry in self.marked.items() if expiry>f]
                if targets:self.hit(e.model_copy(update={'ability':'karmic_oblivion','targets':targets}),dict(slot='skill',params={},literal={'atk':2,'em':4},kind='skill',element='Dendro',special=None,gauge=1,icd=[3,2.5]),True)
        if special and special.startswith('Stellar') and not name.startswith('c4_'):
            for key in ['Sandrone','Odette']:
                if key not in self.party or self.party[key].constellation<4:continue
                state=self.state[key];cd=240 if key=='Sandrone' else 210
                if key=='Sandrone' and c.key!=key:continue
                if f>=state.get('coordinated_cd',0):
                    state['coordinated_cd']=f+cd;state['extra']['c4_swirl' if special=='Stellar-Swirl' else 'c4_conduct']=1
        if c.key=='Sandrone' and name=='beam' and c.constellation>=6 and s['beam_count']>=3:
            extra_name='c6_conduct' if special=='Stellar-Conduct' else 'c6_swirl' if special=='Stellar-Swirl' else 'c6_beam'
            s['extra'][extra_name]=s['extra'].get(extra_name,0)+4
        if c.key=='Mavuika' and name=='ring' and c.constellation>=6:s['extra']['c6_crash']=1
        if c.key=='Lauma' and name=='sanctuary':
            if c.constellation>=4 and f>=s.get('refund_cd',0):s['energy']=min(self.cost(c),s['energy']+4);s['refund_cd']=f+300
            if c.constellation>=6 and s.get('c6_count',0)<8:
                s['c6_count']=s.get('c6_count',0)+1
                def c6_contact():
                    self.advance();now=self.clock.frame
                    self.hit(e.model_copy(update={'frame':now,'ability':'lauma_c6'}),dict(slot='skill',params={},literal={'em':1.85},kind='skill',element='Dendro',special='Lunar-Bloom',gauge=None,icd=None,applies=False),True)
                    if len(e.targets)>1:self.gap('Lauma C6 stack generation per multi-target hit requires independent source reconciliation; displayed pool uses two per attack.')
                    self.pale.add(2,now,round(self.param(c,'burst',5)*60),'lauma_c6',True)
                self.clock.schedule(f+16,Phase.HIT,c6_contact)
        if c.key=='Nefer' and name.startswith(('phantasm','shade')) and s['performance'] and not any(s['performance'].values()):
            if c.constellation>=6:s['extra']['c6_extra']=1
            if s['performances']>=3:s['shadow']=0;s['c4_linger']=f+270
        if c.key=='Odette' and name=='coda_final' and c.constellation>=1:
            sp=radiance or 'Stellar-Conduct'
            self.hit(e.model_copy(update={'ability':'odette_c1'}),dict(slot='skill',params={},literal={'atk':3 if sp=='Stellar-Conduct' else 4.5},kind='skill',element='Cryo',special=sp,gauge=None,icd=None),True)

    def trigger_nahida(self,target):
        if 'Nahida' not in self.party or self.marked.get(target,0)<=self.clock.frame:return
        c=self.party['Nahida'];s=self.state[c.key];f=self.clock.frame
        if f<s.get('tri_cd',0):return
        interval=s.get('tri_interval',2.5) if s['burst']>f else 2.5;s['tri_cd']=f+round(interval*60)
        targets=[t for t,expiry in self.marked.items() if expiry>f]
        self.clock.schedule(f,Phase.HIT,lambda:self.hit(PartyEvent(frame=f,actor=c.key,kind='contact',ability='tri_karma',targets=targets),generated=True))

    def special(self,c,event,v,effects,reaction,target,name):
        f=self.clock.frame;v=copy.deepcopy(v)
        for effect in effects:
            if effect.magnitude is None or not eligible(effect,c,event,self.active):continue
            if effect.stat=='atk_flat':v['atk']+=effect.magnitude
            elif effect.stat=='atk_percent':v['atk']+=v['base_atk']*effect.magnitude
            elif effect.stat=='hp_percent':v['hp']+=v['base_hp']*effect.magnitude
            elif effect.stat=='crit_rate':v['crit_rate']+=effect.magnitude
            elif effect.stat=='crit_damage':v['crit_damage']+=effect.magnitude
        base=sum(v[stat]*coefficient for stat,coefficient in event.scaling.items())
        base_bonus=bonus=additive=elevation=0.;crit=v['crit_rate'];crit_damage=v['crit_damage'];shred=0.
        for effect in effects:
            if effect.stat=='res_shred' and effect.element==event.element and (effect.recipient is None or effect.recipient==target):
                shred+=effect.magnitude
        if reaction.startswith('Lunar'):
            candidates=[min(.14,.000175*self.values(member)['em']) for key,member in self.party.items() if key in ['Nefer','Lauma']]
            if 'Columbina' in self.party:candidates.append(min(.07,.000002*self.values(self.party['Columbina'])['hp']))
            base_bonus=max([0]+candidates)
            bonus+=self.moon_bonus
            if c.key=='Columbina' and name.startswith('gravity_'):additive+=self.state[c.key].get('c4_extra',0)*v['hp']
            if 'Columbina' in self.party:
                col=self.party['Columbina'];s=self.state[col.key]
                if s['burst']>f:bonus+=self.param(col,'burst',2)
                elevation+=sum(amount for gate,amount in [(1,.015),(2,.07),(3,.015),(4,.015),(5,.015),(6,.07)] if col.constellation>=gate)
            if reaction=='Lunar-Bloom':
                if 'Lauma' in self.party:
                    lauma=self.party['Lauma'];ls=self.state[lauma.key]
                    if ls.get('a1',0)>f and self.moonsign>=2 and (lauma.ascension or 0)>=1:crit+=.1;crit_damage+=.2
                    if lauma.constellation>=2 and self.moonsign>=2:bonus+=.4
                    if lauma.constellation>=6 and self.moonsign>=2:elevation+=.25
                    if name!='lauma_c6' and self.pale.live(f)>0:
                        self.pale.consume(1,f);additive+=(self.param(lauma,'burst',4)+(4 if lauma.constellation>=2 else 0))*self.values(lauma)['em']
                if 'Nahida' in self.party and self.party['Nahida'].constellation>=2 and self.marked.get(target,0)>f:crit+=.1;crit_damage+=.2
                if c.key=='Nefer' and c.constellation>=6 and self.moonsign>=2:elevation+=.15
        else:
            base_bonus=max([0]+[min(.14,.00007*self.values(member)['atk']) for key,member in self.party.items() if key in ['Sandrone','Odette']])
            if c.key=='Odette' and (c.ascension or 0)>=4:base*=1+min(.3,max(0,v['atk']-1000)*.00015)
            for key,member in self.party.items():
                state=self.state[key]
                if key=='Sandrone' and member.constellation>=1 and state['mode']=='decoding':bonus+=.3
                if key=='Odette' and state['double']>f:
                    bonus+=.15*state['splendor'].live(f) if c.key=='Odette' else .15*state.get('shared_splendor',0)
                    if state['burst']>f and (c.key=='Odette' or member.constellation>=4):bonus+=self.param(member,'burst',3)*(1 if c.key=='Odette' else .5)
                    if member.constellation>=6 and (c.key=='Odette' or state.get('shared_splendor',0)):elevation+=.45 if c.key=='Odette' else .25
                    if member.constellation>=2 and self.radiance() and event.element in (['Cryo','Electro'] if self.radiance()=='Stellar-Conduct' else ['Cryo','Anemo']):shred+=.2
            if c.key=='Sandrone' and c.constellation>=6:elevation+=.2
        result=special_damage(dict(reaction=reaction,kind='direct',polestar_hits=getattr(self,'polestar_hits',None) if reaction=='Stellar-Conduct' else None,resistance=.1-shred,
            contributors=[dict(key=c.key,em=v['em'],crit_rate=min(1,max(0,crit)),crit_damage=crit_damage,scaling_base=base,base_bonus=base_bonus,reaction_bonus=bonus,additive_base=additive,elevation_bonus=elevation)]))
        for missing in result['missing']:self.gap(c.key+'/'+name+': '+missing)
        return result['value']

    def run(self):
        for event in self.plan.events:
            self.clock.schedule(event.frame,Phase.HIT if event.kind=='contact' else Phase.INPUT,lambda e=event:self.handle(e))
        if not self.missing:self.clock.run()
        self.clock.frame=self.plan.end_frame;self.advance();self.aura.observe(self.plan.end_frame/60)
        for key,state in self.state.items():
            for ability,count in state['extra'].items():
                if count:self.gap(key+': triggered '+ability+' needs '+str(count)+' confirmed contact(s).')
        self.missing+=self.aura.missing
        known=sum(h['damage'] for h in self.hits if h['damage'] is not None)
        return {'version':SPEC['version'],'total':None if self.missing else known,'known_damage':known,'events':self.hits,'log':self.log,
            'missing':sorted(set(self.missing)),'energy':{k:s['energy'] for k,s in self.state.items()},'verdant_dew':self.dew,'pale_hymn':self.pale.live(self.plan.end_frame),'moonridge_dew':self.moonridge,
            'rotation_feasible':None,'resource_feasible':None if self.missing else not any(e['kind']=='rejected' for e in self.log),'rejected_events':sum(e['kind']=='rejected' for e in self.log),'feasibility_note':'Resource and state gates are evaluated. Full animation, cancellation, positioning and HP feasibility is not established.','aura_events':self.aura.rows,
            'classification':'Supplied-contact shared party timeline; not automatic or fully certified rotations',
            'open_requirements':{key:SPEC['characters'][key]['open_requirements'] for key in self.party},'limitations':SPEC['limitations'],'source_urls':[SPEC['characters'][k]['source'] for k in self.party]}
