#!/usr/bin/env python3
"""Verify an extracted Pocket release and stage proposed changes outside both trees.

Use a trusted, freshly extracted release on a POSIX filesystem. Keep both trees
stationary while comparing. Only report.json completes a stage. Never apply a
whole review directory without comparing the recipient hashes and reviewing
the files, especially the combined candidates in merged-review/.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, redirect_stdout
from difflib import SequenceMatcher
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import stat
import unicodedata
import zipfile


RELEASE = Path(__file__).resolve().parents[2]
BASELINE = 'baseline/source-720-sanitized.zip'
TEMPLATE = '.openai/hosting.example.json'
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_MERGE = 512 * 1024
MAX_LINES = 4096
MAX_PAIRS = 4_000_000
MAX_TOTAL_PAIRS = 24_000_000
MAX_HUNKS = 128
DIR_FLAGS = os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0)
BINARY = frozenset("""
.bin .bmp .bz2 .docx .exe .gif .gz .ico .jpeg .jpg .otf .pdf .png .pptx .pyc
.pyz .so .tar .tgz .ttf .wasm .webp .woff .woff2 .xlsx .xz .zip
""".split())
HOST_ID = rb'appgprj_(?!0{32}\b)[a-z0-9]{10,}'
PRIVATE_LITERAL = re.compile(
    HOST_ID + rb'|-----BEGIN [A-Z ]*PRIVATE KEY-----|'
    rb'(?:password|api[_-]?key|access[_-]?token|client[_-]?secret|authorization)'
    rb"""["']?\s*[:=]\s*["'][^"'\r\n]+["']""", re.I)


class Review(Exception):
    """A fixed reason for withholding one file. Never include file contents."""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified_inputs(root):
    """Use the release verifier, including checksums, tree hashes and replay."""
    verifier = root / 'VERIFY.py'
    require(verifier.is_file() and not verifier.is_symlink() and (root / 'HANDOFF.md').is_file(),
            'Run from a complete extracted release.')
    helpers = runpy.run_path(str(verifier))
    require(helpers['BASE'] == root, 'Unexpected verifier root.')
    output = io.StringIO()
    with redirect_stdout(output):
        changes, overlay = helpers['verify']()
    status = json.loads(output.getvalue())
    require(status.get('verified') is True and status.get('replayed') is True, 'Verification failed.')
    base = helpers['checked_zip'](root / BASELINE)
    return changes, overlay, base, status['commit']


def folded(part):
    return unicodedata.normalize('NFC', part).casefold().rstrip(' .')


def check_inputs(changes, overlay, base):
    """Reject unsafe paths and ambiguous directory spellings before any output."""
    require(changes.keys() == overlay.keys(), 'Unexpected overlay members.')
    seen = {}
    for name, item in changes.items():
        path = PurePosixPath(name)
        require(path.parts and str(path) == name and not path.is_absolute()
                and not re.search(r'[\\:\x00-\x1f\x7f]', name), 'Invalid relative name.')
        key = ()
        for i, part in enumerate(path.parts):
            label = folded(part)
            require(label and part == part.rstrip(' .') and label not in {'.git', '.env', '.ssh', '.gnupg'}
                    and not label.startswith('.env.') and (label != '.openai' or name == TEMPLATE),
                    'Private or unsafe path in changes.')
            key += (label,)
            entry = (part, i == len(path.parts)-1)
            require(seen.setdefault(key, entry) == entry, 'Ambiguous overlay paths.')
        require(item['sanitized_before'] == (digest(base[name]) if name in base else None)
                and item['after'] == digest(overlay[name]), 'Change hashes differ from verified content.')
        for pin in (item['before'], item.get('prior_forward')):
            require(pin is None or re.fullmatch('[0-9a-f]{64}', pin), 'Invalid reference hash.')


def absolute(path):
    path = Path(path)
    require('..' not in path.parts, 'Use a direct path without parent traversal.')
    path = path.absolute()
    return Path('/', *path.parts[1:]) if path.anchor == '//' else path


def check_locations(target, stage, release):
    require(os.name == 'posix' and hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'O_DIRECTORY')
            and all(f in os.supports_dir_fd for f in (os.open, os.mkdir, os.stat))
            and os.scandir in os.supports_fd, 'This merge helper needs POSIX no-follow directory operations.')
    target, stage, release = (Path('/', *(folded(s) for s in p.parts[1:]))
                              for p in (target, stage, release))
    for a, b in ((target, release), (target, stage), (stage, release)):
        require(not a.is_relative_to(b) and not b.is_relative_to(a),
                'Use three separate trees for the recipient, release and fresh stage.')


@contextmanager
def directory(root, parts, create=False):
    """Walk one directory descriptor at a time. Never resolve a link."""
    fd = os.dup(root)
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def open_root(path):
    fd = os.open(path.anchor, DIR_FLAGS)
    try:
        with directory(fd, path.parts[1:]) as result:
            yield result
    finally:
        os.close(fd)


def exact_entry(fd, part, budget=None):
    """Check only spelling, never read contents of neighboring files."""
    wanted = folded(part)
    found = False
    with os.scandir(fd) as entries:
        for i, entry in enumerate(entries):
            if budget is not None:
                budget['entries'] -= 1
                if budget['entries'] < 0:
                    raise Review('directory-scan-limit')
            if i >= 100_000:
                raise Review('directory-too-large')
            if folded(entry.name) == wanted:
                if entry.name != part or found:
                    raise Review('path-collision')
                found = True
    return found


def identity(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_nlink)


def read_recipient(root, parts, budget):
    """None denotes an observed absence. A failed lookup never counts as absent."""
    fd = os.dup(root)
    try:
        for i, part in enumerate(parts):
            if not exact_entry(fd, part, budget):
                return None
            info = os.stat(part, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISLNK(info.st_mode):
                raise Review('symlink')
            if i+1 < len(parts):
                if not stat.S_ISDIR(info.st_mode):
                    raise Review('path-collision')
                child = os.open(part, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = child
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise Review('not-a-single-regular-file')
            if info.st_size > min(MAX_FILE, budget['bytes']):
                raise Review('inspection-limit')
            budget['bytes'] -= info.st_size
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(part, flags, dir_fd=fd), 'rb') as stream:
                if identity(info) != identity(os.fstat(stream.fileno())):
                    raise Review('changed-during-read')
                data = stream.read(info.st_size+1)
                if len(data) != info.st_size or identity(info) != identity(os.fstat(stream.fileno())):
                    raise Review('changed-during-read')
            return data
    except OSError:
        raise Review('unreadable-or-changing') from None
    finally:
        os.close(fd)


def check_text(data):
    if len(data) > MAX_FILE:
        raise Review('inspection-limit')
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        raise Review('binary-or-non-utf8') from None
    if re.search(rb'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', data):
        raise Review('binary-or-non-utf8')


def edits(base, branch):
    """Express edits in the original coordinates, refusing ambiguous alignments."""
    def hunks(a, b):
        return [(i, j, b[k:l]) for op, i, j, k, l in
                SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != 'equal']

    forward = hunks(base, branch)
    if len(forward) > MAX_HUNKS:
        raise Review('too-many-hunks')
    n = len(base)
    # A pure insertion or deletion can slide past repeated neighbors even
    # when the longest matching block is the same in both directions.
    for i, j, body in forward:
        if i == j or not body:
            moved = body if body else base[i:j]
            if (i > 0 and base[i-1] == moved[-1]) or (j < n and base[j] == moved[0]):
                raise Review('ambiguous-line-alignment')
    backward = hunks(base[::-1], branch[::-1])
    if forward != [(n-j, n-i, body[::-1]) for i, j, body in reversed(backward)]:
        raise Review('ambiguous-line-alignment')
    return forward


def combine(base, recipient, incoming, budget):
    """Merge only changes separated by an untouched line in the verified base."""
    if max(map(len, (base, recipient, incoming))) > MAX_MERGE:
        raise Review('merge-size-limit')
    lines = []
    for data in (base, recipient, incoming):
        check_text(data)
        if PRIVATE_LITERAL.search(data):
            raise Review('sensitive-literal')
        if b'\r' in data.replace(b'\r\n', b''):
            raise Review('unsupported-line-endings')
        if data.count(b'\n') > MAX_LINES:
            raise Review('line-count-limit')
        lines.append(data.splitlines(keepends=True))
    original, ours, theirs = lines
    cost = len(original) * (len(ours)+len(theirs))
    if cost > min(MAX_PAIRS, budget['pairs']):
        raise Review('comparison-limit')
    budget['pairs'] -= cost
    own, new = edits(original, ours), edits(original, theirs)
    if not own or not new:
        raise Review('no-independent-edits')
    if any(i <= end and start <= j for i, j, _ in own for start, end, _ in new):
        raise Review('overlapping-or-touching-edits')
    # Apply only incoming replacements to a byte-preserving copy of the
    # recipient lines. Reverse order keeps all earlier offsets stationary.
    candidate = ours.copy()
    for start, end, body in reversed(new):
        shift = sum(len(repl) - (j-i) for i, j, repl in own if j < start)
        if candidate[start+shift:end+shift] != original[start:end]:
            raise Review('context-mismatch')
        candidate[start+shift:end+shift] = body
    merged = b''.join(candidate)
    if PRIVATE_LITERAL.search(merged):
        raise Review('sensitive-literal')
    return merged, len(own), len(new)


def classify(root, name, item, base, incoming, budget):
    record = dict(path=name, decision='manual', recipient_sha256=None, candidate_sha256=None,
                  before_sha256=item['before'], sanitized_base_sha256=item['sanitized_before'],
                  prior_forward_sha256=item.get('prior_forward'), release_sha256=item['after'])
    try:
        local = read_recipient(root, name.split('/'), budget)
        if local is not None:
            record['recipient_sha256'] = digest(local)
            if local == incoming:
                record.update(decision='already-current', reason='matches-release')
                return record, None
        if PurePosixPath(name).suffix.lower() in BINARY:
            raise Review('binary-or-non-utf8')
        check_text(incoming)
        if re.search(HOST_ID, incoming, re.I):
            raise Review('sensitive-literal')
        if name == TEMPLATE:
            try:
                template = json.loads(incoming)
            except (ValueError, RecursionError):
                raise Review('invalid-hosting-template') from None
            if not isinstance(template, dict) or template.get('project_id') != 'appgprj_' + '0'*32:
                raise Review('nonempty-hosting-template')
        if local is None:
            if item['before'] or item['sanitized_before'] or item.get('prior_forward'):
                raise Review('tracked-path-missing')
            record.update(decision='pending-addition', reason='new-path')
            return record, incoming
        check_text(local)
        if record['recipient_sha256'] in (item['before'], item['sanitized_before'], item.get('prior_forward')):
            record.update(decision='ready', reason='known-starting-bytes')
            return record, incoming
        if base is None:
            raise Review('both-added')
        if name == TEMPLATE or item['before'] != item['sanitized_before']:
            raise Review('different-or-private-base')
        merged, own, new = combine(base, local, incoming, budget)
        record.update(decision='merged-review', reason='disjoint-line-edits',
                      recipient_hunks=own, incoming_hunks=new)
        return record, merged
    except Review as exc:
        record['reason'] = str(exc)
        return record, None


def write_new(root, name, data):
    parts = name.split('/')
    with directory(root, parts[:-1], create=True) as fd:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        with os.fdopen(os.open(parts[-1], flags, 0o600, dir_fd=fd), 'wb') as stream:
            stream.write(data)


def stage_changes(target, stage, changes, overlay, baseline, commit, release=RELEASE):
    target, stage, release = map(absolute, (target, stage, release))
    check_locations(target, stage, release)
    check_inputs(changes, overlay, baseline)
    budget = dict(bytes=MAX_TOTAL, pairs=MAX_TOTAL_PAIRS, entries=2_000_000)
    with open_root(target) as root, open_root(stage.parent) as parent:
        require(not exact_entry(parent, stage.name), 'Stage already exists.')
        plans = [classify(root, name, changes[name], baseline.get(name), overlay[name], budget)
                 for name in sorted(changes)]
        # A directory full of missing paths may be the wrong checkout. Never
        # infer that those paths are safe additions from absence alone.
        recognized = any(r['decision'] in ('ready', 'already-current') and r['recipient_sha256'] != digest(b'')
                         for r, _ in plans)
        counts = {key: 0 for key in ('ready', 'merged-review', 'already-current', 'manual')}
        report = dict(format='pocket-stage-review-v1', commit=commit, recognized=recognized, counts=counts,
                      instructions='Review all candidates and recheck recipient hashes before applying any changes.',
                      files=[])
        os.mkdir(stage.name, 0o700, dir_fd=parent)
        with directory(parent, [stage.name]) as dest:
            for folder in ('ready', 'merged-review'):
                os.mkdir(folder, 0o700, dir_fd=dest)
            for record, data in plans:
                if record['decision'] == 'pending-addition':
                    if recognized:
                        record['decision'] = 'ready'
                    else:
                        record.update(decision='manual', reason='unrecognized-recipient')
                        data = None
                if data is not None:
                    write_new(dest, record['decision']+'/'+record['path'], data)
                    record['candidate_sha256'] = digest(data)
                counts[record['decision']] += 1
                report['files'].append(record)
            body = json.dumps(report, indent=2, sort_keys=True) + '\n'
            write_new(dest, 'report.json', body.encode())
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--compare', required=True, type=Path, help='Separate recipient source root')
    cli.add_argument('--stage', required=True, type=Path, help='New review directory outside both trees')
    args = cli.parse_args()
    try:
        inputs = verified_inputs(RELEASE)
        report = stage_changes(args.compare, args.stage, *inputs)
    except (OSError, ValueError, TypeError, KeyError, Review, zipfile.BadZipFile):
        cli.error('Verification or staging failed. Check VERIFY.py, use direct paths without links and a fresh stage. '
                  'Discard any incomplete stage without report.json.')
    print(json.dumps(dict(verified=True, commit=report['commit'], counts=report['counts'],
                          recognized=report['recognized'], report='report.json'), sort_keys=True))


if __name__ == '__main__':
    main()
