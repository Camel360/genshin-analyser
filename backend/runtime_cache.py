"""Bounded process-only caches keyed to the private account database revision."""
from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from .account import build_characters
from .catalog import load_characters
from .mechanics import VERSION
from .recommendations import recommend

_lock=RLock(); _accounts=OrderedDict(); _responses=OrderedDict()

def revision(store):
    path=store.path.resolve()
    try: stat=path.stat(); stamp=(stat.st_mtime_ns,stat.st_size)
    except FileNotFoundError: stamp=(0,0)
    try: wal=path.with_name(path.name+'-wal').stat(); wal_stamp=(wal.st_mtime_ns,wal.st_size)
    except FileNotFoundError: wal_stamp=(0,0)
    return (str(path),*stamp,*wal_stamp,VERSION)

def clear_caches():
    with _lock: _accounts.clear(); _responses.clear()

def active_characters(store):
    with _lock:
        key=revision(store)
        if key in _accounts:
            _accounts.move_to_end(key); return _accounts[key]
        account=store.load()
        chars=build_characters(account) if account else load_characters()
        value=(account,chars); _accounts[revision(store)]=value
        while len(_accounts)>2: _accounts.popitem(last=False)
        return value

def cached_recommendation(store,body,characters):
    key=(revision(store),id(characters),body.model_dump_json(exclude={'candidates','candidate','other_candidate','question','provider','cloud_consent'}))
    with _lock:
        if key in _responses:
            _responses.move_to_end(key); return deepcopy(_responses[key])
    by_key={c.key:c for c in characters}
    result=recommend([by_key[k] for k in body.team],characters,body.mode,body.driver,body.swirl_element,body.conditions.model_dump())
    with _lock:
        _responses[key]=result
        while len(_responses)>4: _responses.popitem(last=False)
    return deepcopy(result)
