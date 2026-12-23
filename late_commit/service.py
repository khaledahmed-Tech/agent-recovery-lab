"""Loopback-only HTTP fixture. The parent controls a single late write."""
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import sqlite3
import threading

ACTION = 'ticket-001'
BODY = b'{"subject":"Replace display cable"}'
WAIT = 10


class Store:
    def __init__(self, path, atomic):
        self.path = path
        self.atomic = atomic
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE admissions(id INTEGER PRIMARY KEY, action TEXT NOT NULL);
                CREATE TABLE tickets(id INTEGER PRIMARY KEY, action TEXT NOT NULL,
                                      admission INTEGER UNIQUE NOT NULL);
            """)
            if atomic:
                db.execute('CREATE UNIQUE INDEX by_action ON tickets(action)')

    def admit(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute('INSERT INTO admissions(action) VALUES (?)', (ACTION,)).lastrowid

    def commit(self, request_id):
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute("""
                INSERT INTO tickets(action, admission) VALUES (?, ?)
                ON CONFLICT(action) DO NOTHING
            """ if self.atomic else "INSERT INTO tickets(action, admission) VALUES (?, ?)",
                                (ACTION, request_id))
            return cursor.rowcount == 1

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute('SELECT COUNT(*) FROM tickets WHERE action=?', (ACTION,)).fetchone()[0]


class Fixture(ThreadingHTTPServer):
    daemon_threads = False
    def __init__(self, path, atomic, hide_result):
        self.store = Store(path, atomic)
        self.hide_result = hide_result
        self.token = secrets.token_hex(24)
        self.admitted = threading.Event()
        self.release = threading.Event()
        self.finished = threading.Event()
        self.errors = []
        super().__init__(('127.0.0.1', 0), Handler)

    def handle_error(self, request, client_address):
        self.errors.append('HTTP handler failed')


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(WAIT)

    def log_message(self, *args):
        pass

    def valid(self):
        return (self.path == '/tickets/' + ACTION and
                self.headers.get('X-Lab-Token') == self.server.token)

    def respond(self, status, data):
        data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        server = self.server
        if (not self.valid() or self.headers.get('Content-Length') != str(len(BODY))
                or self.rfile.read(len(BODY)) != BODY):
            return self.respond(400, {})
        order = server.store.admit()
        if order == 1:
            server.admitted.set()
            if not server.release.wait(WAIT):
                raise TimeoutError('Coordinator did not release the initial write')
        created = server.store.commit(order)
        if order == 1:
            server.finished.set()
        try:
            self.respond(201 if created else 200, {'created': created})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # The first client deliberately closed its connection.
            if order != 1:
                raise

    def do_GET(self):
        if not self.valid():
            return self.respond(400, {})
        if self.server.hide_result and self.server.finished.is_set():
            return self.respond(503, {})
        count = self.server.store.count()
        self.respond(200 if count else 404, {'count': count})


@contextmanager
def serve(path, atomic, hide_result):
    with Fixture(path, atomic, hide_result) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .02})
        thread.start()
        try:
            yield server
        finally:
            server.release.set()
            server.shutdown()
            thread.join()
    if server.errors:
        raise RuntimeError(server.errors)
