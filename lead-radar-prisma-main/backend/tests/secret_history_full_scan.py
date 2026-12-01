# Full git-history secret scan: current .env values + generic secret patterns across every reachable/unreachable object (prints counts only)
import re
import subprocess
import sys
from dotenv import dotenv_values

def git(*a):
    return subprocess.run(["git", "-C", "/app", *a], capture_output=True, text=True, errors="ignore").stdout

vals = {**dotenv_values("/app/backend/.env"), **{"FE_" + k: v for k, v in dotenv_values("/app/frontend/.env").items()}}
IGNORE = {"MONGO_URL", "DB_NAME", "CORS_ORIGINS", "FE_REACT_APP_BACKEND_URL", "FE_WDS_SOCKET_PORT", "FE_ENABLE_HEALTH_CHECK"}
secrets = {k: v for k, v in vals.items() if v and len(v) >= 8 and k not in IGNORE and not v.lower() in ("true", "false")}
creds = open("/app/memory/test_credentials.md").read()
for m in re.findall(r"(?:Senha|SECRET|TOKEN)\S*:\s*(\S+)", creds):
    secrets.setdefault("CREDS_" + m[:3], m)

revs = git("rev-list", "--all").split()
# all objects, including unreachable / reflog
objs = set(l.split()[0] for l in git("rev-list", "--all", "--objects", "--reflog").splitlines() if l)
fsck = git("fsck", "--unreachable", "--no-reflogs", "--lost-found")
for l in fsck.splitlines():
    p = l.split()
    if len(p) >= 3:
        objs.add(p[2])
blobs = []
for o in objs:
    if git("cat-file", "-t", o).strip() in ("blob", "commit"):
        blobs.append(git("cat-file", "-p", o))
corpus = "\n".join(blobs)
print("revs:", len(revs), "objects scanned:", len(blobs), "refs:", git("for-each-ref", "--format=%(refname)").split())
fail = 0
for k, v in secrets.items():
    c = corpus.count(v)
    print(f"{k}: {c}")
    fail += c
pat = re.compile(r"(?i)(secret|token|senha|password|api_key|jwt)[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_\-\.]{16,})[\"']")
hits = set()
for b in blobs:
    for m in pat.finditer(b):
        hits.add((m.group(1), m.group(2)[:4] + "..." + str(len(m.group(2)))))
print("generic pattern hits (prefix...len):", sorted(hits)[:40])
print("tracked env files:", [f for f in git("ls-files").split() if ".env" in f or "credentials" in f])
sys.exit(1 if fail else 0)
