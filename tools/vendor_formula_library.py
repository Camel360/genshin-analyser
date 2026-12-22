"""Fetch only the pinned MIT math/data libraries, never the Optimizer application."""
import concurrent.futures
import hashlib
import json
import time
from pathlib import Path

if __package__:
    from .public_download import read_public
else:
    from public_download import read_public

ROOT = Path(__file__).resolve().parent.parent
COMMIT = '05c370688e1acb500e7eb92e1c737d48150ab595'
BASE = f'https://raw.githubusercontent.com/frzyc/genshin-optimizer/{COMMIT}/'
PREFIXES = ['libs/gi/formula/src/', 'libs/gi/consts/src/', 'libs/common/util/src/',
            'libs/pando/engine/src/', 'libs/game-opt/engine/src/', 'libs/game-opt/formula/src/']


def build():
    target = ROOT / '.tmp/formula-source'
    target.mkdir(parents=True, exist_ok=True)
    tree = json.loads(read_public(
        f'https://api.github.com/repos/frzyc/genshin-optimizer/git/trees/{COMMIT}?recursive=1', timeout=40, limit=32*1024*1024))
    if tree.get('truncated'): raise ValueError('Source tree is truncated.')
    paths = [r['path'] for r in tree['tree'] if r['type'] == 'blob'
             and (any(r['path'].startswith(p) for p in PREFIXES)
                  or r['path'] in ['LICENSE', 'libs/gi/stats/src/index.ts', 'libs/gi/stats/src/allStat_gen.json'])
             and not any(x in r['path'] for x in ['.test.', '.spec.', '__tests__'])]
    approved = json.loads((ROOT / 'data/mechanics/formula-library.json').read_text(encoding='utf-8'))
    if approved['commit'] != COMMIT or set(paths) != set(approved['files']):
        raise ValueError('Upstream source list differs from the reviewed manifest.')

    def fetch(path):
        output = target / path
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists(): raw = output.read_bytes()
        else:
            for attempt in range(3):
                try:
                    raw = read_public(BASE + path, timeout=30, limit=8*1024*1024)
                    break
                except OSError:
                    if attempt == 2: raise
                    time.sleep(1)
        sha256 = hashlib.sha256(raw).hexdigest()
        if sha256 != approved['files'][path]:
            raise ValueError('Unapproved source content: ' + path)
        # Verify downloaded bytes against the pinned Git object, including cached files.
        expected = next(r['sha'] for r in tree['tree'] if r['path'] == path)
        digest = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()
        if digest != expected: raise ValueError('Pinned source mismatch: '+path)
        if not output.exists():
            output.write_bytes(raw)
        return path, sha256
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        hashes = dict(pool.map(fetch, paths))
    manifest = dict(repository='https://github.com/frzyc/genshin-optimizer', commit=COMMIT,
                    license='MIT', files=hashes, note='Executable conditional per-hit/stat formulas; no rotation or aura timeline.')
    (target/'source-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Fetched and Git-object-verified {len(hashes)} library files.', flush=True)


if __name__ == '__main__': build()
