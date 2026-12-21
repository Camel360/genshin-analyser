"""Local SQLite account snapshots; failed imports never replace the active account."""
import json
from contextlib import contextmanager
from pathlib import Path
import sqlite3

from .catalog import ROOT

DEFAULT_DB = ROOT / 'data' / 'accounts' / 'accounts.sqlite3'


class AccountStore:
    def __init__(self, path: Path = DEFAULT_DB):
        self.path = path

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                connection.execute('CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
                connection.execute('CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
                yield connection
        finally:
            connection.close()

    def save(self, account):
        with self.connect() as connection:
            cursor = connection.execute('INSERT INTO accounts(payload) VALUES (?)', (json.dumps(account, ensure_ascii=False, allow_nan=False),))
            connection.execute("INSERT OR REPLACE INTO state(key,value) VALUES ('active', ?)", (str(cursor.lastrowid),))
            # Retain five snapshots for local recovery. No account file is overwritten.
            connection.execute('DELETE FROM accounts WHERE id NOT IN (SELECT id FROM accounts ORDER BY id DESC LIMIT 5)')

    def load(self):
        with self.connect() as connection:
            active = connection.execute("SELECT value FROM state WHERE key='active'").fetchone()
            if not active or active[0] == 'demo': return None
            row = connection.execute('SELECT payload FROM accounts WHERE id=?', (active[0],)).fetchone()
        return json.loads(row[0]) if row else None

    def use_demo(self):
        with self.connect() as connection:
            connection.execute("INSERT OR REPLACE INTO state(key,value) VALUES ('active', 'demo')")
