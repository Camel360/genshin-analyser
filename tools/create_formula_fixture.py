"""Reproduce independent numeric fixtures from the synthetic demo, never the account."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from backend.catalog import load_characters
from backend.formula_library import build_inputs
from backend.damage import Event,event_damage
from backend.stats import talent_param


def build():
    rows={c.key:c for c in load_characters()}
    z=rows['Zhongli']
    reference=event_damage(z,Event('Planet Befall','Geo','burst',
        {'atk':talent_param(z,'burst','param1'),'hp':.33},1),z.stats['values'],[],z.key)
    output={'builds':{k:build_inputs(c) for k,c in rows.items()},'zhongli_burst':reference,
            'baseline':{k:c.stats['values'] for k,c in rows.items()}}
    path=ROOT/'.tmp/synthetic-formula-inputs.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(output),encoding='utf-8')
    return path


if __name__=='__main__': print(build())
