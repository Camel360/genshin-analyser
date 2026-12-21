"""Offline bundle integrity/coverage checks. Never reads the account directory."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent

def check_bundle(root=ROOT):
    target=Path(root)/'data/game'; catalog=json.loads((target/'catalog.json').read_text(encoding='utf-8'))
    manifest=catalog['manifest']; db=manifest['sources']['genshin_db']; go=manifest['sources']['good']; checked=[]
    for kind,digest in db['sha256'].items():
        path=target/f'{kind}-{db["commit"][:8]}.json.gz'
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError('Public snapshot hash mismatch: '+kind)
        json.loads(gzip.decompress(raw));checked.append(kind)
    for name,key in [('artifact-main','artifact_main_sha256'),('reaction-level','reaction_level_sha256')]:
        raw=(target/f'{name}-{go["commit"][:8]}.json').read_bytes()
        if key not in go or hashlib.sha256(raw).hexdigest()!=go[key]: raise ValueError('Numeric data hash missing or mismatched: '+name)
        json.loads(raw);checked.append(name)
    for kind,count in manifest['counts'].items():
        if len(catalog[kind])!=count: raise ValueError('Catalog coverage mismatch: '+kind)
    engine=manifest['sources'].get('gcsim')
    if engine:
        for filename,key in [('engine-registry.json','registry_sha256'),('gcsim-LICENSE.txt','license_sha256')]:
            if hashlib.sha256((target/filename).read_bytes()).hexdigest()!=engine[key]:raise ValueError('External registry/license integrity mismatch.')
        checked.append('engine-registry')
    crystal=manifest['sources'].get('crystallize')
    if crystal:
        if hashlib.sha256((target/'crystallize-levels.json').read_bytes()).hexdigest()!=crystal['sha256']:raise ValueError('Crystallize data integrity mismatch.')
        checked.append('crystallize-levels')
    extension=manifest['sources'].get('reaction_extension')
    if extension:
        if hashlib.sha256((target/'reaction-extended.json').read_bytes()).hexdigest()!=extension['sha256']:raise ValueError('Extended reaction data integrity mismatch.')
        checked.append('reaction-extended')
    formula_path=Path(root)/'data/mechanics/formula-library.json'
    if formula_path.exists():
        formula=json.loads(formula_path.read_text(encoding='utf-8'))
        for filename,key in [('formula-library.mjs','bundle_sha256'),('genshin-optimizer-LICENSE.txt','license_sha256')]:
            if hashlib.sha256((Path(root)/'frontend/vendor'/filename).read_bytes()).hexdigest()!=formula[key]:raise ValueError('Formula library/license integrity mismatch.')
        for filename,key in [('formula_bridge.ts','bridge_sha256'),('formula-patches.json','patches_sha256')]:
            if hashlib.sha256((Path(root)/'tools'/filename).read_bytes()).hexdigest()!=formula[key]:raise ValueError('Formula bridge/patch provenance mismatch.')
        checked.append('formula-library')
        if hashlib.sha256((Path(root)/'data/mechanics/special-sheet-gaps.json').read_bytes()).hexdigest()!=formula['special_gaps_sha256']:raise ValueError('Special source-port gap provenance mismatch.')
    special=manifest['sources'].get('special_reactions')
    if special:
        if hashlib.sha256((Path(root)/'data/mechanics/special-reactions.json').read_bytes()).hexdigest()!=special['sha256']:raise ValueError('Special reaction specification integrity mismatch.')
        checked.append('special-reactions')
    energy=manifest['sources'].get('energy_reference')
    if energy:
        if hashlib.sha256((Path(root)/'data/mechanics/energy-rules.json').read_bytes()).hexdigest()!=energy['sha256']:raise ValueError('Energy rule specification integrity mismatch.')
        checked.append('energy-rules')
    party=manifest['sources'].get('party_timeline')
    if party:
        if hashlib.sha256((Path(root)/'data/mechanics/party-timeline.json').read_bytes()).hexdigest()!=party['sha256']:raise ValueError('Party timeline specification integrity mismatch.')
        checked.append('party-timeline')
    xiangling=manifest['sources'].get('xiangling_timeline')
    if xiangling:
        if hashlib.sha256((Path(root)/'data/mechanics/xiangling-timeline.json').read_bytes()).hexdigest()!=xiangling['sha256']:raise ValueError('Xiangling timeline specification integrity mismatch.')
        checked.append('xiangling-timeline')
    kits=manifest['sources'].get('kit_acceptance')
    if kits:
        if hashlib.sha256((Path(root)/'data/mechanics/kit-validation.json').read_bytes()).hexdigest()!=kits['sha256']:raise ValueError('Full-kit acceptance integrity mismatch.')
        checked.append('kit-validation')
    reviewed=manifest['sources'].get('reference_rules')
    if reviewed:
        if set(reviewed['sha256'])!={'supports.json','party-requirements.json'}:raise ValueError('Unexpected reference-rule bundle.')
        for filename,digest in reviewed['sha256'].items():
            if hashlib.sha256((Path(root)/'data/mechanics'/filename).read_bytes()).hexdigest()!=digest:raise ValueError('Reviewed action/party-rule integrity mismatch: '+filename)
            checked.append(filename.removesuffix('.json'))
    return dict(status='ok',checked=checked,counts=manifest['counts'],note='Integrity/shape check, not current-game completeness or mechanic verification.')

if __name__=='__main__': print(json.dumps(check_bundle()))
