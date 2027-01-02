"""A local test inbox with durable acceptance and receipt reconciliation."""
from .store import digest, ensure, key, stamp


def deliver(store, q):
    """Accept the exact approved run once. The destination is a local label only."""
    lost = q.get("simulate_timeout", False)
    ensure(type(lost) is bool, "Use a boolean timeout flag.")
    db = store.db
    with db:
        # Serialize approval checks and acceptance across concurrent UI/CLI calls.
        db.execute("BEGIN IMMEDIATE")
        run = store.get(q["id"])
        fingerprint = digest([run["checksum"], q["destination"], q["audience"], q["cost"]])
        ensure(run["id"] == q["id"] and fingerprint == q["fingerprint"],
               "Handoff changed. Review again before local delivery.")
        approved = db.execute("SELECT 1 FROM approvals WHERE run=? AND fingerprint=? AND status=?",
                              (run["id"], fingerprint, "reviewed locally")).fetchone()
        ensure(approved, "Record approval for this handoff first.")
        db.execute("""CREATE TABLE IF NOT EXISTS local_inbox(
            fingerprint TEXT PRIMARY KEY, receipt TEXT UNIQUE NOT NULL,
            run_id TEXT NOT NULL, checksum TEXT NOT NULL, created TEXT NOT NULL)""")
        receipt = key()
        accepted = db.execute("INSERT INTO local_inbox VALUES(?,?,?,?,?) ON CONFLICT(fingerprint) DO NOTHING",
                              (fingerprint, receipt, run["id"], run["checksum"], stamp())).rowcount == 1
        if accepted:
            store.event("local_delivery", run["id"], {"receipt": receipt, "fingerprint": fingerprint})

    # The inbox has committed. A dropped reply or repeated request must recover
    # the original receipt from durable state without reissuing the delivery.
    if lost or not accepted:
        row = db.execute("SELECT receipt FROM local_inbox WHERE fingerprint=? AND run_id=? AND checksum=?",
                         (fingerprint, run["id"], run["checksum"])).fetchone()
        ensure(row, "Local delivery status is unknown. Check the inbox before retrying.")
        receipt = row["receipt"]
    return {"receipt": receipt, "duplicate": not accepted, "reconciled": lost or not accepted,
            "sent": False, "local_only": True, "run_id": run["id"]}
