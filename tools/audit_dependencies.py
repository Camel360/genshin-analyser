"""Query public PyPI advisories for pinned dependencies; never reads account data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import distributions
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent.parent


def inspect(package):
    name, version = package.metadata['Name'], package.version
    row = {'name': name, 'version': version,
           'license': package.metadata.get('License-Expression') or package.metadata.get('License') or 'See upstream metadata'}
    try:
        with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json', timeout=15) as response:
            info = json.load(response)
        row['vulnerabilities'] = info.get('vulnerabilities', [])
        row['status'] = 'checked'
    except Exception as error:
        row.update(status='unavailable', error=type(error).__name__)
    return row


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(inspect, distributions()))
    output = {'checked_at': datetime.now(timezone.utc).isoformat(), 'source': 'PyPI release JSON vulnerability metadata',
              'limitation': 'Known advisories only; no guarantee of absence of vulnerabilities. No account files accessed.',
              'packages': sorted(rows, key=lambda row: row['name'].lower())}
    target = ROOT / 'docs' / 'dependency-audit.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(output, indent=2), encoding='utf-8')
    print(f"{len(rows)} packages; {sum(row['status'] == 'checked' for row in rows)} checked; "
          f"{sum(bool(row.get('vulnerabilities')) for row in rows)} packages with known advisories")
