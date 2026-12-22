"""Synthetic-only recommendation evidence. Never opens the account store."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from backend.account import build_characters
from backend.catalog import metadata
from backend.good import parse_good
from backend.recommendations import recommend
from backend.models import Mode


def synthetic_roster():
    raw=json.loads((ROOT/'tests/fixtures/synthetic-good-v3.json').read_text(encoding='utf-8'))
    weapons={'Sword':'FavoniusSword','Polearm':'FavoniusLance','Catalyst':'FavoniusCodex','Bow':'FavoniusWarbow','Claymore':'FavoniusGreatsword'}
    for key in ['Skirk','Escoffier','Citlali','Vodyanitsa','Nefer','Lauma','Columbina','Neuvillette','Furina']:
        if any(c['key']==key for c in raw['characters']):continue
        raw['characters'].append(dict(key=key,level=90,ascension=6,constellation=2 if key in ['Citlali','Vodyanitsa'] else 0,talent=dict(auto=9,skill=9,burst=9)))
        weapon={'Skirk':'Azurelight','Escoffier':'SymphonistOfScents','Citlali':'StarcallersWatch'}.get(key,weapons[metadata('characters',key)['weaponText']])
        raw['weapons'].append(dict(key=weapon,level=90,ascension=6,refinement=1,location=key))
        raw['artifacts'] += [a|dict(location=key,setKey='ScrollOfTheHeroOfCinderCity' if key=='Citlali' else a['setKey']) for a in raw['artifacts'][:5]]
    return {c.key:c for c in build_characters(parse_good(json.dumps(raw).encode()))}


def verify():
    roster=synthetic_roster();results=[]
    for keys in [['Nefer','Lauma','Columbina'],['Skirk','Furina','Escoffier']]:
        core=[roster[k] for k in keys]
        for mode in Mode:
            response=recommend(core,list(roster.values()),mode)
            rows=response['results'];order=[r['character']['key'] for r in rows]
            pairs = ([("Nahida", "Xiangling")] if keys[0] == "Nefer" else
                     [("Citlali", "Neuvillette"), ("Vodyanitsa", "Xiangling")])
            for first, second in pairs:
                if order.index(first) >= order.index(second):
                    raise ValueError(f"{mode}: expected {first} before {second}")
            if any(r["context"]["driver"] != keys[0] for r in rows):
                raise ValueError(f"{mode}: unexpected driver for {keys[0]}")
            results.append(dict(team=keys,mode=mode,rows=[dict(key=r['character']['key'],score=r['score'],fit=r['party_compatibility']['status'],priority=r['party_compatibility']['priority'],driver=r['context']['driver']) for r in rows]))
    return dict(kind='synthetic fixtures only',cases=results,
        limitations='Composition ordering and selected support quantities are tested. This is not independent total-DPS or full rotation certification.')


if __name__=='__main__':
    report=verify();(ROOT/'docs/rotation-synergy-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'synthetic_cases':len(report['cases']),'passed':True}))
