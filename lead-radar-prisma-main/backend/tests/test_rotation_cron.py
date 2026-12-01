# Rotated secrets, webhook auth and Vercel cron endpoints (secrets read from backend/.env, never printed)
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv, dotenv_values

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
BASE_URL = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "").rstrip("/")
WEBHOOK = os.getenv("WEBHOOK_SECRET")
API_TOKEN = os.getenv("API_BEARER_TOKEN")
CRON = os.getenv("CRON_SECRET")
USER = os.getenv("PAINEL_USUARIO")
PASS = os.getenv("PAINEL_SENHA")


# Auth with rotated panel credentials
class TestLogin:
    def test_login_new_password(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": PASS}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert isinstance(d["token"], str) and len(d["token"]) > 20
        assert d["usuario"] == USER
        me = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {d['token']}"}, timeout=20)
        assert me.status_code == 200 and me.json()["usuario"] == USER

    def test_wrong_password_rejected(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": "wrong_" + uuid.uuid4().hex}, timeout=20)
        assert r.status_code == 401

    def test_old_user_rejected(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": f"other_{uuid.uuid4().hex[:6]}@example.com", "senha": PASS}, timeout=20)
        assert r.status_code == 401


# Webhook secret
class TestWebhook:
    def test_wrong_secret_401(self):
        r = requests.post(f"{BASE_URL}/api/webhook/datacrazy", json={}, headers={"x-webhook-secret": "nope"}, timeout=20)
        assert r.status_code == 401

    def test_no_secret_401(self):
        r = requests.post(f"{BASE_URL}/api/webhook/datacrazy", json={}, timeout=20)
        assert r.status_code == 401

    def test_new_secret_accepted_and_cleanup(self):
        lid = f"TEST_rot_{uuid.uuid4().hex[:6]}"
        h = {"x-webhook-secret": WEBHOOK}
        ev = {"event": "business.created", "data": {"id": lid, "name": "TEST_rot", "stage": {"name": "Novo Lead"}}}
        r = requests.post(f"{BASE_URL}/api/webhook/datacrazy", json=ev, headers=h, timeout=20)
        assert r.status_code == 200, r.text
        assert r.json()["ok"] is True
        r2 = requests.post(f"{BASE_URL}/api/webhook/datacrazy?secret={WEBHOOK}",
                           json={"event": "business.deleted", "data": {"id": lid}}, timeout=20)
        assert r2.status_code == 200


# Cron endpoints
class TestCron:
    @pytest.mark.parametrize("path", ["varredura", "polling"])
    def test_no_bearer_401(self, path):
        assert requests.get(f"{BASE_URL}/api/cron/{path}", timeout=20).status_code == 401

    @pytest.mark.parametrize("path", ["varredura", "polling"])
    def test_wrong_bearer_401(self, path):
        r = requests.get(f"{BASE_URL}/api/cron/{path}", headers={"Authorization": "Bearer wrong"}, timeout=20)
        assert r.status_code == 401

    def test_empty_bearer_401(self):
        r = requests.get(f"{BASE_URL}/api/cron/polling", headers={"Authorization": "Bearer "}, timeout=20)
        assert r.status_code == 401

    def test_non_bearer_scheme_401(self):
        r = requests.get(f"{BASE_URL}/api/cron/polling", headers={"Authorization": "Basic " + CRON}, timeout=20)
        assert r.status_code == 401, "non-Bearer scheme should be rejected"

    @pytest.mark.parametrize("tok", ["cron", "api"])
    def test_polling_desligado(self, tok):
        t = CRON if tok == "cron" else API_TOKEN
        r = requests.get(f"{BASE_URL}/api/cron/polling", headers={"Authorization": f"Bearer {t}"}, timeout=20)
        assert r.status_code == 200
        assert r.json()["status"] == "desligado"

    @pytest.mark.parametrize("tok", ["cron", "api"])
    def test_varredura(self, tok):
        t = CRON if tok == "cron" else API_TOKEN
        r = requests.get(f"{BASE_URL}/api/cron/varredura", headers={"Authorization": f"Bearer {t}"}, timeout=60)
        assert r.status_code == 200, r.text
        d = r.json()
        print("varredura status:", d.get("status"), "gatilho:", d.get("gatilho"))
        assert d.get("status") in ("ignorada", "concluida", "em_andamento")
