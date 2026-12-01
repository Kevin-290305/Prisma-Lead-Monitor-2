# Check whether real secret values appear in git history (prints counts only)
import subprocess
from dotenv import dotenv_values

vals = dotenv_values("/app/backend/.env")
log = subprocess.run(["git", "-C", "/app", "log", "-p", "--all", "--", ".", ":!backend/.env", ":!frontend/.env",
                      ":!memory/test_credentials.md"], capture_output=True, text=True, errors="ignore").stdout
for k in ["WEBHOOK_SECRET", "API_BEARER_TOKEN", "JWT_SECRET", "PAINEL_SENHA", "PAINEL_USUARIO"]:
    v = vals.get(k)
    if v:
        print(k, "occurrences in history:", log.count(v))
