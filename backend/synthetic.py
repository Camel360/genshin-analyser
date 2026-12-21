"""Explicit public synthetic builds; never reads or replaces an account snapshot."""
import json
from .catalog import ROOT,metadata
from .account import build_characters
from .good import parse_good


def reference_party(keys):
    template=json.loads((ROOT/'data/sample_account_good.json').read_text(encoding='utf-8'))
    artifacts=template['artifacts'][:5]
    weapons={'Sword':'FavoniusSword','Claymore':'FavoniusGreatsword','Polearm':'FavoniusLance','Bow':'FavoniusWarbow','Catalyst':'FavoniusCodex'}
    raw={'format':'GOOD','version':3,'source':'Team Lab synthetic contact reference','characters':[], 'weapons':[], 'artifacts':[]}
    for key in keys:
        info=metadata('characters',key)
        if not info:raise ValueError('Unknown synthetic identity.')
        raw['characters'].append(dict(key=key,level=90,ascension=6,constellation=0,talent=dict(auto=9,skill=9,burst=9)))
        raw['weapons'].append(dict(key=weapons[info['weaponText']],level=90,ascension=6,refinement=1,location=key))
        raw['artifacts'] += [dict(a,location=key) for a in artifacts]
    result=build_characters(parse_good(json.dumps(raw).encode()))
    for character in result:character.investment_kind='synthetic reference'
    return result
