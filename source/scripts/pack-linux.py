"""Assemble and smoke-test Pocket for Debian 13 amd64 with its own CPython.

Only for use with a trusted pocket.zip produced by pack-galaxy.py.
No downloads or installed third-party Python packages are needed.
"""
import base64
import hashlib
import http.client
import io
import json
import os
import platform
import re
import selectors
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build-galaxy'
PACKAGE = BUILD / 'Pocket-Linux.zip'
APP = BUILD / 'pocket.zip'
PYTHON = Path('/usr/bin/python3.13')
LIB = Path('/usr/lib/python3.13')
PACKAGES = ('python3.13-minimal', 'libpython3.13-minimal', 'libpython3.13-stdlib')
EXTENSIONS = ('_bz2', '_decimal', '_hashlib', '_lzma', '_queue', '_ssl', '_uuid', 'resource')
NOTICES_HASH = 'e63b3fd7013965a405c4daa220a882ab8aac89c1adbbf59df29ae2f6c14a553b'
ENTRYPOINTS = {'desktop.sh': 'Launch.py', 'mcp.sh': 'MCPLaunch.py', 'pocket.sh': 'Pocket.py'}
STAMP = (2026, 12, 28, 0, 0, 0)
EXE = 'runtime/bin/python3.13'
LAUNCH = '''#!/bin/sh
set -eu
case "$0" in
  */*) here=${0%/*} ;;
  *) here=. ;;
esac
root=$(CDPATH= cd -P -- "${here:-/}" && pwd -P)
exec "$root/runtime/bin/python3.13" -I -S -B "$root/Pocket/@ENTRY@" "$@"
'''


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return ''.join(f'{sha(data)}  {name}\n' for name, data in sorted(files.items())).encode()


def read_pocket(raw):
    # Bound the input before uncompressing, then compare with the inner manifest.
    sys.path.insert(0, str(ROOT / 'portable'))
    sys.dont_write_bytecode = True
    from Verify import preflight_entries
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = {i.filename: z.read(i) for i in preflight_entries(z.infolist())}
    checksums = files.pop('SHA256SUMS.txt')
    check(manifest(files) == checksums, 'pocket.zip manifest mismatch')
    files['SHA256SUMS.txt'] = checksums
    check(set(ENTRYPOINTS.values()) <= files.keys(), 'Rebuild pocket.zip with the current launchers first')
    return {'Pocket/' + k: v for k, v in files.items()}


def runtime(files):
    check(platform.system() == 'Linux' and platform.machine() == 'x86_64', 'Requires Debian 13 on x86_64')
    query = ['/usr/bin/dpkg-query']
    version = subprocess.check_output([PYTHON, '-I', '-S', '-B', '-c',
                                       'import platform; print(platform.python_version())'], text=True).strip()
    check(version == '3.13.5', 'Review the license notices and ABI before changing CPython versions')
    versions = subprocess.check_output(query + ['-W', '-f=${Package}=${Version}\\n', *PACKAGES], text=True)
    package_versions = dict(line.split('=', 1) for line in versions.splitlines())
    check(set(package_versions) == set(PACKAGES) and len(set(package_versions.values())) == 1,
          'CPython package versions must match')
    owners = subprocess.check_output(query + ['-L', *PACKAGES], text=True)
    owned = set(map(Path, owners.splitlines()))
    check(PYTHON in owned and not PYTHON.is_symlink(), 'Expected the system CPython executable')
    files[EXE] = PYTHON.read_bytes()
    # Only ship Debian-owned modules. Omit tests, optional integrations, host build
    # settings, all cache directories, symlinks and site customization hooks.
    omit = {'__pycache__', '__phello__', 'test', 'tests', 'site-packages', 'dist-packages',
            'tkinter', 'venv', 'ctypes', 'curses', 'dbm', 'sqlite3', 'multiprocessing', '_pyrepl'}
    libdir = 'runtime/lib/python3.13/'
    for file in sorted(owned):
        if not file.is_relative_to(LIB) or file.suffix != '.py' or file.is_symlink():
            continue
        rel = file.relative_to(LIB)
        if set(rel.parts) & omit or file.name.startswith(('_sysconfigdata', 'sitecustomize', 'usercustomize')):
            continue
        check(file.resolve() == file, 'Unexpected library path')
        files[libdir + rel.as_posix()] = file.read_bytes()
    check(libdir + 'os.py' in files, 'Missing CPython interpreter-prefix landmark')
    for name in EXTENSIONS:
        ext = LIB / 'lib-dynload' / (name + '.cpython-313-x86_64-linux-gnu.so')
        check(ext in owned and ext.resolve() == ext, 'Required extension unavailable: ' + name)
        files[libdir + 'lib-dynload/' + ext.name] = ext.read_bytes()
    files[libdir + 'LICENSE.txt'] = (LIB / 'LICENSE.txt').read_bytes()
    notices = (ROOT / 'scripts/python-3.13.5-licenses.txt').read_bytes()
    check(sha(notices) == NOTICES_HASH, 'Check the Python license notices')
    files['runtime/THIRD-PARTY-NOTICES.txt'] = notices
    copyrights = {(Path('/usr/share/doc') / p / 'copyright').read_bytes() for p in PACKAGES}
    check(len(copyrights) == 1, 'Review independent Debian package notices')
    files['runtime/DEBIAN-COPYRIGHT.txt'] = copyrights.pop()
    return {'python': version, 'packages': package_versions, 'extensions': list(EXTENSIONS),
            'target': 'Debian 13 amd64', 'interpreter_sha256': sha(files[EXE])}


def assemble(output):
    raw = APP.read_bytes()
    files = read_pocket(raw)
    info = runtime(files)
    info['pocket_zip_sha256'] = sha(raw)
    info['pocket_manifest_sha256'] = sha(files['Pocket/SHA256SUMS.txt'])
    files['BUILD.json'] = (json.dumps(info, sort_keys=True, indent=2) + '\n').encode()
    files['LINUX.md'] = (ROOT / 'LINUX.md').read_bytes()
    for script, target in ENTRYPOINTS.items():
        files[script] = LAUNCH.replace('@ENTRY@', target).encode()
    files['SHA256SUMS.txt'] = manifest(files)
    with zipfile.ZipFile(output, 'w') as z:
        for path, data in sorted(files.items()):
            entry = zipfile.ZipInfo('Pocket-Linux/' + path, STAMP)
            entry.create_system = 3
            executable = path in ENTRYPOINTS or path in (EXE, 'Pocket/Launch.command')
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=8)
    return info


def extract_verified(archive, directory):
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            mode = item.external_attr >> 16
            name = item.filename
            check(name.startswith('Pocket-Linux/') and '..' not in name.split('/') and stat.S_ISREG(mode),
                  'Unexpected package entry')
            check(not set(name.split('/')) & {'__pycache__', 'site-packages', 'dist-packages'} and
                  not name.endswith(('.pyc','.pyo')), 'Unexpected cache or package')
            path = Path(z.extract(item, directory))
            path.chmod(mode & 0o777)
    folder = directory / 'Pocket-Linux'
    files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    checksums = files.pop('SHA256SUMS.txt')
    check(manifest(files) == checksums, 'Outer checksums did not match')
    check(read_pocket(APP.read_bytes()) == {k:v for k,v in files.items() if k.startswith('Pocket/')},
          'Nested Pocket files changed')
    return folder


def smoke(folder):
    # Deliberately hide PATH and inject unusable Python paths. Every import path
    # must resolve inside this fresh extraction, even when cwd is elsewhere.
    cwd = folder.parent
    env = {'HOME': str(cwd), 'PATH': '/missing', 'PYTHONHOME': '/missing',
           'PYTHONPATH': '/missing', 'LC_ALL': 'C.UTF-8'}
    def run(*argv, data=b''):
        proc = subprocess.run(argv, cwd=cwd, env=env, input=data, capture_output=True, timeout=60)
        check(proc.returncode == 0, f'{Path(argv[0]).name}: {proc.stderr[-1500:]!r} {proc.stdout[-800:]!r}')
        return proc.stdout

    probe = """
import importlib, json, sys
from pathlib import Path
home = Path(sys.executable).resolve().parents[1]
assert Path(sys.prefix) == Path(sys.exec_prefix) == home
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert all(Path(p).is_relative_to(home) for p in sys.path)
for mod in sys.argv[1:]:
    obj = importlib.import_module(mod)
    assert Path(obj.__file__).resolve().is_relative_to(home)
sys.path.insert(0, str(home.parent / 'Pocket/source/execution-bridge'))
from pocket_executor import Executor,digest
def no_network(*a,**kw):
    raise AssertionError("No external calls in portable verification")
engine = Executor(http=no_network)
import lab_core
checks=[]
for entry in json.loads((home.parent/'Pocket/ROUTE-INVENTORY.json').read_bytes())['routes']:
    if entry['kind']!='local_compute':
        continue
    name=entry['route']
    r=engine.run(name,entry['example_arguments'],'execute')
    assert r['status']=='EXECUTED' and r['result_sha256']==digest(r['result']),name
    checks.append({k:r[k] for k in ('route','status','input_sha256','result_sha256')})
assert len(checks)==sum(r.kind=="local_compute" for r in engine.routes.values())
outside = [s.__file__ for s in list(sys.modules.values()) if getattr(s,'__file__',None)
           and not Path(s.__file__).resolve().is_relative_to(home.parent)]
assert not outside, outside
print(json.dumps(dict(prefix=sys.prefix, paths=sys.path[1:],python=sys.version.split()[0], examples=len(lab_core.TOOLS),checks=checks)))
"""
    probe_data = json.loads(run(folder / EXE, '-I', '-S', '-B', '-c', probe, *EXTENSIONS))
    check(Path(probe_data['prefix']) == folder / 'runtime', 'Host prefix detected')
    print('Extracted CPython', probe_data['python'], 'verified',len(probe_data['checks']),'local invocations')
    status = json.loads(run(folder / EXE, '-I', '-S', '-B', folder / 'Pocket/Verify.py'))
    check(status['status'] == 'INTEGRITY_VERIFIED', 'Nested manifest verification failed')
    result = json.loads(run(folder / 'pocket.sh', 'doc.xlsx_create', '--example', '--out', 'spreadsheet.xlsx'))
    xlsx = (cwd / 'spreadsheet.xlsx').read_bytes()
    check(result['status'] == 'EXECUTED' and result['sha256'] == sha(xlsx), 'CLI output mismatch')
    with zipfile.ZipFile(io.BytesIO(xlsx)) as book:
        check(b'autoFilter' in book.read('xl/worksheets/sheet1.xml'), 'Invalid spreadsheet')
    requests = [
        {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
         'params': {'protocolVersion': '2025-11-25', 'clientInfo': {'name': 'PocketLinux', 'version': '1'},
                    'capabilities': {}}},
        {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
        {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
         'params': {'name': 'pocket_execute','arguments': {'route': 'doc.docx_create', 'mode': 'execute',
                    'arguments': {'title': 'Field notes', 'paragraphs': ['Sample α']}}}},
    ]
    messages = ''.join(json.dumps(q) + '\n' for q in requests)
    replies = [json.loads(line) for line in run(folder / 'mcp.sh', data=messages.encode()).splitlines()]
    check([r['id'] for r in replies] == [1,2] and replies[0]['result']['protocolVersion']=='2025-11-25',
          'MCP handshake failure')
    doc = json.loads(replies[1]['result']['content'][0]['text'])['result']
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(doc['file']['base64'], validate=True))) as word:
        check('Sample α' in word.read('word/document.xml').decode(), 'MCP Word output mismatch')
    with subprocess.Popen([folder / 'desktop.sh', '--no-browser'], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                check(selector.select(30), 'Desktop startup timed out')
            line = proc.stdout.readline().decode().strip()
            match = re.search(r'http://127\.0\.0\.1:([0-9]+)/$', line)
            if not match:
                raise RuntimeError('Desktop startup failed: ' + line)
            connection = http.client.HTTPConnection('127.0.0.1', int(match[1]), timeout=15)
            try:
                connection.request('GET', '/tools.json')
                response = connection.getresponse()
                rows = json.loads(response.read())
                check(response.status == 200 and any(r['route']=='doc.xlsx_create' for r in rows),
                      'Desktop inventory missing')
            finally:
                connection.close()
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    check(not any(folder.rglob('__pycache__')), 'Runtime wrote Python caches')
    print('Verified nested integrity, CLI XLSX, MCP DOCX and desktop local routes', len(rows))
    check(len(rows)==len(probe_data["checks"]),"Linux invocation count differs from launcher listing")
    return {"python":probe_data["python"],"local_executed":len(rows),"checks":probe_data["checks"],
            "isolated_paths":True,"cli_xlsx":True,"mcp_docx":True,"nested_manifest":True}


def main():
    with tempfile.TemporaryDirectory(prefix='Pocket Linux test ', dir=BUILD) as tmp:
        pending = Path(tmp) / PACKAGE.name
        info = assemble(pending)
        report=smoke(extract_verified(pending, Path(tmp)))
        check(sha(APP.read_bytes()) == info['pocket_zip_sha256'], 'pocket.zip changed during build')
        pending.replace(PACKAGE)
        evidence=BUILD/'evidence'
        evidence.mkdir(exist_ok=True)
        report.update(archive_sha256=info['pocket_zip_sha256'],linux_sha256=sha(PACKAGE.read_bytes()))
        (evidence/'linux.json').write_text(json.dumps(report,indent=2)+'\n')
    print(PACKAGE.name, PACKAGE.stat().st_size, sha(PACKAGE.read_bytes()))


if __name__ == '__main__':
    main()
