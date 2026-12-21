"""Build wheel hash lists and a CycloneDX component inventory from reviewed wheels."""
from pathlib import Path
import hashlib
import json
import re
import sys
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1] / 'projects' / 'bob-for-robotics'
DEST = ROOT / 'distribution'


def wheels(directory):
    for path in sorted(directory.glob('*.whl')):
        name, version, *_ = path.name.split('-')
        name = re.sub('[-_.]+', '-', name).lower()
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        yield f'{name}=={version}', digest, path.name


def main(mac, *others):
    expected = set((ROOT / 'modules/RoboticsBob/requirements-macos-arm64.lock').read_text().splitlines())
    small = set((DEST / 'operations.lock').read_text().splitlines())
    components = []
    hashes = defaultdict(set)
    records = {}
    for pin, digest, filename in wheels(mac):
        expected.remove(pin)
        name, version = pin.split('==')
        purl = f'pkg:pypi/{name}@{version}'
        components.append({
            'type': 'library', 'bom-ref': purl, 'name': name, 'version': version,
            'purl': purl, 'hashes': [{'alg': 'SHA-256', 'content': digest}],
            'properties': [{'name': 'roboticsbob:wheel', 'value': filename}]
        })
        records[pin] = f'{pin} --hash=sha256:{digest}\n'
        if pin in small:
            hashes[pin].add(digest)
    if expected:
        raise ValueError(f'Missing {expected}')
    for directory in others:
        required = small.copy()
        for pin, digest, _ in wheels(directory):
            required.remove(pin)
            hashes[pin].add(digest)
        if required:
            raise ValueError(f'Missing {required} for {directory}')
    (DEST / 'macos-arm64-hashes.txt').write_text(''.join(records[k] for k in sorted(records)))
    (DEST / 'operations-hashes.txt').write_text(''.join(
        pin + ''.join(f' --hash=sha256:{h}' for h in sorted(hashes[pin])) + '\n'
        for pin in sorted(small)))
    sbom = {
        'bomFormat': 'CycloneDX', 'specVersion': '1.5', 'version': 1,
        'metadata': {'component': {'type': 'application', 'name': 'RoboticsBob',
            'version': (ROOT / 'VERSION').read_text().strip(),
            'description': 'Optional CPython 3.12 macOS arm64 dependency inventory. '
            'Wheels are staged separately. Excludes the OS, interpreter, compiler and optional external tools.'}},
        'components': sorted(components, key=lambda c: c['name'])
    }
    (DEST / 'macos-arm64.cdx.json').write_text(json.dumps(sbom, indent=2) + '\n')


if __name__ == '__main__':
    main(*(Path(arg) for arg in sys.argv[1:]))
