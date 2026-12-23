"""E006. Run a real HTTP timeout against an isolated loopback-only target."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import sqlite3
from tempfile import TemporaryDirectory

from . import client, observer, service

CONFIG = {
    'lookup_retry': ('unsafe_lookup', False, False),
    'atomic_retry': ('contract', True, False),
    'reconcile': ('contract', False, False),
    'no_receipt': ('contract', False, True)
}
ROOT = Path(__file__).resolve().parent
PROTOCOL = ROOT.parent / 'docs' / 'timeout.md'
PROTOCOL_HASH = 'fe6b0055d28c217dda0a4b3b5c5ede994abd3e6bf3ddf641a0ab189befbad236'


def fingerprints():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.py'))}


def one(name, round_number):
    policy, atomic, hide = CONFIG[name]
    row = {'round': round_number, 'case': name, 'atomic': atomic}
    with TemporaryDirectory(prefix='aeil-e006-') as temp:
        path = Path(temp) / 'tickets.sqlite'
        with service.serve(path, atomic, hide) as server:
            api = client.Client(server.server_address, server.token)
            row['first'] = api.lose_response(server.admitted)
            row['early_read'] = api.request('GET')
            row['initial'] = observer.snapshot(path)
            choice = client.decide(row['early_read'], policy, atomic)
            row['decision'] = choice
            row['retry_response'] = api.request('POST') if choice == 'retry' else None
            row['before_release'] = observer.snapshot(path)
            server.release.set()
            if not server.finished.wait(service.WAIT):
                raise TimeoutError('First handler did not commit')
            row['finished'] = True
            row['final_read'] = api.request('GET')
            row['client'] = client.assess(row['final_read'])
        row['target'] = observer.snapshot(path)
    row['checks'] = observer.evaluate(row)
    row['passed'] = all(row['checks'].values())
    return row


def audit(doc):
    if (doc['experiment'] != 'E006' or doc['source_sha256'] != fingerprints()
            or doc['protocol_sha256'] != PROTOCOL_HASH or sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_HASH):
        raise ValueError('E006 source or protocol mismatch')
    expected = [(i, name) for i in range(1, 6) for name in observer.EXPECTED]
    if [(r['round'], r['case']) for r in doc['runs']] != expected:
        raise ValueError('E006 incomplete or duplicated matrix')
    for r in doc['runs']:
        checks = observer.evaluate(r)
        if r['passed'] is not True or r['checks'] != checks or not all(checks.values()):
            raise ValueError('E006 inconsistent record')
    if doc['status'] != 'passed':
        raise ValueError('E006 incomplete')
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Use a fresh output path')
    doc = {'experiment': 'E006', 'status': 'failed', 'python': platform.python_version(),
           'platform': platform.system(), 'sqlite': sqlite3.sqlite_version, 'source_sha256': fingerprints(),
           'protocol_sha256': sha256(PROTOCOL.read_bytes()).hexdigest(), 'runs': []}
    try:
        for i in range(1, 6):
            for name in CONFIG:
                row = one(name, i)
                doc['runs'].append(row)
                if not row['passed']:
                    raise ValueError(f'Failed case {name}, round {i}')
        doc['status'] = 'passed'
        audit(doc)
    except Exception as exc:
        doc.update(status='failed', error=repr(exc))
        raise
    finally:
        with args.out.open('x', encoding='utf-8') as f:
            json.dump(doc, f, indent=2)
            f.write('\n')
    print(doc['status'], len(doc['runs']), 'observations')
    for row in doc['runs'][:4]:
        print(row['case'], row['early_read']['status'], row['decision'],
              len(row['target']['admissions']), len(row['target']['tickets']), row['client'])


if __name__ == '__main__':
    main()
