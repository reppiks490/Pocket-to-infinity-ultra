"""Read-only reconciliation of the pinned ULTRA reports. No executable plans."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat

_U1 = "ultra/REPORT-PHASE1-U1.md"
_U2 = "reports/REPORT-ACTIVATION-WAVE-U2.md"
_GATEWAYS = "ultra/phase2-gateway-unlocks.md"
_FRONTIER = "ultra/phase3-frontier-top50.md"
_PINS = {
    "ultra/phase3-frontier-wave2.md": "a0069fc289e300fcfba2759d3e6d5205d3bcfad2ac709797370fcb8165c64da8",
    "ultra/wave-u2-laneA.json": "3ec9b631b75c8135360b410a8ec60a292898e3ce3cf10e7b0ccedd773cf1916b",
    "ultra/wave-u2-laneB.json": "fe86084fd5f9db83a7319073084fba89bbe37daed2a91a6d23cf799893db46a4",
    "ultra/wave-u2-laneC.json": "314583379112a329fd0098115b3c9491cf84358b341b3b547efa745dd9f389ac",

    _U1: "65d1461302077cf59d3ca323160f06d13e9b8d4037942b181684c40d953e9bb8",
    _U2: "b0a9330260ef7698676e668ac227c5ab5f7bb4ae899c475874702f6cc15835a3",
    _GATEWAYS: "c80d23654418fb6a6afa4443f51056ccfb0129caef5f9ac17621f033aacb4d78",
    _FRONTIER: "4fee0f2b5240a506165c9d2f341ef536bdd5b61a937c426f57c36efb2250f463",
}
_REPO = r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*"
_MIN_FREE = 40 * 1024**3


def _check(condition):
    if not condition:
        raise ValueError("invalid snapshot")


def _read(root, name):
    file = root / name
    _check(file.resolve(strict=True) == file)
    info = file.lstat()
    _check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 65536)
    # Check identity again after opening, before reading. Never parse unpinned text.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(file, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
        opened = os.fstat(stream.fileno())
        _check(os.path.samestat(info, opened) and opened.st_nlink == 1)
        data = stream.read(65537)
    _check(hashlib.sha256(data).hexdigest() == _PINS[name])
    return data.decode("utf-8")


def _rows(doc):
    for line in doc.splitlines():
        if line.startswith("| ") and line.endswith("|"):
            yield [field.strip() for field in line[1:-1].split("|")]


def _license(label):
    label = label.removesuffix(" (from LICENSE file)")
    if label in {"MIT", "Apache-2.0", "BSD-3-Clause"}:
        return dict(reported_license=label, license_gate="verify_before_reuse")
    if label in {"AGPL-3.0", "GPL-3.0"}:
        return dict(reported_license=label, license_gate="copyleft_study_only")
    _check(label in {"NOASSERTION", "unverified*", "present_unclassified — verify LICENSE first"})
    return dict(reported_license=None, license_gate="unverified_hold")


def _frontier(doc):
    downloads = {}
    pattern = (rf"^- ({_REPO}) — (\d+) MB, ([^,]+), head " + r"\x60([0-9a-f]{12})\x60,"
               r" manifest [^,]+, vet shell=(\d+) eval=(\d+) network=(\d+) cred=(\d+) hooks=(\d+)$")
    for repo, mb, label, rev, *flags in re.findall(pattern, doc, re.MULTILINE):
        _check(repo not in downloads)
        downloads[repo] = dict(reported_mb=int(mb), head_prefix=rev,
                               vet_flags=dict(zip(("shell", "eval", "network", "credential", "hooks"),
                                                  map(int, flags))), **_license(label))
    _check(len(downloads) == 20)
    rows = {}
    for fields in _rows(doc):
        if not fields[0].isdigit():
            continue
        rank, link, _, label, category, score, _, status, _ = fields
        repo = re.fullmatch(rf"\[({_REPO})\]\(https://github.com/\1\)", link)[1]
        _check(int(rank) == len(rows) + 1 and 0 <= int(score) <= 100 and repo not in rows)
        _check(re.fullmatch(r"[a-z0-9-]+", category))
        cloned = repo in downloads
        _check(status == ("NEW; wave-cloned quarantined" if cloned else "NEW vs Pocket 9,326"))
        item = dict(rank=int(rank), repo=repo, category=category, score=int(score),
                    reported_downloaded=cloned, pending_u2=False, **_license(label))
        if cloned:
            _check(item["reported_license"] == downloads[repo]["reported_license"])
            item.update(downloads[repo])
        rows[repo] = item
    _check(len({name.casefold() for name in rows}) == 50 and downloads.keys() <= rows.keys())
    return rows


def _activation(doc, frontier, u1):
    prior = {int(r[0]): r[4:] for r in _rows(u1) if r[0].isdigit()}
    batch, names, indices, ranks = [], set(), set(), []
    for fields in _rows(doc):
        if fields[0] in {"Rank", "Repo"}:
            continue
        holds = ["fresh_batch_approval", "static_review", "verify_license", "isolated_offline_smoke"]
        if fields[0].isdigit():
            rank, repo, package, label, records, _ = fields
            rank = int(rank)
            _check(re.fullmatch(_REPO, repo) and re.fullmatch("[a-z0-9-]+", package))
            _check(repo not in frontier and 1 <= rank <= 255)
            if rank <= 30:
                _check(prior[rank] == ["github.com/" + repo, ""])
            ranks.append(rank)
            count, first = records.split(" / ")
            row = dict(source="phase1", rank=rank, package=package, reported_records=int(count),
                       first_index=int(first.split(",")[0].rstrip("…")), **_license(label))
            if package == "mem0ai":
                holds.append("wheel_only")
        else:
            repo, idx, label, flags, _ = fields
            f = frontier[repo]
            _check(f["reported_downloaded"] and 9327 <= int(idx) <= 9346)
            _check(label == f["reported_license"] and list(map(int, flags.split("/"))) ==
                   list(f["vet_flags"].values()))
            indices.add(int(idx))
            f["pending_u2"] = True
            row = dict(source="phase3", rank=f["rank"], index=int(idx), vet_flags=f["vet_flags"],
                       **_license(label))
            if repo == "google-research/timesfm":
                holds.append("weights_size_and_terms_review")
            if repo == "barter-rs/barter-rs":
                holds.append("no_forced_build")
        _check(repo.casefold() not in names)
        names.add(repo.casefold())
        batch.append(dict(repo=repo, status="pending_explicit_approval", gates=holds, **row))
    _check(len(indices) == 5 and len(batch) == 20 and ranks == sorted(set(ranks)) and len(ranks) == 15)
    return dict(pending_explicit_approval=len(batch), phase1_count=len(ranks), phase3_count=len(indices),
                phase1_reported_records=sum(i.get("reported_records", 0) for i in batch),
                activated_here=0, items=batch)


def _gateways(doc):
    picks = ["FMP", "FactorWeave", "Massive / Polygon", "Firecrawl key"]
    candidates = []
    for fields in _rows(doc.split("## Free-key queue")[1].split("\n## ")[0]):
        if fields[0] not in {"1", "2", "3", "4"}:
            continue
        rank = int(fields[0])
        m = re.fullmatch(r"\*\*([^*]+)\*\* \((\d+)(?: remaining)?\)", fields[1])
        _check(rank == len(candidates) + 1 and m[1] == picks[rank-1])
        candidates.append(dict(rank=rank, gateway=picks[rank-1], potential_tools=int(m[2]),
                               status="requires_owner_setup_and_entitlement_check"))
    _check([i["potential_tools"] for i in candidates] == [28, 14, 4, 41])
    historical = {r[0]: int(r[1].split("/")[0]) for r in _rows(doc)
                  if r[0] in {"CoinGecko", "Firecrawl", "Scite"} and re.match(r"\d+/", r[1])}
    _check(sum(historical.values()) == 13)
    return dict(reported_keyless=historical, potential_tools=sum(i["potential_tools"] for i in candidates),
                verified_here=0, free_key_priorities=candidates)


def _outcomes(docs, rows, batch):
    # Reports are historical observations. No local permission follows from these flags.
    _check("17/20 artifacts PASS, registry flipped 107 records" in docs[_U2])
    states = {"google-research/timesfm": "weights_hold", "barter-rs/barter-rs": "study_only"}
    for lane in "ABC":
        for row in json.loads(docs[f"ultra/wave-u2-lane{lane}.json"]):
            key = row["artifact"].casefold()
            _check(key not in states and row["status"] in ("pass", "fail"))
            states[key] = "reported_" + row["status"]
    _check(len(states)==20)
    flips = 0
    for item in batch["items"]:
        state = states.pop(item["repo"].casefold())
        item["status"] = state
        if state == "reported_pass":
            flips += item.get("reported_records", 1)
        if item["repo"] in rows:
            rows[item["repo"]].update(pending_u2=False, u2_outcome=state)
    _check(not states and flips == 107 and sum(i["status"]=="reported_pass" for i in batch["items"])==17)
    batch.update(pending_explicit_approval=0, reported_pass=17, reported_registry_flips=flips,
                 reported_failed=1, owner_hold=1, study_only=1, dispatches_here=0)
    idx = 9347
    for record in _rows(docs["ultra/phase3-frontier-wave2.md"]):
        if not record[0].isdigit():
            continue
        num, rank, name, _, label, _, revision, flags = record
        r = rows[name]
        _check(int(num)==idx and int(rank)==r["rank"] and not r["reported_downloaded"])
        if label.startswith(("BSL-1.1", "NO LICENSE")):
            license_info = dict(reported_license="BSL-1.1" if label.startswith("BSL") else None,
                                license_gate="study_only")
        else:
            license_info = _license(label)
        r.update(reported_downloaded=True, wave=2, index=idx, head_prefix=revision.strip(chr(96)),
                 **license_info)
        idx += 1
    _check(idx == 9377 and all(r["reported_downloaded"] for r in rows.values()))


def report(root: Path) -> dict:
    """Return fixed-schema diagnostics. ok means reports agree, never that execution is allowed."""
    disk = dict(free_bytes=None, review_at_or_below_bytes=_MIN_FREE, stop_for_review=True,
                growth_review_bytes=50_000_000_000, cumulative_growth_bytes=None)
    base = dict(ok=False, mode="offline_snapshot", disk=disk, policy=dict(
        activation_allowed=False, downloads_allowed=False, writes_allowed=False,
        trading_allowed=False, provider_calls_allowed=False, credentials_read=False,
        stop_provider_on_429=True, weights_owner_review_above_bytes=10_000_000_000,
        live_inventory_checked=False, license_grants_verified=False))
    try:
        root = Path(root).absolute()
        _check(root.resolve(strict=True) == root and root.is_dir())
        free = shutil.disk_usage(root).free
        _check(isinstance(free, int) and free >= 0)
        disk.update(free_bytes=free, stop_for_review=free <= _MIN_FREE)
    except (OSError, RuntimeError, TypeError, ValueError):
        return dict(base, error="root_or_disk_unavailable")
    try:
        docs = {name: _read(root, name) for name in _PINS}
        rows = _frontier(docs[_FRONTIER])
        batch = _activation(docs[_U2], rows, docs[_U1])
        gateways = _gateways(docs[_GATEWAYS])
        u1 = docs[_U1]
        _check("255 unique artifacts ranked (3,225 registry records" in u1 and
               "25/25 PASS, 26 artifacts / 103 records" in u1 and "weights-blocked 15" in u1)
        phase1 = dict(reported_ranked_artifacts=255, reported_records=3225, reported_weights_blocked=15,
                      reported_u1_packages_passed=25, reported_u1_artifacts=26, reported_u1_records=103,
                      exclusions={"mlfinlab": "proprietary_owner_decision", "evilginx2": "never_activate",
                                  "semgrep": "copyleft_study_only", "crewai": "unverified_hold",
                                  "phoenix": "unverified_hold"})
        _outcomes(docs, rows, batch)
        remaining = [r for r in rows.values() if not r["reported_downloaded"]]
        phase3 = dict(ranked=len(rows), reported_quarantined=47, reported_downloaded=50, reported_pass=3,
                      outside_downloaded_wave=len(remaining),
                      remaining_by_license_gate={gate: sum(r["license_gate"] == gate for r in remaining)
                                                 for gate in ("verify_before_reuse", "unverified_hold",
                                                              "copyleft_study_only")},
                      items=list(rows.values()))
        return dict(base, ok=True, snapshot_date="2026-12-29", sources_sha256=dict(_PINS),
                    phase1=phase1, phase2=gateways, phase3=phase3, u2=batch)
    except (OSError, RuntimeError, TypeError, ValueError, IndexError, KeyError):
        return dict(base, error="snapshot_missing_changed_or_invalid")
