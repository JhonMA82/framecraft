"""Durable, process-safe reservations in integer USD micro-units."""
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path
import json
import sqlite3
import time

from .core import Error

BLOCKING = ('submitting', 'queued', 'uncertain', 'delivered', 'failed-unknown')


def money(value):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or not 0 <= number <= 100000:
            raise ValueError
        return int((number * 1000000).to_integral_value(rounding=ROUND_CEILING))
    except (InvalidOperation, ValueError):
        raise Error('Importe USD inválido.') from None


class Ledger:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.tx() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS jobs (
              key TEXT PRIMARY KEY, project TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
              amount INTEGER NOT NULL, state TEXT NOT NULL, remote TEXT, confirmed INTEGER,
              updated REAL NOT NULL
            )''')
            db.execute('CREATE TABLE IF NOT EXISTS policy (id INTEGER PRIMARY KEY CHECK (id=1), data TEXT NOT NULL)')

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.path, timeout=20, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.execute('COMMIT')
        finally:
            db.close()

    def bind_policy(self, auth):
        with self.tx() as db:
            used = self.committed(db)
            if auth['budget'] and used > auth['budget']:
                raise Error('El nuevo presupuesto es inferior al coste comprometido.')
            db.execute('INSERT OR REPLACE INTO policy VALUES (1, ?)', (json.dumps(auth),))

    def policy(self, db=None):
        if db is None:
            with self.tx() as conn:
                return self.policy(conn)
        row = db.execute('SELECT data FROM policy WHERE id=1').fetchone()
        return json.loads(row['data']) if row else None

    @staticmethod
    def committed(db):
        return db.execute('SELECT COALESCE(SUM(COALESCE(confirmed, amount)), 0) FROM jobs WHERE state != ?',
                          ('rejected',)).fetchone()[0]

    def reserve(self, key, project, provider, model, amount, authorization, retry=False):
        with self.tx() as db:
            old = db.execute('SELECT * FROM jobs WHERE key=?', (key,)).fetchone()
            if old is not None:
                return dict(old)
            policy = self.policy(db)
            if policy is not None and policy != authorization:
                raise Error('La autorización cambió. Reanuda para cargar la autorización actual.')
            if time.time() > authorization['expires'] or provider not in authorization['providers']:
                raise Error('El proveedor o la vigencia están fuera de la autorización.')
            if model not in authorization['models']:
                raise Error(f'Modelo fuera de la autorización: {model}.')
            if retry and not authorization['regeneration']:
                raise Error('La autorización no permite regenerar recursos de pago.')
            used = self.committed(db)
            budget = authorization['budget']
            usable = budget if retry else budget * (100 - authorization['reserve_pct']) // 100
            if amount <= 0 or amount > authorization['models'][model] or used + amount > usable:
                raise Error('La operación excede el presupuesto, la reserva o el máximo autorizado por solicitud.')
            db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?)',
                       (key, project, provider, model, amount, 'submitting', None, None, time.time()))
            return None

    def update(self, key, state, remote=None, confirmed=None):
        with self.tx() as db:
            db.execute('UPDATE jobs SET state=?, remote=COALESCE(?, remote), confirmed=COALESCE(?, confirmed), updated=? WHERE key=?',
                       (state, remote, confirmed, time.time(), key))

    def job(self, key):
        with self.tx() as db:
            row = db.execute('SELECT * FROM jobs WHERE key=?', (key,)).fetchone()
            return dict(row) if row else None

    def report(self, project=None):
        with self.tx() as db:
            rows = db.execute('SELECT * FROM jobs ORDER BY updated').fetchall()
        jobs = [dict(row) for row in rows if project is None or row['project'] == project]
        for job in jobs:
            remote = job.pop('remote', None)
            if remote:
                job['remote_request_id'] = json.loads(remote)['request_id']
        return {
            'currency': 'USD', 'unit': 'micro-USD', 'jobs': jobs,
            'estimated': sum(j['amount'] for j in jobs),
            'confirmed': sum(j['confirmed'] or 0 for j in jobs),
            'reserved': sum(j['amount'] for j in jobs if j['state'] in {'submitting', 'queued', 'uncertain'}),
            'rejected_requests': sum(j['state'] == 'rejected' for j in jobs),
            'unknown_upper_estimate': sum(j['amount'] for j in jobs
                                          if j['state'] in {'delivered', 'failed-unknown'} and j['confirmed'] is None),
        }
