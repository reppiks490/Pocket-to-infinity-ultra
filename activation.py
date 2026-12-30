"""Inspect existing Wave 1/U1 smoke records without executing registry-supplied commands."""

ACTIVE = {"invocable_now", "invocable_now_activated_venv"}
HOST = {"invocable_now_muse_native_or_connected", "public_api_no_key"}
DENIED = {"evilginx2", "mlfinlab"}


def blocked(rec):
    fields = [str(rec.get(k, "")).lower() for k in ("name", "installed_path", "entrypoint")]
    return rec.get("idx") in (7879, 7887) or any(word in s for s in fields for word in DENIED)


def category(rec):
    status = rec.get("invoke_status") or ""
    if blocked(rec):
        return "policy_blocked"
    if status in ACTIVE:
        return "declared_active"
    if status in HOST:
        return "host_or_public"
    if "quarantin" in status:
        return "quarantined"
    if "metadata" in status or "snapshot" in status:
        return "metadata_only"
    if "connect" in status or "key" in status:
        return "blocked_on_connect"
    return "other_or_unknown"
