"""Read-only views of the optional Muse SQLite body. Never import a reference."""
from collections import Counter
from contextlib import closing, contextmanager
import sqlite3
import time

from .common import require
from .invoke import inspect_entry


def available(root):
    return (root/"index"/"catalog.sqlite").is_file()


@contextmanager
def snapshot(root):
    db = root/"index"/"catalog.sqlite"
    require(available(root) and not db.is_symlink() and not db.parent.is_symlink(), "registry unavailable")
    with connection(db) as c:
        yield c


@contextmanager
def connection(db):
    require(not db.is_symlink() and not db.parent.is_symlink(), "registry unavailable")
    with closing(sqlite3.connect(db.absolute().as_uri()+"?mode=ro", uri=True, timeout=3)) as c:
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA query_only=ON")
        c.execute("PRAGMA trusted_schema=OFF")
        until = time.monotonic()+8
        c.set_progress_handler(lambda: int(time.monotonic()>until), 5000)
        if hasattr(c, "setlimit"):
            c.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2_000_000)
        c.execute("BEGIN")
        yield c


def lookup(root, key):
    if not available(root):
        return []
    with snapshot(root) as c:
        by_index = key.isascii() and key.isdecimal()
        require(not by_index or len(key)<=18, "invalid index")
        return [dict(r) for r in c.execute("SELECT * FROM invoke_registry WHERE "+
                ("idx=?" if by_index else "name=?")+" ORDER BY idx LIMIT 2",
                (int(key) if by_index else key,))]


def counts(root):
    if not available(root):
        return {"registry":"ABSENT","next_step":"Run built-in research now. For the optional archive read reports/RESTORE.md before using restore.py."}
    with snapshot(root) as c:
        kinds = dict(c.execute("SELECT kind,count(*) FROM records GROUP BY kind"))
        total = sum(kinds.values())
        bound = kinds.get("local",0)+kinds.get("remote",0)
        return dict(kinds, total=total, executable=bound, references=total-bound, registry="PRESENT")


def classification(root, r):
    status = str(r.get("invoke_status") or "").lower()
    if r.get("idx") in (7879,7887):
        return "hard_block"
    if "quarantin" in status or r.get("quarantined"):
        return "quarantined"
    if "metadata" in status or "snapshot" in status:
        return "metadata_only"
    if "partial" in status or "weight" in status:
        return "partial"
    if status == "invocable_now_muse_native_or_connected":
        return "host_required"
    if status == "public_api_no_key":
        return "public_read_required"
    if status in ("invocable_now", "invocable_now_activated_venv"):
        if inspect_entry(root,r)["runnable"]:
            return "eligible_local_smoke"
        return "claimed_unverified"
    if "connect" in status or "api_key" in status or "credential" in status:
        return "blocked_on_connect"
    return "unclassified_or_unavailable"


def doctor(root):
    if not available(root):
        return dict(status="ABSENT",rows=None, by_state=None, executed=0)
    states = Counter()
    kinds = Counter()
    with snapshot(root) as c:
        raw, unique = c.execute("SELECT count(*), count(DISTINCT idx) FROM records").fetchone()
        require(raw==unique and raw<=250000, "invalid index identity or size")
        count, unique = c.execute("SELECT count(*),count(DISTINCT idx) FROM invoke_registry").fetchone()
        require(count==unique and count<=raw, "duplicate or excessive registry")
        orphan = c.execute("SELECT count(*) FROM invoke_registry i LEFT JOIN records r ON r.idx=i.idx "
                           "WHERE r.idx IS NULL OR r.kind IN ('local','remote')").fetchone()[0]
        refs = c.execute("SELECT count(*) FROM records WHERE kind NOT IN ('local','remote')").fetchone()[0]
        for row in c.execute("SELECT * FROM invoke_registry"):
            r = dict(row)
            state = classification(root,r)
            states[state] += 1
            if state=="eligible_local_smoke":
                kinds[inspect_entry(root,r)["entrypoint"]["name"]] += 1
    require(sum(states.values())==count)
    return dict(status="CONSISTENT" if not orphan and count==refs else "REVIEW",
                catalog=raw, rows=count, references=refs, unmatched_or_bound=orphan,
                missing_references=refs-count+orphan, by_state=dict(sorted(states.items())),
                eligible_smoke_packages=len(kinds), executed=0)


def catalog(root, key, kind=None, limit=10, exact=False):
    if not available(root):
        return []
    require(0 < len(key) <= 256, "query length")
    if exact:
        if key.isascii() and key.isdecimal():
            require(len(key)<=18, "invalid index")
            clause, params = "r.idx=?", [int(key)]
        else:
            clause, params = "r.name=?", [key]
    else:
        clause = "(instr(lower(r.name),lower(?)) OR instr(lower(r.description),lower(?)) OR instr(lower(r.origin),lower(?)))"
        params = [key]*3
    if kind:
        clause += " AND r.kind=?"
        params.append(kind)
    with snapshot(root) as c:
        return [dict(r) for r in c.execute(
            "SELECT r.idx,r.kind,r.name,r.description,r.origin,r.status,"
            "f.class ref_class,f.installed_status,i.invoke_status "
            "FROM records r LEFT JOIN ref_install f ON f.idx=r.idx LEFT JOIN invoke_registry i ON i.idx=r.idx "
            "WHERE "+clause+" ORDER BY CASE r.kind WHEN 'local' THEN 0 WHEN 'remote' THEN 1 ELSE 2 END,r.idx LIMIT ?",
            params+[limit])]


def references(root):
    with snapshot(root) as c:
        return [dict(r) for r in c.execute("SELECT class,installed_status,count(*) n FROM ref_install GROUP BY class,installed_status")]


def listing(root, only_eligible, kind, limit):
    output = []
    if not available(root):
        return output
    with snapshot(root) as c:
        for row in c.execute("SELECT * FROM invoke_registry WHERE (? IS NULL OR kind=?) ORDER BY idx", (kind,kind)):
            r = dict(row)
            state = classification(root,r)
            if not only_eligible or state=="eligible_local_smoke":
                output.append(dict(idx=r["idx"], kind=r["kind"],name=r["name"],state=state))
            if len(output)>=limit:
                break
    return output
