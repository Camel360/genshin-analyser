"""Reproduce independent energy-table and equipment oracles; synthetic data only."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from backend.energy_timeline import analyze_energy
from backend.catalog import GAME_DATA


def verify():
    report={'synthetic':True,'checks':0,'failures':[],
            'scope':'Standard particle/orb accounting, Favonius R1-R5 generation/cooldown and Amber R1-R5 flat return; not all-equipment or full-kit validation',
            'source':'https://library.keqingmains.com/combat-mechanics/energy',
            'rule_sha256':hashlib.sha256((ROOT/'data/mechanics/energy-rules.json').read_bytes()).hexdigest()}
    elements=['Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo']
    def check(label,actual,expected):
        report['checks']+=1
        if actual is None or abs(actual-expected)>1e-9:
            report['failures'].append(dict(case=label,expected=expected,actual=actual))
    for size in [1,2,3,4]:
        for element in elements:
            for pickup in elements+['Clear']:
                for kind in ['particle','orb']:
                    for er in [1,2,3]:
                        members={f'P{i}':dict(element=element,weapon_type='sword',er=er,capacity=100,
                            burst_cooldown=12,weapon='DullBlade',refinement=1,sets={}) for i in range(size)}
                        keys=list(members)
                        result=analyze_energy(dict(team=keys,initial_active='P0',initial_energy={k:0 for k in keys},
                            events=[dict(time=0,kind=kind,actor='P0',element=pickup,amount=1)],end_time=1),members)
                        base=2 if pickup=='Clear' else 3 if pickup==element else 1
                        for i,key in enumerate(keys):
                            expected=base*(3 if kind=='orb' else 1)*er*(1 if i==0 else {2:.8,3:.7,4:.6}[size])
                            check(f'{size}/{element}/{pickup}/{kind}/ER{er}/{key}',result['energy'][key],expected)
    for weapon in [k for k in GAME_DATA['weapons'] if k.startswith('Favonius')]:
        for rank,cooldown in enumerate([12,10.5,9,7.5,6],1):
            members={'P0':dict(element='Pyro',weapon_type='sword',er=1,capacity=100,burst_cooldown=12,
                               weapon=weapon,refinement=rank,sets={})}
            result=analyze_energy(dict(team=['P0'],initial_active='P0',initial_energy={'P0':0},end_time=15,
                events=[dict(time=t,kind='crit_hit',actor='P0',proc_confirmed=True) for t in [0,cooldown-.001,cooldown]]),members)
            generated=[e for e in result['events'] if e['kind']=='particle_generated']
            check(f'{weapon}/R{rank}/generated-events',len(generated),2)
            check(f'{weapon}/R{rank}/second-proc-time',generated[-1]['time'],cooldown)
            for e in generated:check(f'{weapon}/R{rank}/particle-count',e['count'],3)
            check(f'{weapon}/R{rank}/no-fabricated-pickup',result['energy']['P0'],0)
    for rank,refund in enumerate([12,13.5,15,16.5,18],1):
        members={'P0':dict(element='Hydro',weapon_type='catalyst',er=3,capacity=100,burst_cooldown=12,
                           weapon='PrototypeAmber',refinement=rank,sets={})}
        result=analyze_energy(dict(team=['P0'],initial_active='P0',initial_energy={'P0':100},end_time=6,
            events=[dict(time=0,kind='burst',actor='P0')]),members)
        check(f'Amber/R{rank}/flat-return-unaffected-by-ER',result['energy']['P0'],refund)
    (ROOT/'docs/energy-reference-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    report=verify();print(json.dumps({'checks':report['checks'],'failures':report['failures']}))
    if report['failures']:raise SystemExit(1)
