# Regression tests: editable settings (/api/ajustes), guia ensino, faturamento date range.
# Mutates global settings -> run serially:  pytest tests/test_ajustes_guia.py -n 0
import os
import subprocess
import time
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
API_TOKEN = os.getenv("API_BEARER_TOKEN")
USER = os.getenv("PAINEL_USUARIO")
PASS = os.getenv("PAINEL_SENHA")
RUN = uuid.uuid4().hex[:6]
CREATED: list[str] = []

ORIGINAL = {"nomeEmpresa": "Prisma", "cronAtivo": True, "intervaloVarreduraMin": 30, "janelaMinutos": 30,
            "limiteAtrasoMinutos": 30, "criticosMaxHoras": 0, "maxLeadsDetalhados": 30, "horarioAtivo": True,
            "horarioInicio": "08:00", "horarioFim": "19:00", "horarioDias": [1, 2, 3, 4, 5], "gestorWhatsapp": [],
            "primeiraEtapaNomes": ["Novo Lead"], "usarIndiceZero": False, "pollingAtivo": False,
            "pollingIntervaloMin": 2, "syncDias": 30, "leadTtlDias": 30}


def wh(payload):
    return requests.post(f"{BASE_URL}/api/webhook/datacrazy", json=payload,
                         headers={"x-webhook-secret": WEBHOOK_SECRET}, timeout=30)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@pytest.fixture(scope="module")
def h():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": PASS}, timeout=20)
    if r.status_code != 200:
        pytest.skip("login failed")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module", autouse=True)
def restore(h):
    yield
    r = requests.put(f"{BASE_URL}/api/ajustes", headers=h, json=ORIGINAL, timeout=30)
    assert r.status_code == 200, r.text
    for i in CREATED:
        wh({"event": "deleted", "businessId": i})


def put(h, **over):
    return requests.put(f"{BASE_URL}/api/ajustes", headers=h, json={**ORIGINAL, **over}, timeout=30)


def dash(h):
    return requests.get(f"{BASE_URL}/api/dashboard", headers=h, timeout=30).json()


# --- guia
class TestGuia:
    def test_guia_ensino_and_markdown(self, h):
        d = requests.get(f"{BASE_URL}/api/guia", headers=h, timeout=20).json()
        assert isinstance(d["ensino"], str) and len(d["ensino"]) > 500
        assert isinstance(d["markdown"], str) and len(d["markdown"]) > 200
        assert "{{APP_URL}}" not in d["ensino"]

    def test_guia_requires_jwt(self):
        assert requests.get(f"{BASE_URL}/api/guia", timeout=20).status_code == 401


# --- ajustes read / validation
class TestAjustesValidation:
    def test_get(self, h):
        d = requests.get(f"{BASE_URL}/api/ajustes", headers=h, timeout=20).json()
        assert d["valores"] == ORIGINAL
        assert d["intervalos"] == [15, 30, 60, 120]

    def test_requires_jwt(self):
        assert requests.get(f"{BASE_URL}/api/ajustes", timeout=20).status_code == 401
        assert requests.put(f"{BASE_URL}/api/ajustes", json=ORIGINAL, timeout=20).status_code == 401

    @pytest.mark.parametrize("over", [
        {"horarioInicio": "19:00", "horarioFim": "08:00"},
        {"horarioInicio": "10:00", "horarioFim": "10:00"},
        {"horarioInicio": "8:00"},
        {"horarioFim": "24:00"},
        {"horarioDias": []},
        {"horarioDias": [7]},
        {"gestorWhatsapp": ["123"]},
        {"gestorWhatsapp": ["55119999999999"]},
        {"intervaloVarreduraMin": 45},
        {"janelaMinutos": 1},
        {"limiteAtrasoMinutos": 5000},
        {"maxLeadsDetalhados": 101},
        {"pollingIntervaloMin": 0},
        {"leadTtlDias": 3},
        {"syncDias": 400},
        {"nomeEmpresa": ""},
    ])
    def test_invalid_422(self, h, over):
        r = put(h, **over)
        assert r.status_code == 422, r.text
        assert r.json().get("detail")
        assert requests.get(f"{BASE_URL}/api/ajustes", headers=h, timeout=20).json()["valores"] == ORIGINAL


# --- ajustes apply immediately
class TestAjustesApply:
    def test_frequencia_changes_next_scan(self, h):
        for m in (15, 60, 120, 30):
            r = put(h, intervaloVarreduraMin=m)
            assert r.status_code == 200, r.text
            nxt = datetime.fromisoformat(r.json()["proximaVarredura"])
            d = dash(h)
            assert d["intervaloMin"] == m
            assert d["proximaVarredura"] == r.json()["proximaVarredura"]
            if m == 15:
                assert nxt.minute % 15 == 0
            if m == 60:
                assert nxt.minute == 0
            if m == 120:
                assert nxt.minute == 0 and nxt.hour % 2 == 0

    def test_cron_off_no_next(self, h):
        r = put(h, cronAtivo=False)
        assert r.status_code == 200
        assert r.json()["proximaVarredura"] is None
        assert dash(h)["cronAtivo"] is False
        r = put(h)
        assert r.json()["proximaVarredura"] is not None

    def test_horario_affects_status_and_scan(self, h):
        r = put(h, horarioInicio="00:00", horarioFim="00:01", horarioDias=[0, 1, 2, 3, 4, 5, 6])
        assert r.status_code == 200
        d = dash(h)
        assert d["emHorarioComercial"] is False
        assert d["horario"]["inicio"] == "00:00" and d["horario"]["fim"] == "00:01"
        s = requests.post(f"{BASE_URL}/api/executar-varredura", headers={"Authorization": f"Bearer {API_TOKEN}"},
                          timeout=60).json()
        assert s["status"] == "ignorada", s
        r = put(h, horarioInicio="00:00", horarioFim="23:59", horarioDias=[0, 1, 2, 3, 4, 5, 6])
        assert dash(h)["emHorarioComercial"] is True
        # horarioAtivo false => always "inside"
        put(h, horarioAtivo=False, horarioInicio="00:00", horarioFim="00:01")
        assert dash(h)["emHorarioComercial"] is True

    def test_nome_empresa_in_report(self, h):
        nome = f"TEST_Empresa_{RUN}"
        assert put(h, nomeEmpresa=nome).status_code == 200
        r = requests.post(f"{BASE_URL}/api/executar-varredura?force=true",
                          headers={"Authorization": f"Bearer {API_TOKEN}"}, timeout=90)
        assert r.status_code == 200, r.text
        assert nome in (r.json().get("mensagem") or ""), r.json().get("mensagem")

    def test_gestor_normalized(self, h):
        r = put(h, gestorWhatsapp=["(11) 99999-0000", "55 11 98888 7777", "  "])
        assert r.status_code == 200
        assert r.json()["valores"]["gestorWhatsapp"] == ["11999990000", "5511988887777"]
        c = requests.get(f"{BASE_URL}/api/configuracoes", headers=h, timeout=20).json()
        assert c["integracoes"]["evolution"]["numerosGestor"] == 2

    def test_primeira_etapa_nomes(self, h):
        etapa = f"TEST_Etapa_{RUN}"
        assert put(h, primeiraEtapaNomes=[etapa]).status_code == 200
        i = f"TEST_{RUN}_etapa"
        CREATED.append(i)
        old = iso(datetime.now(timezone.utc) - timedelta(hours=2))
        wh({"event": "created", "businessId": i, "stage": {"name": etapa}, "createdAt": old})
        assert i in {l["id"] for l in dash(h)["criticos"]["leads"]}
        j = f"TEST_{RUN}_novo"
        CREATED.append(j)
        wh({"event": "created", "businessId": j, "stage": {"name": "Novo Lead"}, "createdAt": old})
        assert j not in {l["id"] for l in dash(h)["criticos"]["leads"]}

    def test_polling_toggle(self, h):
        assert put(h, pollingAtivo=True, pollingIntervaloMin=5).status_code == 200
        p = dash(h)["polling"]
        assert p["ativo"] is True and p["intervaloMin"] == 5
        assert put(h).status_code == 200
        assert dash(h)["polling"]["ativo"] is False

    def test_persist_after_restart(self, h):
        assert put(h, janelaMinutos=45, nomeEmpresa=f"TEST_Persist_{RUN}").status_code == 200
        subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=False, capture_output=True)
        for _ in range(40):
            time.sleep(1.5)
            try:
                if requests.get(f"{BASE_URL}/api/health", timeout=5).status_code == 200:
                    break
            except requests.RequestException:
                pass
        v = requests.get(f"{BASE_URL}/api/ajustes", headers=h, timeout=20).json()["valores"]
        assert v["janelaMinutos"] == 45 and v["nomeEmpresa"] == f"TEST_Persist_{RUN}"
        assert put(h).status_code == 200


# --- faturamento exact dates
class TestFaturamentoRange:
    def f(self, h, **p):
        return requests.get(f"{BASE_URL}/api/faturamento", headers=h, params=p, timeout=30)

    def test_range(self, h):
        r = self.f(h, inicio="2026-11-01", fim="2026-11-10")
        assert r.status_code == 200
        d = r.json()
        assert d["dias"] == 10 and d["inicio"] == "2026-11-01" and d["fim"] == "2026-11-10"
        assert [p["data"] for p in d["serie"]][0] == "2026-11-01" and d["serie"][-1]["data"] == "2026-11-10"

    def test_single_day(self, h):
        d = self.f(h, inicio="2026-11-05").json()
        assert d["dias"] == 1 and d["serie"][0]["data"] == "2026-11-05" and d["fim"] == "2026-11-05"

    def test_366_ok_367_fail(self, h):
        assert self.f(h, inicio="2025-01-01", fim="2026-01-01").status_code == 200
        assert self.f(h, inicio="2025-01-01", fim="2026-01-02").status_code == 422

    @pytest.mark.parametrize("p", [{"inicio": "2026-11-10", "fim": "2026-11-01"}, {"inicio": "10/11/2026"},
                                   {"inicio": "2026-11-01", "fim": "xx"}, {"inicio": "2026-02-30"}])
    def test_invalid(self, h, p):
        r = self.f(h, **p)
        assert r.status_code == 422 and r.json()["detail"]
