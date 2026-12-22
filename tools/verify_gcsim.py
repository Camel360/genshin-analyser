"""Independent synthetic single-event check against an explicitly installed gcsim CLI."""
import argparse
import json
import math
import uuid
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from backend.catalog import load_characters
from backend.simulation_export import draft_config
from backend.damage import modeled_damage
from tools.run_gcsim import run_local

def verify(executable):
    roster={c.key:c for c in load_characters()}
    party=[roster[k] for k in ('Xiangling','Xingqiu','Sucrose','Zhongli')]
    draft=draft_config(party,'Zhongli',{'hp_fraction':1})
    if not draft['supported']:
        raise ValueError('Reference party has no supported simulation draft.')
    # Keep exported actual synthetic builds/target; replace all actions with one burst.
    setup=draft['config'].split('active zhongli;')[0]
    setup=setup.replace('iteration=100 duration=20','iteration=10000 duration=3')
    setup+='active zhongli;\nzhongli burst;\n'
    folder=ROOT/'data/accounts/simulations';folder.mkdir(parents=True,exist_ok=True)
    name='reference-'+uuid.uuid4().hex
    config=folder/(name+'.txt');output=folder/(name+'.json')
    config.write_text(setup,encoding='utf-8')
    run_local(executable,config,output)
    external=json.loads(output.read_text(encoding='utf-8'))
    total=external['statistics']['total_damage']
    stats={c.key:c.stats for c in party}
    local=modeled_damage(roster['Zhongli'],stats,[],'Zhongli',True,False)['total']
    uncertainty=5*total['sd']/math.sqrt(external['statistics']['iterations'])
    tolerance=max(1,uncertainty,.005*local)
    passed=abs(total['mean']-local)<=tolerance
    report=dict(case='Synthetic Zhongli single burst; no skill/shield, no support actions or reactions',
        engine_commit=external['sim_version'],iterations=10000,reference_damage=local,
        simulator_mean=total['mean'],simulator_sd=total['sd'],tolerance=tolerance,passed=passed,
        note='Validates this event/build only; not a full roster, rotation or energy-sustainability test.')
    (ROOT/'docs/gcsim-reference-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--exe',required=True)
    report=verify(parser.parse_args().exe);print(json.dumps(report))
    if not report['passed']:raise SystemExit(1)
