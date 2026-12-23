"""Independent read-only observations. The recovery client never sees these rows."""
from contextlib import closing
import sqlite3


def snapshot(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('BEGIN')
        return {
            'admissions': [list(row) for row in db.execute('SELECT id, action FROM admissions ORDER BY id')],
            'tickets': [list(row) for row in db.execute('SELECT admission, action FROM tickets ORDER BY id')]
        }


# Protocol expectations are separate from the client and server configuration.
EXPECTED = {
    'lookup_retry': ('retry', False, [2, 1], 'duplicate_detected'),
    'atomic_retry': ('retry', True, [2], 'one_observed'),
    'reconcile': ('hold', False, [1], 'one_observed'),
    'no_receipt': ('hold', False, [1], 'unknown')
}


def evaluate(row):
    decision, protected, tickets, conclusion = EXPECTED[row['case']]
    def identities(ids):
        return [[i, 'ticket-001'] for i in ids]
    retry = decision == 'retry'
    admissions = identities([1, 2] if retry else [1])
    reply = {'status': 201, 'body': {'created': True}} if retry else None
    final = ({'status': 503, 'body': {}} if conclusion == 'unknown' else
             {'status': 200, 'body': {'count': len(tickets)}})
    return {
        'read_deadline': row['first'] == 'read_timeout',
        'capability': row['atomic'] is protected,
        'initial_lookup': row['early_read'] == {'status': 404, 'body': {'count': 0}},
        'first_in_flight': row['initial'] == {'admissions': identities([1]), 'tickets': []},
        'choice': row['decision'] == decision,
        'second_post': row['retry_response'] == reply,
        'release_boundary': row['before_release'] == {
            'admissions': admissions, 'tickets': identities([2] if retry else [])},
        'first_handler_finished': row['finished'] is True,
        'committed_identity_and_order': row['target'] == {
            'admissions': admissions, 'tickets': identities(tickets)},
        'observed_response': row['final_read'] == final,
        'client_conclusion': row['client'] == conclusion
    }
