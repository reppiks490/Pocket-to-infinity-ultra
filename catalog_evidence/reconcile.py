"""Reconcile Pocket's three independent ledgers, disclosing only aggregate evidence."""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import re
import sqlite3
import time
import unicodedata

from source import SQLITE_LIMIT, require, board_history

MAX_ROWS = 100_000
BOUND = {"local", "remote"}
KINDS = BOUND | {"tool", "skill", "plugin_lead", "plugin", "repository", "adapter",
                 "ecosystem", "frontier", "mcp", "model", "workflow", "recipe"}
DECLARED = {
    "invocable_now": "declared_active",
    "invocable_now_activated_venv": "activated_venv",
    "invocable_now_muse_native_or_connected": "native_or_connected",
    "public_api_no_key": "public_read",
}
# The board snapshot is a comparison point, never an assertion about this host.
BOARD = {"records": 9376, "local": 707, "remote": 293, "declared_active": 211,
         "activated_venv": 7, "native_or_connected": 676, "public_read": 60, "declared_total": 1954}
FIELDS = {
    "records": ("idx", "kind", "name"),
    "invoke_registry": ("idx", "kind", "name", "invoke_status", "blocker", "entrypoint"),
    "ref_install": ("idx", "installed_status"),
}
EXTRA = {"invoke_registry": ("installed_path", "download_status")}
MAX_TEXT = {"kind": 64, "name": 2048, "entrypoint": 512_000, "blocker": 8192,
            "installed_path": 4096}


def read_tables(raw):
    require(100 <= len(raw) <= SQLITE_LIMIT and raw.startswith(b"SQLite format 3\x00"), "invalid catalog")
    require(raw[18:20] == b"\x01\x01", "require a standalone rollback-mode SQLite image")
    pages = int.from_bytes(raw[28:32], "big")
    page_size = int.from_bytes(raw[16:18], "big")
    require(pages * (65536 if page_size == 1 else page_size) == len(raw), "inconsistent database length")
    with closing(sqlite3.connect(":memory:")) as db:
        require(hasattr(db, "deserialize"), "Python SQLite deserialize support required")
        db.deserialize(raw)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024 * 1024)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        deadline = time.monotonic() + 20
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 5000)
        schema = list(db.execute("SELECT type, name, sql FROM sqlite_schema LIMIT 513"))
        require(len(schema) <= 512 and not any(
            kind in ("trigger", "view") or kind == "table" and
            not re.match(r"\s*CREATE\s+TABLE\b", sql or "", re.I)
            for kind, _, sql in schema), "only ordinary tables are supported")
        tables = {row[1] for row in db.execute("PRAGMA table_list") if row[2] == "table"}
        require(set(FIELDS).issubset(tables), "missing registry tables")
        fields = {}
        for table, columns in FIELDS.items():
            info = db.execute(f'PRAGMA table_xinfo("{table}")').fetchall()
            available = {row[1] for row in info if row[6] == 0}
            require(set(columns) <= available, "missing or computed registry columns")
            fields[table] = list(columns) + [x for x in EXTRA.get(table, ()) if x in available]
        require(db.execute("PRAGMA quick_check(1)").fetchone() == ("ok",), "catalog integrity check failed")

        def access(action, table, column, schema_name, origin):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if (action == sqlite3.SQLITE_READ and schema_name == "main" and not origin
                    and column in fields.get(table, ())):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        db.set_authorizer(access)
        result = {}
        for table, columns in fields.items():
            rows = []
            db.row_factory = sqlite3.Row
            for record in db.execute(f'SELECT {",".join(columns)} FROM "{table}" LIMIT {MAX_ROWS+1}'):
                require(len(rows) < MAX_ROWS, "catalog row limit")
                row = dict(record)
                for key, val in row.items():
                    if key != "idx":
                        require(val is None or (type(val) is str and len(val) <= MAX_TEXT.get(key, 256)),
                                "invalid registry text")
                rows.append(row)
            result[table] = rows
        return result


def normalized(s):
    return unicodedata.normalize("NFKC", s or "").strip().casefold()


def by_key(rows):
    groups = defaultdict(list)
    invalid = 0
    for row in rows:
        if type(row["idx"]) is int and row["idx"] > 0:
            groups[row["idx"]].append(row)
        else:
            invalid += 1
    return groups, {"rows": len(rows), "distinct_valid_ids": len(groups), "invalid_id_rows": invalid,
                    "duplicate_ids": sum(len(v) > 1 for v in groups.values()),
                    "duplicate_surplus_rows": sum(len(v) - 1 for v in groups.values())}


def policy_hold(row):
    if row["idx"] in {7879, 7887}:
        return True
    return any(word in normalized(row.get(field)) for field in ("name", "installed_path", "entrypoint")
               for word in ("evilginx2", "mlfinlab"))


def bucket(status):
    if status in DECLARED:
        return DECLARED[status]
    if status in {"vetted_data_only_clean", "vetted_data_only_suspicious"}:
        return "vetted_data_only"
    if status == "injection_flagged_do_not_load":
        return "do_not_load"
    if status in {"metadata_only_no_source_repo", "metadata_only_no_real_thing", "vetted_metadata_only"}:
        return "metadata_only"
    if status == "partial_weights_excluded":
        return "partial_weights"
    if status == "blocked_download_failed":
        return "download_failure"
    if status == "chatgpt_directory_only_platform_account":
        return "platform_account_only"
    if status == "no_real_implementation_found":
        return "no_implementation"
    if status in {"known_oss_package_or_mcp_server_downloadable", "downloadable_package"}:
        return "downloadable_reference"
    if status in {"matches_tool_gateway", "matches_downloaded_repo_or_workflow"}:
        return "possible_match"
    if "quarantin" in (status or ""):
        return "quarantined"
    if any(key in (status or "") for key in ("after_connect", "api_key", "need_key", "requires_key")):
        return "blocked_on_connection"
    return "other_or_unrecognized"


def evidence_kind(row, signals):
    """Inspect JSON structure only. Never return or follow a path found here."""
    raw = row["entrypoint"]
    if not raw:
        return "none"
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return "malformed"
    entries = obj if type(obj) is list else [obj]
    if any(type(entry) is not dict for entry in entries):
        return "malformed"
    venv = [entry for entry in entries if entry.get("type") in ("activated_venv", "python_venv")]
    if len(venv) > 1:
        return "ambiguous_venv"
    if not venv:
        return "other" if entries else "none"
    entry = venv[0]
    python = entry.get("python") or entry.get("venv_python")
    smoke = entry.get("smoke") or entry.get("script")
    if not all(type(x) is str and x and len(x) <= 4096 for x in (python, smoke)):
        return "incomplete_venv"
    signals.add((python, smoke))
    return "venv_metadata"


def reconcile(tables, review_ids=False):
    groups, counts = {}, {}
    for key in FIELDS:
        groups[key], counts[key] = by_key(tables[key])
    records, inv, installs = [groups[t] for t in FIELDS]
    kinds, statuses = Counter(), Counter()
    discrepancies = Counter()
    shapes, distinct_pairs = Counter(), set()
    active_blockers = Counter()
    note_states = Counter()
    review_samples = defaultdict(list)

    def review(group, idx):
        if review_ids and 0 < idx <= 2147483647 and len(review_samples[group]) < 100:
            review_samples[group].append(idx)
    names = Counter()
    raw_states = Counter(bucket(r["invoke_status"]) for r in tables["invoke_registry"])
    policy = Counter()
    ambiguous = 0
    missing = 0
    refs = 0
    bound_ids = set()
    for idx in sorted(records):
        rows = records[idx]
        if len(rows) != 1:
            ambiguous += 1
            review("ambiguous_record", idx)
            continue
        r = rows[0]
        kind, name = r["kind"], r["name"]
        if not normalized(name) or not normalized(kind):
            discrepancies["blank_identity"] += 1
            continue
        kinds[kind if kind in KINDS else "other"] += 1
        names[normalized(name)] += 1
        if kind in BOUND:
            bound_ids.add(idx)
            continue
        refs += 1
        if idx not in installs:
            discrepancies["reference_without_install_row"] += 1
        if idx not in inv:
            missing += 1
            review("missing_registry", idx)
            continue
        if len(inv[idx]) != 1:
            discrepancies["ambiguous_invocation"] += 1
            review("ambiguous_registry", idx)
            continue
        row = inv[idx][0]
        if row["name"] != name or row["kind"] != kind:
            discrepancies["registry_identity_disagrees"] += 1
            review("identity_disagrees", idx)
            continue
        status = row["invoke_status"]
        state = bucket(status)
        statuses[state] += 1
        if policy_hold(row):
            policy["policy_held"] += 1
            if status in DECLARED:
                policy["policy_held_declared_invocable"] += 1
                review("policy_held_declaration", idx)
        if status in DECLARED:
            text = normalized(row["blocker"])
            if text:
                active_blockers["nonempty_notes"] += 1
                note_states[state] += 1
                if any(term in text for term in ("quarantin", "do not load", "not activated",
                                                 "pending vet", "hard block", "download failed",
                                                 "activation pending", "not installed", "not invocable",
                                                 "missing credential", "pending approval")):
                    active_blockers["conflicting_language_review"] += 1
                    review("conflicting_language", idx)
            if row.get("download_status") == "download_failed":
                active_blockers["failed_download_review"] += 1
                review("failed_download", idx)
        if state in {"declared_active", "activated_venv"}:
            shape = evidence_kind(row, distinct_pairs)
            shapes[shape] += 1
            if shape != "venv_metadata":
                review("active_without_unique_venv_pair", idx)
        if state in {"quarantined", "blocked_on_connection", "download_failure"} and not normalized(row["blocker"]):
            discrepancies["blocked_without_reason"] += 1
            review("blocked_without_reason", idx)

    discrepancies.update({
        "ambiguous_record_ids": ambiguous,
        "references_without_invocation": missing,
        "orphan_invocation_ids": len(inv.keys() - records.keys()),
        "orphan_install_ids": len(installs.keys() - records.keys()),
        "invocation_for_bound_id": len(bound_ids.intersection(inv)),
        "install_for_bound_id": len(bound_ids.intersection(installs)),
    })
    # Compute multiplication pressure without ever materializing a many-to-many join.
    extra = sum(len(rows) * (max(1, len(inv.get(idx, ()))) * max(1, len(installs.get(idx, ()))) - 1)
                for idx, rows in records.items())
    discrepancies["extra_search_rows_if_joined"] = extra
    components = {key: statuses[key] for key in DECLARED.values()}
    components.update(local=kinds["local"], remote=kinds["remote"])
    structural = (any(t["invalid_id_rows"] or t["duplicate_ids"] for t in counts.values()) or
                  any(n for k, n in discrepancies.items() if k not in {
                      "reference_without_install_row", "blocked_without_reason", "install_for_bound_id"}))
    matched_total = sum(components.values())
    comparison = {**components, "records": len(tables["records"]), "declared_total": matched_total}
    history = board_history()
    expected_ids = set(map(int, history["frontier_wave_2"]["directory_keys"]))
    frontier_ids = {i for i in expected_ids if i in records and len(records[i]) == 1
                    and records[i][0]["kind"] == "frontier"}
    flips = history["u2"]["reported_flips"]
    delta = None if structural else {key: comparison[key] - value for key, value in BOARD.items()}
    expected_delta = {k: 0 for k in BOARD}
    expected_delta.update(records=-len(expected_ids), declared_active=-flips, declared_total=-flips)
    historical = {"frontier_wave_2_ids_checked": len(expected_ids), "frontier_wave_2_ids_present": len(frontier_ids),
                  "frontier_wave_2_ids_with_different_kind_or_ambiguous": len(records.keys() & expected_ids) - len(frontier_ids),
                  "u2_reported_flips": flips,
                  "counts_consistent_with_pre_wave_state": delta == expected_delta and not (records.keys() & expected_ids),
                  "u2_row_identities_proven": False}
    return {
        "format": "pocket.catalog-evidence/1", "tables": counts,
        "identity_status": "review" if structural else "reconciled",
        "observed": {"record_kinds": dict(kinds), "unambiguous_references": refs,
                     "registry_status_by_row": dict(raw_states), "matched_reference_status": dict(statuses),
                     "matched_invocable_components": components,
                     "declared_total": None if structural else matched_total,
                     "repeated_normalized_names": sum(n > 1 for n in names.values()),
                     "rows_with_repeated_name": sum(n for n in names.values() if n > 1)},
        "review": {"identity_and_coverage": dict(discrepancies), "policy": dict(policy),
                   "notes_on_declared_records": dict(active_blockers), "notes_by_active_category": dict(note_states),
                   **({"review_ids_first_100_per_category": dict(review_samples)} if review_ids else {})},
        "health_metadata": {"shapes": dict(shapes), "distinct_venv_pairs": len(distinct_pairs)},
        "board_comparison": {"expected": BOARD, "delta": delta, "historical": historical},
        "execution": {"dispatched": 0, "verified_executable_count": None, "activations": 0,
                      "registry_changes": 0, "trading_authorized": False}}


def audit(raw, source, review_ids=False):
    result = reconcile(read_tables(raw), review_ids)
    result["source"] = {**source, "catalog_bytes": len(raw),
                        "catalog_sha256": hashlib.sha256(raw).hexdigest()}
    return result
