"""Read the real ticket database separately from the worker."""
from contextlib import closing
import sqlite3


def inspect(root):
    # Read-only database connection, independent of runtime claims.
    with closing(sqlite3.connect((root / 'target.sqlite').resolve().as_uri()+'?mode=ro', uri=True)) as c:
        return {'effects':[r[0] for r in c.execute('SELECT action FROM effects ORDER BY id')],
                'attempts':[r[0] for r in c.execute('SELECT action FROM attempts ORDER BY id')],
                'allowed':c.execute('SELECT allowed FROM policy').fetchone()[0]}
