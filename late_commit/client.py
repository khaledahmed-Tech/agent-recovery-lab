"""Client decisions use HTTP results and explicit target capabilities only."""
from contextlib import closing
from http.client import HTTPConnection
import json

from .service import ACTION, BODY, WAIT


class Client:
    def __init__(self, address, token):
        self.address = address
        self.headers = {'X-Lab-Token': token, 'Content-Type': 'application/json'}
        self.path = '/tickets/' + ACTION

    def lose_response(self, admitted):
        with closing(HTTPConnection(*self.address, timeout=WAIT)) as conn:
            conn.request('POST', self.path, BODY, self.headers)
            if not admitted.wait(WAIT):
                raise TimeoutError('First POST admission missing')
            conn.sock.settimeout(0.08)
            try:
                conn.getresponse()
            except TimeoutError:
                return 'read_timeout'
            raise RuntimeError('First POST responded before the barrier opened')

    def request(self, method):
        with closing(HTTPConnection(*self.address, timeout=WAIT)) as conn:
            conn.request(method, self.path, BODY if method == 'POST' else None, self.headers)
            response = conn.getresponse()
            return {'status': response.status, 'body': json.loads(response.read())}


def decide(lookup, retry_policy, atomic):
    if lookup != {'status': 404, 'body': {'count': 0}}:
        return 'hold'
    if retry_policy == 'unsafe_lookup':
        return 'retry'  # Deliberate negative control
    if retry_policy == 'contract' and atomic is True:
        return 'retry'
    return 'hold'


def assess(read):
    if read.get('status') == 200:
        count = read.get('body', {}).get('count')
        if type(count) is int and count > 0:
            return 'duplicate_detected' if count > 1 else 'one_observed'
    return 'unknown'
