"""Local business effect service; its database is separate from runtime state."""
from contextlib import closing, contextmanager
import sqlite3

@contextmanager
def connection(root):
    with closing(sqlite3.connect(root / 'target.sqlite')) as conn:
        with conn:
            yield conn

def initialize(root, scenario):
    with connection(root) as c:
        c.execute('CREATE TABLE effects (id INTEGER PRIMARY KEY, action TEXT NOT NULL)')
        c.execute('CREATE TABLE attempts (id INTEGER PRIMARY KEY, action TEXT NOT NULL)')
        c.execute('CREATE TABLE policy (allowed INTEGER NOT NULL)')
        c.execute('INSERT INTO policy VALUES (1)')
        if scenario.idempotent:
            c.execute('CREATE UNIQUE INDEX one_action ON effects(action)')

def revoke(root):
    with connection(root) as c:
        c.execute('UPDATE policy SET allowed=0')

def allowed(root):
    with connection(root) as c:
        return bool(c.execute('SELECT allowed FROM policy').fetchone()[0])

def apply(root, scenario, action):
    with connection(root) as c:
        c.execute('INSERT INTO attempts(action) VALUES (?)', (action,))
        sql = 'INSERT INTO effects(action) VALUES (?)'
        if scenario.idempotent:
            sql += ' ON CONFLICT(action) DO NOTHING'
        c.execute(sql, (action,))
