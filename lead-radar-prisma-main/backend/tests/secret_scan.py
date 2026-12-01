# Static check: real secret values from backend/.env must not appear in code files (prints var names only, never values)
import os
import sys
from dotenv import dotenv_values

ROOT = "/app"
VARS = ["WEBHOOK_SECRET", "API_BEARER_TOKEN", "JWT_SECRET", "PAINEL_SENHA", "PAINEL_USUARIO",
        "OPENAI_API_KEY", "EVOLUTION_API_KEY", "DATACRAZY_API_TOKEN"]
EXCL_DIRS = {"node_modules", ".git", "test_reports", "__pycache__", ".emergent", "build"}
EXCL_FILES = {"/app/backend/.env", "/app/frontend/.env", "/app/memory/test_credentials.md"}
EXTS = (".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".md", ".yml", ".yaml", ".sh", ".example", ".txt", ".html")

vals = dotenv_values("/app/backend/.env")
targets = {k: v for k, v in vals.items() if k in VARS and v and len(v) >= 6}
print("checking vars:", sorted(targets))
hits = 0
for d, dirs, files in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x not in EXCL_DIRS]
    for f in files:
        p = os.path.join(d, f)
        if p in EXCL_FILES or not (f.endswith(EXTS) or f.startswith(".env")):
            continue
        try:
            txt = open(p, errors="ignore").read()
        except Exception:
            continue
        for k, v in targets.items():
            if v in txt:
                hits += 1
                print(f"HIT {p}: value of {k}")
print("total hits:", hits)
sys.exit(1 if hits else 0)
