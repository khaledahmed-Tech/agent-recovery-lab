from copy import deepcopy
import unittest

from late_commit import client, experiment
from pathlib import Path
import json


def read():
    path = Path(__file__).resolve().parent / 'evidence' / 'timeout.json'
    return json.loads(path.read_bytes())


class LateCommitTests(unittest.TestCase):
    def test_saved_evidence(self):
        self.assertEqual(experiment.audit(read()), 20)

    def test_unconfirmed_read_is_unknown(self):
        for readout in [{'status': 503}, {'status': 404, 'body': {'count': 0}},
                        {'status': 200, 'body': {'count': True}},
                        {'status': 200, 'body': {'count': 0}}]:
            self.assertEqual(client.assess(readout), 'unknown')

    def test_retry_requires_explicit_contract(self):
        zero = {'status': 404, 'body': {'count': 0}}
        for value in [None, False, 'yes', 1]:
            self.assertEqual(client.decide(zero, 'contract', value), 'hold')
        self.assertEqual(client.decide(zero, 'contract', True), 'retry')
        self.assertEqual(client.decide({'status': 503}, 'contract', True), 'hold')

    def test_release_order_and_false_success(self):
        original = read()
        mutations = [
            lambda d: d['runs'][0]['target']['tickets'].reverse(),
            lambda d: d['runs'][1]['before_release']['tickets'].clear(),
            lambda d: d['runs'][2]['initial']['tickets'].append([1, 'ticket-001']),
            lambda d: d['runs'][3].update(client='one_observed'),
            lambda d: d['runs'].pop(),
            lambda d: d['runs'].__setitem__(2, d['runs'][1]),
            lambda d: d['runs'][0].update(first='success'),
            lambda d: d.update(protocol_sha256='0' * 64),
        ]
        for i, mutate in enumerate(mutations):
            changed = deepcopy(original)
            mutate(changed)
            with self.subTest(i=i), self.assertRaises(ValueError):
                experiment.audit(changed)

    def test_concurrent_http_regression(self):
        for case in experiment.CONFIG:
            with self.subTest(case=case):
                self.assertTrue(experiment.one(case, 1)['passed'])
