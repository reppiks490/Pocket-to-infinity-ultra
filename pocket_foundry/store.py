"""Private local storage. No registry or downloaded-body writes."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from datetime import datetime, timezone
import uuid


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def key():
    return uuid.uuid4().hex


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def default_db():
    root = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return root / "PocketToInfinity" / "foundry.sqlite3"


SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 id TEXT PRIMARY KEY, created TEXT NOT NULL, tools TEXT, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cache(
 key TEXT PRIMARY KEY, output TEXT NOT NULL, checksum TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions(
 tool TEXT NOT NULL, version TEXT NOT NULL, created TEXT NOT NULL, body TEXT NOT NULL,
 PRIMARY KEY(tool,version));
CREATE TABLE IF NOT EXISTS active(tool TEXT PRIMARY KEY,version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY,title TEXT,text TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,created TEXT,kind TEXT,subject TEXT,detail TEXT);
CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, run TEXT, fingerprint TEXT, created TEXT, status TEXT);
"""


class Store:
    def __init__(self, path):
        if str(path) != ":memory:":
            path = Path(path)
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            ensure(not path.is_symlink(), "Choose a regular database file.")
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.executescript(SCHEMA)
        if os.name != "nt" and str(path) != ":memory:":
            path.chmod(0o600)

    def event(self, kind, subject, detail):
        self.db.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                        (key(), stamp(), kind, subject, encode(detail)))

    def cached(self, fingerprint):
        row = self.db.execute("SELECT output,checksum FROM cache WHERE key=?", (fingerprint,)).fetchone()
        if row:
            obj = json.loads(row["output"])
            ensure(digest(obj) == row["checksum"], "Cached output failed verification. Run again with fresh=true.")
            return obj

    def commit_run(self, receipt, entries):
        record = encode(receipt)
        ensure(len(record) <= 20_000_000, "Run exceeds the 20 MB local receipt limit. Split this workflow.")
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO cache VALUES(?,?,?,?)", entries)
            self.db.execute("DELETE FROM cache WHERE key IN (SELECT key FROM cache ORDER BY created DESC LIMIT -1 OFFSET 256)")
            self.db.execute("INSERT INTO runs VALUES(?,?,?,?)",
                            (receipt["id"], receipt["created"], encode([x["tool"] for x in receipt["steps"]]), record))
            self.event("run", receipt["id"], {"result": digest(receipt["result"])})

    def get(self, ident):
        row = self.db.execute("SELECT record FROM runs WHERE id=?", (ident,)).fetchone()
        ensure(row, "Run not found.")
        obj = json.loads(row[0])
        ensure(digest({k: v for k, v in obj.items() if k != "checksum"}) == obj["checksum"],
               "Receipt failed verification.")
        return obj

    def history(self):
        return [dict(r, tools=json.loads(r["tools"])) for r in self.db.execute(
            "SELECT id, created, tools FROM runs ORDER BY created DESC LIMIT 100")]

    def version(self, tool, version=None):
        if version is None:
            row = self.db.execute("SELECT version FROM active WHERE tool=?", (tool,)).fetchone()
            ensure(row, "Unknown saved tool.")
            version = row[0]
        row = self.db.execute("SELECT body FROM versions WHERE tool=? AND version=?", (tool, version)).fetchone()
        ensure(row, "Pinned tool version unavailable. Import its dependency first.")
        body = json.loads(row[0])
        ensure(digest(body) == version and body["tool"] == tool, "Tool definition failed verification.")
        return body

    def activate(self, body, reason):
        tool, version = body["tool"], digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO versions VALUES(?,?,?,?)",
                            (tool, version, stamp(), encode(body)))
            self.db.execute("INSERT OR REPLACE INTO active VALUES(?,?)", (tool, version))
            self.event(reason, tool, {"version": version})
        return {"tool": tool, "version": version}

    def versions(self, tool):
        return [dict(row, active=bool(row["active"])) for row in self.db.execute(
            "SELECT v.version,v.created,v.version=a.version AS active FROM versions v "
            "JOIN active a ON v.tool=a.tool WHERE v.tool=? ORDER BY v.created DESC", (tool,))]

    def note(self, title, text):
        ensure(isinstance(title, str) and 0 < len(title.strip()) <= 160 and isinstance(text, str)
               and 0 < len(text.strip()) <= 100_000, "Supply a note title and text within the size limits.")
        ident = key()
        with self.db:
            self.db.execute("INSERT INTO notes VALUES(?,?,?,?)", (ident, title, text, stamp()))
        return {"id": ident}

    def search(self, query):
        ensure(isinstance(query, str) and len(query) <= 300, "Use a short search query.")
        terms = query.casefold().split()
        found = []
        for row in self.db.execute("SELECT * FROM notes ORDER BY created DESC"):
            text = (row["title"] + " " + row["text"]).casefold()
            if all(t in text for t in terms):
                found.append(dict(row))
                if len(found) == 40:
                    break
        return found
