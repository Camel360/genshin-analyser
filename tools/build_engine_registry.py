"""Generate pinned identity/coverage facts. No third-party combat code is copied."""
import hashlib
import json
import re
import subprocess
import urllib.request
import shutil
if __package__:
    from .public_numeric_data import engine_reaction_levels
else:
    from public_numeric_data import engine_reaction_levels
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
COMMIT='1f9c1f2e9698239a24b44e38a21358a00fd16bff'
SOURCE=f'https://raw.githubusercontent.com/genshinsim/gcsim/{COMMIT}/ui/packages/editor/src/language/names/'

def build(validate_executable=None):
    catalog=json.loads((ROOT/'data/game/catalog.json').read_text(encoding='utf-8'))
    output=dict(engine_commit=COMMIT,source=SOURCE,verified_on='2026-10-12',mappings={},unmapped={},sha256={},validation={})
    for kind,singular in [('characters','character'),('weapons','weapon'),('artifacts','artifact')]:
        raw=urllib.request.urlopen(SOURCE+singular+'.dm.json',timeout=20).read(1024*1024)
        table=json.loads(raw);output['sha256'][kind]=hashlib.sha256(raw).hexdigest()
        mappings={}
        for key,record in catalog[kind].items():
            normalized=re.sub('[^a-z0-9]','',key.lower())
            if key.startswith('Traveler'):normalized='aether'+key[8:].lower()
            canonical=table.get(normalized)
            if canonical:mappings[key]=canonical
        output['mappings'][kind]=mappings
        output['unmapped'][kind]=sorted(set(catalog[kind])-set(mappings))
    if validate_executable:
        executable=Path(validate_executable).resolve()
        version=subprocess.run([str(executable),'-version'],capture_output=True,text=True,timeout=10)
        if version.returncode or version.stdout.strip()!=COMMIT:raise ValueError('Exact pinned CLI required.')
        folder=ROOT/'.tmp/registry-validation';folder.mkdir(parents=True,exist_ok=True)
        targets={'Sword':'bennett','Claymore':'beidou','Polearm':'xiangling','Bow':'fischl','Catalyst':'sucrose'}
        starters={'Sword':'dullblade','Claymore':'wastergreatsword','Polearm':'beginnersprotector','Bow':'huntersbow','Catalyst':'apprenticesnotes'}
        for kind, mappings in output['mappings'].items():
            failures={}
            for key,name in mappings.items():
                record=catalog[kind][key]
                if kind=='characters':
                    char=name; weapon=starters.get(record['weaponText']);set_name=None
                elif kind=='weapons':
                    char=targets.get(record['weaponText']);weapon=name;set_name=None
                else:char='bennett';weapon='dullblade';set_name=name
                if not char:failures[key]='Unrecognized weapon type';continue
                config=f'options iteration=1 duration=1 workers=1;\ntarget lvl=90 resist=0.1 pos=0,0 radius=2;\n{char} char lvl=100/100 cons=6 talent=1,1,1;\n'
                if weapon:config+=f'{char} add weapon="{weapon}" refine=1 lvl=1/20;\n'
                if set_name:config+=f'{char} add set="{set_name}" count=4;\n'
                config+=f'active {char};\nwait(60);\n'
                path=folder/'config.txt';path.write_text(config)
                result=subprocess.run([str(executable),'-c',str(path)],capture_output=True,timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode:failures[key]='CLI setup rejected (not combat validation)'
            output['validation'][kind]=dict(tested=len(mappings),accepted=len(mappings)-len(failures),rejected=failures)
            print(kind,{'tested':len(mappings),'accepted':len(mappings)-len(failures),'rejected_keys':list(failures)},flush=True)
    output['note']='Identity/setup acceptance only. Does not verify rotations, every constellation, passive, ICD or combat correctness. Reference engine coverage remains separate.'
    path=ROOT/'data/game/engine-registry.json'
    path.write_text(json.dumps(output,indent=2),encoding='utf-8', newline='\n')
    license_path=ROOT/'data/game/gcsim-LICENSE.txt'
    development_license=ROOT/'.tmp/gcsim-v2.48.8/LICENSE'
    if development_license.exists():shutil.copyfile(development_license,license_path)
    if not license_path.exists():raise ValueError('Keep the official upstream license alongside the registry.')
    catalog['manifest']['sources']['gcsim']=dict(repository='https://github.com/genshinsim/gcsim',commit=COMMIT,
        registry_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),license_sha256=hashlib.sha256(license_path.read_bytes()).hexdigest(),
        note='Derived public identity facts and external-process coverage; no combat engine code copied.')
    url=f'https://raw.githubusercontent.com/genshinsim/gcsim/{COMMIT}/pkg/core/combat/reaction.dm.go'
    payload=urllib.request.urlopen(url,timeout=20).read(1024*1024)
    levels=engine_reaction_levels(payload)
    go_commit=catalog['manifest']['sources']['good']['commit'][:8]
    shared=json.loads((ROOT/f'data/game/reaction-level-{go_commit}.json').read_text(encoding='utf-8'))['level_multipliers']
    if levels[:91]!=shared:raise ValueError('Reaction source tables disagree; review required.')
    extension=ROOT/'data/game/reaction-extended.json'
    extension.write_text(json.dumps(dict(level_multipliers=levels,source_url=url,source_commit=COMMIT,
        source_sha256=hashlib.sha256(payload).hexdigest(),verified_on='2026-10-12',
        note='Numeric constants only, levels 1–100. Shared values match GO exactly. No extrapolation or combat code copied.'),indent=2),encoding='utf-8', newline='\n')
    catalog['manifest']['sources']['reaction_extension']=dict(repository='https://github.com/genshinsim/gcsim',commit=COMMIT,
        source_sha256=hashlib.sha256(payload).hexdigest(),sha256=hashlib.sha256(extension.read_bytes()).hexdigest())
    (ROOT/'data/game/catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8', newline='\n')
    return output

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--exe')
    build(parser.parse_args().exe)
