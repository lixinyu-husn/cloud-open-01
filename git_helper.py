"""Git transport helper: uses ghproxy mirror + gh credential header (never writes token to disk)."""
import base64
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MIRROR = "https://ghproxy.net/https://github.com/lixinyu-husn/cloud-open-01.git"
REPO = "lixinyu-husn/cloud-open-01"


def ensure_remote():
    subprocess.run(["git", "remote", "set-url", "origin", MIRROR], cwd=str(ROOT), check=True,
                   capture_output=True)


def auth_header():
    tok = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    return "Authorization: Basic " + base64.b64encode(("x-access-token:" + tok).encode()).decode()


def git(*args, check=True):
    ensure_remote()
    cmd = ["git", "-c", "http.extraheader=" + auth_header(), *args]
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, errors="replace")
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stdout} {p.stderr}")
    return p


def sync_and_push(msg="local sync"):
    """Single canonical write path: commit all local changes, rebase cloud commits, push, verify remote."""
    import time
    git("add", "-A")
    staged = git("diff", "--cached", "--quiet", check=False)
    if staged.returncode != 0:
        git("commit", "-m", msg)
    head = git("ls-remote", "--heads", "origin", "main", check=False)
    if "refs/heads/main" in (head.stdout or ""):
        git("pull", "--rebase", "origin", "main")
    for attempt in range(4):
        git("push", "-u", "origin", "main")
        verify = git("ls-remote", "--heads", "origin", "main", check=False)
        if "refs/heads/main" in (verify.stdout or ""):
            return
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("push ok but remote main missing after retries (mirror visibility lag)")
