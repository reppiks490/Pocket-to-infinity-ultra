# Local-only: git+dvc init/add/status in private tmp; no remote, no network.
# If git absent in sandbox, fall back to import/class qualification (recorded).
import importlib.metadata as md, os, shutil, subprocess, sys, tempfile
from pathlib import Path
print("dvc version", md.version("dvc"), "git", shutil.which("git"))
if not shutil.which("git"):
    from dvc.repo import Repo
    from dvc.fs import DVCFileSystem
    import inspect
    print("PASS dvc", md.version("dvc"), "FALLBACK import-only git-missing",
          "Repo", Repo.__name__, list(inspect.signature(Repo.__init__).parameters)[:6],
          "DVCFileSystem", DVCFileSystem.__name__)
else:
    tmp = Path(tempfile.mkdtemp(prefix="dvc-smoke-"))
    repo = tmp / "repo"; repo.mkdir()
    env = dict(os.environ)
    env.update({"HOME": str(tmp), "CI": "true", "DVC_IGNORE_ISATTY": "1",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "smoke", "GIT_AUTHOR_EMAIL": "smoke@example.invalid",
                "GIT_COMMITTER_NAME": "smoke", "GIT_COMMITTER_EMAIL": "smoke@example.invalid"})
    dvc_bin = str(Path(sys.executable).parent / "dvc")
    def run(cmd):
        r = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True, timeout=240)
        print("$", " ".join(cmd), "rc", r.returncode)
        print((r.stdout + r.stderr).strip()[-800:])
        return r
    assert run(["git", "init", "-q"]).returncode == 0
    assert run(["git", "config", "user.email", "smoke@example.invalid"]).returncode == 0
    assert run(["git", "config", "user.name", "smoke"]).returncode == 0
    r = run([dvc_bin, "init", "-q"])
    assert r.returncode == 0, "dvc init failed"
    (repo / "data.txt").write_text("synthetic dvc payload\n" * 20)
    r = run([dvc_bin, "add", "data.txt"])
    assert r.returncode == 0, "dvc add failed"
    assert (repo / "data.txt.dvc").exists(), list(repo.iterdir())
    r = run([dvc_bin, "status"])
    assert r.returncode == 0, "dvc status failed"
    print("PASS dvc", md.version("dvc"), "local init+add+status ok, data.txt.dvc exists, no remote")
