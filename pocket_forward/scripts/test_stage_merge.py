"""Test the merge helper with disposable recipient trees and the real release verifier."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'stage-merge.py'
HELPERS = runpy.run_path(str(SCRIPT))
VERIFY = runpy.run_path(str(HERE / 'verify-handoff.py'))
sha = HELPERS['digest']


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def encode(value):
    return json.dumps(value, sort_keys=True).encode()


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for name, data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), data)
    return stream.getvalue()


def changes(base, overlay):
    result = {}
    for name, data in overlay.items():
        before = sha(base[name]) if name in base else None
        result[name] = dict(change='modify' if before else 'add', before=before,
                            sanitized_before=before, prior_forward=None, after=sha(data), bytes=len(data))
    return result


def fixture(root, base, overlay):
    """A miniature release fixture. VERIFY.py still checks all 720 legacy contracts."""
    source = {**base, **overlay, 'scripts/stage-merge.py': SCRIPT.read_bytes(),
              'scripts/verify-handoff.py': (HERE / 'verify-handoff.py').read_bytes()}
    base = {**base, **{key: value for key, value in source.items() if key.startswith('scripts/')}}
    rows = [dict(route=f'fixture.item_{i}', kind='public_read' if i else 'local_compute') for i in range(720)]
    portable = archive({'ROUTE-INVENTORY.json': encode({'routes': rows})})
    meta = dict(commit='1'*40, modes={}, tree=VERIFY['tree_hash'](source, {}),
                baseline=dict(sanitized_tree=VERIFY['tree_hash'](base, {}), portable_sha256=sha(portable)),
                counts=dict(local_executed=1))
    items = {'source/' + name: data for name, data in source.items()}
    items.update({
        'HANDOFF.md': b'Offline test fixture',
        'VERIFY.py': source['scripts/verify-handoff.py'],
        'CHECKPOINT.json': encode(meta),
        'merge/CHANGES.json': encode(changes(base, overlay)),
        'merge/overlay.zip': archive(overlay),
        'baseline/source-720-sanitized.zip': archive(base),
        'baseline/Pocket-720-Portable.zip': portable,
        'builds/Pocket-Portable.zip': portable,
        'builds/Pocket-Linux.zip': archive({'fixture.txt': b'test'}),
    })
    for key in ('linux', 'portable', 'infinity-browser'):
        field = 'receipts' if key == 'portable' else 'checks'
        items['evidence/' + key + '.json'] = encode({
            'archive_sha256': sha(portable), field: [dict(route='fixture.item_0', result_sha256='2'*64)]
        })
    items['SHA256SUMS.txt'] = ''.join(sha(v)+'  '+k+'\n' for k, v in sorted(items.items())).encode()
    for name, data in items.items():
        put(root / name, data)


@unittest.skipUnless(os.name == 'posix' and os.scandir in os.supports_fd, 'Needs POSIX directory descriptors')
class StageMergeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.release = self.folder / 'release'
        self.release.mkdir()
        self.target = self.folder / 'recipient'
        self.target.mkdir()
        self.stage = self.folder / 'staged'

    def compare(self, base, overlay, entries=None):
        return HELPERS['stage_changes'](self.target, self.stage,
            changes(base, overlay) if entries is None else entries, overlay, base, '1'*40, self.release)

    def cli(self):
        path = self.release / 'source/scripts/stage-merge.py'
        argv = [str(path), '--compare', str(self.target), '--stage', str(self.stage)]
        output = io.StringIO()
        with patch.object(sys, 'argv', argv), redirect_stdout(output), redirect_stderr(io.StringIO()):
            runpy.run_path(str(path), run_name='__main__')
        return json.loads(output.getvalue())

    def test_full_verified_handoff_and_byte_preservation(self):
        original = 'a = 1\r\n# 中\r\nb = 2\r\n\r\nc = 3'.encode()
        recipient = original.replace(b'a = 1', b'a = 11  ')
        incoming = original.replace(b'c = 3', b'c = 33')
        base = {'src/calc.py': original, 'README.md': b'old', 'done.txt': b'done'}
        overlay = {'src/calc.py': incoming, 'README.md': b'changed', 'done.txt': b'current',
                   'more/new.txt': b'added'}
        fixture(self.release, base, overlay)
        local = {'src/calc.py': recipient, 'README.md': b'old', 'done.txt': b'current',
                 'unrelated.txt': b'private notes', '.openai/hosting.json': b'private config'}
        for name, data in local.items():
            put(self.target / name, data)
        result = self.cli()
        self.assertTrue(result['verified'])
        self.assertEqual(result['counts'], {'ready': 2, 'already-current': 1, 'merged-review': 1, 'manual': 0})
        expected = recipient.replace(b'c = 3', b'c = 33')
        self.assertEqual((self.stage / 'merged-review/src/calc.py').read_bytes(), expected)
        self.assertEqual((self.stage / 'ready/README.md').read_bytes(), b'changed')
        self.assertEqual((self.stage / 'ready/more/new.txt').read_bytes(), b'added')
        self.assertEqual({p.relative_to(self.stage).as_posix() for p in self.stage.rglob('*') if p.is_file()},
                         {'merged-review/src/calc.py', 'ready/README.md', 'ready/more/new.txt', 'report.json'})
        for name, data in local.items():
            self.assertEqual((self.target / name).read_bytes(), data)
        self.assertFalse((self.target / 'more').exists())
        raw = (self.stage / 'report.json').read_bytes()
        self.assertNotIn(b'private', raw)
        self.assertNotIn(str(self.target).encode(), raw)
        report = json.loads(raw)
        record = next(r for r in report['files'] if r['path'] == 'src/calc.py')
        self.assertEqual(record['recipient_sha256'], sha(recipient))
        self.assertEqual(record['sanitized_base_sha256'], sha(original))
        self.assertEqual(record['release_sha256'], sha(incoming))
        self.assertEqual(record['candidate_sha256'], sha(expected))
        self.assertEqual(record['incoming_hunks'], 1)
        self.assertEqual(record['recipient_hunks'], 1)
        self.stage = self.folder / 'repeat'
        self.cli()
        self.assertEqual((self.stage / 'report.json').read_bytes(), raw)

    def test_verification_fails_before_staging(self):
        fixture(self.release, {'test.py': b'a'}, {'test.py': b'b'})
        put(self.release / 'source/test.py', b'changed after packaging')
        with self.assertRaises(SystemExit) as stopped:
            self.cli()
        self.assertNotEqual(stopped.exception.code, 0)
        self.assertFalse(self.stage.exists())

    def test_insert_delete_and_several_disjoint_hunks(self):
        base = b'a\nb\nc\nd\ne\nf\ng\nh\ni\n'
        ours = b'A\nextra\nb\nc\nd\ne\nf\ng\ni\n'
        theirs = b'a\nb\nC\nd\ne\ninsert\nf\ng\nh\ni\n'
        expected = b'A\nextra\nb\nC\nd\ne\ninsert\nf\ng\ni\n'
        for x, y in ((ours, theirs), (theirs, ours)):
            merged, left, right = HELPERS['combine'](base, x, y, dict(pairs=10000))
            self.assertEqual(merged, expected)
            self.assertEqual((left, right), (2, 2))

    def test_every_pair_of_simple_edits_on_unique_lines(self):
        # Check interval endpoints independently of the alignment algorithm.
        lines = [f'line {i}\n'.encode() for i in range(7)]
        original = b''.join(lines)
        for i in range(8):
            for j in range(8):
                for a, b in [(0, 0), (0, 1), (1, 0), (1, 1)]:
                    if i+a > len(lines) or j+b > len(lines):
                        continue
                    first = (i, i+a, b'A\n')
                    second = (j, j+b, b'B\n')
                    def apply_edits(*edits):
                        result = lines.copy()
                        for start, end, replacement in sorted(edits, reverse=True):
                            result[start:end] = [replacement]
                        return b''.join(result)
                    args = (original, apply_edits(first), apply_edits(second), dict(pairs=10000))
                    if i+a < j or j+b < i:
                        self.assertEqual(HELPERS['combine'](*args)[0], apply_edits(first, second))
                    else:
                        with self.assertRaises(HELPERS['Review']):
                            HELPERS['combine'](*args)

    def test_overlap_touching_boundaries_and_repeated_line_ambiguity(self):
        initial = b'a\nb\nc\nd\n'
        examples = [
            (initial, b'a\nB\nc\nd\n', b'a\nC\nc\nd\n'),
            (initial, b'a\nB\nc\nd\n', b'a\nb\nC\nd\n'),
            (initial, b'a\nnew\nb\nc\nd\n', b'a\nother\nb\nc\nd\n'),
            (initial, b'a\nc\nd\n', b'a\nb\nnew\nc\nd\n'),
            (b'a\na\nb\nc\n', b'a\nb\nc\n', b'a\na\nb\nC\n'),
        ]
        for base, ours, theirs in examples:
            with self.subTest(ours=ours, theirs=theirs), self.assertRaises(HELPERS['Review']):
                HELPERS['combine'](base, ours, theirs, dict(pairs=10000))

    def test_private_binary_changed_base_and_large_inputs_are_manual(self):
        base = {k: b'a\nb\nc\n' for k in ('bin.py', 'utf8.py', 'big.py', 'secret.py', 'foreign.py')}
        incoming = {k: b'a\nb\nC\n' for k in base}
        incoming['binary.zip'] = b'PK'
        entries = changes(base, incoming)
        entries['foreign.py']['before'] = sha(b'unsanitized')
        files = {'bin.py': b'A\x00\nb\nc\n', 'utf8.py': b'\xff\nb\nc\n',
                 'big.py': b'q\n' * 4100, 'secret.py': b'appgprj_' + b'X'*32 + b'\nb\nc\n',
                 'foreign.py': b'A\nb\nc\n'}
        for name, data in files.items():
            put(self.target / name, data)
        report = self.compare(base, incoming, entries)
        self.assertEqual(report['counts']['manual'], 6)
        self.assertTrue(all(row['candidate_sha256'] is None for row in report['files']))
        self.assertNotIn(b'X'*32, encode(report))
        self.assertEqual({r['reason'] for r in report['files']},
                         {'binary-or-non-utf8', 'sensitive-literal', 'different-or-private-base', 'line-count-limit'})
        with self.assertRaisesRegex(HELPERS['Review'], 'comparison-limit'):
            HELPERS['combine'](b'a\nb\nc\n', b'A\nb\nc\n', b'a\nb\nC\n', dict(pairs=1))

    def test_absent_private_template_and_incoming_identifiers(self):
        put(self.target / 'known', b'old')
        private_project = 'appgprj_' + 'X'*32
        overlay = {'known': b'new', 'extra.py': private_project.encode(),
                   '.openai/hosting.example.json': encode({'project_id': 'another project'})}
        report = self.compare({'known': b'old'}, overlay)
        self.assertEqual(report['counts']['manual'], 2)
        self.assertEqual([p.name for p in (self.stage/'ready').iterdir()], ['known'])
        self.assertNotIn(private_project, json.dumps(report))

    def test_recipient_path_collisions_and_links(self):
        put(self.target / 'known', b'old')
        put(self.target / 'blocked', b'not a directory')
        put(self.target / 'Case/file', b'secret')
        (self.target / 'folder.txt').mkdir()
        (self.target / 'link').symlink_to(self.release, target_is_directory=True)
        (self.target / 'dead').symlink_to(self.folder / 'missing')
        put(self.folder / 'external', b'secret')
        os.link(self.folder / 'external', self.target / 'hard')
        os.mkfifo(self.target / 'pipe')
        names = ['blocked/file', 'case/file', 'folder.txt', 'link/file', 'dead', 'hard', 'pipe']
        planned = {'known': b'new', **{name: b'new' for name in names}}
        report = self.compare({'known': b'old'}, planned)
        self.assertEqual(report['counts']['manual'], len(names))
        self.assertEqual(report['counts']['ready'], 1)
        self.assertTrue(all(r['recipient_sha256'] is None for r in report['files'] if r['path'] != 'known'))
        self.assertEqual(list((self.stage/'ready').iterdir()), [self.stage/'ready/known'])
        self.assertFalse((self.release/'file').exists())

    def test_absent_paths_and_both_added(self):
        put(self.target / 'both.txt', b'existing independent work')
        base = {'deleted.txt': b'old'}
        overlay = {'new.py': b'new', 'deleted.txt': b'modified', 'both.txt': b'new', 'prior.txt': b'new'}
        entries = changes(base, overlay)
        entries['prior.txt']['prior_forward'] = sha(b'earlier')
        decisions = self.compare(base, overlay, entries)
        self.assertFalse(decisions['recognized'])
        self.assertEqual(decisions['counts']['manual'], 4)
        self.assertEqual({r['path']: r['reason'] for r in decisions['files']},
                         {'new.py': 'unrecognized-recipient', 'deleted.txt': 'tracked-path-missing',
                          'prior.txt': 'tracked-path-missing', 'both.txt': 'both-added'})
        self.assertFalse(list((self.stage/'ready').iterdir()))

    def test_no_overwrites_or_path_aliases(self):
        put(self.target / 'known', b'old')
        put(self.stage / 'report.json', b'keep')
        alias = self.folder / 'alias'
        alias.symlink_to(self.target, target_is_directory=True)
        for recipient, destination in [(self.target, self.stage), (self.target, self.target/'nested'),
                (self.target, self.release/'nested'), (self.target, alias/'nested'),
                (self.target, Path('/' + str(self.target))/'nested'),
                (alias, self.folder/'new'), (self.folder/'missing', self.folder/'new'),
                (self.target, self.folder/'missing'/'new')]:
            with self.subTest(path=destination), self.assertRaises((OSError, ValueError)):
                HELPERS['stage_changes'](recipient, destination, {}, {}, {}, '1'*40, self.release)
        self.assertEqual((self.stage/'report.json').read_bytes(), b'keep')
        self.assertFalse((self.target/'nested').exists())
        self.assertFalse((self.folder/'new').exists())

    def test_bad_manifest_is_rejected_before_any_write(self):
        for paths in (['../x'], ['/outside'], ['.openai/hosting.json'], ['x/.OPENAI/Hosting.JSON'],
                      ['.git/config'], ['.env'], ['x', 'x/y'], ['A/x', 'a/y'], ['space./file']):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.compare({}, {path: b'abc' for path in paths})
        overlay = {'file.txt': b'new'}
        entries = changes({}, overlay)
        entries['file.txt']['after'] = sha(b'wrong')
        with self.assertRaises(ValueError):
            self.compare({}, overlay, entries)
        self.assertFalse(self.stage.exists())


if __name__ == '__main__':
    unittest.main()
