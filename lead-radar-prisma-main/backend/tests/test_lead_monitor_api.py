# Regression tests: DataCrazy Lead Monitor API (webhook, leads logic, scan, panel endpoints)
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "test-webhook-secret")
API_TOKEN = os.getenv("API_BEARER_TOKEN", "test-api-token")
USER = os.getenv("PAINEL_USUARIO", "test-user@example.com")
PASS = os.getenv("PAINEL_SENHA", "test-password")
RUN = uuid.uuid4().hex[:6]
CREATED: list[str] = []


def tid(s):
    i = f"TEST_{RUN}_{s}"
    CREATED.append(i)
    return i


def wh(payload, **kw):
    return requests.post(f"{BASE_URL}/api/webhook/datacrazy", json=payload,
                         headers=kw.get("headers", {"x-webhook-secret": WEBHOOK_SECRET}),
                         params=kw.get("params"), timeout=30)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@pytest.fixture(scope="session")
def jwt_h():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": PASS}, timeout=20)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    for i in CREATED:
        wh({"event": "deleted", "businessId": i})


def dash(h):
    r = requests.get(f"{BASE_URL}/api/dashboard", headers=h, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def ids_in(block):
    return {l["id"] for l in block["leads"]}


# --- health / guia / auth
class TestBasics:
    def test_health(self):
        r = requests.get(f"{BASE_URL}/api/health", timeout=20)
        assert r.status_code == 200 and r.json()["banco"] == "ok"

    def test_login_bad(self):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": "wrong"}, timeout=20)
        assert r.status_code == 401

    def test_guia(self, jwt_h):
        r = requests.get(f"{BASE_URL}/api/guia", headers=jwt_h, timeout=20)
        assert r.status_code == 200
        md = r.json()["markdown"]
        assert "{{APP_URL}}" not in md
        assert BASE_URL in md, r.json().get("appUrl")

    def test_panel_requires_jwt(self):
        assert requests.get(f"{BASE_URL}/api/dashboard", timeout=20).status_code == 401

    def test_configuracoes_no_secrets(self, jwt_h):
        r = requests.get(f"{BASE_URL}/api/configuracoes", headers=jwt_h, timeout=20)
        assert r.status_code == 200
        txt = r.text
        for s in (WEBHOOK_SECRET, API_TOKEN, PASS):
            assert s not in txt


# --- webhook auth & parsing
class TestWebhook:
    def test_no_secret_401(self):
        assert wh({"businessId": "x"}, headers={}).status_code == 401

    def test_header_bearer_query(self):
        a = wh({"businessId": tid("auth1"), "stage": {"name": "Novo Lead"}})
        b = wh({"businessId": tid("auth2"), "stage": {"name": "Novo Lead"}},
               headers={"Authorization": f"Bearer {WEBHOOK_SECRET}"})
        c = wh({"businessId": tid("auth3"), "stage": {"name": "Novo Lead"}}, headers={},
               params={"secret": WEBHOOK_SECRET})
        assert [a.status_code, b.status_code, c.status_code] == [200, 200, 200]
        assert a.json()["resultados"][0]["resultado"] == "criado"

    def test_array_and_no_id(self):
        r = wh([{"businessId": tid("arr1"), "stage": {"name": "novo lead"}}, {"foo": "bar"}])
        assert r.status_code == 200
        res = r.json()["resultados"]
        assert res[0]["resultado"] == "criado"
        assert res[1]["resultado"] == "ignorado" and res[1]["motivo"] == "payload sem id"

    def test_deleted_removes(self, jwt_h):
        i = tid("del")
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        wh({"event": "business.created", "businessId": i, "stage": {"name": "Novo Lead"}, "createdAt": old})
        assert i in ids_in(dash(jwt_h)["criticos"])
        r = wh({"event": "deleted", "businessId": i})
        assert r.json()["resultados"][0]["resultado"] == "removido"
        assert i not in ids_in(dash(jwt_h)["criticos"])

    def test_eventos(self, jwt_h):
        r = requests.get(f"{BASE_URL}/api/eventos", headers=jwt_h, timeout=20)
        assert r.status_code == 200
        ev = r.json()
        assert 0 < len(ev) <= 50
        assert "resultado" in ev[0] and "motivo" in ev[0] and "payload" in ev[0]


# --- lead logic
class TestLeadLogic:
    def test_critical_and_case_insensitive(self, jwt_h):
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        a, b = tid("crit1"), tid("crit2")
        wh({"event": "created", "businessId": a, "stage": {"name": "Novo Lead"}, "createdAt": old,
            "lead": {"name": "TEST Crit", "phone": "5500000000000"}, "attendant": {"name": "TEST_Vend"}})
        wh({"event": "created", "businessId": b, "stage": {"name": "NOVO LEAD"}, "createdAt": old})
        d = dash(jwt_h)
        assert {a, b} <= ids_in(d["criticos"])
        assert any(g["vendedor"] == "TEST_Vend" for g in d["criticos"]["porVendedor"])

    def test_creation_without_stage_assumes_first(self, jwt_h):
        i = tid("nostage")
        old = iso(datetime.now(timezone.utc) - timedelta(hours=1))
        r = wh({"event": "business.created", "businessId": i, "createdAt": old})
        assert r.json()["resultados"][0]["resultado"] == "criado"
        assert i in ids_in(dash(jwt_h)["criticos"])

    def test_future_createdat_is_now(self, jwt_h):
        i = tid("future")
        fut = iso(datetime.now(timezone.utc) + timedelta(days=2))
        wh({"event": "created", "businessId": i, "stage": {"name": "Novo Lead"}, "createdAt": fut})
        d = dash(jwt_h)
        assert i in ids_in(d["novos"]) and i not in ids_in(d["criticos"])
        lead = [l for l in d["novos"]["leads"] if l["id"] == i][0]
        assert lead["minutosParado"] <= 1

    def test_move_to_other_stage_is_avanco(self, jwt_h):
        i = tid("move")
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        wh({"event": "created", "businessId": i, "stage": {"name": "Novo Lead"}, "createdAt": old})
        r = wh({"event": "business.moved", "businessId": i, "stage": {"name": "Qualificação"}})
        assert r.json()["resultados"][0]["motivo"] == "saiu da primeira etapa"
        d = dash(jwt_h)
        assert i not in ids_in(d["criticos"])
        av = [l for l in d["avancos"]["leads"] if l["id"] == i]
        assert av and av[0]["de"] == "Novo Lead" and av[0]["para"] == "Qualificação"

    def test_lost_not_avanco(self, jwt_h):
        i = tid("lost")
        wh({"event": "created", "businessId": i, "stage": {"name": "Novo Lead"}})
        wh({"event": "updated", "businessId": i, "status": "lost"})
        d = dash(jwt_h)
        assert i not in {l["id"] for l in d["avancos"]["leads"]}
        assert i not in ids_in(d["criticos"])

    def test_won_not_first(self, jwt_h):
        i = tid("won")
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        wh({"event": "created", "businessId": i, "stage": {"name": "Novo Lead"}, "status": "won", "createdAt": old})
        assert i not in ids_in(dash(jwt_h)["criticos"])

    def test_primeira_etapa_custom(self, jwt_h):
        r = requests.post(f"{BASE_URL}/api/assistente/primeira-etapa", headers=jwt_h,
                          json={"pipelineIds": [], "stageIds": [], "stageNomes": ["Triagem"]}, timeout=20)
        try:
            assert r.status_code == 200 and "Triagem" in r.json()["efetivo"]["nomes"]
            g = requests.get(f"{BASE_URL}/api/assistente/primeira-etapa", headers=jwt_h, timeout=20).json()
            assert g["stageNomes"] == ["Triagem"]
            i = tid("triagem")
            old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
            wh({"event": "created", "businessId": i, "stage": {"name": "Triagem"}, "createdAt": old})
            assert i in ids_in(dash(jwt_h)["criticos"])
        finally:
            rr = requests.post(f"{BASE_URL}/api/assistente/primeira-etapa", headers=jwt_h,
                               json={"pipelineIds": [], "stageIds": [], "stageNomes": []}, timeout=20)
            assert rr.status_code == 200


# --- datacrazy not configured
class TestDataCrazy:
    def test_pipelines_400(self, jwt_h):
        r = requests.get(f"{BASE_URL}/api/assistente/pipelines", headers=jwt_h, timeout=20)
        assert r.status_code == 400 and "DATACRAZY_API_TOKEN" in r.json()["detail"]

    def test_sync_400(self):
        r = requests.post(f"{BASE_URL}/api/sync", headers={"Authorization": f"Bearer {API_TOKEN}"}, timeout=20)
        assert r.status_code == 400 and r.json()["detail"] == "Configure o DATACRAZY_API_TOKEN primeiro"


# --- scan
class TestScan:
    H = {"Authorization": f"Bearer {API_TOKEN}"}

    def test_no_token_401(self):
        assert requests.post(f"{BASE_URL}/api/executar-varredura?force=true", timeout=20).status_code == 401

    def test_outside_hours_ignored(self, jwt_h):
        if dash(jwt_h)["emHorarioComercial"]:
            pytest.skip("inside business hours")
        r = requests.post(f"{BASE_URL}/api/executar-varredura", headers=self.H, timeout=60)
        assert r.status_code == 200 and r.json()["status"] == "ignorada"

    def test_forced_template(self, jwt_h):
        i = tid("scan")
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        wh({"event": "created", "businessId": i, "stage": {"name": "Novo Lead"}, "createdAt": old,
            "lead": {"name": "TEST ScanLead"}})
        r = requests.post(f"{BASE_URL}/api/executar-varredura?force=true", headers=self.H, timeout=90)
        assert r.status_code == 200, r.text
        v = r.json()
        assert v["status"] == "concluida"
        assert v["origemTexto"] == "template"
        assert v["statusEnvio"] == "nao_configurado"
        assert v["totais"]["criticos"] >= 1
        assert "TEST ScanLead" in v["mensagem"]
        lst = requests.get(f"{BASE_URL}/api/varreduras", headers=jwt_h, timeout=20).json()
        assert any(x.get("id") == v.get("id") for x in lst)

    def test_async_202(self):
        r = requests.post(f"{BASE_URL}/api/executar-varredura?force=true&async=true", headers=self.H, timeout=30)
        assert r.status_code == 202
