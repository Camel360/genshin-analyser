"""Download only public pinned datasets. No account directory is read."""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import urllib.request
if __package__:
    from .public_numeric_data import reaction_levels, crystallize_levels
else:
    from public_numeric_data import reaction_levels, crystallize_levels

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'data' / 'game'
DEFAULT_DB = '371c228cabc9e182995919e595d67409823a0bbe'
DEFAULT_GO = '05c370688e1acb500e7eb92e1c737d48150ab595'


def download(repo, commit, path):
    url = f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
    with urllib.request.urlopen(url, timeout=30) as response:
        payload = response.read(15 * 1024 * 1024 + 1)
    if len(payload) > 15 * 1024 * 1024:
        raise ValueError('Public data exceeds the update size limit.')
    return payload


def array(source, key):
    match = re.search(r'export const ' + re.escape(key) + r'\s*=\s*\[(.*?)\]\s*as const', source, re.S)
    if not match:
        raise ValueError(f'Upstream identifier array changed: {key}')
    return re.findall(r"'([^']+)'", match[1])


def slug(name):
    return re.sub('[^a-z0-9]', '', name.lower())


def update(db_commit=DEFAULT_DB, go_commit=DEFAULT_GO, dry_run=False, activate_reviewed=False):
    if not all(re.fullmatch('[0-9a-f]{40}', s) for s in (db_commit, go_commit)):
        raise ValueError('Use full source commit hashes.')
    if (db_commit!=DEFAULT_DB or go_commit!=DEFAULT_GO) and not dry_run and not activate_reviewed:
        raise ValueError('New source commits require --dry-run review, then --activate-reviewed after mechanic/identifier verification.')
    payloads = {folder: download('theBowja/genshin-db-dist', db_commit,
                f'data/gzips/english-{folder}.min.json.gzip')
                for folder in ['characters', 'weapons', 'artifacts', 'talents', 'constellations']}
    datasets = {key: json.loads(gzip.decompress(value)) for key, value in payloads.items()}
    sources = {key: download('frzyc/genshin-optimizer', go_commit,
                f'libs/gi/consts/src/{key}.ts').decode('utf-8') for key in ['character', 'weapon', 'artifact']}
    artifact_main = download('frzyc/genshin-optimizer', go_commit,
                'libs/gi/stats/Data/Artifacts/artifact_main.json')
    json.loads(artifact_main)  # Reject invalid upstream data before activating any catalog.
    reaction_payload=download('frzyc/genshin-optimizer',go_commit,'libs/gi/formula/src/data/common/reaction.ts')
    reaction_data=reaction_levels(reaction_payload,go_commit)
    crystal=dict(level_multipliers=crystallize_levels(reaction_payload),
        source_url=f'https://raw.githubusercontent.com/frzyc/genshin-optimizer/{go_commit}/libs/gi/formula/src/data/common/reaction.ts',
        source_sha256=hashlib.sha256(reaction_payload).hexdigest(),verified_on=datetime.now(timezone.utc).date().isoformat(),
        note='Level 1–90 neutral Crystallize shield base absorption; no extrapolation. Numeric facts only.')
    character_keys = array(sources['character'], 'nonTravelerCharacterKeys') + array(sources['character'], 'allTravelerKeys')
    weapon_keys = sum((array(sources['weapon'], f'allWeapon{kind}Keys') for kind in ['Sword', 'Claymore', 'Polearm', 'Bow', 'Catalyst']), [])
    artifact_keys = array(sources['artifact'], 'allArtifactSetKeys')
    contents = {key: value['data']['English'][key] for key, value in datasets.items()}
    output = {'characters': {}, 'weapons': {}, 'artifacts': {}}
    missing = {}
    unused_collisions={}
    used = set()
    for kind, keys in [('characters', character_keys), ('weapons', weapon_keys), ('artifacts', artifact_keys)]:
        missing[kind] = []
        groups={}
        for source_key,record in contents[kind].items(): groups.setdefault(slug(record['name']),[]).append((source_key,record))
        collisions={name:rows for name,rows in groups.items() if len(rows)>1}
        if any(name in {slug(key) for key in keys} for name in collisions) or kind=='characters' and collisions:
            raise ValueError(f'Ambiguous canonical normalized names in upstream {kind}; existing catalog unchanged.')
        unused_collisions[kind]={name:[row[0] for row in rows] for name,rows in collisions.items()}
        by_name={name:rows[0] for name,rows in groups.items() if len(rows)==1}
        for key in keys:
            if kind == 'characters' and key.startswith('Traveler'):
                base = contents[kind]['aether']
                element = key.removeprefix('Traveler')
                output[kind][key] = dict(base, name=f'Traveler ({element})', elementText=element,
                    source_slug='aether', good_key=key, release_version=None, metadata_status='traveler_variant',
                    talents=contents['talents'].get('traveler' + element.lower()),
                    constellations=contents['constellations'].get('traveler' + element.lower()))
                continue
            match = by_name.get(slug(key))
            if not match:
                missing[kind].append(key)
                continue
            source_slug, record = match
            if kind == 'characters': used.add(source_slug)
            output[kind][key] = dict(record, source_slug=source_slug, good_key=key, metadata_status='matched',
                release_version=datasets[kind].get('version', {}).get(kind, {}).get(source_slug))
            if kind == 'characters':
                output[kind][key]['talents'] = contents['talents'].get(source_slug)
                output[kind][key]['constellations'] = contents['constellations'].get(source_slug)
    unmatched = [s for s in contents['characters'] if s not in used and s not in ['aether', 'lumine']]
    # Retain known basic metadata even when GOOD has no canonical key yet.
    for source_slug in unmatched:
        record = contents['characters'][source_slug]
        key = re.sub('[^a-zA-Z0-9]', '', record['name'])
        output['characters'][key] = dict(record, source_slug=source_slug, good_key=None,
            metadata_status='no_GOOD_key', release_version=datasets['characters']['version']['characters'].get(source_slug),
            talents=contents['talents'].get(source_slug), constellations=contents['constellations'].get(source_slug))
    if len(output['characters']) < 100 or len(output['weapons']) < 200 or len(output['artifacts']) < 50:
        raise ValueError('Unexpected coverage regression. Existing catalog is unchanged.')
    hashes = {key: hashlib.sha256(value).hexdigest() for key, value in payloads.items()}
    manifest = {'data_version': f'genshin-db-{db_commit[:8]}', 'updated_at': datetime.now(timezone.utc).isoformat(),
        'game_version': None, 'coverage_note': 'Upstream metadata snapshot; release status is not independently verified.',
        'sources': {'genshin_db': {'repository': 'https://github.com/theBowja/genshin-db-dist', 'commit': db_commit, 'sha256': hashes},
                    'good': {'repository': 'https://github.com/frzyc/genshin-optimizer', 'commit': go_commit,
                        'artifact_main_sha256': hashlib.sha256(artifact_main).hexdigest(),
                        'reaction_level_source_sha256': reaction_data['source_sha256'],
                        'artifact_main_path': 'libs/gi/stats/Data/Artifacts/artifact_main.json'}},
        'counts': {k: len(v) for k, v in output.items()}, 'missing_metadata': missing,
        'metadata_without_good_key': unmatched, 'unused_name_collisions':unused_collisions,'good_character_keys': character_keys,
        'good_weapon_keys': weapon_keys, 'good_artifact_keys': artifact_keys,
        'main_stat_keys': array(sources['artifact'], 'allMainStatKeys'),
        'substat_keys': array(sources['artifact'], 'allSubstatKeys')}
    reaction_text=json.dumps(reaction_data,indent=2)
    registry_path=TARGET/'engine-registry.json';license_path=TARGET/'gcsim-LICENSE.txt'
    if registry_path.exists() and license_path.exists():
        engine=json.loads(registry_path.read_text(encoding='utf-8'))
        manifest['sources']['gcsim']=dict(repository='https://github.com/genshinsim/gcsim',commit=engine['engine_commit'],
            registry_sha256=hashlib.sha256(registry_path.read_bytes()).hexdigest(),license_sha256=hashlib.sha256(license_path.read_bytes()).hexdigest(),
            note='Pinned independent engine registry; regenerate/verify mappings after metadata updates.')
    extension_path=TARGET/'reaction-extended.json'
    if extension_path.exists():
        extended=json.loads(extension_path.read_text(encoding='utf-8'))
        if extended['level_multipliers'][:91]!=reaction_data['level_multipliers']:raise ValueError('GO/engine reaction constants disagree; review before activation.')
        manifest['sources']['reaction_extension']=dict(repository='https://github.com/genshinsim/gcsim',commit=extended['source_commit'],
            source_sha256=extended['source_sha256'],sha256=hashlib.sha256(extension_path.read_bytes()).hexdigest())
    manifest['sources']['good']['reaction_level_sha256']=hashlib.sha256(reaction_text.encode('utf-8')).hexdigest()
    existing_catalog=TARGET/'catalog.json'
    if existing_catalog.exists():
        reviewed=json.loads(existing_catalog.read_text(encoding='utf-8'))['manifest']['sources'].get('reference_rules')
        if reviewed:manifest['sources']['reference_rules']=reviewed # Independent reviewed mechanics are not silently repinned by metadata updates.
        energy=json.loads(existing_catalog.read_text(encoding='utf-8'))['manifest']['sources'].get('energy_reference')
        if energy:manifest['sources']['energy_reference']=energy
        xiangling=json.loads(existing_catalog.read_text(encoding='utf-8'))['manifest']['sources'].get('xiangling_timeline')
        if xiangling:manifest['sources']['xiangling_timeline']=xiangling
        party=json.loads(existing_catalog.read_text(encoding='utf-8'))['manifest']['sources'].get('party_timeline')
        if party:manifest['sources']['party_timeline']=party
        kits=json.loads(existing_catalog.read_text(encoding='utf-8'))['manifest']['sources'].get('kit_acceptance')
        if kits:manifest['sources']['kit_acceptance']=kits
    special_path=ROOT/'data/mechanics/special-reactions.json'
    if special_path.exists():
        special=json.loads(special_path.read_text(encoding='utf-8'))
        manifest['sources']['special_reactions']=dict(urls=[special['sources'][kind]['url'] for kind in ('lunar','stellar')],
            sha256=hashlib.sha256(special_path.read_bytes()).hexdigest(),verified_on=special['sources']['lunar']['verified_on'],
            note='Independently pinned per-event equations; metadata updates do not revalidate these mechanics.')
    crystal_text=json.dumps(crystal,indent=2)
    manifest['sources']['crystallize']=dict(repository='https://github.com/frzyc/genshin-optimizer',commit=go_commit,
        source_sha256=crystal['source_sha256'],sha256=hashlib.sha256(crystal_text.encode('utf-8')).hexdigest())
    if dry_run:
        print(json.dumps({'dry_run':True,'counts':manifest['counts'],'missing_metadata':missing,
            'metadata_without_good_key':unmatched,'unused_name_collisions':unused_collisions,'source_commits':{'db':db_commit,'good':go_commit}}))
        return manifest
    TARGET.mkdir(parents=True,exist_ok=True)
    for kind, payload in payloads.items():
        (TARGET / f'{kind}-{db_commit[:8]}.json.gz').write_bytes(payload)
    for kind, content in sources.items():
        (TARGET / f'good-{kind}-{go_commit[:8]}.ts').write_text(content, encoding='utf-8', newline='\n')
    (TARGET / f'artifact-main-{go_commit[:8]}.json').write_bytes(artifact_main)
    (TARGET / f'reaction-level-{go_commit[:8]}.json').write_bytes(reaction_text.encode('utf-8'))
    (TARGET/'crystallize-levels.json').write_text(crystal_text,encoding='utf-8', newline='\n')
    for label, repo, commit in [('genshin-db', 'theBowja/genshin-db-dist', db_commit), ('genshin-optimizer', 'frzyc/genshin-optimizer', go_commit)]:
        (TARGET / f'{label}-LICENSE.txt').write_bytes(download(repo, commit, 'LICENSE'))
    document = {'manifest': manifest, **output}
    staging = TARGET / 'catalog.staging.json'
    staging.write_text(json.dumps(document, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='\n')
    staging.replace(TARGET / 'catalog.json')
    print(json.dumps({'counts': manifest['counts'], 'missing_metadata': missing, 'metadata_without_good_key': unmatched}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db-commit', default=DEFAULT_DB)
    parser.add_argument('--good-commit', default=DEFAULT_GO)
    parser.add_argument('--dry-run',action='store_true',help='Inspect public coverage without writing or activating files.')
    parser.add_argument('--activate-reviewed',action='store_true',help='Activate explicitly reviewed new source commits; restart and revalidate mechanics afterward.')
    args = parser.parse_args()
    update(args.db_commit, args.good_commit,args.dry_run,args.activate_reviewed)
